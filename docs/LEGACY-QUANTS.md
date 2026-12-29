# Legacy and hybrid-offload quants

[README](../README.md) · [User guide](README.md) · [Installer](../install/README.md) · [Model checksums](../MODEL-SHA256SUMS)

The [main model table](../README.md#choose-a-model) lists only the newest all-GPU quants for **L0xRE v0.3.1**. This page tracks:

- **Active hybrid CPU-offload Qwen4 profiles** (`qwen4-8gb`, `qwen4-reduced-12gb`, `qwen4-mid-12gb`), which remain pinned to uniform-K checkpoints so experts can spill to system RAM.
- **Superseded checkpoints** kept in their HuggingFace repositories so older `v0.1.x`–`v0.3.0` installations continue to resolve and verify cleanly.

## Active hybrid CPU-offload profiles (uniform-K Qwen4)

**Why these stay on uniform-K instead of V4:** Qwen4 V4 (`qwen4-1m`, `qwen4-512k`, `qwen4-mid-1m`, `qwen4-mid-512k`) uses 1D ragged per-expert mixed-bitrate MoE (`PAIR1-W18`/`W16`), which requires all MoE layers to stay GPU-resident (`-ngl 99`). Partial CPU-expert offload (`--moe-cache-mib`, `--n-cpu-moe`, `-ot ...=CPU`) is not supported on V4 ragged models and exits loudly if requested.

Use these three active profiles when you have an **8 GB GPU** or want lower GPU VRAM usage on **12 GB** via CPU-expert offload. They use the uniform-K `Low-v2.1` / `Mid` main shard paired with the `Q5_1` Engram split-2 shard (`15.36 GB`, SHA-256 `bc58fdf89fe6...`).

| Profile | Checkpoint & HF Repo | GPU VRAM / Offload | Download (w/ vision) | Windows shortcut | Linux / WSL2 shortcut |
| --- | --- | --- | ---: | --- | --- |
| `qwen4-8gb` | [Qwen4 Low v2.1](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Low-v2.1) (`Low-v2.1`, uniform-K) | `5,871 MiB` peak measured (8 GB class; CPU-expert offload) | `27.27 GB` | `.\start-qwen4-8gb.cmd` | `./start-qwen4-8gb.sh` |
| `qwen4-reduced-12gb` | [Qwen4 Low v2.1](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Low-v2.1) (`Low-v2.1`, uniform-K) | `10,227 MiB` peak measured (12 GB hybrid CPU offload) | `27.27 GB` | `.\start-qwen4-reduced-12gb.cmd` | `./start-qwen4-reduced-12gb.sh` |
| `qwen4-mid-12gb` | [Qwen4 Mid](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Mid) (`Mid`, uniform-K) | `10,165 MiB` peak measured (12 GB hybrid CPU offload) | `30.57 GB` | `.\start-qwen4-mid-12gb.cmd` | `./start-qwen4-mid-12gb.sh` |

- Measured peak VRAM figures above are from an RTX 3060 12 GB.
- **Fan-out on 12 GB:** pass `--fanout 4` to any of these profiles (for example `./start-qwen4-reduced-12gb.sh --fanout 4` or `.\start-qwen4-reduced-12gb.cmd --fanout 4`). On an RTX 3060 12 GB, `qwen4-reduced-12gb` completed 4 shared-prefix children (20,000 shared tokens, 200 tokens/answer) in **`8.5 s`** under `11,350 MiB`.
- **Single-user speed reference (RTX 3060, `v0.2.1`):** `qwen4-8gb` `88 / 118 t/s`, `qwen4-reduced-12gb` `114 / 161 t/s`, `qwen4-mid-12gb` `105 / 150 t/s` (essay / code, short prompts).
- See [V0181-RELEASE.md](V0181-RELEASE.md#512k-text-presets) for historical manual 512K text preset details.

## Superseded Qwen4 uniform-K checkpoints (`v0.1.8`–`v0.3.0`)

Preserved in their HuggingFace repositories so older `v0.2.x`–`v0.3.0` installations and the hybrid profiles above continue to work. For all-GPU **`v0.3.1+`** setups, use **Qwen4 V4-Low** (`qwen4-1m`, `qwen4-512k`) or **Qwen4 V4-Mid** (`qwen4-mid-1m`, `qwen4-mid-512k`) instead.

| Checkpoint | HF Repo | Main shard (`00001-of-00002`) | Engram shard (`00002-of-00002`) | Download (w/ vision) | Notes |
| --- | --- | --- | --- | ---: | --- |
| Qwen4 Low v2.1 | [L0xRE-Qwen4-35B-A3B-Low-v2.1](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Low-v2.1) | `L0xRE-Qwen4-35B-A3B-Low-v2.1-00001-of-00002.gguf` (`10.68 GB`) | `Q5_1` (`15.36 GB`, `bc58fdf89fe6...`) | `27.27 GB` | Superseded by `V4-Low` for all-GPU; still used by `qwen4-8gb` and `qwen4-reduced-12gb` |
| Qwen4 Mid | [L0xRE-Qwen4-35B-A3B-Mid](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Mid) | `L0xRE-Qwen4-35B-A3B-Mid-00001-of-00002.gguf` (`13.97 GB`) | `Q5_1` (`15.36 GB`, `bc58fdf89fe6...`) | `30.57 GB` | Superseded by `V4-Mid` for all-GPU; still used by `qwen4-mid-12gb` |

## Superseded Muse Glimmer 1.5 30B V1 (`v0.2.0`–`v0.2.3`)

Replaced in **`v0.3.0`** by **Muse Glimmer 1.5 30B V2** (`glimmer-low`, `glimmer-mid`, `glimmer-high`), which cut quantization KLD by ~2× (`0.0911 → 0.0557` Low, `0.0224 → 0.0109` Mid, `0.0098 → 0.0063` High). V1 files remain preserved in the same HuggingFace repositories for older releases:

| Legacy V1 file | HF Repo | Replacement in `v0.3.0+` |
| --- | --- | --- |
| `L0xRE-Muse-Glimmer-1.5-30B-Low-QSA.gguf` | [L0xRE-Muse-Glimmer-1.5-30B-Low-QSA](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Low-QSA) | `glimmer-low` (`V2-Low-QSA`) |
| `L0xRE-Muse-Glimmer-1.5-30B-Mid-16GB-QSA.gguf` | [L0xRE-Muse-Glimmer-1.5-30B-Mid-16GB-QSA](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Mid-16GB-QSA) | `glimmer-mid` (`V2-Mid-QSA`) |
| `L0xRE-Muse-Glimmer-1.5-30B-SweetSpot-QSA.gguf` | [L0xRE-Muse-Glimmer-1.5-30B-SweetSpot-QSA](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-SweetSpot-QSA) | `glimmer-high` (`V2-High-QSA`) |
| `dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf` (V1 draft) | All three Glimmer repos | `dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K-v2.gguf` + `draft-head-Muse-Glimmer-1.5-30B.gguf` |

## Historical `v0.1.x` checkpoints

- **`L0xRE-27b-Low`** and **`L0xRE-27b-Low-MTP`:** early `v0.1.x` 27B checkpoints kept for historical reproducibility. See [MODELS.md](MODELS.md) for file details and links.
- For full SHA-256 verification pins across current and preserved checkpoints, see [MODEL-SHA256SUMS](../MODEL-SHA256SUMS).
- For older runtime packages and matching documentation, browse the [GitHub release history](https://github.com/seanyourhighness/L0xRE-Runtime/releases).
