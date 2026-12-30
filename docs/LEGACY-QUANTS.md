# Legacy quants

[README](../README.md) · [User guide](README.md) · [Installer](../install/README.md) · [Model checksums](../MODEL-SHA256SUMS)

The [main model table](../README.md#choose-a-model) lists the newest current quants for **L0xRE v0.3.4** — including **Glimmer V3 Low** (with the `Q2K-FFN-v2` draft in `v0.3.4+`), **Glimmer V3 Mid-v2** (`glimmer-mid`, clean 16 GB fit), and the **Qwen4 V4 hybrid CPU-offload profiles** (`qwen4-8gb`, `qwen4-reduced-12gb`, `qwen4-mid-12gb`, `qwen4-high-16gb`).

This page tracks superseded checkpoints kept in their HuggingFace repositories so older `v0.1.x`–`v0.3.1` installations continue to resolve and verify cleanly.

## Superseded Qwen4 uniform-K checkpoints (`v0.1.8`–`v0.3.1`)

Preserved in their HuggingFace repositories so older `v0.1.8`–`v0.3.1` installations continue to work. For **`v0.3.2+`** (both all-GPU and hybrid CPU-offload), use **Qwen4 V4-Low** (`qwen4-1m`, `qwen4-512k`, `qwen4-8gb`, `qwen4-reduced-12gb`), **Qwen4 V4-Mid** (`qwen4-mid-1m`, `qwen4-mid-512k`, `qwen4-mid-12gb`), or **Qwen4 V4-High** (`qwen4-high-1m`, `qwen4-high-512k`, `qwen4-high-16gb`) instead.

| Checkpoint | HF Repo | Main shard (`00001-of-00002`) | Engram shard (`00002-of-00002`) | Download (w/ vision) | Notes |
| --- | --- | --- | --- | ---: | --- |
| Qwen4 Low v2.1 | [L0xRE-Qwen4-35B-A3B-Low-v2.1](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Low-v2.1) | `L0xRE-Qwen4-35B-A3B-Low-v2.1-00001-of-00002.gguf` (`10.68 GB`) | `Q5_1` (`15.36 GB`, `bc58fdf89fe6...`) | `27.27 GB` | Superseded by `V4-Low` (all-GPU & hybrid) |
| Qwen4 Mid | [L0xRE-Qwen4-35B-A3B-Mid](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Mid) | `L0xRE-Qwen4-35B-A3B-Mid-00001-of-00002.gguf` (`13.97 GB`) | `Q5_1` (`15.36 GB`, `bc58fdf89fe6...`) | `30.57 GB` | Superseded by `V4-Mid` (all-GPU & hybrid) |

## Superseded Muse Glimmer 1.5 30B `V3-Mid-QSA` v1 (`v0.3.2`)

Replaced in **`v0.3.3`** by **`L0xRE-Muse-Glimmer-1.5-30B-V3-Mid-QSA-v2.gguf`** (`13.55 GiB` file / `12.51 GiB` GPU body+head, empirical MCKP + `Q8_0` CPU `token_embd`). Preserved in the same HuggingFace repository:

| Legacy V3 v1 file | HF Repo | Replacement in `v0.3.3+` |
| --- | --- | --- |
| `L0xRE-Muse-Glimmer-1.5-30B-V3-Mid-QSA.gguf` | [L0xRE-Muse-Glimmer-1.5-30B-Mid-16GB-QSA](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Mid-16GB-QSA) | `glimmer-mid` (`V3-Mid-QSA-v2`) |

## Superseded Muse Glimmer 1.5 30B V2 (`v0.3.0`–`v0.3.1`)

Replaced in **`v0.3.2`** by **Muse Glimmer 1.5 30B V3** (`glimmer-low`, `glimmer-mid`, `glimmer-high`) using `PAIR1-W18`/`W16` `1/8`-bpw STQ encoding (`escha_version=2`). V2 files remain preserved in the same HuggingFace repositories:

| Legacy V2 file | HF Repo | Replacement in `v0.3.2+` |
| --- | --- | --- |
| `L0xRE-Muse-Glimmer-1.5-30B-V2-Low-QSA.gguf` | [L0xRE-Muse-Glimmer-1.5-30B-Low-QSA](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Low-QSA) | `glimmer-low` (`V3-Low-QSA`) |
| `L0xRE-Muse-Glimmer-1.5-30B-V2-Mid-QSA.gguf` | [L0xRE-Muse-Glimmer-1.5-30B-Mid-16GB-QSA](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Mid-16GB-QSA) | `glimmer-mid` (`V3-Mid-QSA`) |
| `L0xRE-Muse-Glimmer-1.5-30B-V2-High-QSA.gguf` | [L0xRE-Muse-Glimmer-1.5-30B-SweetSpot-QSA](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-SweetSpot-QSA) | `glimmer-high` (`V3-High-QSA`) |

## Superseded Muse Glimmer 1.5 30B V1 (`v0.2.0`–`v0.2.3`)

Replaced in `v0.3.0` by V2 and in `v0.3.2` by V3. V1 files remain preserved in the same HuggingFace repositories for older releases:

| Legacy V1 file | HF Repo | Replacement in `v0.3.2+` |
| --- | --- | --- |
| `L0xRE-Muse-Glimmer-1.5-30B-Low-QSA.gguf` | [L0xRE-Muse-Glimmer-1.5-30B-Low-QSA](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Low-QSA) | `glimmer-low` (`V3-Low-QSA`) |
| `L0xRE-Muse-Glimmer-1.5-30B-Mid-16GB-QSA.gguf` | [L0xRE-Muse-Glimmer-1.5-30B-Mid-16GB-QSA](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Mid-16GB-QSA) | `glimmer-mid` (`V3-Mid-QSA`) |
| `L0xRE-Muse-Glimmer-1.5-30B-SweetSpot-QSA.gguf` | [L0xRE-Muse-Glimmer-1.5-30B-SweetSpot-QSA](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-SweetSpot-QSA) | `glimmer-high` (`V3-High-QSA`) |
| `dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf` (V1 draft) | All three Glimmer repos | `dflash-Muse-Glimmer-1.5-30B-Q2K-FFN-v2.gguf` (`glimmer-low`, `v0.3.4+`) or `dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K-v2.gguf` (`glimmer-mid`/`glimmer-high`) + `draft-head-Muse-Glimmer-1.5-30B.gguf` |

## Historical `v0.1.x` checkpoints

- **`L0xRE-27b-Low`** and **`L0xRE-27b-Low-MTP`:** early `v0.1.x` 27B checkpoints kept for historical reproducibility. See [MODELS.md](MODELS.md) for file details and links.
- For full SHA-256 verification pins across current and preserved checkpoints, see [MODEL-SHA256SUMS](../MODEL-SHA256SUMS).
- For older runtime packages and matching documentation, browse the [GitHub release history](https://github.com/seanyourhighness/L0xRE-Runtime/releases).
