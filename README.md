# L0xRE Runtime

Run **Qwen4-35B-A3B**, **Muse Glimmer 1.5 30B**, **Inkling 2 Mini**, and **Qwen3.8 27B** locally on your NVIDIA RTX GPU. The guided installer selects a self-contained Windows or Linux build (CUDA 13.3 and compiler runtimes bundled), verifies the model files, and creates shortcuts for an OpenAI-compatible server with embedded WebUI, DFlash2 speculative decoding, KV-prefix-sharing fan-out, and on-demand vision.

[Download v0.3.4](https://github.com/seanyourhighness/L0xRE-Runtime/releases/tag/l0xre-v0.3.4) · [User guide](docs/README.md) · [Fan-out guide](#fan-out-and-multi-user-serving) · [Legacy quants](docs/LEGACY-QUANTS.md) · [FAQ](docs/FAQ.md) · [N/150 Competitor Benchmarks](docs/BENCHMARKS-N150.md) · [Benchmarks](docs/BENCHMARKS.md) · [v0.3.4 Release notes](docs/V034-RELEASE.md)

**What's new in [v0.3.4](docs/V034-RELEASE.md):** **multi-slot concurrency & fan-out isolation hardening**, **`~11 GB` desktop headroom across 12 GB profiles** with the smaller `Q2K-FFN-v2` draft for `glimmer-low` (`-523 MB`, `13.74 GB` download), **Windows MoE device cache + cubin-only `sm_120a`** (`-34 MB` archive), **tuned RTX 4090 `HOT=8192`** (`+17.0%` agg t/s, `2.09×` faster TTFT) & **RTX 3060 `glimmer-low --fanout 4` `T423–T434` + `HOT=1024`** (`11,097 MiB` peak), and the **`/fanout` v2 orchestrator skill** (`DAG`, JSON schema, warm self-repair, `best-of`, auto-`low` Glimmer reasoning).

Previous releases: [v0.3.3](docs/V033-RELEASE.md) (Glimmer V3 speedups + `V3-Mid-v2`) · [v0.3.2](docs/V032-RELEASE.md) (Qwen4 V4 hybrid/High + Glimmer V3) · [v0.3.1](docs/V031-RELEASE.md) (Qwen4 V4-Low/V4-Mid) · [v0.3.0](docs/V030-RELEASE.md) (Glimmer V2 + default fan-out) · [v0.2.3](docs/V023-RELEASE.md) · [v0.2.2](docs/V022-RELEASE.md) · [v0.2.1](docs/V021-RELEASE.md) · [v0.2.0](docs/V020-RELEASE.md)

## Choose a model

These are the **newest current quants** supported in `v0.3.4`. Start with **Inkling** for the smallest download, **Glimmer V3 Low** or **Qwen4 V4-Mid Hybrid** for 12 GB GPUs, **Qwen4 V4-High Hybrid** / **Glimmer V3 Mid-v2** for 16 GB GPUs, or **Qwen4 V4-High** / **Glimmer V3 High** for 24 GB+ GPUs. Pass `--profile <name>` on Linux or `-Profile <name>` on Windows to select any profile at install time.

| Model & Quant | GPU VRAM / Best Fit | Download (w/ vision) | Quality | Profiles |
| --- | --- | ---: | --- | --- |
| [Qwen4-35B-A3B V4-Low](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Low-v2.1) | `8.99 GiB` GPU all-GPU · `7.35 GiB` (`8gb`) / `11.08 GiB` (`reduced-12gb`) hybrid | `33.68 GB`* | Club 3090 `127/150` (`135` p@3) · WT2 `7.4469` | `qwen4-1m`, `qwen4-512k`, `qwen4-8gb`, `qwen4-reduced-12gb` |
| [Qwen4-35B-A3B V4-Mid](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Mid) | `12.39 GiB` GPU all-GPU · `11.47 GiB` (`12gb`) hybrid | `37.33 GB`* | Club 3090 `132/150` (`139` p@3) · WT2 `7.3120` | `qwen4-mid-1m`, `qwen4-mid-512k`, `qwen4-mid-12gb` |
| [Qwen4-35B-A3B V4-High](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-High) | `15.18 GiB` GPU all-GPU (`17.80 GiB` loaded @ 1M) · `13.66 GiB` (`16gb`) hybrid | `40.32 GB`* | WT2 `7.3435` (Top-1 `56.75%`) · 36/36 anti-loop | `qwen4-high-1m`, `qwen4-high-512k`, `qwen4-high-16gb` |
| [Muse Glimmer 1.5 30B V3 Low](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Low-QSA) | `8.99 GiB` GPU (12 GB+) | `13.74 GB` | Club 3090 `133/150` low · **`134/150` xhigh (#1)** · WT2 KLD `0.0477` · PPL `8.5490` | `glimmer-low` |
| [Muse Glimmer 1.5 30B V3 Mid-v2](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Mid-16GB-QSA) | `12.51 GiB` GPU (16 GB+) | `18.06 GB` | Club 3090 `131/150` low · `129/150` xhigh (`88/90` core 6) · WT2 PPL `8.3846` | `glimmer-mid` |
| [Muse Glimmer 1.5 30B V3 High](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-SweetSpot-QSA) | `16.08 GiB` GPU (24 GB+) | `21.88 GB` | WT2 KLD `0.0048` (`-23.1%` vs V2) · PPL `8.3077` | `glimmer-high` |
| [Inkling 2 Mini V4.1 Low](https://huggingface.co/YourHighnessLA/L0xRE-v4.1-Inkling-Mini-2-Low-QSA) | `10.76 GiB` peak (12 GB+, smallest download) | `11.00 GB` | 1M context · 5/5 needle retrieval | `inkling-1m` (default), `inkling-512k` |
| [Qwen3.8 27B Low QSA](https://huggingface.co/YourHighnessLA/L0xRE-Qwen3.8-27B-Low-QSA) | `11.45 GiB` peak (12 GB+, GPU vision) | `13.33 GB` | Dense 27B QSA | `qwen38-low` |
| [Qwen3.8 27B Mid QSA](https://huggingface.co/YourHighnessLA/L0xRE-Qwen3.8-27B-Mid-QSA) | `15.67 GiB` peak (16 GB+, GPU vision) | `17.32 GB` | Dense 27B QSA | `qwen38-mid` |

\* **Qwen4 V4 disk vs VRAM:** Qwen4 V4 downloads include a `21.76 GB` host-mapped `Q8_0` Engram split-2 shard that lives in system RAM, not GPU VRAM. All-GPU profiles (`*-1m`, `*-512k`) keep all MoE layers GPU-resident (`-ngl 99`), while hybrid profiles (`qwen4-8gb`, `qwen4-reduced-12gb`, `qwen4-mid-12gb`, `qwen4-high-16gb`) offload the smallest MoE layers to CPU RAM with the GPU device cache. Allow **5 GB extra disk space** for runtime setup. [How disk, VRAM and context differ](docs/FAQ.md#why-is-the-download-larger-than-my-vram)

> **Looking for superseded uniform-K Qwen4 (`Low-v2.1` / `Mid`), Glimmer V1/V2, or historical `v0.1.x` checkpoints?** See **[Legacy quants](docs/LEGACY-QUANTS.md)**.

## N/150 Head-to-Head Benchmarks (L0xRE vs. Unsloth vs. ISTA-DASLab)

**2,850 verified agentic evaluations** (`19 arms × 150 scenarios`) on one **RTX 4090 (24 GB, `v0.3.3` `sm_89`, `-c 131072`, `q8_0` KV, shared `Q8_0` Engram, DFlash2)** comparing **L0xRE STQ `PAIR1-W18`** against **Unsloth Dynamic (`UD3.1` / `UD3.5`)** and **ISTA-DASLab `GSQ-RCO`**:

![L0xRE N/150 Head-to-Head Benchmark Summary](docs/assets/n150-2026-12-29/n150-hero-summary.png)

- **Glimmer Low (`~9.1–10.2 GB` GPU):** **`V3-Low` swept both efforts** — **`133/150` (`low`)** and **`134/150` (`xhigh`, #1 overall)**, **`236.0 tok/s`** sustained (`+31–42%` faster), `429.2` total tok/pass, fastest wall time (`725s` / `1,691s`).
- **Glimmer Mid (`~13.1–13.4 GB` GPU):** `Unsloth UD-Q3_K_XL` led `low` (`136` vs `131`), while **`V3-Mid-v2`** led `low` Non-CLI (`103` vs `102`), fewest tokens (`57.0K` vs `63.3K`), and tied on `xhigh` (`129/150`, `88/90` Core 6 vs `87`, `91s` faster, `228 MiB` less VRAM).
- **Qwen4 Low (`~9.65–10.68 GB` GPU):** **`V4-Low` won cleanly** — **`128/150`** (`+2` vs `UD-IQ1_M`, tied `14.31 GB` `UD-IQ2_M`), **#1 Non-CLI (`99/110`)**, **`-28%` fewer tokens** (`170.6K` vs `236.8K`), fastest wall time (`1,150s`), smallest VRAM (`12,246 MiB`).
- **Runtime fidelity:** **`V4-Mid`** ranked #1 in Qwen4 DFlash2 acceptance (**`53.70%`**), **`V3-Mid-v2`** ranked #1 in Glimmer `xhigh` (**`44.70%`**), **`0`** graph reallocs across all 19 valid runs.

**[Read the full N/150 benchmark report, all 5 charts, per-pack heatmap & checksums →](docs/BENCHMARKS-N150.md)** · **[Interactive HuggingFace Blog Space →](https://huggingface.co/spaces/YourHighnessLA/L0xRE-N150-Benchmarks)** · **[HF Collection →](https://huggingface.co/collections/YourHighnessLA/l0xre-v033-n-150-benchmarks-and-active-quants-6b347a7b37628ae395c07475)**

## Install and start

Use an **RTX 30, 40 or 50 series GPU with at least 12 GB VRAM** (or 8 GB with `qwen4-8gb`) and a CUDA 13.3-compatible NVIDIA driver. **No separate CUDA Toolkit install is required** — every archive bundles CUDA 13.3 and compiler runtime libraries.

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

Use [`skills/fanout/scripts/l0xre-fanout.py`](skills/fanout/scripts/l0xre-fanout.py) (pure Python 3 stdlib, no dependencies) to inspect live slots or run primed shared-prefix fan-out v2 bursts (DAG `depends_on` waves, `--validate-cmd` warm-KV self-repair, `--schema-file`/`--strict-json`, `best-of`, `--from-csv`/`--glob`, `--resume`, `--stall-timeout`, and capability-aware reasoning detection for Qwen4 vs Muse Glimmer):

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
| Qwen4 V4-Low (`1M` / `512K`, 12 GB+ all-GPU) | `.\start-qwen4-1m.cmd` / `.\start-qwen4-512k.cmd` | `./start-qwen4-1m.sh` / `./start-qwen4-512k.sh` |
| Qwen4 V4-Low Hybrid (`8gb` / `reduced-12gb`) | `.\start-qwen4-8gb.cmd` / `.\start-qwen4-reduced-12gb.cmd` | `./start-qwen4-8gb.sh` / `./start-qwen4-reduced-12gb.sh` |
| Qwen4 V4-Mid (`1M` / `512K`, 16 GB+ all-GPU) | `.\start-qwen4-mid-1m.cmd` / `.\start-qwen4-mid-512k.cmd` | `./start-qwen4-mid-1m.sh` / `./start-qwen4-mid-512k.sh` |
| Qwen4 V4-Mid Hybrid (`12gb`) | `.\start-qwen4-mid-12gb.cmd` | `./start-qwen4-mid-12gb.sh` |
| Qwen4 V4-High (`1M` / `512K`, 24 GB+ all-GPU) | `.\start-qwen4-high-1m.cmd` / `.\start-qwen4-high-512k.cmd` | `./start-qwen4-high-1m.sh` / `./start-qwen4-high-512k.sh` |
| Qwen4 V4-High Hybrid (`16gb`) | `.\start-qwen4-high-16gb.cmd` | `./start-qwen4-high-16gb.sh` |
| Muse Glimmer 1.5 V3 Low (12 GB+) | `.\start-glimmer-low.cmd` | `./start-glimmer-low.sh` |
| Muse Glimmer 1.5 V3 Mid-v2 (16 GB+) | `.\start-glimmer-mid.cmd` | `./start-glimmer-mid.sh` |
| Muse Glimmer 1.5 V3 High (24 GB+) | `.\start-glimmer-high.cmd` | `./start-glimmer-high.sh` |
| Inkling 2 Mini V4.1 (`1M` / `512K`) | `.\start-inkling-1m.cmd` / `.\start-inkling-512k.cmd` | `./start-inkling-1m.sh` / `./start-inkling-512k.sh` |
| Qwen3.8 27B Low / Mid | `.\start-qwen38-low.cmd` / `.\start-qwen38-mid.cmd` | `./start-qwen38-low.sh` / `./start-qwen38-mid.sh` |
| Start without vision | `.\start-inkling.cmd --no-vision` | `./start-inkling.sh --no-vision` |
| Preview / install an update | `.\update.cmd -DryRun` / `.\update.cmd` | `./update.sh --dry-run` / `./update.sh` |

For custom paths, storage previews, and rollback, see [install/README.md](install/README.md). For superseded uniform-K Qwen4 and Glimmer V1/V2 checkpoints, see [Legacy quants](docs/LEGACY-QUANTS.md).

## Performance highlights

- **Qwen4-35B-A3B V4 Hybrid (`v0.3.2`, RTX 3060 `sm_86` & RTX 4090 `sm_89`):**
  - **`V4-Mid` 12 GB (`qwen4-mid-12gb`, `11,469 MiB`):** essay `102.5 t/s` (`+1.6%` vs legacy uniform-K `Mid`), prime `1,498.7 t/s` (`+9.8%`), `--fanout 4` wave 1 `114.7` (`+21.2%`), wave 2 `145.4 agg t/s` (`+13.9%`, `3.253 s`).
  - **`V4-Low` 8 GB (`qwen4-8gb`, `7,349 MiB`):** essay `98.5 t/s` (`+32.9%` vs legacy `Low-v2.1`), prime `1,417.3 t/s` (`+9.5%`), `--fanout 4` wave 1 `95.1` (`+17.0%`), wave 2 `116.5 agg t/s` (`+7.0%`).
  - **`V4-Low` Reduced 12 GB (`qwen4-reduced-12gb`, `-c 1048576`, `11,079 MiB`):** code `158.7 t/s`, prime `1,865.4 t/s`, `--fanout 4` wave 2 `147.3 agg t/s` (`3.129 s`).
  - **`V4-High` 16 GB (`qwen4-high-16gb`, RTX 4090, `13,664 MiB` peak):** essay `151.8 / 186.3 t/s`, code `179.7 / 210.3 t/s`, prime `2,369.2 t/s`, `--fanout 4` wave 2 `210.5 agg t/s` (`2.262 s`). All-GPU `qwen4-high-1m` loads in `17,796 MiB` on RTX 4090.
- **Muse Glimmer 1.5 30B V3 (`v0.3.3` speedups + `V3-Mid-v2`):**
  - **RTX 3060 (`sm_86`, `V3-Low`, `PAIR1` dual-HMMA):** Code **`79.2 t/s`** (`47.36 ms/rnd`, beats `V2-Low` `77.3 t/s`), `--fanout 4` **`11.32 s / 131.3 agg t/s`** (`+13.1%` vs `V2-Low`).
  - **RTX 4090 (`sm_89`):** `V3-Low` `--fanout 4` **`357.8 agg t/s`** (`+6.5%`), `V3-Mid-v2` `mprof N=4` **`361.5 t/s`** / `--fanout 4` **`335.1 agg t/s`** (`+8.1%`), `V3-High` `mprof N=4` **`330.1 t/s`** / `--fanout 4` **`292.6 agg t/s`** (`+5.9%`).
  - **Rebuilt `V3-Mid-v2`:** `13.55 GiB` file / `12.51 GiB` GPU body+head (`00c72ff6...`), C++ WT2 PPL **`8.3846`** (`Δ=-0.0127`), `36/36` anti-loop, 17K QSA needle PASS.
- **1M context retrieval:** Inkling 2 Mini Low QSA v4.1 and Qwen4 35B-A3B Low v2.1 each recovered **5/5 synthetic codes** past one million tokens on a single RTX 3060 12 GB. [Compare the runs](docs/1M-RETRIEVAL.md) · [Interactive viewer](https://l0xre.com/#retrieval)
- **Vision:** All 17 launcher profiles include verified on-demand vision projectors (pass `--no-vision` to skip).

Full release numbers and historical comparisons: [v0.3.4 release notes](docs/V034-RELEASE.md) · [v0.3.3 release notes](docs/V033-RELEASE.md) · [v0.3.2 release notes](docs/V032-RELEASE.md) · [v0.3.1 release notes](docs/V031-RELEASE.md) · [v0.3.0 release notes](docs/V030-RELEASE.md) · [Benchmarks](docs/BENCHMARKS.md)

## Architecture

L0xRE ships from the `l0xre-next` architecture rebased directly onto upstream `llama.cpp` (`6a72ead8115d`):

- **Thin marked hooks:** Every edit to an upstream-owned file carries an `L0XRE-HOOK(<topic>)` marker (≤ 20 added lines per hunk), making upstream rebases routine.
- **Ratchet-only hook-budget ledger:** Upstream additions only shrink — **4,396 added lines across 80 upstream files** in `v0.3.4`.
- **Owned directories & clean-room KV:** Core runtime logic lives in `src/l0xre/`, `tools/server/l0xre/`, `ggml/src/ggml-cuda/exl3/`, and the pinned clean-room `l0xre-kv` library (`9c7591c31bf0cb9683385aab52b65bc8e0f3a0da`).
- **Mechanical gates (G0–G5):** Every release passes hook/ownership audit (G0), pinned CUDA build receipt (G1), unit/behavior `ctest` suite (G2), stock upstream + real-model parity (G3), and multi-GPU VRAM/speed qualification (G4–G5).

See [docs/V020-RELEASE.md](docs/V020-RELEASE.md) for architecture details.

[Get help](docs/FEEDBACK.md) · [Legacy quants](docs/LEGACY-QUANTS.md) · [Runtime manifest](MANIFEST.json) · [Model checksums](MODEL-SHA256SUMS) · [Licenses](licenses/) · [Third-party notices](THIRD-PARTY-NOTICES.md)
