#!/usr/bin/env python3
"""Inspect or run KV-prefix-sharing fan-out bursts against a L0xRE llama-server."""
import argparse
import csv
import glob
import http.client
import json
import os
import re
import shlex
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LANG_EXT = {
    "js": ".js", "javascript": ".js", "mjs": ".js", "cjs": ".js",
    "ts": ".ts", "typescript": ".ts", "tsx": ".tsx", "jsx": ".jsx",
    "py": ".py", "python": ".py",
    "html": ".html", "htm": ".html",
    "css": ".css", "scss": ".scss",
    "json": ".json",
    "sh": ".sh", "bash": ".sh", "shell": ".sh", "zsh": ".sh",
    "cpp": ".cpp", "cc": ".cpp", "cxx": ".cpp", "c++": ".cpp",
    "c": ".c", "h": ".h", "hpp": ".hpp", "cu": ".cu", "cuh": ".cuh",
    "rs": ".rs", "rust": ".rs",
    "go": ".go", "sql": ".sql",
    "md": ".md", "markdown": ".md",
    "yaml": ".yml", "yml": ".yml", "toml": ".toml",
    "xml": ".xml", "svg": ".svg",
}

_COMPLETE_FENCE_RE = re.compile(r"```([a-zA-Z0-9_+-]*)[ \t]*\r?\n(.*?)\r?\n?```", re.DOTALL)
_OPEN_FENCE_RE = re.compile(r"```([a-zA-Z0-9_+-]*)[ \t]*\r?\n(.*)", re.DOTALL)
_CONT_HEADER_RE = re.compile(r"^\s*```[a-zA-Z0-9_+-]*[ \t]*\r?\n")
_PLACEHOLDER_RE = re.compile(r"\{([A-Za-z0-9_]+)\}")
_CMD_PLACEHOLDER_RE = re.compile(r"\{(file|name)\}")

RETRY_BACKOFF_S = 1.5
_BAD_FINISH_REASONS = ("length", "stall_timeout", "timeout")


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
    caps = props.get("chat_template_caps") if isinstance(props.get("chat_template_caps"), dict) else {}
    tmpl = props.get("chat_template") if isinstance(props.get("chat_template"), str) else ""
    effort_levels = [str(x) for x in (caps.get("reasoning_effort_levels") or [])]
    effort_rejected = [str(x) for x in (caps.get("reasoning_effort_rejected") or [])]
    supports_enable_thinking = ("enable_thinking" in tmpl) if tmpl else (not bool(effort_levels))
    m_def = re.search(r"reasoning_effort\s*\|\s*default\(\s*['\"]([a-z]+)['\"]", tmpl)
    default_reasoning_effort = m_def.group(1) if m_def else None
    max_children = max(0, total_slots - 1)
    ready = total_slots > 1
    recommended_burst = min(max_children, 8) if total_slots >= 9 else min(max_children, 4)
    max_recommended = min(max_children, 12)
    return {
        "url": base,
        "reachable": bool(props or slots),
        "fanout_ready": ready,
        "total_slots": total_slots,
        "max_children": max_children,
        "recommended_burst": recommended_burst,
        "max_recommended": max_recommended,
        "busy_slots": busy,
        "idle_slots": idle,
        "n_ctx": n_ctx,
        "model": model,
        "reasoning_effort_levels": effort_levels,
        "reasoning_effort_rejected": effort_rejected,
        "supports_enable_thinking": supports_enable_thinking,
        "default_reasoning_effort": default_reasoning_effort,
    }


def resolve_reasoning_params(
    st: dict | None,
    *,
    no_thinking: bool,
    reasoning_effort: str | None,
    reasoning_budget: int | None,
) -> tuple[bool, str | None, int | None, str | None]:
    """Map requested reasoning flags to server-compatible (no_thinking, effort, budget, note)."""
    st = st or {}
    levels = list(st.get("reasoning_effort_levels") or [])
    rejected = set(st.get("reasoning_effort_rejected") or [])
    supports_et = st.get("supports_enable_thinking", True)
    default_effort = st.get("default_reasoning_effort")

    if supports_et:
        if reasoning_effort in ("none", "off"):
            return True, None, None, None
        if no_thinking:
            return True, None, None, None
        if reasoning_effort and (reasoning_effort in rejected or (levels and reasoning_effort not in levels)):
            fallback = "low" if "low" in levels else (levels[0] if levels else None)
            note = f"reasoning_effort={reasoning_effort!r} unsupported by server template; mapped to {fallback!r}"
            return False, fallback, reasoning_budget, note
        return False, reasoning_effort, reasoning_budget, None

    if not levels:
        return no_thinking, reasoning_effort, reasoning_budget, None

    lowest = "low" if "low" in levels else levels[0]
    if no_thinking or reasoning_effort in ("none", "off"):
        return False, lowest, None, None
    if reasoning_effort:
        if reasoning_effort in levels and reasoning_effort not in rejected:
            return False, reasoning_effort, None, None
        fallback = "medium" if (reasoning_effort == "high" and "medium" in levels) else lowest
        note = f"reasoning_effort={reasoning_effort!r} unsupported by server template; mapped to {fallback!r}"
        return False, fallback, None, note
    if reasoning_budget is not None:
        rb = int(reasoning_budget)
        if rb <= 1024:
            mapped = lowest
        elif rb <= 2048:
            mapped = "medium" if "medium" in levels else lowest
        else:
            mapped = "high" if "high" in levels else ("medium" if "medium" in levels else lowest)
        return False, mapped, None, None
    if default_effort == "xhigh":
        return False, lowest, None, None
    return False, None, None, None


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
    extras = []
    if st.get("reasoning_effort_levels"):
        extras.append(f"effort={st['reasoning_effort_levels']}")
    if not st.get("supports_enable_thinking", True):
        extras.append("enable_thinking=no")
    extra_s = (" | " + " | ".join(extras)) if extras else ""
    print(
        f"L0xRE fanout: {flag} | url={st['url']} | model={st['model']} | "
        f"slots={st['total_slots']} (idle={st['idle_slots']}, busy={st['busy_slots']}, "
        f"max_children={st['max_children']}, recommended_burst={st['recommended_burst']}) | "
        f"n_ctx={st['n_ctx']}{extra_s}"
    )
    if not st["fanout_ready"]:
        print(
            "Hint: restart with `python3 l0xre/launcher/launch.py --profile <name> --serve 9` (or default 16-slot on 24 GB GPUs) "
            "or `--fanout 4` on 12 GB GPUs.",
            file=sys.stderr,
        )
    return 0


def render_template(tmpl: str, mapping: dict[str, str]) -> str:
    """Substitute only known {identifier} placeholders; leave literal braces untouched."""
    return _PLACEHOLDER_RE.sub(lambda m: mapping[m.group(1)] if m.group(1) in mapping else m.group(0), tmpl)


def extract_code_block(content: str) -> tuple[str | None, str | None, bool]:
    """Extract the largest fenced code block from markdown content.

    Returns (code_or_none, lang_tag_or_none, fence_balanced).
    """
    balanced = (content.count("```") % 2) == 0
    matches = _COMPLETE_FENCE_RE.findall(content)
    if matches:
        lang, body = max(matches, key=lambda m: len(m[1]))
        return body, (lang.strip().lower() or None), balanced
    m_open = _OPEN_FENCE_RE.search(content)
    if m_open:
        lang, body = m_open.group(1), m_open.group(2)
        return body, (lang.strip().lower() or None), False
    return None, None, balanced


def strip_duplicate_opening_fence(prev_content: str, cont_text: str) -> str:
    """If prev_content ended inside an open fence, drop a repeated opening fence on continuation."""
    if (prev_content.count("```") % 2) == 1:
        return _CONT_HEADER_RE.sub("", cont_text, count=1)
    return cont_text


def safe_filename(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", name.strip()).strip("._-")
    return cleaned or "child"


def _reasoning_pct(content_chars: int, reasoning_chars: int) -> float:
    return round(100.0 * reasoning_chars / max(1, content_chars + reasoning_chars), 1)


def _is_number(val) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool)


def _is_integer(val) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def _matches_type(val, t: str) -> bool:
    if t == "null":
        return val is None
    if t == "boolean":
        return isinstance(val, bool)
    if t == "integer":
        return _is_integer(val)
    if t == "number":
        return _is_number(val)
    if t == "string":
        return isinstance(val, str)
    if t == "array":
        return isinstance(val, list)
    if t == "object":
        return isinstance(val, dict)
    return True


def validate_json_schema(value, schema: dict, path: str = "$") -> list[str]:
    """Pure-stdlib recursive JSON Schema validator (common Draft-07/2020-12 subset)."""
    if not isinstance(schema, dict):
        return []
    errors: list[str] = []

    if "const" in schema and value != schema["const"]:
        errors.append(f"{path}: expected const {schema['const']!r}, got {value!r}")

    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: value {value!r} not in enum {schema['enum']!r}")

    if "anyOf" in schema and isinstance(schema["anyOf"], list):
        if not any(not validate_json_schema(value, sub, path) for sub in schema["anyOf"]):
            errors.append(f"{path}: did not match anyOf")

    if "oneOf" in schema and isinstance(schema["oneOf"], list):
        hits = sum(1 for sub in schema["oneOf"] if not validate_json_schema(value, sub, path))
        if hits != 1:
            errors.append(f"{path}: matched {hits} oneOf branches (expected 1)")

    if "type" in schema:
        expected = schema["type"]
        types = expected if isinstance(expected, list) else [expected]
        if not any(_matches_type(value, t) for t in types):
            errors.append(f"{path}: expected type {expected!r}, got {type(value).__name__}")
            return errors

    if isinstance(value, str):
        if "minLength" in schema and len(value) < int(schema["minLength"]):
            errors.append(f"{path}: length {len(value)} < minLength {schema['minLength']}")
        if "maxLength" in schema and len(value) > int(schema["maxLength"]):
            errors.append(f"{path}: length {len(value)} > maxLength {schema['maxLength']}")

    if _is_number(value):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{path}: {value} < minimum {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{path}: {value} > maximum {schema['maximum']}")

    if isinstance(value, list):
        if "minItems" in schema and len(value) < int(schema["minItems"]):
            errors.append(f"{path}: len {len(value)} < minItems {schema['minItems']}")
        if "maxItems" in schema and len(value) > int(schema["maxItems"]):
            errors.append(f"{path}: len {len(value)} > maxItems {schema['maxItems']}")
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for idx, item in enumerate(value):
                errors.extend(validate_json_schema(item, item_schema, f"{path}[{idx}]"))

    if isinstance(value, dict):
        for req_key in schema.get("required") or []:
            if req_key not in value:
                errors.append(f"{path}: missing required key {req_key!r}")
        props = schema.get("properties") if isinstance(schema.get("properties"), dict) else {}
        add_props = schema.get("additionalProperties", True)
        for k, v in value.items():
            if k in props:
                errors.extend(validate_json_schema(v, props[k], f"{path}.{k}"))
            elif add_props is False:
                errors.append(f"{path}: unexpected additionalProperty {k!r}")
            elif isinstance(add_props, dict):
                errors.extend(validate_json_schema(v, add_props, f"{path}.{k}"))

    return errors


def parse_json_output(content: str):
    """Parse raw JSON or JSON inside a markdown code fence."""
    stripped = content.strip()
    try:
        return json.loads(stripped), None
    except json.JSONDecodeError as first_err:
        code, _, _ = extract_code_block(content)
        if code is not None:
            try:
                return json.loads(code.strip()), None
            except json.JSONDecodeError as fence_err:
                return None, f"invalid JSON: {fence_err.msg} at line {fence_err.lineno} col {fence_err.colno}"
        return None, f"invalid JSON: {first_err.msg} at line {first_err.lineno} col {first_err.colno}"


def append_schema_hint(user_text: str, schema: dict) -> str:
    compact = json.dumps(schema, separators=(",", ":"))
    return f"{user_text}\n\nReturn ONLY valid JSON matching this JSON Schema:\n{compact}"


def _prepare_output_body(content: str, extract_code: bool, task_ext: str | None) -> tuple[str, str, bool, bool]:
    code, lang, balanced = extract_code_block(content)
    if extract_code and code is not None:
        body = code if code.endswith("\n") else (code + "\n")
        extracted = True
        inferred_ext = LANG_EXT.get(lang or "", ".txt")
    else:
        body = content if content.endswith("\n") else (content + "\n")
        extracted = False
        inferred_ext = ".md"
    ext = str(task_ext or inferred_ext)
    if not ext.startswith("."):
        ext = "." + ext
    return body, ext, extracted, balanced


def _quote_shell_arg(val: str) -> str:
    return subprocess.list2cmdline([val]) if os.name == "nt" else shlex.quote(val)


def run_validate_cmd(cmd_tmpl: str, name: str, body: str, ext: str, timeout: float = 30.0) -> tuple[bool, int, str]:
    with tempfile.TemporaryDirectory(prefix="l0xre_val_") as td:
        fpath = Path(td) / f"{safe_filename(name)}{ext}"
        fpath.write_text(body, encoding="utf-8")
        vals = {"file": _quote_shell_arg(str(fpath)), "name": _quote_shell_arg(name)}
        cmd = _CMD_PLACEHOLDER_RE.sub(lambda m: vals[m.group(1)], cmd_tmpl)
        try:
            proc = subprocess.run(
                cmd,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return False, -1, f"validate_cmd timed out after {timeout}s"
        if proc.returncode == 0:
            return True, 0, ""
        combined = ((proc.stderr or "") + "\n" + (proc.stdout or "")).strip()
        if len(combined) > 2000:
            combined = combined[:2000] + "\n...[truncated]"
        return False, proc.returncode, combined or f"exit code {proc.returncode}"


def _is_transient_reset(exc: BaseException) -> bool:
    if isinstance(exc, (ConnectionResetError, http.client.RemoteDisconnected, BrokenPipeError)):
        return True
    if isinstance(exc, urllib.error.URLError):
        return isinstance(exc.reason, (ConnectionResetError, http.client.RemoteDisconnected, BrokenPipeError))
    return False


def _is_timeout_exc(exc: BaseException) -> bool:
    if isinstance(exc, (TimeoutError, socket.timeout)):
        return True
    if isinstance(exc, urllib.error.URLError):
        return isinstance(exc.reason, (TimeoutError, socket.timeout))
    return False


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
    reasoning_budget: int | None = None,
    response_format: dict | None = None,
    timeout: float = 300.0,
    stall_timeout: float = 60.0,
) -> dict:
    body: dict = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "cache_prompt": True,
        "stream": True,
        "timings_per_token": True,
    }
    if seed is not None:
        body["seed"] = seed
    if no_thinking:
        body["chat_template_kwargs"] = {"enable_thinking": False}
    if reasoning_effort:
        body["reasoning_effort"] = reasoning_effort
    if reasoning_budget is not None and reasoning_budget >= 0 and not no_thinking:
        body["reasoning_budget_tokens"] = int(reasoning_budget)
    if response_format is not None:
        body["response_format"] = response_format

    payload_bytes = json.dumps(body).encode("utf-8")
    read_timeout = max(0.05, min(float(stall_timeout), float(timeout)))
    t0 = time.monotonic()
    first_t = None
    timings: dict = {}
    finish_reason: str | None = None
    text_parts: list[str] = []
    reasoning_parts: list[str] = []
    error_detail: str | None = None
    retries = 0

    for attempt in range(2):
        bytes_streamed = 0
        req = urllib.request.Request(
            f"{base}/v1/chat/completions",
            payload_bytes,
            auth_headers(api_key),
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=read_timeout) as resp:
                for raw_line in resp:
                    bytes_streamed += len(raw_line)
                    if time.monotonic() - t0 > timeout:
                        finish_reason = "timeout"
                        error_detail = f"total timeout after {timeout}s"
                        break
                    if not raw_line.startswith(b"data: {"):
                        continue
                    d = json.loads(raw_line[6:])
                    if "error" in d:
                        raise RuntimeError(str(d["error"])[:300])
                    if d.get("timings"):
                        timings = d["timings"]
                    choice = (d.get("choices") or [{}])[0]
                    fr = choice.get("finish_reason")
                    if fr is not None:
                        finish_reason = str(fr)
                    delta = choice.get("delta", {})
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
            break
        except urllib.error.HTTPError as exc:
            if attempt == 0 and bytes_streamed == 0 and exc.code in (502, 503):
                exc.close()
                retries += 1
                time.sleep(RETRY_BACKOFF_S)
                continue
            raise
        except Exception as exc:
            if attempt == 0 and bytes_streamed == 0 and _is_transient_reset(exc):
                retries += 1
                time.sleep(RETRY_BACKOFF_S)
                continue
            if _is_timeout_exc(exc):
                elapsed = time.monotonic() - t0
                finish_reason = "timeout" if elapsed >= timeout else "stall_timeout"
                error_detail = f"{finish_reason} after {elapsed:.2f}s (stall_timeout={stall_timeout}s)"
                break
            raise

    wall = time.monotonic() - t0
    ttft = (first_t - t0) if first_t is not None else wall
    content = "".join(text_parts)
    reasoning = "".join(reasoning_parts)
    c_len = len(content)
    r_len = len(reasoning)
    fr_final = finish_reason or "unknown"
    prompt_n = int(timings.get("prompt_n") or 0)
    cache_n = int(timings.get("cache_n") or 0)
    pred_n = int(timings.get("predicted_n") or 0)
    gen_tps = float(timings.get("predicted_per_second") or 0.0)
    out = {
        "content": content,
        "reasoning": reasoning,
        "finish_reason": fr_final,
        "truncated": fr_final in _BAD_FINISH_REASONS,
        "content_chars": c_len,
        "reasoning_chars": r_len,
        "reasoning_pct": _reasoning_pct(c_len, r_len),
        "continues": 0,
        "retries": retries,
        "prompt_n": prompt_n,
        "cache_n": cache_n,
        "predicted_n": pred_n,
        "ttft_s": round(ttft, 3),
        "wall_s": round(wall, 3),
        "gen_tps": round(gen_tps, 1),
    }
    if error_detail:
        out["stall_error"] = error_detail
    return out


def _accumulate_turn(dst: dict, r2: dict, *, replace_content: bool = False) -> None:
    if replace_content:
        dst["content"] = r2["content"]
    dst["predicted_n"] += r2["predicted_n"]
    dst["wall_s"] = round(dst["wall_s"] + r2["wall_s"], 3)
    dst["retries"] = dst.get("retries", 0) + r2.get("retries", 0)
    dst["content_chars"] = len(dst["content"])
    dst["reasoning_pct"] = _reasoning_pct(dst["content_chars"], dst["reasoning_chars"])
    dst["finish_reason"] = r2["finish_reason"]
    dst["truncated"] = r2["finish_reason"] in _BAD_FINISH_REASONS
    dst["gen_tps"] = round(dst["predicted_n"] / max(dst["wall_s"], 1e-3), 1)
    if r2.get("stall_error"):
        dst["stall_error"] = r2["stall_error"]


def _continue_if_length(
    base: str,
    prefix_msgs: list[dict],
    r: dict,
    *,
    model: str,
    max_tokens: int,
    temperature: float,
    seed: int | None,
    api_key: str | None,
    response_format: dict | None,
    auto_continue: int,
    continue_max_tokens: int,
    timeout: float,
    stall_timeout: float,
    server_caps: dict | None = None,
) -> dict:
    cap = max(0, min(3, int(auto_continue)))
    supports_et = (server_caps or {}).get("supports_enable_thinking", True)
    min_no_think, min_effort, min_budget, _ = resolve_reasoning_params(
        server_caps, no_thinking=True, reasoning_effort=None, reasoning_budget=None
    )
    while r["finish_reason"] == "length" and r["continues"] < cap:
        cont_seed = (seed + 1000 + r["continues"]) if seed is not None else None
        if not r["content"].strip():
            # 100% of tokens went into <think>; retry with minimal reasoning so final answer lands.
            retry_msgs = prefix_msgs
            if not supports_et and len(prefix_msgs) >= 2:
                retry_msgs = prefix_msgs[:-1] + [
                    {
                        "role": "user",
                        "content": (
                            prefix_msgs[-1]["content"]
                            + "\n\nKeep reasoning very brief (1-3 short bullets) and output the complete final answer directly."
                        ),
                    }
                ]
            r2 = chat_completion(
                base,
                retry_msgs,
                model=model,
                max_tokens=max_tokens,
                temperature=temperature,
                seed=cont_seed,
                api_key=api_key,
                no_thinking=min_no_think,
                reasoning_effort=min_effort,
                reasoning_budget=min_budget,
                response_format=response_format,
                timeout=timeout,
                stall_timeout=stall_timeout,
            )
            _accumulate_turn(r, r2, replace_content=True)
        else:
            cont_msgs = prefix_msgs + [
                {"role": "assistant", "content": r["content"]},
                {
                    "role": "user",
                    "content": (
                        "Continue immediately from the exact last character where your response cut off. "
                        "Do not repeat any prior lines, preamble, or opening markdown fence."
                    ),
                },
            ]
            r2 = chat_completion(
                base,
                cont_msgs,
                model=model,
                max_tokens=continue_max_tokens,
                temperature=temperature,
                seed=cont_seed,
                api_key=api_key,
                no_thinking=min_no_think,
                reasoning_effort=min_effort,
                reasoning_budget=min_budget,
                response_format=response_format,
                timeout=timeout,
                stall_timeout=stall_timeout,
            )
            r["content"] += strip_duplicate_opening_fence(r["content"], r2["content"])
            _accumulate_turn(r, r2, replace_content=False)
        r["continues"] += 1
    return r


def _evaluate_checks(
    name: str,
    content: str,
    *,
    extract_code: bool,
    task_ext: str | None,
    schema: dict | None,
    validate_cmd: str | None,
    validate_timeout: float,
) -> tuple[dict, list[str]]:
    checks: dict = {
        "schema_valid": None,
        "schema_errors": [],
        "parsed": None,
        "valid": None,
        "validate_rc": None,
        "validate_err": "",
    }
    feedback: list[str] = []

    if schema is not None:
        parsed, parse_err = parse_json_output(content)
        if parse_err:
            checks["schema_valid"] = False
            checks["schema_errors"] = [parse_err]
            feedback.append(f"JSON schema parse error: {parse_err}")
        else:
            errs = validate_json_schema(parsed, schema)
            checks["parsed"] = parsed
            checks["schema_valid"] = len(errs) == 0
            checks["schema_errors"] = errs
            if errs:
                feedback.append("JSON schema errors:\n- " + "\n- ".join(errs[:20]))

    if validate_cmd:
        if not content.strip():
            checks["valid"] = False
            checks["validate_rc"] = -2
            checks["validate_err"] = "empty response content (all tokens consumed by reasoning)"
            feedback.append("Empty response content (all tokens consumed by reasoning).")
        else:
            body, ext, _, _ = _prepare_output_body(content, extract_code, task_ext)
            ok, rc, err = run_validate_cmd(validate_cmd, name, body, ext, timeout=validate_timeout)
            checks["valid"] = ok
            checks["validate_rc"] = rc
            checks["validate_err"] = err
            if not ok:
                feedback.append(f"Validation command failed (rc={rc}):\n{err}")

    return checks, feedback


def run_child_with_continue(
    base: str,
    sys_msg: dict,
    user_msg: dict,
    *,
    name: str = "child",
    model: str,
    max_tokens: int,
    temperature: float,
    seed: int | None,
    api_key: str | None,
    no_thinking: bool,
    reasoning_effort: str | None,
    reasoning_budget: int | None,
    auto_continue: int,
    continue_max_tokens: int,
    timeout: float,
    stall_timeout: float = 60.0,
    extract_code: bool = False,
    task_ext: str | None = None,
    schema: dict | None = None,
    strict_json: bool = False,
    validate_cmd: str | None = None,
    max_repairs: int = 1,
    validate_timeout: float = 30.0,
    repair_reasoning_budget: int | None = None,
    server_caps: dict | None = None,
) -> dict:
    resp_fmt = None
    if strict_json and schema is not None:
        resp_fmt = {
            "type": "json_schema",
            "json_schema": {"name": safe_filename(name), "schema": schema},
        }
    prefix_msgs = [sys_msg, user_msg]
    eff_no_think, eff_effort, eff_budget, _ = resolve_reasoning_params(
        server_caps,
        no_thinking=no_thinking,
        reasoning_effort=reasoning_effort,
        reasoning_budget=reasoning_budget,
    )
    r = chat_completion(
        base,
        prefix_msgs,
        model=model,
        max_tokens=max_tokens,
        temperature=temperature,
        seed=seed,
        api_key=api_key,
        no_thinking=eff_no_think,
        reasoning_effort=eff_effort,
        reasoning_budget=eff_budget,
        response_format=resp_fmt,
        timeout=timeout,
        stall_timeout=stall_timeout,
    )
    r = _continue_if_length(
        base,
        prefix_msgs,
        r,
        model=model,
        max_tokens=max_tokens,
        temperature=temperature,
        seed=seed,
        api_key=api_key,
        response_format=resp_fmt,
        auto_continue=auto_continue,
        continue_max_tokens=continue_max_tokens,
        timeout=timeout,
        stall_timeout=stall_timeout,
        server_caps=server_caps,
    )
    r["repairs"] = 0

    checks, feedback = _evaluate_checks(
        name,
        r["content"],
        extract_code=extract_code,
        task_ext=task_ext,
        schema=schema,
        validate_cmd=validate_cmd,
        validate_timeout=validate_timeout,
    )
    repair_cap = max(0, min(3, int(max_repairs)))
    while (
        feedback
        and r["repairs"] < repair_cap
        and r["finish_reason"] not in ("stall_timeout", "timeout")
    ):
        rep_seed = (seed + 2000 + r["repairs"]) if seed is not None else None
        if not r["content"].strip():
            # Never pass an empty assistant message into repair; retry fresh with minimal reasoning.
            repair_msgs = [
                sys_msg,
                {
                    "role": "user",
                    "content": (
                        user_msg["content"]
                        + "\n\nIMPORTANT: Keep reasoning minimal and output the complete final answer directly."
                    ),
                },
            ]
            rep_no_think, rep_effort, rep_rb, _ = resolve_reasoning_params(
                server_caps, no_thinking=True, reasoning_effort=None, reasoning_budget=None
            )
        else:
            fb_text = "\n\n".join(feedback)
            repair_msgs = prefix_msgs + [
                {"role": "assistant", "content": r["content"]},
                {
                    "role": "user",
                    "content": (
                        f"Your previous output failed validation:\n{fb_text}\n\n"
                        "Return the COMPLETE corrected output only. Do not repeat explanations."
                    ),
                },
            ]
            if repair_reasoning_budget is not None:
                rep_no_think, rep_effort, rep_rb, _ = resolve_reasoning_params(
                    server_caps,
                    no_thinking=int(repair_reasoning_budget) == 0,
                    reasoning_effort=None,
                    reasoning_budget=int(repair_reasoning_budget) if int(repair_reasoning_budget) > 0 else None,
                )
            else:
                rep_no_think, rep_effort, rep_rb = eff_no_think, eff_effort, eff_budget
        r2 = chat_completion(
            base,
            repair_msgs,
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            seed=rep_seed,
            api_key=api_key,
            no_thinking=rep_no_think,
            reasoning_effort=rep_effort,
            reasoning_budget=rep_rb,
            response_format=resp_fmt,
            timeout=timeout,
            stall_timeout=stall_timeout,
        )
        r2 = _continue_if_length(
            base,
            repair_msgs,
            r2,
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            seed=rep_seed,
            api_key=api_key,
            response_format=resp_fmt,
            auto_continue=auto_continue,
            continue_max_tokens=continue_max_tokens,
            timeout=timeout,
            stall_timeout=stall_timeout,
            server_caps=server_caps,
        )
        # Keep raw output if the repair itself stalled with empty content.
        replace = not (r2["finish_reason"] in ("stall_timeout", "timeout") and not r2["content"].strip())
        _accumulate_turn(r, r2, replace_content=replace)
        r["continues"] += r2.get("continues", 0)
        r["repairs"] += 1
        checks, feedback = _evaluate_checks(
            name,
            r["content"],
            extract_code=extract_code,
            task_ext=task_ext,
            schema=schema,
            validate_cmd=validate_cmd,
            validate_timeout=validate_timeout,
        )

    r.update(checks)
    return r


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


_TASK_EXTRA_KEYS = (
    "max_tokens",
    "reasoning_budget",
    "reasoning_effort",
    "no_thinking",
    "temperature",
    "ext",
    "validate_cmd",
    "schema",
    "depends_on",
)


def _normalize_depends_on(val) -> list[str]:
    if not val:
        return []
    if isinstance(val, str):
        return [val]
    if isinstance(val, list):
        return [str(x) for x in val if str(x).strip()]
    raise ValueError(f"invalid depends_on value: {val!r}")


def _normalize_task_entry(entry, fallback_name: str, source_label: str) -> dict:
    if isinstance(entry, str):
        return {"name": fallback_name, "prompt": entry}
    if isinstance(entry, dict) and "prompt" in entry:
        out = {"name": str(entry.get("name") or fallback_name), "prompt": str(entry["prompt"])}
        for k in _TASK_EXTRA_KEYS:
            if k in entry and entry[k] is not None:
                if k == "depends_on":
                    out[k] = _normalize_depends_on(entry[k])
                else:
                    out[k] = entry[k]
        return out
    raise ValueError(f"invalid task entry in {source_label}")


def _read_capped_file(path: Path, max_chars: int) -> str:
    txt = path.read_text(encoding="utf-8", errors="replace")
    if max_chars > 0 and len(txt) > max_chars:
        return txt[:max_chars] + "\n...[truncated]"
    return txt


def _load_csv_tasks(args, template: str | None) -> list[dict]:
    csv_path = Path(args.from_csv).expanduser()
    items: list[dict] = []
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        name_col = args.name_col or ("name" if "name" in fieldnames else None)
        for idx, row in enumerate(reader):
            mapping = {k: ("" if v is None else str(v)) for k, v in row.items() if k is not None}
            tname = mapping.get(name_col, "").strip() if name_col else ""
            if not tname:
                tname = f"row-{idx + 1}"
            file_content = ""
            file_path_str = ""
            if args.include_file_col:
                raw_fp = mapping.get(args.include_file_col, "").strip()
                if raw_fp:
                    p = Path(raw_fp).expanduser()
                    if not p.is_absolute() and not p.exists():
                        p = csv_path.parent / raw_fp
                    file_path_str = str(p)
                    file_content = _read_capped_file(p, args.max_file_chars)
            mapping.setdefault("name", tname)
            if args.include_file_col:
                mapping["file_path"] = file_path_str
                mapping["file_content"] = file_content
            if template is not None:
                prompt = render_template(template, mapping)
                if args.include_file_col and file_content and "{file_content}" not in template:
                    prompt += f"\n\n=== FILE: {file_path_str} ===\n{file_content}"
            else:
                kv = "\n".join(f"{k}: {v}" for k, v in row.items() if k is not None)
                prompt = kv
                if args.include_file_col and file_content:
                    prompt += f"\n\n=== FILE: {file_path_str} ===\n{file_content}"
            items.append({"name": tname, "prompt": prompt})
    return items


def _load_glob_tasks(args, template: str | None) -> list[dict]:
    matches = [Path(p) for p in sorted(glob.glob(args.glob, recursive=True)) if Path(p).is_file()]
    if not matches:
        raise ValueError(f"--glob matched no files: {args.glob}")
    used: dict[str, int] = {}
    items: list[dict] = []
    for p in matches:
        stem = safe_filename(p.stem)
        cnt = used.get(stem, 0) + 1
        used[stem] = cnt
        tname = stem if cnt == 1 else f"{stem}_{cnt}"
        content = _read_capped_file(p, args.max_file_chars) if args.inline_glob_file else ""
        mapping = {
            "path": str(p),
            "name": tname,
            "filename": p.name,
            "ext": p.suffix,
            "content": content,
        }
        if template is not None:
            prompt = render_template(template, mapping)
            if args.inline_glob_file and "{content}" not in template:
                prompt += f"\n\n=== FILE: {p} ===\n{content}"
        else:
            prompt = f"Analyze file: {p}"
            if args.inline_glob_file:
                prompt += f"\n\n=== FILE: {p} ===\n{content}"
        items.append({"name": tname, "prompt": prompt})
    return items


def load_tasks(args) -> list[dict]:
    items: list[dict] = []
    if args.stdin_json:
        raw = json.loads(sys.stdin.read())
        if not isinstance(raw, list):
            raise ValueError("--stdin-json expects a JSON array of strings or {name, prompt} objects")
        for idx, entry in enumerate(raw):
            items.append(_normalize_task_entry(entry, f"child-{idx + 1}", "--stdin-json"))
    if args.tasks_file:
        raw = json.loads(Path(args.tasks_file).read_text(encoding="utf-8"))
        if not isinstance(raw, list):
            raise ValueError("--tasks-file expects a JSON array")
        for entry in raw:
            items.append(_normalize_task_entry(entry, f"child-{len(items) + 1}", str(args.tasks_file)))
    template = None
    if getattr(args, "template_file", None):
        template = Path(args.template_file).expanduser().read_text(encoding="utf-8")
    elif getattr(args, "template", None) is not None:
        template = args.template
    if getattr(args, "from_csv", None):
        items.extend(_load_csv_tasks(args, template))
    if getattr(args, "glob", None):
        items.extend(_load_glob_tasks(args, template))
    for t in args.task or []:
        items.append({"name": f"child-{len(items) + 1}", "prompt": t})
    if not items:
        raise ValueError("no child tasks provided; pass --task, --tasks-file, --stdin-json, --from-csv, or --glob")
    return items


def build_dag_waves(tasks: list[dict]) -> list[list[int]]:
    """Validate depends_on references/cycles and return topological execution waves."""
    has_deps = any(t.get("depends_on") for t in tasks)
    if not has_deps:
        return [list(range(len(tasks)))]

    name_to_idx: dict[str, int] = {}
    for i, t in enumerate(tasks):
        nm = t["name"]
        if nm in name_to_idx:
            raise ValueError(f"duplicate task name {nm!r} is not allowed when using depends_on")
        name_to_idx[nm] = i

    pending_deps: dict[int, set[int]] = {}
    for i, t in enumerate(tasks):
        deps: set[int] = set()
        for dep_name in t.get("depends_on") or []:
            if dep_name not in name_to_idx:
                raise ValueError(f"task {t['name']!r} depends_on missing task {dep_name!r}")
            dep_idx = name_to_idx[dep_name]
            if dep_idx == i:
                raise ValueError(f"task {t['name']!r} cannot depend on itself")
            deps.add(dep_idx)
        pending_deps[i] = deps

    waves: list[list[int]] = []
    remaining = set(range(len(tasks)))
    while remaining:
        ready = sorted(i for i in remaining if not pending_deps[i])
        if not ready:
            cycle_names = sorted(tasks[i]["name"] for i in remaining)
            raise ValueError(f"dependency cycle detected involving tasks: {', '.join(cycle_names)}")
        waves.append(ready)
        for done_idx in ready:
            remaining.remove(done_idx)
        done_set = set(ready)
        for i in remaining:
            pending_deps[i] -= done_set
    return waves


def _load_resume_map(out_dir: Path) -> dict[str, dict]:
    manifest_p = out_dir / "manifest.json"
    if not manifest_p.exists():
        return {}
    try:
        data = json.loads(manifest_p.read_text(encoding="utf-8"))
    except Exception:
        return {}
    reusable: dict[str, dict] = {}
    for r in data.get("results") or []:
        if not isinstance(r, dict) or "name" not in r:
            continue
        if "error" in r:
            continue
        if r.get("truncated"):
            continue
        if r.get("finish_reason") in _BAD_FINISH_REASONS:
            continue
        if r.get("valid") is False or r.get("schema_valid") is False:
            continue
        fp = r.get("file")
        if fp and not Path(fp).exists():
            continue
        reusable[r["name"]] = r
    return reusable


def _compute_validation_tag(r: dict) -> str:
    has_any = r.get("valid") is not None or r.get("schema_valid") is not None
    if not has_any:
        return "-"
    if r.get("valid") is False or r.get("schema_valid") is False:
        return "FAIL"
    return "ok"


def write_out_dir(out_dir: Path, payload: dict, tasks: list[dict], extract_code: bool) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    used_names: dict[str, int] = {}
    for idx, r in enumerate(payload["results"]):
        if not r or "error" in r:
            continue
        task = tasks[idx] if idx < len(tasks) else {}
        if r.get("resumed") and r.get("file") and Path(r["file"]).exists():
            stem = safe_filename(r["name"])
            used_names[stem] = used_names.get(stem, 0) + 1
            continue
        content = r.get("content", "")
        body_to_write, ext, extracted, balanced = _prepare_output_body(content, extract_code, task.get("ext"))
        r["fence_balanced"] = balanced
        r["code_extracted"] = extracted
        stem = safe_filename(r["name"])
        n = used_names.get(stem, 0) + 1
        used_names[stem] = n
        fname = f"{stem}{ext}" if n == 1 else f"{stem}_{n}{ext}"
        fpath = out_dir / fname
        fpath.write_text(body_to_write, encoding="utf-8")
        r["file"] = str(fpath)

    (out_dir / "manifest.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def print_summary_table(payload: dict) -> None:
    ok_res = [r for r in payload["results"] if r and "error" not in r]
    extra = []
    if payload.get("waves", 1) > 1:
        extra.append(f"waves={payload['waves']}")
    if payload.get("invalid_count", 0) or payload.get("total_repairs", 0):
        extra.append(f"invalid={payload.get('invalid_count', 0)}, repairs={payload.get('total_repairs', 0)}")
    if payload.get("resumed_count", 0):
        extra.append(f"resumed={payload['resumed_count']}")
    if payload.get("effective_reasoning_effort"):
        extra.append(f"effort={payload['effective_reasoning_effort']}")
    extra_s = (", " + ", ".join(extra)) if extra else ""
    print(
        f"[l0xre-fanout] {len(ok_res)}/{payload['children']} children done in {payload['wall_s']}s "
        f"(concurrency={payload['concurrency']}, agg={payload['agg_gen_tps']} t/s, "
        f"prefix_cache_hit={payload['prefix_cache_hit_pct']}% "
        f"[cached={payload['total_cache_n']}, evaluated={payload['total_prompt_n']}], "
        f"truncated={payload['truncated_count']}, continues={payload['total_continues']}{extra_s})"
    )
    if payload.get("prime"):
        pr = payload["prime"]
        print(f"[l0xre-fanout] prime: prompt_n={pr['prompt_n']}, cache_n={pr['cache_n']}, wall={pr['wall_s']}s")
    print(f"{'name':14s} {'finish':9s} {'val':4s} {'gen_tok':>7s} {'think%':>6s} {'cache_n':>7s} {'tps':>6s} {'wall_s':>6s} {'c/r':>5s} file")
    for r in payload["results"]:
        if not r:
            continue
        if "error" in r:
            print(f"{r['name'][:14]:14s} {'ERROR':9s} {'-':4s} {'-':>7s} {'-':>6s} {'-':>7s} {'-':>6s} {'-':>6s} {'-':>5s} {r['error'][:80]}")
            continue
        fin = r.get("finish_reason", "unknown")
        if r.get("resumed"):
            fin = "resumed"
        elif r.get("truncated") and fin == "length":
            fin = "length!"
        val_col = _compute_validation_tag(r)
        cr_col = f"{r.get('continues', 0)}/{r.get('repairs', 0)}"
        f_col = r.get("file", "-")
        print(
            f"{r['name'][:14]:14s} {fin[:9]:9s} {val_col:4s} {r['predicted_n']:7d} {r['reasoning_pct']:5.1f}% "
            f"{r['cache_n']:7d} {r['gen_tps']:6.1f} {r['wall_s']:6.2f} {cr_col:>5s} {f_col}"
        )


def _summarize_results(results: list[dict | None], wall_s: float) -> dict:
    ok_res = [r for r in results if r and "error" not in r]
    fresh = [r for r in ok_res if not r.get("resumed")]
    tot_cache = sum(int(r.get("cache_n") or 0) for r in ok_res)
    tot_prompt = sum(int(r.get("prompt_n") or 0) for r in ok_res)
    tot_pred = sum(int(r.get("predicted_n") or 0) for r in ok_res)
    fresh_pred = sum(int(r.get("predicted_n") or 0) for r in fresh)
    hit_pct = round(100.0 * tot_cache / max(1, tot_cache + tot_prompt), 1)
    agg_tps = round((fresh_pred if fresh else tot_pred) / max(wall_s, 1e-3), 1)
    truncated_names = [r["name"] for r in ok_res if r.get("truncated")]
    invalid_names = [r["name"] for r in ok_res if r.get("valid") is False or r.get("schema_valid") is False]
    return {
        "ok_res": ok_res,
        "total_cache_n": tot_cache,
        "total_prompt_n": tot_prompt,
        "prefix_cache_hit_pct": hit_pct,
        "agg_gen_tps": agg_tps,
        "truncated_count": len(truncated_names),
        "truncated_names": truncated_names,
        "total_continues": sum(int(r.get("continues") or 0) for r in ok_res),
        "invalid_count": len(invalid_names),
        "invalid_names": invalid_names,
        "total_repairs": sum(int(r.get("repairs") or 0) for r in ok_res),
        "resumed_count": sum(1 for r in ok_res if r.get("resumed")),
    }


def _load_default_schema(args) -> dict | None:
    if not getattr(args, "schema_file", None):
        return None
    return json.loads(Path(args.schema_file).expanduser().read_text(encoding="utf-8"))


def _maybe_prime(args, base: str, sys_msg: dict, model: str, run_count: int, server_caps: dict | None = None) -> dict | None:
    if args.no_prime or run_count <= 1:
        return None
    p_no_think, p_effort, p_budget, _ = resolve_reasoning_params(
        server_caps,
        no_thinking=args.no_thinking,
        reasoning_effort=args.reasoning_effort,
        reasoning_budget=args.reasoning_budget,
    )
    prime_msgs = [sys_msg, {"role": "user", "content": "Acknowledge the shared context with OK."}]
    return chat_completion(
        base,
        prime_msgs,
        model=model,
        max_tokens=1,
        temperature=args.temperature,
        seed=args.seed,
        api_key=args.api_key,
        no_thinking=p_no_think,
        reasoning_effort=p_effort,
        reasoning_budget=p_budget,
        timeout=args.timeout,
        stall_timeout=args.stall_timeout,
    )


def _execute_waves(
    args,
    base: str,
    sys_msg: dict,
    model: str,
    tasks: list[dict],
    waves: list[list[int]],
    max_workers: int,
    default_schema: dict | None,
    reusable: dict[str, dict],
    server_caps: dict | None = None,
) -> tuple[list[dict | None], list[str], float]:
    results: list[dict | None] = [None] * len(tasks)
    errors: list[str] = []
    err_lock = threading.Lock()
    dep_max = max(0, int(args.dep_max_chars))

    for idx, item in enumerate(tasks):
        if item["name"] in reusable:
            r_prev = dict(reusable[item["name"]])
            r_prev["resumed"] = True
            results[idx] = r_prev

    name_to_idx = {t["name"]: i for i, t in enumerate(tasks)}

    t0 = time.monotonic()
    for wave_idx, wave_indices in enumerate(waves):
        to_run = [i for i in wave_indices if results[i] is None]
        if not to_run:
            continue

        def run_one(idx: int) -> None:
            item = tasks[idx]
            dep_blocks: list[str] = []
            for dep_name in item.get("depends_on") or []:
                dep_r = results[name_to_idx[dep_name]]
                if not dep_r:
                    continue
                if "error" in dep_r:
                    dep_blocks.append(f"=== DEPENDENCY OUTPUT: {dep_name} [ERROR] ===\n{dep_r['error']}")
                else:
                    txt = dep_r.get("content", "")
                    if dep_max > 0 and len(txt) > dep_max:
                        txt = txt[:dep_max] + "\n...[truncated]"
                    tag = ""
                    if dep_r.get("valid") is False or dep_r.get("schema_valid") is False:
                        tag = " [VALIDATION FAILED]"
                    elif dep_r.get("truncated"):
                        tag = " [TRUNCATED]"
                    dep_blocks.append(f"=== DEPENDENCY OUTPUT: {dep_name}{tag} ===\n{txt}")

            user_text = item["prompt"]
            if dep_blocks:
                user_text = "\n\n".join(dep_blocks) + "\n\n" + user_text

            t_schema = item.get("schema", default_schema)
            if t_schema is not None:
                user_text = append_schema_hint(user_text, t_schema)

            user_msg = {"role": "user", "content": user_text}
            seed = (args.seed + idx + 1) if args.seed is not None else None
            t_max_tokens = int(item.get("max_tokens", args.max_tokens))
            t_rb = item.get("reasoning_budget", args.reasoning_budget)
            t_rb = int(t_rb) if t_rb is not None else None
            t_no_think = bool(item.get("no_thinking", args.no_thinking))
            t_effort = item.get("reasoning_effort", args.reasoning_effort)
            t_temp = float(item.get("temperature", args.temperature))
            t_val_cmd = item["validate_cmd"] if "validate_cmd" in item else args.validate_cmd
            if t_val_cmd == "":
                t_val_cmd = None
            try:
                r = run_child_with_continue(
                    base,
                    sys_msg,
                    user_msg,
                    name=item["name"],
                    model=model,
                    max_tokens=t_max_tokens,
                    temperature=t_temp,
                    seed=seed,
                    api_key=args.api_key,
                    no_thinking=t_no_think,
                    reasoning_effort=t_effort,
                    reasoning_budget=t_rb,
                    auto_continue=args.auto_continue,
                    continue_max_tokens=args.continue_max_tokens,
                    timeout=args.timeout,
                    stall_timeout=args.stall_timeout,
                    extract_code=args.extract_code,
                    task_ext=item.get("ext"),
                    schema=t_schema,
                    strict_json=args.strict_json,
                    validate_cmd=t_val_cmd,
                    max_repairs=args.max_repairs,
                    validate_timeout=args.validate_timeout,
                    repair_reasoning_budget=args.repair_reasoning_budget,
                    server_caps=server_caps,
                )
                results[idx] = {"name": item["name"], "wave": wave_idx, **r}
            except Exception as exc:
                msg = f"{item['name']}: {exc}"
                with err_lock:
                    errors.append(msg)
                results[idx] = {"name": item["name"], "wave": wave_idx, "error": str(exc)}

        wave_workers = max(1, min(max_workers, len(to_run)))
        with ThreadPoolExecutor(max_workers=wave_workers) as pool:
            list(pool.map(run_one, to_run))

    return results, errors, round(time.monotonic() - t0, 3)


def cmd_run(args) -> int:
    base = normalize_base_url(args.url)
    st = fetch_status(base, args.api_key)
    if not st["reachable"]:
        print(f"Cannot reach L0xRE server at {base}", file=sys.stderr)
        return 1

    tasks = load_tasks(args)
    waves = build_dag_waves(tasks)
    default_schema = _load_default_schema(args)

    reusable: dict[str, dict] = {}
    if args.resume:
        if not args.out_dir:
            raise ValueError("--resume requires --out-dir")
        reusable = _load_resume_map(Path(args.out_dir).expanduser())

    pending_count = sum(1 for t in tasks if t["name"] not in reusable)
    shared_system = build_shared_system(args)
    sys_msg = {"role": "system", "content": shared_system}
    model = args.model or st["model"] or "local"

    max_workers = args.concurrency
    if max_workers is None:
        max_workers = min(len(tasks), max(1, st["max_children"]), 12) if st["fanout_ready"] else 1
    max_workers = max(1, min(max_workers, max(1, len(tasks))))

    eff_no_think, eff_effort, eff_budget, eff_note = resolve_reasoning_params(
        st,
        no_thinking=args.no_thinking,
        reasoning_effort=args.reasoning_effort,
        reasoning_budget=args.reasoning_budget,
    )
    if eff_note:
        print(f"[l0xre-fanout] note: {eff_note}", file=sys.stderr)

    prime_info = _maybe_prime(args, base, sys_msg, model, pending_count, server_caps=st)
    results, errors, fan_wall = _execute_waves(
        args, base, sys_msg, model, tasks, waves, max_workers, default_schema, reusable, server_caps=st
    )
    stats = _summarize_results(results, fan_wall)
    ok_res = stats["ok_res"]

    # Optional final synthesis on the same warm prefix.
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
            no_thinking=eff_no_think,
            reasoning_effort=eff_effort,
            reasoning_budget=eff_budget,
            timeout=args.timeout,
            stall_timeout=args.stall_timeout,
        )

    payload = {
        "url": base,
        "model": model,
        "fanout_ready": st["fanout_ready"],
        "server_slots": st["total_slots"],
        "concurrency": max_workers,
        "children": len(tasks),
        "waves": len(waves),
        "wave_plan": [[tasks[i]["name"] for i in w] for w in waves],
        "effective_reasoning_effort": eff_effort,
        "wall_s": fan_wall,
        "agg_gen_tps": stats["agg_gen_tps"],
        "total_cache_n": stats["total_cache_n"],
        "total_prompt_n": stats["total_prompt_n"],
        "prefix_cache_hit_pct": stats["prefix_cache_hit_pct"],
        "truncated_count": stats["truncated_count"],
        "truncated_names": stats["truncated_names"],
        "total_continues": stats["total_continues"],
        "invalid_count": stats["invalid_count"],
        "invalid_names": stats["invalid_names"],
        "total_repairs": stats["total_repairs"],
        "resumed_count": stats["resumed_count"],
        "prime": (
            {"prompt_n": prime_info["prompt_n"], "cache_n": prime_info["cache_n"], "wall_s": prime_info["wall_s"]}
            if prime_info
            else None
        ),
        "results": results,
        "synthesis": synthesis,
        "errors": errors,
    }

    if args.out_dir:
        write_out_dir(Path(args.out_dir).expanduser(), payload, tasks, args.extract_code)
    if args.out:
        Path(args.out).expanduser().write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    if args.summary_only:
        print_summary_table(payload)
        if synthesis:
            print(
                f"\n=== SYNTHESIS (finish={synthesis['finish_reason']}, cache_n={synthesis['cache_n']}, "
                f"gen={synthesis['predicted_n']} tok @ {synthesis['gen_tps']} t/s) ===\n{synthesis['content']}"
            )
    elif args.json:
        print(json.dumps(payload, indent=2))
    else:
        print_summary_table(payload)
        for r in results:
            if not r:
                continue
            if "error" in r:
                print(f"\n--- {r['name']} [ERROR]: {r['error']}")
            else:
                tags = []
                if r.get("resumed"):
                    tags.append("RESUMED")
                if r.get("truncated"):
                    tags.append(f"TRUNCATED:{r['finish_reason']}")
                if r.get("continues"):
                    tags.append(f"cont={r['continues']}")
                if r.get("repairs"):
                    tags.append(f"rep={r['repairs']}")
                if r.get("valid") is False or r.get("schema_valid") is False:
                    tags.append("INVALID")
                tag_str = (" [" + ", ".join(tags) + "]") if tags else ""
                print(
                    f"\n--- {r['name']}{tag_str} (finish={r['finish_reason']}, cache_n={r['cache_n']}, prompt_n={r['prompt_n']}, "
                    f"gen={r['predicted_n']} tok @ {r['gen_tps']} t/s, think={r['reasoning_pct']}%, ttft={r['ttft_s']}s) ---\n{r['content']}"
                )
        if synthesis:
            print(
                f"\n=== SYNTHESIS (finish={synthesis['finish_reason']}, cache_n={synthesis['cache_n']}, prompt_n={synthesis['prompt_n']}, "
                f"gen={synthesis['predicted_n']} tok @ {synthesis['gen_tps']} t/s) ===\n{synthesis['content']}"
            )
    return 1 if errors else 0


_JUDGE_SCHEMA = {
    "type": "object",
    "required": ["winner", "reason", "disagreements"],
    "properties": {
        "winner": {"type": "string"},
        "reason": {"type": "string"},
        "disagreements": {"type": "array", "items": {"type": "string"}},
    },
}


def cmd_best_of(args) -> int:
    base = normalize_base_url(args.url)
    st = fetch_status(base, args.api_key)
    if not st["reachable"]:
        print(f"Cannot reach L0xRE server at {base}", file=sys.stderr)
        return 1

    if args.prompt_file:
        prompt_text = Path(args.prompt_file).expanduser().read_text(encoding="utf-8", errors="replace")
    elif args.prompt:
        prompt_text = args.prompt
    else:
        raise ValueError("best-of requires --prompt or --prompt-file")

    n_cand = max(2, int(args.n))
    temps = [float(x.strip()) for x in args.temps.split(",") if x.strip()] if args.temps else [args.temperature]
    angles = list(args.angles or [])
    default_schema = _load_default_schema(args)

    tasks: list[dict] = []
    for i in range(n_cand):
        temp = temps[i % len(temps)]
        cand_prompt = prompt_text
        if angles:
            angle = angles[i % len(angles)]
            cand_prompt = f"{prompt_text}\n\nApproach angle: {angle}"
        t_entry: dict = {
            "name": f"cand-{i + 1}",
            "prompt": cand_prompt,
            "temperature": temp,
        }
        if args.ext:
            t_entry["ext"] = args.ext
        tasks.append(t_entry)

    shared_system = build_shared_system(args)
    sys_msg = {"role": "system", "content": shared_system}
    model = args.model or st["model"] or "local"
    max_workers = args.concurrency or (min(n_cand, max(1, st["max_children"]), 12) if st["fanout_ready"] else 1)
    max_workers = max(1, min(max_workers, n_cand))

    eff_no_think, eff_effort, eff_budget, eff_note = resolve_reasoning_params(
        st,
        no_thinking=args.no_thinking,
        reasoning_effort=args.reasoning_effort,
        reasoning_budget=args.reasoning_budget,
    )
    if eff_note:
        print(f"[l0xre-fanout] note: {eff_note}", file=sys.stderr)

    prime_info = _maybe_prime(args, base, sys_msg, model, n_cand, server_caps=st)
    results, errors, fan_wall = _execute_waves(
        args, base, sys_msg, model, tasks, [list(range(n_cand))], max_workers, default_schema, {}, server_caps=st
    )
    stats = _summarize_results(results, fan_wall)
    ok_res = stats["ok_res"]

    passing = [
        r for r in ok_res
        if not r.get("truncated") and r.get("valid") is not False and r.get("schema_valid") is not False
    ]
    all_failed_validation = len(passing) == 0
    pool = passing if passing else ok_res
    pool_names = {r["name"]: r for r in pool}

    judge_info: dict | None = None
    winner_res: dict | None = None
    if len(pool) == 1:
        winner_res = pool[0]
        judge_info = {
            "winner": winner_res["name"],
            "reason": "Only candidate passing validation/completion checks." if not all_failed_validation else "Only non-error candidate.",
            "disagreements": [],
            "skipped": True,
        }
    elif len(pool) >= 2 and not args.no_judge:
        criteria = args.judge or (
            "Compare correctness, completeness, edge-case handling, and code cleanliness against the original task. "
            "Surface concrete behavioral/structural disagreements before choosing the winner."
        )
        cand_blocks = "\n\n".join(f"=== CANDIDATE: {r['name']} ===\n{r['content']}" for r in pool)
        judge_user = (
            f"Original task:\n{prompt_text}\n\n"
            f"{cand_blocks}\n\n"
            f"Judging criteria: {criteria}\n"
            f"Valid candidate names: {sorted(pool_names.keys())}\n\n"
            "Return ONLY valid JSON matching this schema:\n"
            + json.dumps(_JUDGE_SCHEMA, separators=(",", ":"))
        )
        j_no_think, j_effort, j_budget, _ = resolve_reasoning_params(
            st,
            no_thinking=(False if (st.get("supports_enable_thinking", True) and args.reasoning_budget) else args.no_thinking),
            reasoning_effort=args.reasoning_effort,
            reasoning_budget=(min(args.reasoning_budget, 512) if (st.get("supports_enable_thinking", True) and args.reasoning_budget) else args.reasoning_budget),
        )
        jr = chat_completion(
            base,
            [sys_msg, {"role": "user", "content": judge_user}],
            model=model,
            max_tokens=args.judge_max_tokens,
            temperature=0.1,
            seed=args.seed,
            api_key=args.api_key,
            no_thinking=j_no_think,
            reasoning_effort=j_effort,
            reasoning_budget=j_budget,
            response_format=({"type": "json_schema", "json_schema": {"name": "judge", "schema": _JUDGE_SCHEMA}} if args.strict_json else None),
            timeout=args.timeout,
            stall_timeout=args.stall_timeout,
        )
        parsed, parse_err = parse_json_output(jr["content"])
        if parsed and isinstance(parsed, dict) and parsed.get("winner") in pool_names:
            winner_res = pool_names[parsed["winner"]]
            judge_info = {
                "winner": parsed["winner"],
                "reason": str(parsed.get("reason", "")),
                "disagreements": list(parsed.get("disagreements") or []),
                "wall_s": jr["wall_s"],
                "cache_n": jr["cache_n"],
                "predicted_n": jr["predicted_n"],
            }
        else:
            winner_res = pool[0]
            judge_info = {
                "winner": winner_res["name"],
                "reason": f"Judge fallback to first passing candidate ({parse_err or 'invalid winner name'})",
                "disagreements": [],
                "raw": jr["content"],
                "wall_s": jr["wall_s"],
                "cache_n": jr["cache_n"],
                "predicted_n": jr["predicted_n"],
            }
    elif pool:
        winner_res = pool[0]
        judge_info = {
            "winner": winner_res["name"],
            "reason": "Selected first passing candidate (--no-judge).",
            "disagreements": [],
            "skipped": True,
        }

    winner_file = None
    payload = {
        "mode": "best-of",
        "url": base,
        "model": model,
        "fanout_ready": st["fanout_ready"],
        "server_slots": st["total_slots"],
        "concurrency": max_workers,
        "children": n_cand,
        "waves": 1,
        "effective_reasoning_effort": eff_effort,
        "wall_s": fan_wall,
        "agg_gen_tps": stats["agg_gen_tps"],
        "total_cache_n": stats["total_cache_n"],
        "total_prompt_n": stats["total_prompt_n"],
        "prefix_cache_hit_pct": stats["prefix_cache_hit_pct"],
        "truncated_count": stats["truncated_count"],
        "truncated_names": stats["truncated_names"],
        "total_continues": stats["total_continues"],
        "invalid_count": stats["invalid_count"],
        "invalid_names": stats["invalid_names"],
        "total_repairs": stats["total_repairs"],
        "resumed_count": 0,
        "passing_names": [r["name"] for r in passing],
        "all_failed_validation": all_failed_validation,
        "winner": winner_res["name"] if winner_res else None,
        "winner_file": None,
        "judge": judge_info,
        "prime": (
            {"prompt_n": prime_info["prompt_n"], "cache_n": prime_info["cache_n"], "wall_s": prime_info["wall_s"]}
            if prime_info
            else None
        ),
        "results": results,
        "errors": errors,
    }

    if args.out_dir:
        out_dir = Path(args.out_dir).expanduser()
        write_out_dir(out_dir, payload, tasks, args.extract_code)
        if winner_res is not None:
            w_body, w_ext, _, _ = _prepare_output_body(winner_res["content"], args.extract_code, args.ext)
            wp = out_dir / f"winner{w_ext}"
            wp.write_text(w_body, encoding="utf-8")
            winner_file = str(wp)
            payload["winner_file"] = winner_file
            (out_dir / "manifest.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    if args.out:
        Path(args.out).expanduser().write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print_summary_table(payload)
        if judge_info:
            print(f"[best-of] winner={payload['winner']} file={winner_file or '-'} passing={len(passing)}/{n_cand} reason={judge_info['reason']}")
            for d in judge_info.get("disagreements") or []:
                print(f"  - disagreement: {d}")
        if not args.summary_only and winner_res is not None:
            print(f"\n=== WINNER ({winner_res['name']}) ===\n{winner_res['content']}")

    return 1 if (errors or winner_res is None) else 0


def _add_shared_exec_args(sp):
    sp.add_argument("--model", help="Model name for /v1/chat/completions (default: server's loaded alias)")
    sp.add_argument("--system", help="Shared system prompt text (byte-identical across all children)")
    sp.add_argument("--system-file", help="File containing shared system prompt text")
    sp.add_argument("--context-file", action="append", default=[], help="Shared context file appended to system prompt (repeatable)")
    sp.add_argument("--concurrency", "-n", type=int, help="Max concurrent children (default: min(tasks, slots-1, 12))")
    sp.add_argument("--max-tokens", type=int, default=8192)
    sp.add_argument("--temperature", type=float, default=0.6)
    sp.add_argument("--seed", type=int, default=1)
    sp.add_argument("--no-prime", action="store_true", help="Skip initial 1-turn shared-prefix prime")
    sp.add_argument("--no-thinking", action="store_true", help="Pass chat_template_kwargs.enable_thinking=false")
    sp.add_argument("--reasoning-effort", choices=("none", "off", "low", "medium", "high", "xhigh"))
    sp.add_argument("--reasoning-budget", type=int, help="Pass reasoning_budget_tokens to llama-server (>= 0)")
    sp.add_argument("--auto-continue", type=int, default=1, help="Auto-resume truncated (finish_reason=length) children up to K times (0-3, default 1)")
    sp.add_argument("--continue-max-tokens", type=int, default=4096, help="Max tokens per auto-continuation turn")
    sp.add_argument("--validate-cmd", help="Shell validation command with {file} and/or {name} placeholders")
    sp.add_argument("--max-repairs", type=int, default=1, help="Max warm-KV self-repair turns after validation/schema failure (0-3, default 1)")
    sp.add_argument("--validate-timeout", type=float, default=30.0, help="Per-invocation validation command timeout in seconds")
    sp.add_argument("--repair-reasoning-budget", type=int, help="Override reasoning_budget_tokens on repair turns (0 disables thinking)")
    sp.add_argument("--schema-file", help="JSON Schema file for lightweight validation of child outputs")
    sp.add_argument("--strict-json", action="store_true", help="Send response_format=json_schema to llama-server when schema is set")
    sp.add_argument("--dep-max-chars", type=int, default=12000, help="Max chars injected per depends_on output")
    sp.add_argument("--timeout", type=float, default=300.0, help="Total per-request timeout in seconds")
    sp.add_argument("--stall-timeout", type=float, default=60.0, help="Per-read SSE stall timeout in seconds")
    sp.add_argument("--out", help="Write full JSON payload to this file")
    sp.add_argument("--out-dir", help="Write extracted child files and manifest.json to this directory")
    sp.add_argument("--extract-code", action="store_true", help="Extract fenced code block when writing files to --out-dir")
    sp.add_argument("--summary-only", action="store_true", help="Print only compact telemetry table to stdout")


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
    _add_shared_exec_args(sp_run)
    sp_run.add_argument("--task", action="append", default=[], help="Child task prompt (repeatable)")
    sp_run.add_argument("--tasks-file", help="JSON file with array of strings or {name, prompt, ...} objects")
    sp_run.add_argument("--stdin-json", action="store_true", help="Read JSON array of tasks from stdin")
    sp_run.add_argument("--from-csv", help="Generate one child task per CSV row")
    sp_run.add_argument("--name-col", help="CSV column to use for child name (default: 'name' or row-N)")
    sp_run.add_argument("--include-file-col", help="CSV column holding a file path to load as {file_content}")
    sp_run.add_argument("--glob", help="Generate one child task per file matching glob pattern (recursive ** allowed)")
    sp_run.add_argument("--inline-glob-file", action="store_true", help="Inline matched file contents as {content} in each child prompt")
    sp_run.add_argument("--max-file-chars", type=int, default=24000, help="Max chars read per CSV/glob file")
    sp_run.add_argument("--template", help="Task prompt template using safe {placeholder} substitution")
    sp_run.add_argument("--template-file", help="File containing task prompt template")
    sp_run.add_argument("--resume", action="store_true", help="Skip healthy tasks already completed in --out-dir/manifest.json")
    sp_run.add_argument("--synthesize", help="Optional final synthesis instruction run after all children finish")
    sp_run.add_argument("--synth-max-tokens", type=int, default=4096)
    sp_run.set_defaults(func=cmd_run)

    sp_bo = sub.add_parser("best-of", help="Run N parallel candidates, filter with validation/schema, and pick winner via disagreement-aware judge")
    add_conn(sp_bo)
    _add_shared_exec_args(sp_bo)
    sp_bo.add_argument("--prompt", help="Task prompt for all candidates")
    sp_bo.add_argument("--prompt-file", help="File containing task prompt for all candidates")
    sp_bo.add_argument("--n", type=int, default=4, help="Number of candidates (>= 2, default 4)")
    sp_bo.add_argument("--temps", help="Comma-separated temperatures cycled across candidates (e.g. 0.2,0.6,0.9)")
    sp_bo.add_argument("--angles", action="append", default=[], help="Approach angle appended to candidate user prompt (repeatable)")
    sp_bo.add_argument("--ext", help="Output file extension override (e.g. .js, .py)")
    sp_bo.add_argument("--judge", help="Custom judging criteria")
    sp_bo.add_argument("--no-judge", action="store_true", help="Skip LLM judge and select first passing candidate")
    sp_bo.add_argument("--judge-max-tokens", type=int, default=2048)
    sp_bo.set_defaults(func=cmd_best_of)

    args = p.parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, OSError, urllib.error.URLError) as exc:
        print(f"[l0xre-fanout] error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
