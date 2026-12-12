# Guided L0xRE install

The [public catalog](catalog.json) pins **L0xRE v0.1.8**: six platform/architecture runtime archives (Linux `sm86`/`sm89`/`sm120` and native Windows `sm86`/`sm89`/`sm120`) plus SHA-256 pinned model assets on HuggingFace.

Three promoted models are supported out of the box, each with **`1M`** (`1,048,576`) and **`512K`** (`524,288`) profiles:

- **`inkling-1m`** (alias `inkling`, default) & **`inkling-512k`**: `L0xRE-v4.1-Inkling-Mini-2-Low-QSA`, tree DFlash2 (`n_max=7`), Q8_0 on-demand vision.
- **`qwen4-1m`** (aliases `qwen4`, `qwen`) & **`qwen4-512k`**: `L0xRE-Qwen4-35B-A3B-Low-v2.1` (split GGUF + Q5_1 PLE + BF16 vision), linear DFlash2 (`n_max=3`). Fits all GPU weights cleanly in 12 GB VRAM.
- **`qwen4-mid-1m`** (alias `qwen4-mid`) & **`qwen4-mid-512k`**: `L0xRE-Qwen4-35B-A3B-Mid` (~12.06 GiB body+head). `launch.py` automatically runs all-GPU weight-resident on 16 GB+ cards and `--cpu-moe` + Option B prefill fast-path on 12 GB cards.

**Linux / WSL2** needs Python 3.12+, `curl`, `zstd`, glibc 2.39+ (Ubuntu 24.04 or newer) and a CUDA 13.3-compatible NVIDIA driver:

```bash
curl -fL --retry 3 -o install-l0xre.sh https://raw.githubusercontent.com/seanyourhighness/L0xRE-BeeLLama-Low/main/install/install.sh
bash install-l0xre.sh --dry-run
bash install-l0xre.sh
~/L0xRE/start.sh
```

**Native Windows** needs x64 Windows 10/11, a CUDA 13.3-compatible NVIDIA driver, and native 64-bit Python 3.10+ (`winget install Python.Python.3.12`). CUDA 13.3 & MSVC runtime DLLs are bundled:

```bat
curl.exe -LO https://raw.githubusercontent.com/seanyourhighness/L0xRE-BeeLLama-Low/main/install/install.cmd
.\install.cmd -DryRun
.\install.cmd
```

`install.cmd` invokes `install.ps1` with `-ExecutionPolicy Bypass`. Update an existing install with `update.cmd` (Windows) or `./update.sh` (Linux).

## Profile Shortcuts

Stop the running server before switching profiles. Each profile downloads and SHA-256 verifies any missing model assets on first launch:

| Profile | Windows | Linux / WSL2 |
| --- | --- | --- |
| Inkling V4.1 (`1M`, default) | `start-inkling-1m.cmd` / `start-inkling.cmd` | `./start-inkling-1m.sh` / `./start-inkling.sh` |
| Inkling V4.1 (`512K`, `64K` hot-KV) | `start-inkling-512k.cmd` | `./start-inkling-512k.sh` |
| Qwen4 Low v2.1 (`1M`) | `start-qwen4-1m.cmd` / `start-qwen.cmd` | `./start-qwen4-1m.sh` / `./start-qwen.sh` |
| Qwen4 Low v2.1 (`512K`, `32K` hot-KV) | `start-qwen4-512k.cmd` | `./start-qwen4-512k.sh` |
| Qwen4 Mid (`1M`, 16 GB resident / 12 GB MoE) | `start-qwen4-mid-1m.cmd` | `./start-qwen4-mid-1m.sh` |
| Qwen4 Mid (`512K`, 16 GB resident / 12 GB MoE) | `start-qwen4-mid-512k.cmd` | `./start-qwen4-mid-512k.sh` |

Options:
- `--profile <name>` / `-Profile <name>`: choose initial default profile (`inkling-1m`, `inkling-512k`, `qwen4-1m`, `qwen4-512k`, `qwen4-mid-1m`, `qwen4-mid-512k`, plus `inkling`/`qwen`/`qwen4`/`qwen4-mid`).
- `--no-vision` / `-NoVision`: text-only mode (skips downloading the vision projector).
- `--models-dir` / `-ModelsDir`: point to existing model downloads.
- `--gpu` / `-Gpu`: select a physical GPU by index or UUID.
- `--port` / `-Port`: listen port (default `8080`).
- `--runtime-archive` / `--runtime-only` / `--catalog`: offline archive, runtime-only staging, or local catalog testing.
