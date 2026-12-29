# L0xRE-NEXT v0.3.1 release notes

[Download](https://github.com/seanyourhighness/L0xRE-Runtime/releases/tag/l0xre-v0.3.1) · [v0.3.0 release notes](V030-RELEASE.md) · [Installer](../install/README.md)

**Qwen4-35B-A3B V4 (`V4-Low` and `V4-Mid`) with 1D ragged per-expert mixed-bitrate MoE, `PAIR1-W18`/`PAIR1-W16` `1/8`-bpw STQ kernels, `Q8_0` Engram shard parity, `L0XRE_ESCHA_PAIR1_CUBLAS=2` + `L0XRE_ESCHA_PAIR1_MOE_I8=1` enabled in V4 launcher profiles, and six deep-audit bug fixes.**

> **Note:** `qwen4-8gb`, `qwen4-reduced-12gb`, and `qwen4-mid-12gb` stay pinned to the legacy uniform-K `Low-v2.1` / `Mid` checkpoints so partial CPU-expert offload (`--moe-cache-mib` / `--n-cpu-moe` / `-ot ...=CPU`) continues to work unchanged. `V4-High` will follow in a subsequent update once staged.

### New: Qwen4-35B-A3B V4 (`qwen4-1m`, `qwen4-512k`, `qwen4-mid-1m`, `qwen4-mid-512k`)

Two new `escha_version=2` checkpoints built with Track A 1D ragged per-expert mixed-bitrate MoE + Track B 33-rate `1/8`-bpw STQ `PAIR1-W18`/`W16`, paired with the exact **`Q8_0` Engram split-2 shard (`21,760,487,616` B, `ac01d342...`)** used in all verification receipts. Legacy `Low-v2.1` and `Mid` files remain preserved in the same HuggingFace repos so `v0.2.x`–`v0.3.0` and hybrid offload installs keep working.

| Profile | HF Repo & V4 File (`00001-of-00002`) | GPU Body+Head | WT2 PPL (`32×2048`) / Top-1 | Held-Out Teacher KL | Club 3090 `n/150` (`high` / `off`) | 36-Run Anti-Loop |
| --- | --- | ---: | --- | --- | --- | --- |
| `qwen4-1m` / `qwen4-512k` | `L0xRE-Qwen4-35B-A3B-V4-Low-00001-of-00002.gguf` (`Low-v2.1` @ `1fb005ce`) | `8.9888 GiB` | **`7.4469`** / `56.33%` (S5 `7.4480`, `\|Δ\|=0.0011`) | **`0.13098`** (`-38.51%` vs V3-Low) | **`127/150`** (`135` p@3) / `102/150` (`126` p@3) | **36/36** (`0` loops) |
| `qwen4-mid-1m` / `qwen4-mid-512k` | `L0xRE-Qwen4-35B-A3B-V4-Mid-00001-of-00002.gguf` (`Mid` @ `84d70b09`) | `12.3888 GiB` | **`7.3120`** / `56.65%` (S5 `7.3090`, `\|Δ\|=0.0030`) | **`0.06006`** (`-20.26%` vs V3-Mid) | **`132/150`** (`139` p@3) / `107/150` (`122` p@3) | **36/36** (`0` loops) |

BF16 reference (`wikitext2_32x2048.i32`): `PPL = 7.4095`, `Top-1 = 56.76%`. Both V4 models require all MoE layers GPU-resident (`-ngl 99` without `--n-cpu-moe` / `--moe-cache-mib`).

### Runtime & kernel upgrades (`ba3a7862ee92`, `0` new upstream hook lines — `4,434 / 4,484`)

- **PAIR1-W18/W16 + ragged MoE kernels:** In-kernel `0x3600` zero-clamp INT8 TC prefill (`L0XRE_ESCHA_PAIR1_MOE_I8=1`, `cublasGemmEx` `INT8` `L0XRE_ESCHA_PAIR1_CUBLAS=2` enabled in V4 launcher profiles; C++ defaults remain off), unrolled `ti += 4` `dense_multi_m8` / `dense_mma` (`BM_G <= 2`) with single `uint32_t a[4]`, fused `moe_grouped_m8` (`n_tokens = 3..32`) with split-K=2 `gate_up`, and 1-warp-per-stream coalesced loads in `l0xre_hc_gate_mix`.
- **Extended fusion to 16 tokens:** `l0xre-hc`, `l0xre-float-few`, `l0xre-gdn`, `qkv-z`, and 32-row pipelined `Q8_0`/`Q6_K` `mmvq` (`k256` & `wide_m4`) for single- and multi-batch DFlash2 verify.
- **Measured on `z840` RTX 4090 (`sm_89`, `CUBLAS=2 MOE_I8=1`, `e7808d1` vs `8fd6319`):**
  - Interleaved warm `llama-bench` (`-r 5`):
    - **`V4-Mid`:** `pp4 546.7 → 563.6 (+3.1%)`, `pp8 872.8 → 920.1 (+5.4%)`, `pp16 1,100.9 → 1,223.7 (+11.2%)`, `pp32 1,833.0 → 1,859.4 (+1.4%)`, `pp512 9,343.5 → 9,434.2 (+1.0%)`, `pp2048 10,080.7 → 10,172.7 (+0.9%)`, `tg128 165.7 t/s`.
    - **`V4-Low`:** `pp4 558.6 → 595.4 (+6.6%)`, `pp8 887.1 → 964.2 (+8.7%)`, `pp16 1,154.1 → 1,292.0 (+12.0%)`, `pp32 1,908.8`, `pp512 9,271.7`, `pp2048 10,059.0`, `tg128 172.6 t/s`.
  - Live DFlash2 `-np 1` (`n_max=3`, med of 3): `V4-Mid` `code 341.6`, `prose 236.1`, `json 315.5 t/s`; `V4-Low` `code 337.9`, `prose 235.1`, `json 313.4 t/s`.
  - Live DFlash2 `-np 4` (`launch.py --serve 4`, `n_max=7`, 2 waves × 4 × 256 tok): **`V4-Mid` `393.0 → 457.0 agg t/s (+16.3%)`** (`avg_ml 3.18 → 3.17`, `med_slot_ms/rnd 22.32 → 18.98 ms`, `-15.0%`); `V4-Low` `453.5 → 432.3` (`avg_ml 3.20 → 3.06`).

### Six deep-audit bug fixes (`e7808d1`)

1. **Split-K empty slice bug (`escha-pair1.cu`):** Replaced ceiling-chunk split-K (`if (k0 >= k1) return;`) across all 5 split-K kernels with exact balanced partitioning `k0 = (slices * blockIdx.y) / gridDim.y; k1 = (slices * (blockIdx.y + 1)) / gridDim.y;` and clamped `escha_pair1_pick_m1_splits` `<= slices`, preventing uninitialized partial buffers on shapes like `ic=1024, oc=2048`.
2. **Odd-slice tail OOB read (`escha-pair1.cu`):** Fixed double-`k0` pointer offset in `escha_pair1_walk_m1` odd-slice tails for `n_hw in {24, 30, 32}`.
3. **MCG v1 misrouting guard (`escha-gemv.cu`, `escha-moe-prefill.cu`):** Rejected `escha_is_pair1_v2` tensors from legacy MCG v1 dense, routed, and `situ` paths.
4. **Ragged MoE cache/offload guard (`src/l0xre/moe-experts.h`):** Added loud `std::runtime_error` refusing 1D ragged `GGML_TYPE_I16` MoE models under `--moe-cache-mib` / `--n-cpu-moe` / `-ot ...=CPU`, and removed the `low_vram` MoE-cache block from `qwen4-1m.json` (`-b 1024 -ub 512`).
5. **Validated `glu` fusion (`escha-pair1.cu`, `escha-moe-prefill.cu`):** Added `escha_pair1_glu_parse` (shape/stride/F32 checks and safe `swapped` handling) and routed `ggml_cuda_escha_moe_prefill_swiglu` through `escha_pair1_moe_swiglu`.
6. **Cache keys, CUDA graph capture & bounds (`escha-pair1-common.cuh`, `escha-ragged-common.cuh`, `escha-pair1.cu`, `l0xre/KNOBS.md`):** Keyed metadata caches on `(device, ptr, buf[, ne0])` capped at `4096`, used a per-device non-blocking probe stream during CUDA graph capture, added `e < n_exp` bound in `group_experts_warp_kernel`, and updated `KNOBS.md` (`n_tokens > 32`).

### Verification scope

- **All 6 archives (`linux-{sm86,sm89,sm120}.tar.zst`, `windows-{sm86,sm89,sm120}.zip`):** Built cleanly from `ba3a7862ee92ecbacbd0d6c1eb5b004c0e390d3d` + `l0xre-kv 9c7591c31bf0cb9683385aab52b65bc8e0f3a0da` with CUDA 13.3 and embedded WebUI; **`204` cubins verified in every archive** (`sm_86`, `sm_89`, `sm_120a`); standalone `llama-server --version` (Linux `sm86`/`sm89`/`sm120`) and `llama-server.exe --version` (Windows `sm120`) verified; `SHA256SUMS` verified `OK`.
- **Runtime qualification (`z840` RTX 4090 `sm_89`, `e7808d1`/`ba3a786`):** Parallel 3-arch PTXAS on `escha-pair1.cu` (`43/43` kernels × 3 arches, `0` spills/stack), all 9 unit tests PASS, `leak.py --share` multi-user isolation PASS (`max diff 0`, `96/96` top-1, `0/39936` draft score diffs), ragged MoE cache guard refusal PASS, backward-compat smokes PASS (`Old-Mid` MCG v1, `V4-Low`/`V4-Mid` `HC=0`), `ub1_off` logprob parity 0 top-1 flips (`p4`, `p12`, `p16b`, `p23`), full `32×2048` WT2 PPL PASS (`|ΔPPL| <= 0.00302`).

### Choose your download

Use `.zip` for native Windows or `.tar.zst` for Linux and WSL2. Choose **SM86** for RTX 30, **SM89** for RTX 40, and **SM120** for RTX 50. Every archive bundles CUDA 13.3 and compiler runtime libraries — no separate CUDA Toolkit is required.

### SHA-256 checksums

| File | Size (bytes) | SHA-256 |
|---|---:|---|
| `L0xRE-v0.3.1-linux-sm86.tar.zst` | 431,327,754 | `558fe056308ba92795498c6413db57342eedfdaae5f3978a6346a4c606f8189d` |
| `L0xRE-v0.3.1-linux-sm89.tar.zst` | 431,342,925 | `c3d388130755d3c9f3a5090c69226008441bfbfda0711065965309462e9bb6d6` |
| `L0xRE-v0.3.1-linux-sm120.tar.zst` | 469,844,426 | `10383f8221ba9404193f9753cca21b57deba103ec43cf7f49d63ec38f626afd8` |
| `L0xRE-v0.3.1-windows-sm86.zip` | 432,762,210 | `1b22dd1aaf078d08b7da3e3e4ce18458815ac76a644a32c5f6a37cd8044a19fa` |
| `L0xRE-v0.3.1-windows-sm89.zip` | 433,985,098 | `141227f57a14304e5d4f91f95a13a526df1b2789b055c2b412ac4ba125edde91` |
| `L0xRE-v0.3.1-windows-sm120.zip` | 471,284,447 | `a1e793a28b465fc1b8eea9110ae02d6796f128d06f83f07d72cbfe0e325511fb` |
| `release-manifest-v0.3.1.json` | — | `f7a4416bd173b50dd5ea315cf9602325d94dfc56b12628e8042b9f6a6636b6f8` |

Built from `ba3a7862ee92` with the clean-room `l0xre-kv` library at `9c7591c31bf0` and CUDA 13.3.
