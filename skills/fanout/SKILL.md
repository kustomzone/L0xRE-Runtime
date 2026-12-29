---
name: fanout
description: Run parallel KV-prefix-sharing fan-out bursts against a L0xRE server or check server fanout readiness (/fanout [status | [N] <goal>]).
---

# `/fanout` — Parallel Shared-Prefix Fan-Out on L0xRE

Runs `N` concurrent worker requests against a L0xRE `llama-server` while **borrowing one shared KV prefix** (system prompt + shared files/context) across all children with zero re-prefill and without evicting the orchestrator's slot (`L0XRE_SERVER_FANOUT=1`, default mode on 24 GB+ GPUs in `v0.3.0+`).

## Argument handling

Parse the text immediately following `/fanout`:
- **`status`** (or empty): check live server slots and fan-out readiness.
- **`[N] <goal>`** (optional integer `N`, default `4`, capped to the server's `max_children = total_slots - 1`):
  1. Run `status` first if unsure whether the server is reachable and multi-slot.
  2. Keep all shared context needed by every worker **byte-identical at the front** (`--system`, `--system-file`, `--context-file`). Never place timestamps, worker IDs, or per-child instructions inside the shared prefix.
  3. Decompose `<goal>` into `N` clean, independent child tasks (`--task`, `--tasks-file`, or `--stdin-json`).
  4. Dispatch all `N` workers in parallel with `run` (primes the shared prefix once unless `--no-prime` is set, executes all children concurrently, and reports `prefix_cache_hit_pct`, `cache_n`, `prompt_n`, and `agg_gen_tps`).
  5. Synthesize the worker outputs cleanly (directly in your reply or with `--synthesize`) and include a one-line telemetry summary showing `children`, `wall_s`, `agg_gen_tps`, and `prefix_cache_hit_pct`.

## Execution

Run the bundled cross-platform Python helper relative to this skill directory (Python 3 stdlib only, no dependencies):

- **Linux / macOS / WSL:**
  ```bash
  python3 scripts/l0xre-fanout.py status
  ```
- **Windows (PowerShell / cmd):**
  ```powershell
  python scripts\l0xre-fanout.py status
  ```

### Server URL and authentication

Defaults to `$L0XRE_URL` or `http://127.0.0.1:8080`. Pass `--url <base_url>` (trailing `/v1` is stripped automatically) and `--api-key <key>` (or `$L0XRE_API_KEY`) when targeting a non-default host or port.

### Useful `run` flags

- `--system <text>` / `--system-file <path>`: byte-identical shared system prompt for all children.
- `--context-file <path>`: append a shared file into the shared prefix (repeatable).
- `--task <text>` / `--tasks-file <json>` / `--stdin-json`: child tasks (`--tasks-file` and `--stdin-json` accept a JSON array of strings or `{"name", "prompt"}` objects).
- `--concurrency <N>` (`-n <N>`): cap parallel workers (defaults to `min(tasks, total_slots - 1)` when multi-slot).
- `--synthesize <instruction>`: run a final synthesis pass after all children finish, reusing the same shared prefix.
- `--no-thinking`: pass `chat_template_kwargs.enable_thinking = false`.
- `--reasoning-effort low|medium|high`: set reasoning effort.
- `--no-prime`: skip the initial 1-turn shared-prefix prime when the prefix is already warm.
- `--json` / `--out <path>`: emit or save structured JSON telemetry and outputs.

## Example

```bash
python3 scripts/l0xre-fanout.py run \
  --url "${L0XRE_URL:-http://127.0.0.1:8080}" \
  --context-file path/to/shared_module.py \
  --task "Audit error handling and edge cases." \
  --task "Audit concurrency, locking, and race conditions." \
  --task "Audit performance hotspots and allocations." \
  --task "Propose minimal unit tests covering the riskiest paths." \
  --synthesize "Merge the findings into a prioritized checklist."
```

### HTTP fallback (if `scripts/l0xre-fanout.py` is unavailable)

- Check server metadata & total slots: `curl -sf http://127.0.0.1:8080/props`
- Check live slot occupancy: `curl -sf http://127.0.0.1:8080/slots`

*(On Windows PowerShell: `Invoke-RestMethod http://127.0.0.1:8080/props` and `Invoke-RestMethod http://127.0.0.1:8080/slots`)*

## Notes

- Normal single-user requests keep full peak tree-speculative speed on the exact same default 24 GB+ server with zero restart (`L0XRE_TREE_SOLO_ONLY=1` switches smoothly to linear chain drafting whenever 2+ slots are active).
- If `status` reports `SINGLE-SLOT (-np 1)`, fan-out will serialize on 1 slot until the server is restarted with default 16-slot fanout mode on 24 GB+ GPUs (`./start.sh` or `.\start.cmd`) or `--fanout 4` on 12 GB GPUs (for example `./start-glimmer-low.sh --fanout 4` or `.\start-glimmer-low.cmd --fanout 4`).
