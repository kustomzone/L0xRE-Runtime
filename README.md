# L0xRE Runtime

Run **Inkling**, **Qwen4**, **Muse Glimmer 1.5**, and **Qwen3.8 27B** on your own NVIDIA RTX GPU. The guided installer selects a self-contained Windows or Linux build (CUDA 13.3 and compiler runtimes bundled), verifies the model files, and creates shortcuts for a local OpenAI-compatible server with embedded WebUI, DFlash2 speculative decoding, and on-demand vision.

[Download v0.2.1](https://github.com/seanyourhighness/L0xRE-Runtime/releases/tag/l0xre-v0.2.1) · [User guide](docs/README.md) · [FAQ](docs/FAQ.md) · [Benchmarks](docs/BENCHMARKS.md) · [v0.2.1 Release notes](docs/V021-RELEASE.md)

**New in [v0.2.1](docs/V021-RELEASE.md): faster decoding in every profile we timed, with the same models and commands.** Against v0.2.0:

| GPU | Short prompts | After 20,000 tokens |
| --- | --- | --- |
| RTX 5090 | +25% to +62% | +33% to +63%, Qwen3.8 Mid 2.9x |
| RTX 4090 | +18% to +29%, Qwen3.8 Mid +6% | +21% to +46%, Qwen3.8 Mid 2.5x |
| RTX 3060 | Inkling +30%, Qwen4 +9% to +15%, Glimmer Low +5%, Qwen3.8 Low +1% | +12% to +65% |

[v0.2.0](docs/V020-RELEASE.md) brought the rebase onto upstream `llama.cpp` `main`, vision in every profile, self-contained archives, and Muse Glimmer 1.5 and Qwen3.8 27B.

## Cleanup onto upstream `llama.cpp` `main`

Starting in `v0.2.0`, L0xRE ships from the cleaned-up `l0xre-next` architecture built directly on upstream `llama.cpp` (`6a72ead8115d`):

- **Thin marked hooks:** Every edit to an upstream-owned file carries an `L0XRE-HOOK(<topic>)` marker (≤ 20 added lines per hunk), eliminating monolithic fork drift and making weekly upstream rebases routine.
- **Ratchet-only hook-budget ledger:** Upstream additions are tracked per file in `l0xre/hook-budget.json` and only shrink — **4,755 added lines across 77 upstream files** in v0.2.1.
- **Owned directories & clean-room KV:** Core runtime logic lives in `src/l0xre/`, `tools/server/l0xre/`, `ggml/src/ggml-cuda/exl3/`, and the pinned clean-room `l0xre-kv` library (`bb77b2c3160fbf428b807e6b91555404e66bd4b2`).
- **Mechanical gates (G0–G5):** Every change passes hook/ownership audit (G0), pinned CUDA build receipt (G1), unit/behavior `ctest` suite (G2), stock upstream + real-model parity (G3), and multi-GPU VRAM/speed qualification (G4–G5).

See [docs/V020-RELEASE.md](docs/V020-RELEASE.md) for full details.

## Choose a model and quant

Start with **Inkling** for the smallest download. Pass `--profile <name>` on Linux or `-Profile <name>` on Windows to install any supported profile.

| Model | Quant / Tier | Best fit | Files w/ vision | Profiles |
| --- | --- | --- | ---: | --- |
| [Inkling V4.1](https://huggingface.co/YourHighnessLA/L0xRE-v4.1-Inkling-Mini-2-Low-QSA) | Low QSA v4.1 | First install, 12 GB VRAM (`10,757 MiB`) | 11.00 GB | `inkling-1m` (default), `inkling-512k` |
| [Qwen4 Low v2.1](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Low-v2.1) | Low v2.1 | 8 GB hybrid / 12 GB (`6,051–11,375 MiB`) | 27.27 GB | `qwen4-1m`, `qwen4-512k`, `qwen4-reduced-12gb`, `qwen4-8gb` |
| [Qwen4 Mid](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Mid) | Mid | 12 GB hybrid / 16 GB (`10,351–14,680 MiB`) | 30.57 GB | `qwen4-mid-1m`, `qwen4-mid-512k`, `qwen4-mid-12gb` |
| [Muse Glimmer 1.5 Low](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Low-QSA) | Low QSA | 12 GB VRAM (`11,437 MiB`, CPU vision fallback) | 14.13 GB | `glimmer-low` |
| [Muse Glimmer 1.5 Mid](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Mid-16GB-QSA) | Mid 16GB QSA | 16 GB (`14,934 MiB`, 1,450 MiB headroom) / 24 GB+ | 17.09 GB | `glimmer-mid` |
| [Muse Glimmer 1.5 SweetSpot](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-SweetSpot-QSA) | SweetSpot QSA | 24 GB+ GPUs (higher-precision weights) | 19.69 GB | manual / 24 GB+ |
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
| Try Muse Glimmer 1.5 Low (12 GB) | `.\start-glimmer-low.cmd` | `./start-glimmer-low.sh` |
| Try Muse Glimmer 1.5 Mid (16 GB) | `.\start-glimmer-mid.cmd` | `./start-glimmer-mid.sh` |
| Try Qwen3.8 27B Low (12 GB) | `.\start-qwen38-low.cmd` | `./start-qwen38-low.sh` |
| Try Qwen3.8 27B Mid (16 GB) | `.\start-qwen38-mid.cmd` | `./start-qwen38-mid.sh` |
| Try Qwen4 8 GB / 12 GB hybrid | `.\start-qwen4-8gb.cmd` / `.\start-qwen4-mid-12gb.cmd` | `./start-qwen4-8gb.sh` / `./start-qwen4-mid-12gb.sh` |
| Start without vision | `.\start-inkling.cmd --no-vision` | `./start-inkling.sh --no-vision` |
| Preview / install an update | `.\update.cmd -DryRun` / `.\update.cmd` | `./update.sh --dry-run` / `./update.sh` |

All `v0.1.8.2` saved settings keys (`low_vram`, `attention_kv`, `stable_prefill`), `presets/`, `qwen` alias, and 512K profiles (`inkling-512k`, `qwen4-512k`, `qwen4-mid-512k`) continue to work directly. See [all shortcuts, custom paths and rollback](install/README.md).

## Performance summary (`v0.2.1`)

Measured with the published v0.2.0 package against v0.2.1, each through its own launcher on Linux: sampled essay and code prompts, 5 seeds, two starts of each version. The percentages compare the time per drafted round, essay / code. RTX 3060 at 212 W, RTX 4090 at 300 W. — means not measured.

| GPU | Profile | Decode, essay / code (t/s) | Against v0.2.0, short prompt | Against v0.2.0, after 20K tokens | 10K prompt (t/s) | Peak MiB |
|---|---|---:|---:|---:|---:|---:|
| RTX 5090 | `qwen4-1m` | 273 / 428 | +40% / +50% | +62% / +63% | 6,283 | 11,878 |
| RTX 5090 | `qwen4-mid-1m` | 268 / 414 | +41% / +62% | +40% / +46% | 6,329 | 15,012 |
| RTX 5090 | `inkling-1m` | 207 / 309 | +38% / +49% | +38% / +44% | 4,497 | 11,278 |
| RTX 5090 | `glimmer-low` | 178 / 268 | +33% / +35% | +51% / +50% | — | 12,128 |
| RTX 5090 | `glimmer-mid` | 175 / 262 | +25% / +25% | +34% / +33% | — | 15,142 |
| RTX 5090 | `qwen38-mid` | 173 / 288 | +35% / +32% | 2.9x | — | 16,060 |
| RTX 4090 | `qwen4-1m` | 217 / 327 | +24% / +29% | +44% / +46% | 6,716 | 11,766 |
| RTX 4090 | `qwen4-mid-1m` | 228 / 312 | +26% / +28% | — | 6,731 | 14,680 |
| RTX 4090 | `inkling-1m` | 160 / 243 | +26% / +29% | +21% / +24% | 4,006 | 11,138 |
| RTX 4090 | `glimmer-low` | 133 / 203 | +24% / +26% | +37% / +37% | 2,410 | 11,918 |
| RTX 4090 | `glimmer-mid` | 121 / 186 | +18% / +21% | +26% / +27% | 2,401 | 14,934 |
| RTX 4090 | `qwen38-mid` | 118 / 205 | +6% / +6% | 2.5x | 2,760 | 15,870 |
| RTX 3060 | `qwen4-1m` | 125 / 178 | +13% / +15% | +21% / +22% | 1,975 | 11,375 |
| RTX 3060 | `qwen4-mid-12gb` | 105 / 150 | +11% / +14% | — | — | 10,165 |
| RTX 3060 | `qwen4-reduced-12gb` | 114 / 161 | +12% / +15% | — | — | 10,227 |
| RTX 3060 | `qwen4-8gb` | 88 / 118 | +9% / +10% | — | — | 5,871 |
| RTX 3060 | `inkling-1m` | 78 / 131 | +31% / +30% | +26% / +24% | 953 | 10,757 |
| RTX 3060 | `glimmer-low` | 48 / 74 | +5% / +5% | +12% / +12% | 863 | 11,437 |
| RTX 3060 | `qwen38-low` | 53 / 100 | +1% / +1% | +65% / +64% | 855 | 11,449 |

On native Windows with the RTX 5090, short prompts: `qwen4-mid-1m` +26% / +39%, `inkling-1m` +33% / +38%, `glimmer-mid` +24% / +27%, `qwen38-mid` +27% / +30%. Prompts are read as fast as in v0.2.0 or faster in every profile we compared. [All results and limits](docs/V021-RELEASE.md)

- **Glimmer 1.5 Low (`9.46 GB`) vs IST GSQ-RCO on RTX 3060:** Wiki KLD **`0.0911`** / Top-1 **`89.05%`**, **`217/225`** on 3×75 tasks, and **`52.0/62.8 t/s`** (measured with v0.2.0) — ahead of both IST `IQ2_S` (`0.1661`, `212/225`) and `IQ3_XXS` (`0.1274`, `216/225`, `24.0 t/s` nodraft; draft OOMed on 12 GB).
- **Vision:** all 13 launcher profiles pass the `smoke.png` check: 12 checks on the RTX 5090 under Linux and 6 under Windows, 10 on the RTX 3060 and 4 on the RTX 4090.
- **Five out of five codes, over one million tokens, one RTX 3060.** Inkling 2 Mini Low QSA v4.1 and Qwen4 35B-A3B Low v2.1 each recovered all five codes in a separate synthetic request. [Compare the runs and download the results](docs/1M-RETRIEVAL.md) · [Check the answers interactively](https://l0xre.com/#retrieval)

[Get help](docs/FEEDBACK.md) · [Runtime manifest](MANIFEST.json) · [Model checksums](MODEL-SHA256SUMS) · [Licenses](licenses/) · [Third-party notices](THIRD-PARTY-NOTICES.md)
