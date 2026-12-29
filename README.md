# L0xRE Runtime

Run **Inkling**, **Qwen4**, **Muse Glimmer 1.5**, and **Qwen3.8 27B** on your own NVIDIA RTX GPU. The guided installer selects a self-contained Windows or Linux build (CUDA 13.3 and compiler runtimes bundled), verifies the model files, and creates shortcuts for a local OpenAI-compatible server with embedded WebUI, DFlash2 speculative decoding, and on-demand vision.

[Download v0.3.1](https://github.com/seanyourhighness/L0xRE-Runtime/releases/tag/l0xre-v0.3.1) · [User guide](docs/README.md) · [FAQ](docs/FAQ.md) · [Benchmarks](docs/BENCHMARKS.md) · [v0.3.1 Release notes](docs/V031-RELEASE.md)

**New in [v0.3.1](docs/V031-RELEASE.md): Qwen4-35B-A3B V4 (`V4-Low` and `V4-Mid`) with 1D ragged per-expert mixed-bitrate MoE, `PAIR1-W18`/`W16` `1/8`-bpw STQ kernels (`CUBLAS=2` + `MOE_I8=1` enabled in V4 profiles), `Q8_0` Engram shard parity, `V4-Mid` `-np 4` `+16.3%` (`457.0 agg t/s` on RTX 4090), and six deep-audit bug fixes.** Legacy uniform-K `Low-v2.1` / `Mid` stay pinned for `qwen4-8gb`, `qwen4-reduced-12gb`, and `qwen4-mid-12gb`.

[v0.3.0](docs/V030-RELEASE.md) added Muse Glimmer 1.5 30B V2 (`glimmer-low`, `glimmer-mid`, and `glimmer-high`), fan-out & multi-user serving by default on 24 GB+ GPUs (`--fanout N`, `--serve N`), fractional half-bit + INT8-folded ESCHA kernels, three-tier correctness fixes, and experimental host-backed sparse KV for ordinary GGUFs.

**[v0.2.3](docs/V023-RELEASE.md) fixes two crashes with several users.** On v0.2.2, two or more users with long prompts could stop a Glimmer server. If you run v0.2.2, update. Speeds and model files are unchanged, and four users now fit on an RTX 3060 with `--low-vram on -- -np 4`.

**New in [v0.2.2](docs/V022-RELEASE.md): faster Muse Glimmer 1.5 on every card, and a setting that keeps Glimmer Low near 11 GB.** Against v0.2.1:

| GPU | Glimmer Low, essay / code | Glimmer Low, 83,000-token prompt |
| --- | --- | --- |
| RTX 3060 | 48 / 72 → **62 / 90 t/s** | read at 933 → **1,063 t/s** |
| RTX 4090 | 130 / 212 → **156 / 228 t/s** | read at 2,443 → **4,008 t/s** |
| RTX 5090 | 170 / 271 → **200 / 301 t/s** | read at 3,324 → **4,441 t/s** |

- **Low memory:** `--low-vram on` keeps `glimmer-low` at 11,175 MiB on an RTX 3060 after an 83,000-token prompt. v0.2.1 needed 11,469.
- **Also faster:** Glimmer Mid, and Qwen3.8 Low on RTX 30 cards. The Glimmer profiles download two new files (1.85 GB).

[v0.2.1](docs/V021-RELEASE.md) made decoding faster in every profile we timed: against v0.2.0, 25% to 62% on the RTX 5090, 6% to 29% on the RTX 4090 and 1% to 31% on the RTX 3060, on short prompts.

[v0.2.0](docs/V020-RELEASE.md) brought the rebase onto upstream `llama.cpp` `main`, vision in every profile, self-contained archives, and Muse Glimmer 1.5 and Qwen3.8 27B.

## Cleanup onto upstream `llama.cpp` `main`

Starting in `v0.2.0`, L0xRE ships from the cleaned-up `l0xre-next` architecture built directly on upstream `llama.cpp` (`6a72ead8115d`):

- **Thin marked hooks:** Every edit to an upstream-owned file carries an `L0XRE-HOOK(<topic>)` marker (≤ 20 added lines per hunk), eliminating monolithic fork drift and making weekly upstream rebases routine.
- **Ratchet-only hook-budget ledger:** Upstream additions are tracked per file in `l0xre/hook-budget.json` and only shrink — **4,434 added lines across 80 upstream files** in v0.3.1.
- **Owned directories & clean-room KV:** Core runtime logic lives in `src/l0xre/`, `tools/server/l0xre/`, `ggml/src/ggml-cuda/exl3/`, and the pinned clean-room `l0xre-kv` library (`9c7591c31bf0cb9683385aab52b65bc8e0f3a0da`).
- **Mechanical gates (G0–G5):** Every change passes hook/ownership audit (G0), pinned CUDA build receipt (G1), unit/behavior `ctest` suite (G2), stock upstream + real-model parity (G3), and multi-GPU VRAM/speed qualification (G4–G5).

See [docs/V020-RELEASE.md](docs/V020-RELEASE.md) for full details.

## Choose a model and quant

Start with **Inkling** for the smallest download. Pass `--profile <name>` on Linux or `-Profile <name>` on Windows to install any supported profile.

| Model | Quant / Tier | Best fit | Files w/ vision | Profiles |
| --- | --- | --- | ---: | --- |
| [Inkling V4.1](https://huggingface.co/YourHighnessLA/L0xRE-v4.1-Inkling-Mini-2-Low-QSA) | Low QSA v4.1 | First install, 12 GB VRAM (`10,757 MiB`) | 11.00 GB | `inkling-1m` (default), `inkling-512k` |
| [Qwen4 V4-Low](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Low-v2.1) | V4-Low (PAIR1-W18/W16) | 12 GB (`8.99 GiB` GPU; `127/150` Club 3090, WT2 `7.4469`) | 33.68 GB | `qwen4-1m`, `qwen4-512k` |
| [Qwen4 Low v2.1 (legacy hybrid)](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Low-v2.1) | Low v2.1 uniform-K | 8 GB / 12 GB hybrid CPU-expert offload | 27.27 GB | `qwen4-reduced-12gb`, `qwen4-8gb` |
| [Qwen4 V4-Mid](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Mid) | V4-Mid (PAIR1-W18) | 16 GB+ (`12.39 GiB` GPU; `132/150` Club 3090, WT2 `7.3120`) | 37.33 GB | `qwen4-mid-1m`, `qwen4-mid-512k` |
| [Qwen4 Mid (legacy hybrid)](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Mid) | Mid uniform-K | 12 GB hybrid CPU-expert offload | 30.57 GB | `qwen4-mid-12gb` |
| [Muse Glimmer 1.5 V2 Low](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Low-QSA) | V2 Low QSA | 12 GB VRAM (`8.98 GiB` GPU trunk+head; Club 3090 `134/150` low, `133/150` xhigh) | 14.26 GB | `glimmer-low` |
| [Muse Glimmer 1.5 V2 Mid](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Mid-16GB-QSA) | V2 Mid QSA | 16 GB+ (`12.92 GiB` GPU trunk+head; WT2 KLD `0.0109`, Top-1 `95.93%`) | 18.48 GB | `glimmer-mid` |
| [Muse Glimmer 1.5 V2 High](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-SweetSpot-QSA) | V2 High QSA | 24 GB+ GPUs (`16.12 GiB` GPU trunk+head; WT2 KLD `0.0063`, Top-1 `96.64%`) | 21.92 GB | `glimmer-high` |
| [Qwen3.8 27B Low](https://huggingface.co/YourHighnessLA/L0xRE-Qwen3.8-27B-Low-QSA) | Low QSA | 12 GB VRAM (`11,449 MiB`, GPU vision) | 13.33 GB | `qwen38-low` |
| [Qwen3.8 27B Mid](https://huggingface.co/YourHighnessLA/L0xRE-Qwen3.8-27B-Mid-QSA) | Mid QSA | 16 GB VRAM (`15,668 MiB`, GPU vision, 716 MiB headroom) | 17.32 GB | `qwen38-mid` |

Allow **5 GB extra disk space** for runtime setup. Qwen4 profiles map part of the model into host memory; `qwen4-8gb`, `qwen4-reduced-12gb`, and `qwen4-mid-12gb` offload selected experts to CPU. The sizes above are the highest use we measured. Profiles stay within `11,488 MiB` on the RTX 3060 and `15,584 MiB` on 16 GB, except `qwen38-mid`, which reaches `15,668 MiB` after a 20,000-token prompt. On cards with more memory the launcher takes a larger cache. [How disk, VRAM and context differ](docs/FAQ.md#why-is-the-download-larger-than-my-vram)

## Install and start

Use an **RTX 30, 40 or 50 series GPU with at least 12 GB VRAM** (or 8 GB with `qwen4-8gb`) and a CUDA 13.3-compatible NVIDIA driver. **No separate CUDA Toolkit install is required** — every archive bundles its CUDA 13.3 and compiler runtime libraries.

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

## Switch models or update

Stop the server with **Ctrl+C** before starting another profile or updating. Run these examples from the installation folder.

| Task | Windows PowerShell | Linux |
| --- | --- | --- |
| Try Qwen4 Low at 512K | `.\start-qwen4-512k.cmd` | `./start-qwen4-512k.sh` |
| Try Muse Glimmer 1.5 V2 Low (12 GB) | `.\start-glimmer-low.cmd` | `./start-glimmer-low.sh` |
| Try Muse Glimmer 1.5 V2 Mid (16 GB+) | `.\start-glimmer-mid.cmd` | `./start-glimmer-mid.sh` |
| Try Muse Glimmer 1.5 V2 High (24 GB+) | `.\start-glimmer-high.cmd` | `./start-glimmer-high.sh` |
| Try Qwen3.8 27B Low (12 GB) | `.\start-qwen38-low.cmd` | `./start-qwen38-low.sh` |
| Try Qwen3.8 27B Mid (16 GB) | `.\start-qwen38-mid.cmd` | `./start-qwen38-mid.sh` |
| Try Qwen4 8 GB / 12 GB hybrid | `.\start-qwen4-8gb.cmd` / `.\start-qwen4-mid-12gb.cmd` | `./start-qwen4-8gb.sh` / `./start-qwen4-mid-12gb.sh` |
| Start without vision | `.\start-inkling.cmd --no-vision` | `./start-inkling.sh --no-vision` |
| Preview / install an update | `.\update.cmd -DryRun` / `.\update.cmd` | `./update.sh --dry-run` / `./update.sh` |

All `v0.1.8.2` saved settings keys (`low_vram`, `attention_kv`, `stable_prefill`), `presets/`, `qwen` alias, and 512K profiles (`inkling-512k`, `qwen4-512k`, `qwen4-mid-512k`) continue to work directly. See [all shortcuts, custom paths and rollback](install/README.md).

## Performance summary (`v0.2.2`)

### Faster in v0.2.2

Tokens per second, essay / code, short prompts, one user. Published v0.2.1 package against v0.2.2 on Linux, sampled at temperature 0.6.

| GPU | Profile | v0.2.1 | v0.2.2 | Change | Time per drafted round | Seeds |
|---|---|---:|---:|---:|---:|---:|
| RTX 3060 | `glimmer-low` | 47.8 / 72.4 | 62.3 / 90.2 | +30% / +25% | 55.9 → 46.5 ms | 12 |
| RTX 3060 | `qwen38-low` | 50.2 / 96.1 | 60.6 / 106.6 | +21% / +11% | 57.9 → 50.8 ms | 5 |
| RTX 4090 | `glimmer-low` | 130 / 212 | 156 / 228 | +20% / +8% | 20.2 → 18.7 ms | 12 |
| RTX 4090 | `glimmer-mid` | 122 / 187 | 131 / 195 | +8% / +4% | 22.6 → 21.6 ms | 12 |
| RTX 5090 | `glimmer-low` | 170 / 271 | 200 / 301 | +17% / +11% | 15.4 → 14.4 ms | 8 |
| RTX 5090 | `glimmer-mid` | 170 / 271 | 193 / 289 | +13% / +7% | 15.8 → 15.1 ms | 8 |

t/s depends on how many drafted tokens the text accepts, so single runs vary by several percent. Qwen4, Inkling and Qwen3.8 Mid keep their v0.2.1 speeds: none was slower than our 2% limit in repeated runs.

**After a prompt of 83,000 tokens**

| GPU | Profile | Prompt, t/s | Time per drafted round | Peak MiB |
|---|---|---:|---:|---:|
| RTX 3060 | `glimmer-low` | 933 → 1,063 | 61.3 → 51.9 ms | 11,469 → 11,421 |
| RTX 3060 | `glimmer-low --low-vram on` | 933 → 938 | 61.3 → 52.8 ms | 11,469 → **11,175** |
| RTX 4090 | `glimmer-low` | 2,443 → 4,008 | 24.8 → 22.3 ms | 12,412 |
| RTX 4090 | `glimmer-mid` | 2,429 → 4,016 | 25.0 → 25.2 ms | 15,004 → 15,432 |
| RTX 4090, 16 GB settings | `glimmer-mid` | 2,429 → 3,448 | 25.0 → 24.7 ms | 15,004 → 15,032 |
| RTX 5090 | `glimmer-low` | 3,324 → 4,441 | 18.0 → 17.0 ms | 12,160 → 12,644 |
| RTX 5090 | `glimmer-mid` | 3,228 → 4,751 | 18.0 → 18.2 ms | 15,230 → 15,664 |

`qwen38-low` on the RTX 3060, 89,000 tokens: 68.0 → 62.5 ms per round, prompt speed and memory unchanged.

### Same speed as in v0.2.1

Measured with the published v0.2.0 package against v0.2.1, each through its own launcher on Linux: sampled essay and code prompts, 5 seeds, two starts of each version. The percentages compare the time per drafted round, essay / code. RTX 3060 at 212 W, RTX 4090 at 300 W. — means not measured.

| GPU | Profile | Decode, essay / code (t/s) | Against v0.2.0, short prompt | Against v0.2.0, after 20K tokens | 10K prompt (t/s) | Peak MiB |
|---|---|---:|---:|---:|---:|---:|
| RTX 5090 | `qwen4-1m` | 273 / 428 | +40% / +50% | +62% / +63% | 6,283 | 11,878 |
| RTX 5090 | `qwen4-mid-1m` | 268 / 414 | +41% / +62% | +40% / +46% | 6,329 | 15,012 |
| RTX 5090 | `inkling-1m` | 207 / 309 | +38% / +49% | +38% / +44% | 4,497 | 11,278 |
| RTX 5090 | `qwen38-mid` | 173 / 288 | +35% / +32% | 2.9x | — | 16,060 |
| RTX 4090 | `qwen4-1m` | 217 / 327 | +24% / +29% | +44% / +46% | 6,716 | 11,766 |
| RTX 4090 | `qwen4-mid-1m` | 228 / 312 | +26% / +28% | — | 6,731 | 14,680 |
| RTX 4090 | `inkling-1m` | 160 / 243 | +26% / +29% | +21% / +24% | 4,006 | 11,138 |
| RTX 4090 | `qwen38-mid` | 118 / 205 | +6% / +6% | 2.5x | 2,760 | 15,870 |
| RTX 3060 | `qwen4-1m` | 125 / 178 | +13% / +15% | +21% / +22% | 1,975 | 11,375 |
| RTX 3060 | `qwen4-mid-12gb` | 105 / 150 | +11% / +14% | — | — | 10,165 |
| RTX 3060 | `qwen4-reduced-12gb` | 114 / 161 | +12% / +15% | — | — | 10,227 |
| RTX 3060 | `qwen4-8gb` | 88 / 118 | +9% / +10% | — | — | 5,871 |
| RTX 3060 | `inkling-1m` | 78 / 131 | +31% / +30% | +26% / +24% | 953 | 10,757 |

[All results and limits](docs/V022-RELEASE.md)

- **Glimmer 1.5 Low (`9.46 GB`) vs IST GSQ-RCO on RTX 3060:** Wiki KLD **`0.0911`** / Top-1 **`89.05%`**, **`217/225`** on 3×75 tasks, and **`52.0/62.8 t/s`** (measured with v0.2.0) — ahead of both IST `IQ2_S` (`0.1661`, `212/225`) and `IQ3_XXS` (`0.1274`, `216/225`, `24.0 t/s` nodraft; draft OOMed on 12 GB).
- **Vision:** all 13 launcher profiles pass the `smoke.png` check. 14 checks on the RTX 5090 under Linux and 7 under Windows, 11 on the RTX 3060 and 5 on the RTX 4090. All pass.
- **Five out of five codes, over one million tokens, one RTX 3060.** Inkling 2 Mini Low QSA v4.1 and Qwen4 35B-A3B Low v2.1 each recovered all five codes in a separate synthetic request. [Compare the runs and download the results](docs/1M-RETRIEVAL.md) · [Check the answers interactively](https://l0xre.com/#retrieval)

[Get help](docs/FEEDBACK.md) · [Runtime manifest](MANIFEST.json) · [Model checksums](MODEL-SHA256SUMS) · [Licenses](licenses/) · [Third-party notices](THIRD-PARTY-NOTICES.md)
