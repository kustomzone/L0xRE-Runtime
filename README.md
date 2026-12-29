# L0xRE Runtime

Run **Qwen4-35B-A3B**, **Muse Glimmer 1.5 30B**, **Inkling 2 Mini**, and **Qwen3.8 27B** locally on your NVIDIA RTX GPU. The guided installer selects a self-contained Windows or Linux build (CUDA 13.3 and compiler runtimes bundled), verifies the model files, and creates shortcuts for an OpenAI-compatible server with embedded WebUI, DFlash2 speculative decoding, KV-prefix-sharing fan-out, and on-demand vision.

[Download v0.3.1](https://github.com/seanyourhighness/L0xRE-Runtime/releases/tag/l0xre-v0.3.1) · [User guide](docs/README.md) · [Fan-out guide](#fan-out-and-multi-user-serving) · [Legacy quants](docs/LEGACY-QUANTS.md) · [FAQ](docs/FAQ.md) · [Benchmarks](docs/BENCHMARKS.md) · [v0.3.1 Release notes](docs/V031-RELEASE.md)

**What's new in [v0.3.1](docs/V031-RELEASE.md):** **Qwen4-35B-A3B V4** (`V4-Low` and `V4-Mid`) with 1D ragged per-expert mixed-bitrate MoE, `PAIR1-W18`/`W16` `1/8`-bpw STQ kernels (`L0XRE_ESCHA_PAIR1_CUBLAS=2` + `L0XRE_ESCHA_PAIR1_MOE_I8=1` enabled in V4 profiles), `Q8_0` Engram shard parity, **`V4-Mid` `-np 4` `+16.3%`** (`457.0 agg t/s` on RTX 4090), and six deep-audit bug fixes.

Previous releases: [v0.3.0](docs/V030-RELEASE.md) (Glimmer V2 + default fan-out) · [v0.2.3](docs/V023-RELEASE.md) · [v0.2.2](docs/V022-RELEASE.md) · [v0.2.1](docs/V021-RELEASE.md) · [v0.2.0](docs/V020-RELEASE.md)

## Choose a model

These are the **newest current quants** supported in `v0.3.1`. Start with **Inkling** for the smallest download, **Glimmer V2 Low** for top 12 GB quality, or **Qwen4 V4-Mid** / **Glimmer V2 Mid** for 16 GB+ GPUs. Pass `--profile <name>` on Linux or `-Profile <name>` on Windows to select any profile at install time.

| Model & Quant | GPU VRAM / Best Fit | Download (w/ vision) | Quality | Profiles |
| --- | --- | ---: | --- | --- |
| [Qwen4-35B-A3B V4-Low](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Low-v2.1) | `8.99 GiB` GPU (12 GB+ all-GPU) | `33.68 GB`* | Club 3090 `127/150` (`135` p@3) · WT2 `7.4469` | `qwen4-1m`, `qwen4-512k` |
| [Qwen4-35B-A3B V4-Mid](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Mid) | `12.39 GiB` GPU (16 GB+ all-GPU) | `37.33 GB`* | Club 3090 `132/150` (`139` p@3) · WT2 `7.3120` | `qwen4-mid-1m`, `qwen4-mid-512k` |
| [Muse Glimmer 1.5 30B V2 Low](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Low-QSA) | `8.98 GiB` GPU (12 GB+) | `14.26 GB` | Club 3090 `134/150` low / `133/150` xhigh · KLD `0.0557` | `glimmer-low` |
| [Muse Glimmer 1.5 30B V2 Mid](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Mid-16GB-QSA) | `12.92 GiB` GPU (16 GB+) | `18.48 GB` | Club 3090 `132/150` · KLD `0.0109` | `glimmer-mid` |
| [Muse Glimmer 1.5 30B V2 High](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-SweetSpot-QSA) | `16.12 GiB` GPU (24 GB+) | `21.92 GB` | Club 3090 `132/150` · KLD `0.0063` | `glimmer-high` |
| [Inkling 2 Mini V4.1 Low](https://huggingface.co/YourHighnessLA/L0xRE-v4.1-Inkling-Mini-2-Low-QSA) | `10.76 GiB` peak (12 GB+, smallest download) | `11.00 GB` | 1M context · 5/5 needle retrieval | `inkling-1m` (default), `inkling-512k` |
| [Qwen3.8 27B Low QSA](https://huggingface.co/YourHighnessLA/L0xRE-Qwen3.8-27B-Low-QSA) | `11.45 GiB` peak (12 GB+, GPU vision) | `13.33 GB` | Dense 27B QSA | `qwen38-low` |
| [Qwen3.8 27B Mid QSA](https://huggingface.co/YourHighnessLA/L0xRE-Qwen3.8-27B-Mid-QSA) | `15.67 GiB` peak (16 GB+, GPU vision) | `17.32 GB` | Dense 27B QSA | `qwen38-mid` |

\* **Qwen4 V4 disk vs VRAM:** Qwen4 V4 downloads include a `21.76 GB` host-mapped `Q8_0` Engram split-2 shard that lives in system RAM, not GPU VRAM. Both V4 checkpoints require all MoE layers GPU-resident (`-ngl 99`). Allow **5 GB extra disk space** for runtime setup. [How disk, VRAM and context differ](docs/FAQ.md#why-is-the-download-larger-than-my-vram)

> **Need an 8 GB GPU, 12 GB hybrid CPU-expert offload (`qwen4-8gb`, `qwen4-reduced-12gb`, `qwen4-mid-12gb`), or older V1 / `Low-v2.1` quants?** See **[Legacy & hybrid-offload quants](docs/LEGACY-QUANTS.md)**.

## Install and start

Use an **RTX 30, 40 or 50 series GPU with at least 12 GB VRAM** (or 8 GB with `qwen4-8gb` from [Legacy quants](docs/LEGACY-QUANTS.md)) and a CUDA 13.3-compatible NVIDIA driver. **No separate CUDA Toolkit install is required** — every archive bundles CUDA 13.3 and compiler runtime libraries.

### Windows 10 or 11

Use native 64-bit Python 3.10+ and PowerShell. The installer needs access to logical processors 0–7.

```powershell
curl.exe -fL --retry 3 -o install.cmd https://raw.githubusercontent.com/seanyourhighness/L0xRE-Runtime/main/install/install.cmd
.\install.cmd
& "$env:LOCALAPPDATA\L0xRE\start.cmd"
```

### Linux

Use Python 3.12+, `curl`, `zstd`, glibc 2.39+ and at least four available CPU cores. Ubuntu 24.04 is a suitable starting point.

```bash
curl -fL --retry 3 -o install-l0xre.sh https://raw.githubusercontent.com/seanyourhighness/L0xRE-Runtime/main/install/install.sh
bash install-l0xre.sh
"$HOME/L0xRE/start.sh"
```

**WSL2** and **native Windows** have been tested on RTX 5090 (`sm120`), with identical answers in the image checks. Linux `sm86` (RTX 3060) and `sm89` (RTX 4090) are fully GPU-verified; Windows `sm86`/`sm89` are build- and DLL-verified. See [coverage and known limits](docs/FAQ.md#which-gpus-have-been-tested).

## Connect your app

Leave the launcher running. Once the model loads, open the built-in WebUI at [http://127.0.0.1:8080/](http://127.0.0.1:8080/) (pass `-- --no-webui` to disable it), or check [the model list](http://127.0.0.1:8080/v1/models) on the same machine. Set your client's base URL to `http://127.0.0.1:8080/v1` and use the `id` from `data[0]` as the model name.

[Send a first message](docs/API.md) or run the [Python connection check](examples/check_api.py) with `--chat`. If you changed ports, use that port throughout.

## Fan-out and multi-user serving

L0xRE supports **KV-prefix-sharing fan-out**: an orchestrator and `N` parallel child requests share one prefilled prefix (system prompt, tool schemas, repo context) without re-prefilling it or evicting the orchestrator's slot.

### Default behavior

- **24 GB+ GPUs (RTX 4090 / RTX 5090):** every launcher starts in **16-slot fanout-ready mode by default** (`L0XRE_SERVER_FANOUT=1`, `L0XRE_SERVER_HOST_SHARE=1`, `L0XRE_TREE_SOLO_ONLY=1`). A single active user keeps full peak tree-speculative speed; when 2+ slots decode concurrently, the server smoothly switches to linear chain drafting and shares KV pages with zero restart.
- **12 GB GPUs (RTX 3060):** default startup stays single-slot (`-np 1`) to preserve headroom. Pass `--fanout 4` to enable parallel fan-out.

### Launcher flags

Pass these flags directly to `start.sh` / `start-<profile>.sh` (Linux) or `start.cmd` / `start-<profile>.cmd` (Windows):

| Mode | Flag | What it does | Example (Linux / Windows) |
| --- | --- | --- | --- |
| Orchestrator + parallel workers | `--fanout N` | Reserves `N + 1` slots (1 orchestrator + `N` concurrent children) | `./start-glimmer-low.sh --fanout 4`<br>`.\start-qwen4-mid-1m.cmd --fanout 8` |
| Multi-user / high concurrency | `--serve N [--preset auto\|low-latency\|max-throughput]` | Scales to `N` concurrent slots (up to 50 on Qwen4 24 GB+). `auto` uses `low-latency` for `N <= 24` and `max-throughput` above `24`. | `./start-qwen4-mid-1m.sh --serve 8 --preset low-latency`<br>`.\start-qwen4-1m.cmd --serve 32 --preset max-throughput` |
| Legacy single-slot | `--single-user` (or `--serve 0`) | Forces `-np 1` single-slot mode on any GPU | `./start-qwen4-mid-1m.sh --single-user`<br>`.\start-qwen4-mid-1m.cmd --single-user` |

### How to structure prompts for KV prefix sharing

1. **Put byte-identical shared material FIRST:** `messages[0]` system prompt, tool definitions, and shared files/context.
2. **Put each child's unique task LAST:** `messages[-1]` user prompt.
3. **Keep the shared prefix strictly static:** never inject timestamps, worker IDs, or request UUIDs inside the shared prefix — one changed byte near the start invalidates prefix reuse.
4. **Prime cold prefixes once:** before firing `N` parallel requests against a brand-new long prefix, send one tiny prime turn (`max_tokens: 4`) so every child hits `cache_n` instead of cold-prefilling concurrently.

### Using `/fanout` and the bundled helper (`skills/fanout/`)

Use [`skills/fanout/scripts/l0xre-fanout.py`](skills/fanout/scripts/l0xre-fanout.py) (pure Python 3 stdlib, no dependencies) to inspect live slots or run primed shared-prefix fan-out bursts with optional synthesis:

```bash
# Check server slots and fan-out readiness
python3 skills/fanout/scripts/l0xre-fanout.py status

# Prime once, run 4 workers concurrently on the same shared file, and synthesize
python3 skills/fanout/scripts/l0xre-fanout.py run \
  --context-file path/to/shared_module.py \
  --task "Audit error handling and edge cases." \
  --task "Audit concurrency and race conditions." \
  --task "Audit performance hotspots and allocations." \
  --task "Propose minimal unit tests for the riskiest paths." \
  --synthesize "Merge the findings into a prioritized checklist."
```

On Windows PowerShell, substitute `python skills\fanout\scripts\l0xre-fanout.py`. Pass `--url <base_url>` (or set `L0XRE_URL`) and `--api-key <key>` (or `L0XRE_API_KEY`) for remote or authenticated servers.

To add the **`/fanout`** slash command (`/fanout status`, `/fanout [N] <goal>`) to an agent harness that reads `SKILL.md` skills, copy [`skills/fanout/`](skills/fanout/) into your skills directory (for example `~/.agents/skills/fanout` or `.claude/skills/fanout`). The companion control-vector skill lives at [`skills/uncensored/SKILL.md`](skills/uncensored/SKILL.md).

### Measured fan-out speedups

Shared 20,000-token prefix, 200 tokens per answer (RTX 4090 at 300 W and RTX 3060 12 GB, `v0.3.0` + `v0.3.1`):

| GPU | Profile | Workload | Time / Throughput |
| --- | --- | --- | --- |
| RTX 4090 | `glimmer-low` | 8 parallel children | `100.6 s` (`v0.2.3`) → **`7.0 s`** |
| RTX 4090 | `qwen4-mid-1m` | 8 parallel children | `49.4 s` (`v0.2.3`) → **`6.5 s`** |
| RTX 4090 | `qwen38-low` | 4 parallel children | `208 s` (`v0.2.3`) → **`7.7 s`** |
| RTX 4090 (`v0.3.1`) | `qwen4-mid-1m` (`V4-Mid`) | `--serve 4`, DFlash2 `n_max=7` | `393.0` → **`457.0 agg t/s`** (`+16.3%`) |
| RTX 3060 12 GB | `glimmer-low --fanout 4` | 4 parallel children (`< 11,350 MiB`) | **`11.4 s`** |
| RTX 3060 12 GB | `qwen4-reduced-12gb --fanout 4` | 4 parallel children (`< 11,350 MiB`) | **`8.5 s`** |
| RTX 3060 12 GB | `inkling-1m --fanout 4` | 4 parallel children (`< 11,350 MiB`) | **`16.4 s`** |

## Switch models or update

Stop the server with **Ctrl+C** before starting another profile or updating. Run these commands from the installation folder.

| Task | Windows PowerShell | Linux |
| --- | --- | --- |
| Qwen4 V4-Low (`1M` / `512K`) | `.\start-qwen4-1m.cmd` / `.\start-qwen4-512k.cmd` | `./start-qwen4-1m.sh` / `./start-qwen4-512k.sh` |
| Qwen4 V4-Mid (`1M` / `512K`) | `.\start-qwen4-mid-1m.cmd` / `.\start-qwen4-mid-512k.cmd` | `./start-qwen4-mid-1m.sh` / `./start-qwen4-mid-512k.sh` |
| Muse Glimmer 1.5 V2 Low (12 GB+) | `.\start-glimmer-low.cmd` | `./start-glimmer-low.sh` |
| Muse Glimmer 1.5 V2 Mid (16 GB+) | `.\start-glimmer-mid.cmd` | `./start-glimmer-mid.sh` |
| Muse Glimmer 1.5 V2 High (24 GB+) | `.\start-glimmer-high.cmd` | `./start-glimmer-high.sh` |
| Inkling 2 Mini V4.1 (`1M` / `512K`) | `.\start-inkling-1m.cmd` / `.\start-inkling-512k.cmd` | `./start-inkling-1m.sh` / `./start-inkling-512k.sh` |
| Qwen3.8 27B Low / Mid | `.\start-qwen38-low.cmd` / `.\start-qwen38-mid.cmd` | `./start-qwen38-low.sh` / `./start-qwen38-mid.sh` |
| Start without vision | `.\start-inkling.cmd --no-vision` | `./start-inkling.sh --no-vision` |
| Preview / install an update | `.\update.cmd -DryRun` / `.\update.cmd` | `./update.sh --dry-run` / `./update.sh` |

For legacy hybrid CPU-offload shortcuts (`qwen4-8gb`, `qwen4-reduced-12gb`, `qwen4-mid-12gb`), see [Legacy quants](docs/LEGACY-QUANTS.md). For custom paths, storage previews, and rollback, see [install/README.md](install/README.md).

## Performance highlights

- **Qwen4-35B-A3B V4 (`v0.3.1`, RTX 4090 `sm_89`, `CUBLAS=2 MOE_I8=1`):**
  - Warm `llama-bench` (`-r 5`) vs prior V4 baseline: **`V4-Mid`** `pp4 +3.1%`, `pp8 +5.4%`, `pp16 +11.2%` (`1,223.7 t/s`), `pp2048 10,172.7 t/s`, `tg128 165.7 t/s`; **`V4-Low`** `pp4 +6.6%`, `pp8 +8.7%`, `pp16 +12.0%` (`1,292.0 t/s`), `pp2048 10,059.0 t/s`, `tg128 172.6 t/s`.
  - Live DFlash2 `-np 1` (`n_max=3`): **`V4-Mid`** `341.6` code / `236.1` prose / `315.5` json t/s; **`V4-Low`** `337.9` code / `235.1` prose / `313.4` json t/s.
  - Live DFlash2 `-np 4` (`--serve 4`, `n_max=7`): **`V4-Mid` `457.0 agg t/s`** (`+16.3%`, median slot `22.32 → 18.98 ms/round`).
  - Full `32×2048` WT2 PPL parity: `V4-Mid` **`7.3120`** (`|Δ| = 0.0030`), `V4-Low` **`7.4469`** (`|Δ| = 0.0011`), `36/36` anti-loop (`0` loops).
- **Muse Glimmer 1.5 30B V2 (`v0.3.0`):** `~2×` lower quantization KLD vs V1 (`0.0557` Low, `0.0109` Mid, `0.0063` High); `glimmer-low` `150–164 t/s` on RTX 4090, `glimmer-mid` `199.1 t/s` on RTX 5090, `glimmer-high` `131.5 t/s` on RTX 5090.
- **1M context retrieval:** Inkling 2 Mini Low QSA v4.1 and Qwen4 35B-A3B Low v2.1 each recovered **5/5 synthetic codes** past one million tokens on a single RTX 3060 12 GB. [Compare the runs](docs/1M-RETRIEVAL.md) · [Interactive viewer](https://l0xre.com/#retrieval)
- **Vision:** All 14 launcher profiles include verified on-demand vision projectors (pass `--no-vision` to skip).

Full release numbers and historical comparisons: [v0.3.1 release notes](docs/V031-RELEASE.md) · [v0.3.0 release notes](docs/V030-RELEASE.md) · [Benchmarks](docs/BENCHMARKS.md)

## Architecture

L0xRE ships from the `l0xre-next` architecture rebased directly onto upstream `llama.cpp` (`6a72ead8115d`):

- **Thin marked hooks:** Every edit to an upstream-owned file carries an `L0XRE-HOOK(<topic>)` marker (≤ 20 added lines per hunk), making upstream rebases routine.
- **Ratchet-only hook-budget ledger:** Upstream additions only shrink — **4,434 added lines across 80 upstream files** in `v0.3.1`.
- **Owned directories & clean-room KV:** Core runtime logic lives in `src/l0xre/`, `tools/server/l0xre/`, `ggml/src/ggml-cuda/exl3/`, and the pinned clean-room `l0xre-kv` library (`9c7591c31bf0cb9683385aab52b65bc8e0f3a0da`).
- **Mechanical gates (G0–G5):** Every release passes hook/ownership audit (G0), pinned CUDA build receipt (G1), unit/behavior `ctest` suite (G2), stock upstream + real-model parity (G3), and multi-GPU VRAM/speed qualification (G4–G5).

See [docs/V020-RELEASE.md](docs/V020-RELEASE.md) for architecture details.

[Get help](docs/FEEDBACK.md) · [Legacy quants](docs/LEGACY-QUANTS.md) · [Runtime manifest](MANIFEST.json) · [Model checksums](MODEL-SHA256SUMS) · [Licenses](licenses/) · [Third-party notices](THIRD-PARTY-NOTICES.md)
