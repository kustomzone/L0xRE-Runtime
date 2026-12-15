# L0xRE Runtime

Run **Inkling** or **Qwen4** on your own NVIDIA RTX GPU. The guided installer selects a Windows or Linux build, verifies the model files and creates shortcuts for a local OpenAI-compatible server. Each model has **512K** and **1M** context profiles, DFlash2 speculative decoding and optional vision.

[Download v0.1.8.2](https://github.com/seanyourhighness/L0xRE-Runtime/releases/tag/l0xre-v0.1.8.2) · [User guide](docs/README.md) · [FAQ](docs/FAQ.md) · [Benchmarks](docs/BENCHMARKS.md) · [Release notes](docs/V018-RELEASE.md)

**New in [v0.1.8.2](docs/V0182-RELEASE.md)** — Free R6 single-slot speed optimizations (RTX 3060 Low **99.2 / 144.8 tok/s** story/code, **1,534 tok/s** 10K prefill; RTX 4090 Mid **280.2 / 233.8 tok/s**, **5,883 tok/s** prefill), CUDA 13.3 prefill fix (native Windows 5090 10K prefill **7,879 / 8,008 tok/s**), and the **embedded WebUI restored** at `http://127.0.0.1:8080/`. The 8 GB Low and 12 GB Mid [512K text presets](docs/V0181-RELEASE.md#512k-text-presets) are also included.

## Choose a model

Start with **Inkling** for the smallest download. To start with another model, add its profile to the install command, for example `-Profile qwen4-512k` on Windows or `--profile qwen4-512k` on Linux.

| Model | Best fit | Files with vision | Profiles |
| --- | --- | ---: | --- |
| [Inkling V4.1](https://huggingface.co/YourHighnessLA/L0xRE-v4.1-Inkling-Mini-2-Low-QSA) | First install, 12 GB VRAM | 11.00 GB | `inkling-1m` (default), `inkling-512k` |
| [Qwen4 Low v2.1](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Low-v2.1) | Qwen4 on a 12 GB card | 27.27 GB | `qwen4-1m`, `qwen4-512k` |
| [Qwen4 Mid](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Mid) | Higher precision, 16 GB preferred | 30.57 GB | `qwen4-mid-1m`, `qwen4-mid-512k` |

Allow **5 GB extra disk space** for runtime setup. Both Qwen4 profiles map part of the model into host memory. Mid also offloads experts to the CPU on 12 GB GPUs. [How disk, VRAM and context differ](docs/FAQ.md#why-is-the-download-larger-than-my-vram)

## Install and start

Use an **RTX 30, 40 or 50 series GPU with at least 12 GB VRAM** and a CUDA 13.3-compatible NVIDIA driver. Run `nvidia-smi` to check the GPU and driver. Use a writable folder and review the estimated download before confirming.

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

**WSL2** has been tested on an RTX 5090. For RTX 30 and 40 series cards, see [coverage and known limits](docs/FAQ.md#which-gpus-have-been-tested).

## Connect your app

Leave the launcher running. Once the model loads, open the built-in WebUI at [http://127.0.0.1:8080/](http://127.0.0.1:8080/) (pass `-- --no-webui` to disable it), or check [the model list](http://127.0.0.1:8080/v1/models) on the same machine. Set your client's base URL to `http://127.0.0.1:8080/v1` and use the `id` from `data[0]` as the model name.

[Send a first message](docs/API.md) or run the [Python connection check](examples/check_api.py) with `--chat`. If you changed ports, use that port throughout.

## Switch models or update

Stop the server with **Ctrl+C** before starting another profile or updating. Run these examples from the installation folder.

| Task | Windows PowerShell | Linux |
| --- | --- | --- |
| Try Qwen4 Low at 512K | `.\start-qwen4-512k.cmd` | `./start-qwen4-512k.sh` |
| Start Inkling without vision | `.\start-inkling.cmd --no-vision` | `./start-inkling.sh --no-vision` |
| Preview an update | `.\update.cmd -DryRun` | `./update.sh --dry-run` |
| Install the update | `.\update.cmd` | `./update.sh` |

The first launch of another model can download new files. The two context sizes share the same model files. See [all shortcuts, custom paths and rollback](install/README.md).

## Performance on a 12 GB GPU

On an RTX 3060 running Linux, the v0.1.8.2 512K presets decoded **65.7 tokens/s for Low and 72.7 for Mid** on the narrative test. Low ran with 7,500 MiB available at launch to approximate the memory budget of an 8 GB desktop. [Full benchmark and limits](docs/BENCHMARKS.md)

**Five out of five codes, over one million tokens, one RTX 3060.** Inkling 2 Mini Low QSA v4.1 and Qwen4 35B-A3B Low v2.1 each recovered all five codes in a separate synthetic request. [Compare the runs and download the results](docs/1M-RETRIEVAL.md) · [Check the answers interactively](https://l0xre.com/#retrieval)

On an RTX 3060 running Linux, the v0.1.8 1M profiles decoded **69.9 tokens/s** for Qwen4 Low and **55.1 tokens/s** for Inkling on the narrative test. These are short-generation measurements. The [full results](docs/BENCHMARKS.md) include code, 90K prompts, peak VRAM and RTX 5090 comparisons.

[Get help](docs/FEEDBACK.md) · [Runtime manifest](MANIFEST.json) · [Model checksums](MODEL-SHA256SUMS) · [Licenses](licenses/) · [Third-party notices](THIRD-PARTY-NOTICES.md)
