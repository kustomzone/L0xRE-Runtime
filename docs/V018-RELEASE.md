# L0xRE v0.1.8 — Promoted Qwen4 v2.1 / Mid & Inkling V4.1 (`s2`), 1M & 512K Launchers

L0xRE `v0.1.8` upgrades both flagship model families to the unified Dec 11/12 QSA runtime (`c6d9bca`), ships dedicated **`1M` (`1,048,576`)** and **`512K` (`524,288`)** launch profiles for every model, and brings Windows builds back up to full source parity with Linux (including Inkling V4.1 dense Escha K=4 attention and Option B MoE offload prefill acceleration).

## Promoted Models

- **Inkling-2-Mini V4.1 `s2`** ([`YourHighnessLA/L0xRE-v4.1-Inkling-Mini-2-Low-QSA`](https://huggingface.co/YourHighnessLA/L0xRE-v4.1-Inkling-Mini-2-Low-QSA))
  - Trained-in QSA global attention layers (`blk.5/11/17/23`) + dense Escha K=4 (`blk.0–4`, `blk.18–22`) + `K=4`/`K=3` routed experts (`9.53 GiB` / `10,236,899,776 B`).
  - `held3_11.txt` PPL: `9.7952` (vs V3 `dec6` `9.978`). Matched Club N/150: `117/150` pass@1 (`119/150` pass@2).
  - Uses tree DFlash2 (`Inkling-2-Mini-DFlash2-Q6_K.gguf`) with `--spec-draft-n-max 7`.
- **Qwen4-35B-A3B Low v2.1** ([`YourHighnessLA/L0xRE-Qwen4-35B-A3B-Low-v2.1`](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Low-v2.1))
  - Sub-9 GiB GPU body+head (`<= 9.00 GiB`) + CPU `token_embd.weight` + host-mapped Q5_1 PLE split 2 + `qwen4-dflash2-q6_k.gguf` + BF16 on-demand vision.
  - Uses linear DFlash2 (`--spec-draft-n-max 3`; beats `n_max=5/7` on narrative & deep 90K decode).
- **Qwen4-35B-A3B Mid** ([`YourHighnessLA/L0xRE-Qwen4-35B-A3B-Mid`](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Mid))
  - Higher-bit (`~12.06 GiB` body+head, WikiText-2 PPL `7.3992`) quant. `launch.py` automatically runs all-GPU weight-resident on 16 GB+ GPUs and `--cpu-moe` + Option B prefill fast-path on 12 GB GPUs (`--spec-draft-n-max 3`).

## What's New in Runtime `v0.1.8` (`c6d9bca`)

- **Dense Escha K=4 Attention + Inkling QSA Tiling:** Inkling V4.1 K=4 dense projections + `L0XRE_QSA_DYNAMIC_CHUNK=1` + tiled QSA scoring (`QCHUNK=256`).
- **Qwen4 Tiled QSA + Compact Staging + Hot-KV:** Fits both Qwen4 v2.1 and Inkling V4.1 `1M` (`-b 2048 -ub 1024`) inside the `11,450 MiB` 12 GB display-safe ceiling (`11,217 MiB` and `11,229 MiB` measured on RTX 3060).
- **Option B MoE Prefill Fast-Path (Qwen4 Mid 12 GB):** Bank gather + batched H2D + split-ahead prefetch for offloaded MoE experts (`ggml-backend.cpp` fixed to resolve CUDA helper procs via device registry with zero circular library deps).
- **Portable AVX2 Hosts (`GGML_NATIVE=OFF`):** Linux and Windows binaries emit SSE4.2/FMA/AVX2 without AVX-512 instructions for maximum desktop CPU compatibility.

## Testing & GPU Coverage

| Target | Build Status | GPU Test Coverage |
| --- | --- | --- |
| **Linux `sm86` (RTX 30)** | Clean `c6d9bca` | **RTX 3060 12 GB (`bench.sh`):** Qwen4 Low v2.1 `1M n_max=3` (`69.93` narr / `106.76` code / `1,261.88` 10K pp / `1,176.10` 90K pp / `90.02` 90K tg / `11,217 MiB`); Inkling `s2` `1M n_max=7` (`55.06` narr / `90.68` code / `904.10` 10K pp / `705.75` 90K pp / `11,229 MiB`) & `512K` (`768.50` 90K pp / `54.95` 90K tg / `11,081 MiB`). *(Executed on `6c02a86`; clean `c6d9bca` adds only the circular-dep and MSVC fixes.)* |
| **Linux `sm120` (RTX 50)** | Clean `c6d9bca` | **RTX 5090:** Qwen4 v2.1 `1M n_max=3` (`116.81` narr / `135.47` code / `5,436.14` 90K pp); Inkling `s2` `1M n_max=7` (`146.34` narr / `182.04` code / `3,244.89` 90K pp) + extracted archive smoke pass. |
| **Windows `sm120` (RTX 50)** | Clean `c6d9bca` | **RTX 5090 native WDDM:** Qwen4 v2.1 `1M n_max=3` (`114.57` narr / `144.86` code / `5,404.12` 90K pp); Inkling `s2` `1M n_max=7` (`160.69` narr / `172.04` code / `3,523.54` 90K pp / `162.37` 90K tg) + extracted archive smoke pass. |
| **Linux `sm89` (RTX 40)** | Clean `c6d9bca` | **Build verified** (`sm_89` cubins verified via `cuobjdump`). Awaits live RTX 4070 Ti / 4090 `c6d9bca` validation (earlier Phase 4 RTX 4090 Qwen4 Mid 16 GB sweep hit `206–230` short / `3,710–4,969` pp). |
| **Windows `sm86` / `sm89`** | Clean `c6d9bca` | **Build verified** (`sm_86` and `sm_89` cubins verified via `cuobjdump.exe`, all runtime/CRT DLLs bundled). Untested on physical RTX 30/40 Windows hardware until user testing. |

## Shortcuts Installed (`1M` + `512K`)

| Shortcut (`sh` / `cmd`) | Profile | Context / Batch | `n_max` |
| --- | --- | --- |---:|
| `start-inkling-1m` *(also `start-inkling`)* | `inkling-1m` | `1M -b 2048 -ub 1024`, `HOT=16K` | `7` |
| `start-inkling-512k` | `inkling-512k` | `512K -b 1024 -ub 512`, `HOT=64K` | `7` |
| `start-qwen4-1m` *(also `start-qwen`)* | `qwen4-1m` | `1M -b 2048 -ub 1024`, `HOT=16K` | `3` |
| `start-qwen4-512k` | `qwen4-512k` | `512K -b 2048 -ub 1024`, `HOT=32K` | `3` |
| `start-qwen4-mid-1m` | `qwen4-mid-1m` | `1M -b 2048 -ub 1024` (`16GB` resident / `12GB` `--cpu-moe`) | `3` |
| `start-qwen4-mid-512k` | `qwen4-mid-512k` | `512K -b 2048 -ub 1024` (`16GB` resident / `12GB` `--cpu-moe`) | `3` |
