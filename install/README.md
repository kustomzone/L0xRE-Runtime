# Guided L0xRE install

The [public catalog](catalog.json) pins **L0xRE v0.3.1**: six platform/architecture runtime archives (Linux `sm86`/`sm89`/`sm120` and native Windows `sm86`/`sm89`/`sm120`) plus SHA-256 pinned model assets on HuggingFace (including Qwen4-35B-A3B V4-Low/V4-Mid with `Q8_0` Engram, and Muse Glimmer 1.5 30B V2 Low, Mid, and High).

For the two new hybrid presets, follow the [manual 512K instructions](../docs/V0181-RELEASE.md#512k-text-presets). The 8 GB setup uses the archive directly.

Three promoted models are supported out of the box, each with **`1M`** (`1,048,576`) and **`512K`** (`524,288`) profiles:

- **`inkling-1m`** (alias `inkling`, default) & **`inkling-512k`**: `L0xRE-v4.1-Inkling-Mini-2-Low-QSA`, tree DFlash2 (`n_max=7`), Q8_0 on-demand vision.
- **`qwen4-1m`** (aliases `qwen4`, `qwen`) & **`qwen4-512k`**: `L0xRE-Qwen4-35B-A3B-V4-Low` (1D ragged PAIR1-W18/W16 + `Q8_0` PLE + BF16 vision), linear DFlash2 (`n_max=3`). Fits 12 GB VRAM with all MoE layers GPU-resident (`-ngl 99`; use `qwen4-8gb`/`qwen4-reduced-12gb` for partial CPU-expert offload).
- **`qwen4-mid-1m`** (alias `qwen4-mid`) & **`qwen4-mid-512k`**: `L0xRE-Qwen4-35B-A3B-Mid` (~12.06 GiB body+head). `launch.py` keeps experts on the GPU on 16 GB+ cards and selects `--cpu-moe` on 12 GB cards.

[Check hardware coverage](../docs/FAQ.md#which-gpus-have-been-tested) before choosing WSL2. Linux requires four available CPU cores. Windows requires access to logical processors 0–7.

**Linux / WSL2** needs Python 3.12+, `curl`, `zstd`, glibc 2.39+ (Ubuntu 24.04 or newer) and a CUDA 13.3-compatible NVIDIA driver:

```bash
curl -fL --retry 3 -o install-l0xre.sh https://raw.githubusercontent.com/seanyourhighness/L0xRE-Runtime/main/install/install.sh
bash install-l0xre.sh --dry-run
bash install-l0xre.sh
~/L0xRE/start.sh
```

**Native Windows** needs x64 Windows 10/11, a CUDA 13.3-compatible NVIDIA driver, and native 64-bit Python 3.10+ (`winget install Python.Python.3.12`). CUDA 13.3 & MSVC runtime DLLs are bundled:

```powershell
curl.exe -fL --retry 3 -o install.cmd https://raw.githubusercontent.com/seanyourhighness/L0xRE-Runtime/main/install/install.cmd
.\install.cmd -DryRun
.\install.cmd
& "$env:LOCALAPPDATA\L0xRE\start.cmd"
```

`install.cmd` invokes `install.ps1` with `-ExecutionPolicy Bypass`. Update an existing install with `update.cmd` (Windows) or `./update.sh` (Linux).

## Preview storage

Use `-DryRun` on Windows or `--dry-run` on Linux. Setup prints JSON without downloading the runtime or model files. The bootstrap script may still fetch installer files. Look for `selection.storage` on Windows or `storage` on Linux.

- `model_bytes` covers the chosen model files, including vision unless disabled.
- `estimated_model_download_bytes` excludes files with matching names and sizes. The launcher checks hashes before reuse. A damaged file can increase the download.
- `runtime_reserve_bytes` is the free space required on the installation drive for runtime setup. Keep extra headroom on a separate model drive for downloads (at least 1 GiB beyond the missing files).

For example, preview text-only Qwen4 Low on a separate model drive with `.\install.cmd -DryRun -Profile qwen4-512k -ModelsDir D:\Models -NoVision` or `bash install-l0xre.sh --dry-run --profile qwen4-512k --models-dir /mnt/models --no-vision`. Remove the preview flag to proceed.

## Profile shortcuts

Stop the running server before switching profiles. Each profile downloads and SHA-256 verifies any missing model assets on first launch:

| Profile | Windows | Linux / WSL2 |
| --- | --- | --- |
| Inkling V4.1 (`1M`, default) | `start-inkling-1m.cmd` / `start-inkling.cmd` | `./start-inkling-1m.sh` / `./start-inkling.sh` |
| Inkling V4.1 (`512K`, `64K` hot-KV) | `start-inkling-512k.cmd` | `./start-inkling-512k.sh` |
| Qwen4 V4-Low (`1M`) | `start-qwen4-1m.cmd` / `start-qwen.cmd` | `./start-qwen4-1m.sh` / `./start-qwen.sh` |
| Qwen4 Low v2.1 (`512K`, `32K` hot-KV) | `start-qwen4-512k.cmd` | `./start-qwen4-512k.sh` |
| Qwen4 Mid (`1M`, 16 GB resident / 12 GB MoE) | `start-qwen4-mid-1m.cmd` | `./start-qwen4-mid-1m.sh` |
| Qwen4 Mid (`512K`, 16 GB resident / 12 GB MoE) | `start-qwen4-mid-512k.cmd` | `./start-qwen4-mid-512k.sh` |

Options:
- `--profile <name>` / `-Profile <name>`: choose initial default profile (`inkling-1m`, `inkling-512k`, `qwen4-1m`, `qwen4-512k`, `qwen4-mid-1m`, `qwen4-mid-512k`, plus `inkling`/`qwen`/`qwen4`/`qwen4-mid`).
- `--no-vision` / `-NoVision`: text-only mode (skips downloading the vision projector).
- `--models-dir` / `-ModelsDir`: point to existing model downloads.
- `--gpu` / `-Gpu`: select a physical GPU by index or UUID.
- `--port` / `-Port`: listen port (default `8080`).
- `--runtime-archive` / `--runtime-only` / `--catalog`: use a local runtime archive, stage without models, or test a local catalog. On Windows use `-RuntimeArchive`, `-RuntimeOnly` or `-CatalogPath`. A local archive alone does not provide model files.

## Updates and rollback

Stop the server. Open PowerShell or Bash in the install directory. The updater reads `INSTALLATION.json` and checks the current catalog. A new release can change model filenames and require fresh downloads.

| Action | Windows | Linux |
| --- | --- | --- |
| Preview update | `.\update.cmd -DryRun` | `./update.sh --dry-run` |
| Update | `.\update.cmd` | `./update.sh` |
| Preview rollback | `.\update.cmd -Rollback -DryRun` | `./update.sh --rollback --dry-run` |
| Restore previous launcher | `.\update.cmd -Rollback` | `./update.sh --rollback` |

Rollback needs the previous receipt and its verified runtime on disk. It restores the earlier launcher and receipt. Keep backups of any customized settings and model files. The updater fetches installer code even for a rollback preview.

If an old updater fails, download the current installer from the [quickstart](../README.md#install-and-start). For the default installation, run `.\install.cmd -Update -DryRun` or `bash install-l0xre.sh --update --dry-run`. For a custom path add `-InstallDir` or `--dir`. Check the preview before removing the dry-run flag.

## Verify a manual download

Download the matching archive and `SHA256SUMS` from the [same release](https://github.com/seanyourhighness/L0xRE-Runtime/releases/tag/l0xre-v0.3.1). For example, for RTX 30 series on Linux, run `sha256sum L0xRE-v0.3.1-linux-sm86.tar.zst`. On Windows use `Get-FileHash .\L0xRE-v0.3.1-windows-sm86.zip -Algorithm SHA256`. Compare the full digest with the line for that exact filename. The guided installer does this automatically.

[Client setup](../docs/API.md) · [FAQ](../docs/FAQ.md) · [Report a problem](../docs/FEEDBACK.md)
