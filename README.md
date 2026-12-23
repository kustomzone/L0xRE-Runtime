# L0xRE Runtime

Run **Inkling**, **Qwen4**, **Muse Glimmer 1.5**, and **Qwen3.8 27B** on your own NVIDIA RTX GPU. The guided installer selects a self-contained Windows or Linux build (CUDA 13.3 and compiler runtimes bundled), verifies the model files, and creates shortcuts for a local OpenAI-compatible server with embedded WebUI, DFlash2 speculative decoding, and on-demand vision.

[Download v0.2.0](https://github.com/seanyourhighness/L0xRE-Runtime/releases/tag/l0xre-v0.2.0) · [User guide](docs/README.md) · [FAQ](docs/FAQ.md) · [Benchmarks](docs/BENCHMARKS.md) · [v0.2.0 Release notes](docs/V020-RELEASE.md)

**New in [v0.2.0](docs/V020-RELEASE.md) (`4ebd689d443e`, `l0xre-kv` `deee2345`)** — Complete rebase and cleanup onto upstream `llama.cpp` `main`, native Windows `sm120` support with bit-exact Linux parity, self-contained CUDA 13.3 bundles, **working vision across every profile** (fixing Qwen3.8 image block selection `T325` and adding safe on-demand CPU fallback `T328`), **12 GB & 16 GB display headroom** across all Low, Mid, and hybrid profiles, and full Hugging Face support for **Muse Glimmer 1.5** (`Low`, `Mid-16GB`, `SweetSpot`) and **Qwen3.8 27B** (`Low`, `Mid`).

## Cleanup onto upstream `llama.cpp` `main`

Starting in `v0.2.0`, L0xRE ships from the cleaned-up `l0xre-next` architecture built directly on upstream `llama.cpp` (`6a72ead8115d` → `4ebd689d443e`):

- **Thin marked hooks:** Every edit to an upstream-owned file carries an `L0XRE-HOOK(<topic>)` marker (≤ 20 added lines per hunk), eliminating monolithic fork drift and making weekly upstream rebases routine.
- **Ratchet-only hook-budget ledger:** Upstream additions are tracked per file in `l0xre/hook-budget.json` and only shrink — **4,841 added lines across 77 upstream files**.
- **Owned directories & clean-room KV:** Core runtime logic lives in `src/l0xre/`, `tools/server/l0xre/`, `ggml/src/ggml-cuda/exl3/`, and the pinned clean-room `l0xre-kv` library (`deee2345a8c1d418c02f86ec61624189364e57db`).
- **Mechanical gates (G0–G5):** Every change passes hook/ownership audit (G0), pinned CUDA build receipt (G1), unit/behavior `ctest` suite (G2), stock upstream + real-model parity (G3), and multi-GPU VRAM/speed qualification (G4–G5).

See [docs/V020-RELEASE.md](docs/V020-RELEASE.md) for full details.

## Choose a model and quant

Start with **Inkling** for the smallest download. Pass `--profile <name>` on Linux or `-Profile <name>` on Windows to install any supported profile.

| Model | Quant / Tier | Best fit | Files w/ vision | Profiles |
| --- | --- | --- | ---: | --- |
| [Inkling V4.1](https://huggingface.co/YourHighnessLA/L0xRE-v4.1-Inkling-Mini-2-Low-QSA) | Low QSA v4.1 | First install, 12 GB VRAM (`10,601 MiB`) | 11.00 GB | `inkling-1m` (default), `inkling-512k` |
| [Qwen4 Low v2.1](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Low-v2.1) | Low v2.1 | 8 GB hybrid / 12 GB (`6,065–10,965 MiB`) | 27.27 GB | `qwen4-1m`, `qwen4-512k`, `qwen4-reduced-12gb`, `qwen4-8gb` |
| [Qwen4 Mid](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Mid) | Mid | 12 GB hybrid / 16 GB (`10,367–14,830 MiB`) | 30.57 GB | `qwen4-mid-1m`, `qwen4-mid-512k`, `qwen4-mid-12gb` |
| [Muse Glimmer 1.5 Low](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Low-QSA) | Low QSA | 12 GB VRAM (`11,323 MiB`, CPU vision fallback) | 14.13 GB | `glimmer-low` |
| [Muse Glimmer 1.5 Mid](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Mid-16GB-QSA) | Mid 16GB QSA | 16 GB (`14,810 MiB`, 1,574 MiB headroom) / 24 GB+ | 17.09 GB | `glimmer-mid` |
| [Muse Glimmer 1.5 SweetSpot](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-SweetSpot-QSA) | SweetSpot QSA | 24 GB+ GPUs (higher-precision weights) | 19.69 GB | manual / 24 GB+ |
| [Qwen3.8 27B Low](https://huggingface.co/YourHighnessLA/L0xRE-Qwen3.8-27B-Low-QSA) | Low QSA | 12 GB VRAM (`11,295 MiB`, GPU vision) | 13.33 GB | `qwen38-low` |
| [Qwen3.8 27B Mid](https://huggingface.co/YourHighnessLA/L0xRE-Qwen3.8-27B-Mid-QSA) | Mid QSA | 16 GB VRAM (`15,544 MiB`, GPU vision, 840 MiB headroom) | 17.32 GB | `qwen38-mid` |

Allow **5 GB extra disk space** for runtime setup. Qwen4 profiles map part of the model into host memory; `qwen4-8gb`, `qwen4-reduced-12gb`, and `qwen4-mid-12gb` offload selected experts to CPU. All 13 profiles keep display headroom on their target card (`<= 11,488 MiB` on 12 GB, `<= 15,584 MiB` on 16 GB). [How disk, VRAM and context differ](docs/FAQ.md#why-is-the-download-larger-than-my-vram)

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

**WSL2** and **native Windows** have been tested on RTX 5090 (`sm120`) with bit-exact text and image parity. Linux `sm86` (RTX 3060) and `sm89` (RTX 4090) are fully GPU-verified; Windows `sm86`/`sm89` are build- and DLL-verified. See [coverage and known limits](docs/FAQ.md#which-gpus-have-been-tested).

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

## Performance summary (`v0.2.0`)

Real-text `bench.sh` prefill + 16-seed decode across RTX 3060 (212 W), RTX 4090 (300 W), and RTX 5090:

| GPU | Profile | 16-seed (essay / code) | 10K / 90K PP (t/s) | Peak MiB |
|---|---|---:|---:|---:|
| RTX 5090 (Linux `sm120`) | `qwen4-mid-1m` (`SHORT_CKPT=3`) | 205.3 / 286.0 | 6,868 / 7,059 | 15,044 |
| RTX 5090 (Linux `sm120`) | `glimmer-mid` | 157.5 / 192.4 | 3,215 / 3,515 | 15,497 |
| RTX 5090 (Linux `sm120`) | `qwen38-mid` (`T308`) | 134.9 / 231.5* | — / **3,809.4** | 15,990 |
| RTX 3060 (212 W) | `qwen4-1m` (`p3 s3`) | 105.8 / 150.9 | 2,156.3 / 1,851.6 | 11,189 |
| RTX 3060 (212 W) | `qwen4-8gb` (`p2`) | 86.0 / 110.3 | 1,775 / 1,609 | 6,183 |
| RTX 3060 (212 W) | `qwen4-mid-12gb` (`p3 s3`) | 96.5 / 133.7 | 1,919.9 / 1,723.7 | 10,527 |
| RTX 3060 (212 W) | `qwen4-reduced-12gb` (`p1`) | 107.5 / 146.9 | 2,041 / 1,769 | 10,373 |
| RTX 3060 (212 W) | `inkling-1m` (`p2`) | 60.03 / 86.81 | 932.4 / 820 | 10,713 |
| RTX 3060 (212 W) | `glimmer-low` (`p2`) | 52.01 / 62.82 | 803 / 920 | 11,397 |
| RTX 3060 (212 W) | `qwen38-low` (`T308`, `HOT=64`) | 48.41 / 89.67** | 854.3 / 810.8 | 11,395 |
| RTX 4090 (300 W) | `qwen38-mid` (`T308`, `HOT=256`) | 102.32 / 183.63** | 2,760.3 / 2,738.3 | 15,856 |

- **Glimmer 1.5 Low (`9.46 GB`) vs IST GSQ-RCO on RTX 3060:** Wiki KLD **`0.0911`** / Top-1 **`89.05%`**, **`217/225`** on 3×75 tasks, and **`52.0/62.8 t/s`** — ahead of both IST `IQ2_S` (`0.1661`, `212/225`) and `IQ3_XXS` (`0.1274`, `216/225`, `24.0 t/s` nodraft; draft OOMed on 12 GB).
- **16 GB & 12 GB vision headroom:** Every Low, Mid, and hybrid profile passes `smoke.png` vision checks (`T325` + `T328`) while preserving **840–2,135 MiB** of display headroom. See [full matrix and caveats](docs/V020-RELEASE.md).
- **Five out of five codes, over one million tokens, one RTX 3060.** Inkling 2 Mini Low QSA v4.1 and Qwen4 35B-A3B Low v2.1 each recovered all five codes in a separate synthetic request. [Compare the runs and download the results](docs/1M-RETRIEVAL.md) · [Check the answers interactively](https://l0xre.com/#retrieval)

[Get help](docs/FEEDBACK.md) · [Runtime manifest](MANIFEST.json) · [Model checksums](MODEL-SHA256SUMS) · [Licenses](licenses/) · [Third-party notices](THIRD-PARTY-NOTICES.md)
