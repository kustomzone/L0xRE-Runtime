# Guided L0xRE install

The [public catalog](catalog.json) pins **L0xRE v0.3.4**: six platform/architecture runtime archives (Linux `sm86`/`sm89`/`sm120` and native Windows `sm86`/`sm89`/`sm120`) plus SHA-256 pinned model assets on HuggingFace (including **Qwen4-35B-A3B V4-Low/V4-Mid/V4-High** with `Q8_0` Engram and ragged MoE hybrid offload, **Muse Glimmer 1.5 30B V3 Low / Mid-v2 / High**, **Inkling 2 Mini V4.1**, and **Qwen3.8 27B Low/Mid**).

Four model families are supported out of the box across **17 launcher profiles**:

- **Qwen4-35B-A3B V4** (`qwen4-1m`/`512k`, `qwen4-8gb`, `qwen4-reduced-12gb`, aliases `qwen4`/`qwen`; `qwen4-mid-1m`/`512k`, `qwen4-mid-12gb`, alias `qwen4-mid`; `qwen4-high-1m`/`512k`, `qwen4-high-16gb`, alias `qwen4-high`): 1D ragged `PAIR1-W18`/`W16` + host-mapped `Q8_0` Engram (`21.76 GB`) + BF16 vision, linear DFlash2 (`n_max=3`). Supports both all-GPU (`-ngl 99`) and ragged hybrid CPU-expert offload (`8 GB` `qwen4-8gb`, `12 GB` `qwen4-reduced-12gb` & `qwen4-mid-12gb`, `16 GB` `qwen4-high-16gb`).
- **Muse Glimmer 1.5 30B V3** (`glimmer-low`, `glimmer-mid`, `glimmer-high`): `PAIR1-W18`/`W16` `1/8`-bpw STQ ESCHA (`escha_version=2`) + DFlash2 (`Q2K-FFN-v2` on `glimmer-low`, `INT4-Q4_K-v2` on `glimmer-mid`/`glimmer-high`) + INT4 vision. `glimmer-low` fits 12 GB (`8.99 GiB` GPU, `13.74 GB` download), `glimmer-mid` (`V3-Mid-v2`) fits 16 GB+ (`12.51 GiB` GPU), and `glimmer-high` fits 24 GB+ (`16.08 GiB` GPU).
- **Inkling 2 Mini V4.1** (`inkling-1m` default, alias `inkling`; `inkling-512k`): smallest download (`11.00 GB` w/ vision, `10.76 GiB` peak on 12 GB), tree DFlash2 (`n_max=7`), `Q8_0` on-demand vision.
- **Qwen3.8 27B QSA** (`qwen38-low`, `qwen38-mid`): dense 27B with GPU `Q8_0` vision (`11.45 GiB` peak on 12 GB, `15.67 GiB` peak on 16 GB).
- **Legacy uniform-K Qwen4 and Glimmer V1/V2 checkpoints** remain preserved in their HuggingFace repositories for older installs. See [Legacy quants](../docs/LEGACY-QUANTS.md).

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

For example, preview text-only Qwen4 V4-Low on a separate model drive with `.\install.cmd -DryRun -Profile qwen4-512k -ModelsDir D:\Models -NoVision` or `bash install-l0xre.sh --dry-run --profile qwen4-512k --models-dir /mnt/models --no-vision`. Remove the preview flag to proceed.

## Profile shortcuts

Stop the running server before switching profiles. Each profile downloads and SHA-256 verifies any missing model assets on first launch:

| Profile | Windows | Linux / WSL2 |
| --- | --- | --- |
| Inkling V4.1 (`1M`, default) | `start-inkling-1m.cmd` / `start-inkling.cmd` | `./start-inkling-1m.sh` / `./start-inkling.sh` |
| Inkling V4.1 (`512K`, `64K` hot-KV) | `start-inkling-512k.cmd` | `./start-inkling-512k.sh` |
| Qwen4 V4-Low (`1M`, 12 GB+ all-GPU) | `start-qwen4-1m.cmd` / `start-qwen.cmd` | `./start-qwen4-1m.sh` / `./start-qwen.sh` |
| Qwen4 V4-Low (`512K`, 12 GB+ all-GPU) | `start-qwen4-512k.cmd` | `./start-qwen4-512k.sh` |
| Qwen4 V4-Low Hybrid (`8gb` / `reduced-12gb`) | `start-qwen4-8gb.cmd` / `start-qwen4-reduced-12gb.cmd` | `./start-qwen4-8gb.sh` / `./start-qwen4-reduced-12gb.sh` |
| Qwen4 V4-Mid (`1M` / `512K`, 16 GB+ all-GPU) | `start-qwen4-mid-1m.cmd` / `start-qwen4-mid-512k.cmd` | `./start-qwen4-mid-1m.sh` / `./start-qwen4-mid-512k.sh` |
| Qwen4 V4-Mid Hybrid (`12gb`) | `start-qwen4-mid-12gb.cmd` | `./start-qwen4-mid-12gb.sh` |
| Qwen4 V4-High (`1M` / `512K`, 24 GB+ all-GPU) | `start-qwen4-high-1m.cmd` / `start-qwen4-high-512k.cmd` | `./start-qwen4-high-1m.sh` / `./start-qwen4-high-512k.sh` |
| Qwen4 V4-High Hybrid (`16gb`) | `start-qwen4-high-16gb.cmd` | `./start-qwen4-high-16gb.sh` |
| Muse Glimmer 1.5 V3 Low (12 GB+) | `start-glimmer-low.cmd` | `./start-glimmer-low.sh` |
| Muse Glimmer 1.5 V3 Mid (16 GB+) | `start-glimmer-mid.cmd` | `./start-glimmer-mid.sh` |
| Muse Glimmer 1.5 V3 High (24 GB+) | `start-glimmer-high.cmd` | `./start-glimmer-high.sh` |
| Qwen3.8 27B Low (12 GB+) | `start-qwen38-low.cmd` | `./start-qwen38-low.sh` |
| Qwen3.8 27B Mid (16 GB+) | `start-qwen38-mid.cmd` | `./start-qwen38-mid.sh` |

Installer options:
- `--profile <name>` / `-Profile <name>`: choose initial default profile (`inkling-1m`, `inkling-512k`, `qwen4-1m`, `qwen4-512k`, `qwen4-8gb`, `qwen4-reduced-12gb`, `qwen4-mid-1m`, `qwen4-mid-512k`, `qwen4-mid-12gb`, `qwen4-high-1m`, `qwen4-high-512k`, `qwen4-high-16gb`, `glimmer-low`, `glimmer-mid`, `glimmer-high`, `qwen38-low`, `qwen38-mid`, plus aliases `inkling`/`qwen`/`qwen4`/`qwen4-mid`/`qwen4-high`).
- `--no-vision` / `-NoVision`: text-only mode (skips downloading the vision projector).
- `--models-dir` / `-ModelsDir`: point to existing model downloads.
- `--gpu` / `-Gpu`: select a physical GPU by index or UUID.
- `--port` / `-Port`: listen port (default `8080`).
- `--runtime-archive` / `--runtime-only` / `--catalog`: use a local runtime archive, stage without models, or test a local catalog. On Windows use `-RuntimeArchive`, `-RuntimeOnly` or `-CatalogPath`. A local archive alone does not provide model files.

Runtime concurrency & fan-out flags (passed to `start.sh` / `start.cmd` or any `start-<profile>` shortcut):
- `--fanout N`, `--serve N`, `--preset auto|low-latency|max-throughput`, `--single-user` (or `--serve 0`): 24 GB+ GPUs default to 16-slot fanout-ready mode; 12 GB GPUs default to `-np 1` and accept `--fanout 4`. See the [Fan-out and multi-user serving guide](../README.md#fan-out-and-multi-user-serving).
- Extra `llama-server` flags go after `--`, for example `.\start-glimmer-low.cmd --host 0.0.0.0 --port 8090 -- --metrics` or `./start-glimmer-low.sh --host 0.0.0.0 --port 8090 -- --metrics`.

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

Download the matching archive and `SHA256SUMS` from the [same release](https://github.com/seanyourhighness/L0xRE-Runtime/releases/tag/l0xre-v0.3.4). For example, for RTX 30 series on Linux, run `sha256sum L0xRE-v0.3.4-linux-sm86.tar.zst`. On Windows use `Get-FileHash .\L0xRE-v0.3.4-windows-sm86.zip -Algorithm SHA256`. Compare the full digest with the line for that exact filename. The guided installer does this automatically.

[Client setup](../docs/API.md) · [Legacy quants](../docs/LEGACY-QUANTS.md) · [FAQ](../docs/FAQ.md) · [Report a problem](../docs/FEEDBACK.md)
