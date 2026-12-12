# L0xRE v0.1.8

Run **[Inkling Low V4.1 (`s2`)](https://huggingface.co/YourHighnessLA/L0xRE-v4.1-Inkling-Mini-2-Low-QSA)**, **[Qwen4-35B-A3B Low v2.1](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Low-v2.1)**, or **[Qwen4-35B-A3B Mid](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Mid)** locally on Linux or Windows with dedicated **1M (`1,048,576`)** and **512K (`524,288`)** profiles, DFlash2 speculative decoding, and on-demand vision.

[Download v0.1.8](https://github.com/seanyourhighness/L0xRE-BeeLLama-Low/releases/tag/l0xre-v0.1.8) · [Installer guide](install/README.md) · [Release notes](docs/V018-RELEASE.md)

## Install

Use an NVIDIA RTX 30, 40, or 50 series GPU with at least **12 GB VRAM** (`sm86`, `sm89`, or `sm120`) and a CUDA 13.3-compatible NVIDIA driver. Allow ~12 GB free disk for Inkling V4.1 or ~28–31 GB for Qwen4 v2.1 / Mid (including host-mapped split 2 PLE). Existing files matching pinned SHA-256 checksums are reused automatically.

**Windows 10/11** requires native 64-bit Python 3.10 or newer:

```powershell
curl.exe -LO https://raw.githubusercontent.com/seanyourhighness/L0xRE-BeeLLama-Low/main/install/install.cmd
.\install.cmd
```

**Linux or WSL2** requires Python 3.12+, `curl`, `zstd`, and glibc 2.39+ (Ubuntu 24.04 or newer):

```bash
curl -fL -o install-l0xre.sh https://raw.githubusercontent.com/seanyourhighness/L0xRE-BeeLLama-Low/main/install/install.sh
bash install-l0xre.sh
```

**Already installed?** Run `update.cmd` on Windows or `./update.sh` on Linux in your install folder to upgrade to `v0.1.8` while keeping your models and settings.

## Start a model (`1M` & `512K` shortcuts)

| Model | `1M` Launcher (Win / Linux) | `512K` Launcher (Win / Linux) | DFlash2 `n_max` |
| --- | --- | --- |---:|
| **Inkling V4.1 `s2`** *(default)* | `start-inkling-1m` *(or `start-inkling`)* | `start-inkling-512k` | `7` |
| **Qwen4 Low v2.1** *(all GPU weights in 12 GB)* | `start-qwen4-1m` *(or `start-qwen`)* | `start-qwen4-512k` | `3` |
| **Qwen4 Mid** *(16 GB all-GPU / 12 GB `--cpu-moe`)* | `start-qwen4-mid-1m` | `start-qwen4-mid-512k` | `3` |

OpenAI-compatible API endpoint: `http://127.0.0.1:8080/v1`. Stop the server before switching profiles. Pass `--no-vision` to skip projector downloads or `--dry-run` to inspect the generated `llama-server` command.

## Measured throughput

Rates below are canonical `bench.sh` / matched A/B measurements (`tok/s`, `ENABLE_THINKING=0` on `bench.sh`):

| GPU & OS | Model & Profile | Narrative / Code decode | 10K pp | 90K pp / decode | Peak VRAM |
| --- | --- | ---: | ---: | ---: | ---: |
| RTX 3060 12 GB (Linux) | Qwen4 Low v2.1 `1M` (`n_max=3`) | `69.9` / `106.8` | `1,262` | `1,176` / `90.0` | `11,217 MiB` |
| RTX 3060 12 GB (Linux) | Inkling V4.1 `s2` `1M` (`n_max=7`) | `55.1` / `90.7` | `904` | `706` / `47.6` | `11,229 MiB` |
| RTX 3060 12 GB (Linux) | Inkling V4.1 `s2` `512K` (`n_max=7`) | `55.3` / `93.2` | `856` | `769` / `55.0` | `11,081 MiB` |
| RTX 5090 (Linux WSL2) | Qwen4 Low v2.1 `1M` (`n_max=3`) | `116.8` / `135.5` | `5,020` | `5,436` / `128.9` | `11,612 MiB` |
| RTX 5090 (Windows WDDM) | Qwen4 Low v2.1 `1M` (`n_max=3`) | `114.6` / `144.9` | `3,834` | `5,404` / `118.8` | `11,650 MiB` |
| RTX 5090 (Linux WSL2) | Inkling V4.1 `s2` `1M` (`n_max=7`) | `146.3` / `182.0` | `4,608` | `3,245` / `119.2` | `11,752 MiB` |
| RTX 5090 (Windows WDDM) | Inkling V4.1 `s2` `1M` (`n_max=7`) | `160.7` / `172.0` | `3,766` | `3,524` / `162.4` | `11,812 MiB` |

*Coverage note:* Linux `sm86` & `sm120` and native Windows `sm120` passed live GPU qualification; Linux `sm89` and Windows `sm86`/`sm89` are build-verified (`cuobjdump` cubin + DLL checks passed) awaiting RTX 40 / 30 Windows user validation.

## More

[Release notes](docs/V018-RELEASE.md) · [Installer guide](install/README.md) · [Model checksums](MODEL-SHA256SUMS) · [Licenses](licenses/) · [Report an issue](https://github.com/seanyourhighness/L0xRE-BeeLLama-Low/issues/new/choose)
