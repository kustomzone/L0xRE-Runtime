#!/usr/bin/env python3
"""Inspect or run KV-prefix-sharing fan-out bursts against a L0xRE llama-server."""
import argparse
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def normalize_base_url(raw: str) -> str:
    url = raw.strip().rstrip("/")
    if url.endswith("/v1"):
        url = url[:-3].rstrip("/")
    return url


def auth_headers(api_key: str | None) -> dict[str, str]:
    h = {"Content-Type": "application/json"}
    if api_key:
        h["Authorization"] = f"Bearer {api_key}"
    return h


def request_json(url: str, payload: dict | None = None, api_key: str | None = None, timeout: float = 15.0):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = auth_headers(api_key) if payload is not None else ({"Authorization": f"Bearer {api_key}"} if api_key else {})
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if payload is not None else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_status(base: str, api_key: str | None) -> dict:
    props = {}
    slots = []
    try:
        props = request_json(f"{base}/props", api_key=api_key, timeout=8.0)
    except Exception:
        pass
    try:
        slots = request_json(f"{base}/slots", api_key=api_key, timeout=8.0)
    except Exception:
        slots = []
    total_slots = int(props.get("total_slots") or len(slots) or 0)
    busy = sum(1 for s in slots if isinstance(s, dict) and s.get("is_processing"))
    idle = max(0, total_slots - busy)
    model = props.get("model_alias") or props.get("model_path") or "unknown"
    n_ctx = None
    if isinstance(props.get("default_generation_settings"), dict):
        n_ctx = props["default_generation_settings"].get("n_ctx")
    if n_ctx is None and slots and isinstance(slots[0], dict):
        n_ctx = slots[0].get("n_ctx")
    ready = total_slots > 1
    return {
        "url": base,
        "reachable": bool(props or slots),
        "fanout_ready": ready,
        "total_slots": total_slots,
        "max_children": max(0, total_slots - 1),
        "busy_slots": busy,
        "idle_slots": idle,
        "n_ctx": n_ctx,
        "model": model,
    }


def cmd_status(args) -> int:
    base = normalize_base_url(args.url)
    try:
        st = fetch_status(base, args.api_key)
    except Exception as exc:
        print(f"Cannot reach L0xRE server at {base}: {exc}", file=sys.stderr)
        return 1
    if not st["reachable"]:
        print(f"Cannot reach L0xRE server at {base} (/props and /slots unavailable)", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(st, indent=2))
        return 0
    flag = "READY" if st["fanout_ready"] else "SINGLE-SLOT (-np 1)"
    print(
        f"L0xRE fanout: {flag} | url={st['url']} | model={st['model']} | "
        f"slots={st['total_slots']} (idle={st['idle_slots']}, busy={st['busy_slots']}, max_children={st['max_children']}) | "
        f"n_ctx={st['n_ctx']}"
    )
    if not st["fanout_ready"]:
        print(
            "Hint: restart on 24 GB+ GPUs with default 16-slot fanout mode (./start.sh or .\\start.cmd), "
            "or pass --fanout 4 on 12 GB GPUs (e.g. ./start-glimmer-low.sh --fanout 4).",
            file=sys.stderr,
        )
    return 0


def chat_completion(
    base: str,
    messages: list[dict],
    *,
    model: str,
    max_tokens: int,
    temperature: float,
    seed: int | None,
    api_key: str | None,
    no_thinking: bool,
    reasoning_effort: str | None,
    timeout: float,
) -> dict:
    body: dict = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": True,
        "timings_per_token": True,
    }
    if seed is not None:
        body["seed"] = seed
    if no_thinking:
        body["chat_template_kwargs"] = {"enable_thinking": False}
    if reasoning_effort:
        body["reasoning_effort"] = reasoning_effort

    t0 = time.monotonic()
    req = urllib.request.Request(
        f"{base}/v1/chat/completions",
        json.dumps(body).encode("utf-8"),
        auth_headers(api_key),
        method="POST",
    )
    first_t = None
    timings: dict = {}
    text_parts: list[str] = []
    reasoning_parts: list[str] = []
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        for raw_line in resp:
            if not raw_line.startswith(b"data: {"):
                continue
            d = json.loads(raw_line[6:])
            if "error" in d:
                raise RuntimeError(str(d["error"])[:300])
            if d.get("timings"):
                timings = d["timings"]
            delta = (d.get("choices") or [{}])[0].get("delta", {})
            c = delta.get("content") or ""
            r = delta.get("reasoning_content") or ""
            if c:
                if first_t is None:
                    first_t = time.monotonic()
                text_parts.append(c)
            if r:
                if first_t is None:
                    first_t = time.monotonic()
                reasoning_parts.append(r)
    wall = time.monotonic() - t0
    ttft = (first_t - t0) if first_t is not None else wall
    prompt_n = int(timings.get("prompt_n") or 0)
    cache_n = int(timings.get("cache_n") or 0)
    pred_n = int(timings.get("predicted_n") or 0)
    gen_tps = float(timings.get("predicted_per_second") or 0.0)
    return {
        "content": "".join(text_parts),
        "reasoning": "".join(reasoning_parts),
        "prompt_n": prompt_n,
        "cache_n": cache_n,
        "predicted_n": pred_n,
        "ttft_s": round(ttft, 3),
        "wall_s": round(wall, 3),
        "gen_tps": round(gen_tps, 1),
    }


def build_shared_system(args) -> str:
    parts: list[str] = []
    if args.system:
        parts.append(args.system)
    if args.system_file:
        parts.append(Path(args.system_file).read_text(encoding="utf-8", errors="replace"))
    for fp in args.context_file or []:
        p = Path(fp).expanduser()
        content = p.read_text(encoding="utf-8", errors="replace")
        parts.append(f"=== FILE: {p} ===\n{content}")
    if not parts:
        return "You are one of several specialized worker agents sharing the same workspace context. Answer concisely and accurately."
    return "\n\n".join(parts)


def load_tasks(args) -> list[dict]:
    items: list[dict] = []
    if args.stdin_json:
        raw = json.loads(sys.stdin.read())
        if not isinstance(raw, list):
            raise ValueError("--stdin-json expects a JSON array of strings or {name, prompt} objects")
        for idx, entry in enumerate(raw):
            if isinstance(entry, str):
                items.append({"name": f"child-{idx + 1}", "prompt": entry})
            elif isinstance(entry, dict) and "prompt" in entry:
                items.append({"name": str(entry.get("name") or f"child-{idx + 1}"), "prompt": str(entry["prompt"])})
            else:
                raise ValueError(f"invalid task entry at index {idx}")
    if args.tasks_file:
        raw = json.loads(Path(args.tasks_file).read_text(encoding="utf-8"))
        if not isinstance(raw, list):
            raise ValueError("--tasks-file expects a JSON array")
        for idx, entry in enumerate(raw):
            if isinstance(entry, str):
                items.append({"name": f"child-{len(items) + 1}", "prompt": entry})
            elif isinstance(entry, dict) and "prompt" in entry:
                items.append({"name": str(entry.get("name") or f"child-{len(items) + 1}"), "prompt": str(entry["prompt"])})
            else:
                raise ValueError(f"invalid task entry in {args.tasks_file} at index {idx}")
    for t in args.task or []:
        items.append({"name": f"child-{len(items) + 1}", "prompt": t})
    if not items:
        raise ValueError("no child tasks provided; pass --task, --tasks-file, or --stdin-json")
    return items


def cmd_run(args) -> int:
    base = normalize_base_url(args.url)
    st = fetch_status(base, args.api_key)
    if not st["reachable"]:
        print(f"Cannot reach L0xRE server at {base}", file=sys.stderr)
        return 1

    tasks = load_tasks(args)
    shared_system = build_shared_system(args)
    sys_msg = {"role": "system", "content": shared_system}
    model = args.model or st["model"] or "local"

    max_workers = args.concurrency
    if max_workers is None:
        max_workers = min(len(tasks), max(1, st["max_children"])) if st["fanout_ready"] else 1
    max_workers = max(1, min(max_workers, len(tasks)))

    # Phase 1: Prime shared prefix once so every concurrent child hits cache_n instead of cold-prefilling in parallel.
    prime_info = None
    if not args.no_prime and len(tasks) > 1:
        prime_msgs = [sys_msg, {"role": "user", "content": "Acknowledge the shared context with OK."}]
        prime_info = chat_completion(
            base,
            prime_msgs,
            model=model,
            max_tokens=4,
            temperature=args.temperature,
            seed=args.seed,
            api_key=args.api_key,
            no_thinking=args.no_thinking,
            reasoning_effort=args.reasoning_effort,
            timeout=args.timeout,
        )

    # Phase 2: Dispatch all children concurrently with byte-identical messages[0].
    results: list[dict | None] = [None] * len(tasks)
    errors: list[str] = []
    err_lock = threading.Lock()

    def run_one(idx: int) -> None:
        item = tasks[idx]
        msgs = [sys_msg, {"role": "user", "content": item["prompt"]}]
        seed = (args.seed + idx + 1) if args.seed is not None else None
        try:
            r = chat_completion(
                base,
                msgs,
                model=model,
                max_tokens=args.max_tokens,
                temperature=args.temperature,
                seed=seed,
                api_key=args.api_key,
                no_thinking=args.no_thinking,
                reasoning_effort=args.reasoning_effort,
                timeout=args.timeout,
            )
            results[idx] = {"name": item["name"], **r}
        except Exception as exc:
            msg = f"{item['name']}: {exc}"
            with err_lock:
                errors.append(msg)
            results[idx] = {"name": item["name"], "error": str(exc)}

    t0 = time.monotonic()
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        list(pool.map(run_one, range(len(tasks))))
    fan_wall = round(time.monotonic() - t0, 3)

    ok_res = [r for r in results if r and "error" not in r]
    tot_cache = sum(r["cache_n"] for r in ok_res)
    tot_prompt = sum(r["prompt_n"] for r in ok_res)
    tot_pred = sum(r["predicted_n"] for r in ok_res)
    hit_pct = round(100.0 * tot_cache / max(1, tot_cache + tot_prompt), 1)
    agg_tps = round(tot_pred / max(fan_wall, 1e-3), 1)

    # Optional Phase 3: Synthesize on the parent slot with the same shared prefix.
    synthesis = None
    if args.synthesize and ok_res:
        merged = "\n\n".join(f"### {r['name']}\n{r['content']}" for r in ok_res)
        synth_msgs = [
            sys_msg,
            {"role": "user", "content": f"Worker outputs:\n\n{merged}\n\n{args.synthesize}"},
        ]
        synthesis = chat_completion(
            base,
            synth_msgs,
            model=model,
            max_tokens=args.synth_max_tokens,
            temperature=args.temperature,
            seed=args.seed,
            api_key=args.api_key,
            no_thinking=args.no_thinking,
            reasoning_effort=args.reasoning_effort,
            timeout=args.timeout,
        )

    payload = {
        "url": base,
        "model": model,
        "fanout_ready": st["fanout_ready"],
        "server_slots": st["total_slots"],
        "concurrency": max_workers,
        "children": len(tasks),
        "wall_s": fan_wall,
        "agg_gen_tps": agg_tps,
        "total_cache_n": tot_cache,
        "total_prompt_n": tot_prompt,
        "prefix_cache_hit_pct": hit_pct,
        "prime": (
            {"prompt_n": prime_info["prompt_n"], "cache_n": prime_info["cache_n"], "wall_s": prime_info["wall_s"]}
            if prime_info
            else None
        ),
        "results": results,
        "synthesis": synthesis,
        "errors": errors,
    }

    if args.out:
        Path(args.out).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print(
            f"[l0xre-fanout] {len(ok_res)}/{len(tasks)} children done in {fan_wall}s "
            f"(concurrency={max_workers}, agg={agg_tps} t/s, prefix_cache_hit={hit_pct}% "
            f"[cached={tot_cache}, evaluated={tot_prompt}])"
        )
        if prime_info:
            print(f"[l0xre-fanout] prime: prompt_n={prime_info['prompt_n']}, cache_n={prime_info['cache_n']}, wall={prime_info['wall_s']}s")
        for r in results:
            if not r:
                continue
            if "error" in r:
                print(f"\n--- {r['name']} [ERROR]: {r['error']}")
            else:
                print(
                    f"\n--- {r['name']} (cache_n={r['cache_n']}, prompt_n={r['prompt_n']}, "
                    f"gen={r['predicted_n']} tok @ {r['gen_tps']} t/s, ttft={r['ttft_s']}s) ---\n{r['content']}"
                )
        if synthesis:
            print(
                f"\n=== SYNTHESIS (cache_n={synthesis['cache_n']}, prompt_n={synthesis['prompt_n']}, "
                f"gen={synthesis['predicted_n']} tok @ {synthesis['gen_tps']} t/s) ===\n{synthesis['content']}"
            )
    return 1 if errors else 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    def add_conn(sp):
        sp.add_argument("--url", default=os.environ.get("L0XRE_URL", "http://127.0.0.1:8080"),
                        help="L0xRE server base URL (default: $L0XRE_URL or http://127.0.0.1:8080)")
        sp.add_argument("--api-key", default=os.environ.get("L0XRE_API_KEY"))
        sp.add_argument("--json", action="store_true", help="Emit structured JSON output")

    sp_st = sub.add_parser("status", help="Check live L0xRE server slots and fan-out readiness")
    add_conn(sp_st)
    sp_st.set_defaults(func=cmd_status)

    sp_run = sub.add_parser("run", help="Prime a shared prefix once and run N child tasks concurrently")
    add_conn(sp_run)
    sp_run.add_argument("--model", help="Model name for /v1/chat/completions (default: server's loaded alias)")
    sp_run.add_argument("--system", help="Shared system prompt text (byte-identical across all children)")
    sp_run.add_argument("--system-file", help="File containing shared system prompt text")
    sp_run.add_argument("--context-file", action="append", default=[], help="Shared context file appended to system prompt (repeatable)")
    sp_run.add_argument("--task", action="append", default=[], help="Child task prompt (repeatable)")
    sp_run.add_argument("--tasks-file", help="JSON file with array of strings or {name, prompt} objects")
    sp_run.add_argument("--stdin-json", action="store_true", help="Read JSON array of tasks from stdin")
    sp_run.add_argument("--concurrency", "-n", type=int, help="Max concurrent children (default: min(tasks, slots-1))")
    sp_run.add_argument("--max-tokens", type=int, default=512)
    sp_run.add_argument("--temperature", type=float, default=0.6)
    sp_run.add_argument("--seed", type=int, default=1)
    sp_run.add_argument("--no-prime", action="store_true", help="Skip initial 1-turn shared-prefix prime")
    sp_run.add_argument("--no-thinking", action="store_true", help="Pass chat_template_kwargs.enable_thinking=false")
    sp_run.add_argument("--reasoning-effort", choices=("low", "medium", "high"))
    sp_run.add_argument("--synthesize", help="Optional final synthesis instruction run after all children finish")
    sp_run.add_argument("--synth-max-tokens", type=int, default=1024)
    sp_run.add_argument("--timeout", type=float, default=300.0)
    sp_run.add_argument("--out", help="Write full JSON payload to this file")
    sp_run.set_defaults(func=cmd_run)

    args = p.parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, OSError, urllib.error.URLError) as exc:
        print(f"[l0xre-fanout] error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
