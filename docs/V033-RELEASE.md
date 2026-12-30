# L0xRE-NEXT v0.3.3 release notes

[Download](https://github.com/seanyourhighness/L0xRE-Runtime/releases/tag/l0xre-v0.3.3) · [v0.3.2 release notes](V032-RELEASE.md) · [Installer](../install/README.md) · [Legacy quants](LEGACY-QUANTS.md)

**Muse Glimmer 1.5 30B V3 (`PAIR1-W18`) speedups beating V2 across RTX 4090 (`sm_89`) and RTX 3060 (`sm_86`) multi-user fan-out and code decode, rebuilt `V3-Mid-QSA-v2` (`13.55 GB` file / `12.22 GiB` (`13.12 GB`) GPU body+head for clean 16 GB desktop fit), speed-preserving desktop display-headroom profiles across Glimmer and Qwen4, and strict launcher CLI parsing (`#54`).**

### N/150 Competitor Benchmarks (`v0.3.3`, 2,850 verified agentic evals)

![L0xRE N/150 Head-to-Head Benchmark Summary](https://raw.githubusercontent.com/seanyourhighness/L0xRE-Runtime/main/docs/assets/n150-2026-12-29/n150-hero-summary.png)

19 verified **Club 3090 / BenchLocal `0.11.0`** runs (`150` scenarios each, single **RTX 4090 24 GB**, `-c 131072` `q8_0` KV, identical samplers, identical DFlash2 drafts, shared `Q8_0` Engram across all 7 Qwen4 arms, `0` graph reallocs, `0` errors) comparing **L0xRE STQ `PAIR1-W18`** against **Unsloth Dynamic (`UD3.1` / `UD3.5`)** and **ISTA-DASLab `GSQ-RCO`**:

- **Glimmer Low (`~9.1–10.2 GB` GPU):** **`L0xRE V3-Low`** swept both efforts — **`133/150` (`low`)** and **`134/150` (`xhigh`, #1 overall)**, **`236.0 tok/s` sustained** (`+31–42%` faster), `429.2` total tok/pass, fastest wall time (`725s` / `1,691s`, saving 3–7 min on `xhigh`).
- **Glimmer Mid (`~13.1–13.4 GB` GPU):** `Unsloth UD-Q3_K_XL` led `low` (`136/150` vs `V3-Mid-v2` `131/150`), while **`V3-Mid-v2`** led `low` Non-CLI (`103/110`), fewest tokens (`57.0K` vs `63.3K`), and **`+14%` faster decode** (`204.5` vs `179.8 tok/s`). On `xhigh`, **`V3-Mid-v2` tied `UD-Q3_K_XL` at `129/150`** (`88/90` Core 6, `91s` faster, `228 MiB` less VRAM).
- **Qwen4 Low (`~9.65–10.68 GB` GPU):** **`L0xRE V4-Low`** won cleanly — **`128/150`** (`+2` vs `Unsloth UD-IQ1_M`, tied `14.31 GB` `UD-IQ2_M`), **#1 Non-CLI (`99/110`)**, **`-28%` fewer tokens** (`170.6K` vs `236.8K`), fastest wall time (`1,150s`), smallest VRAM (`12,246 MiB`).
- **Runtime fidelity:** **`V4-Mid`** led Qwen4 DFlash2 acceptance (**`53.70%`**), **`V3-Mid-v2`** led Glimmer `xhigh` (**`44.70%`**). Full 19-arm tables, all 5 high-DPI charts, per-pack heatmap & SHA-256 checksums: **[BENCHMARKS-N150.md](BENCHMARKS-N150.md)** · **[Interactive HF Blog](https://huggingface.co/spaces/YourHighnessLA/L0xRE-N150-Benchmarks)** · **[HF Collection](https://huggingface.co/collections/YourHighnessLA/l0xre-v033-n-150-benchmarks-and-active-quants-6b347a7b37628ae395c07475)**.

### 1. Glimmer V3 `PAIR1-W18` kernel speedups (`ee41a87546ff`, `0` PTXAS spills across `sm_86`/`sm_89`/`sm_120a`)

- **`sm_86` dual-HMMA FP16-accum quad (`L0XRE_ESCHA_PAIR1_QUAD_DUAL=1` default, even `n_hw` `32..64`):** Eliminates GA106 INT32-pipe saturation (`PRMT`/`HADD2`) with algebraic dual-HMMA, `BSCALE=8.0h`, compile-time full-chunk `FLUSH=16` into warp-private SMEM (`#pragma unroll 4` at `NHW==64`, `8` at `32..62`, zero spills), mixed-rate multi-mat splitting keeping caller `splits`, and `splits=2` on `ffn_down` (`nsm <= 36`, removes wave-2 tail). Guarded with `return;` on non-`sm_86` architectures (`0B` stack frames across `sm_89`/`sm_120a`).
- **`nhw=66` 4-shuffle fast decoder (`RATE_ID=7`, `20.4%` of `V3-Mid-v2`) & FP32 `quad_wide` `#pragma unroll 2`:** Improves `V3-Mid-v2` and `V3-High` throughput on RTX 4090/5090.
- **Measured `V3` vs `V2` (pinned `INT4-Q4_K-v2` draft):**
  - **RTX 3060 (`sm_86`, `V3-Low`):** Essay `47.56 ms/rnd (60.2 t/s)` (down `-6.30 ms/rnd` from pre-opt `53.86 ms`), Code **`47.36 ms/rnd (79.2 t/s)`** (beats `V2-Low` `77.3 t/s`), `mprof N=4` `76.55 ms (91.6 t/s)`, `--fanout 4` **`11.32 s / 131.3 agg t/s`** (`0.557` accept, **`+13.1%`** vs `V2-Low` `116.1 t/s`).
  - **RTX 4090 (`sm_89`):**
    - `V3-Low`: `mprof N=4` **`25.14 ms (406.3 t/s)`** vs `V2-Low 26.50 ms`; `--fanout 4` **`3.53 s / 357.8 agg t/s`** (`+6.5%` vs `V2-Low 336.1`).
    - `V3-Mid-v2`: single code **`20.80 ms/rnd`** vs `V2-Mid 21.31 ms`; `mprof N=4` **`28.46 ms (361.5 t/s)`** vs `V2-Mid 28.86 ms`; `--fanout 4` **`3.70 s / 335.1 agg t/s`** (`+8.1%` vs `V2-Mid 310.0`).
    - `V3-High`: `mprof N=4` **`32.25 ms (330.1 t/s)`** vs `V2-High 33.34 ms`; `--fanout 4` **`4.00 s / 292.6 agg t/s`** (`+5.9%` vs `V2-High 276.3`).
- **Numerical parity & isolation:** `f16`-KV `parity.py` passed (`sm_86` `V3-Low` `4/5 SAME, 1/5 TIE`; `sm_89` `V3-Low` `4/5 SAME, 1/5 TIE`; `sm_89` `V3-High` `5/5 SAME`); `leak.py --share` passed bit-identically (`96/96` logits, `168/168` draft tokens, `0/39,936` score diffs); `qwen4-mid-12gb` non-regression passed (`21.31/21.36 ms` vs `v0.3.2` `21.55/21.53 ms`).

### 2. Rebuilt Muse Glimmer 1.5 30B `V3-Mid-QSA-v2` (16 GB desktop fit)

- **HF repo:** `YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Mid-16GB-QSA` @ `6ca57436aabd514f18bc5d5376e714e13375d9ec`
  - `L0xRE-Muse-Glimmer-1.5-30B-V3-Mid-QSA-v2.gguf`: `14,548,738,624` B (`13.55 GiB` file, `12.22 GiB` (`13.12 GB`) GPU body+head, `00c72ff61657fa531e32994007649ff1a8e1a65c079788482998284215804c9c`).
  - Empirical MCKP + `Q8_0` CPU `token_embd` (reduces download total with vision from `18.45 GB` to `18.06 GB` and trims GPU footprint by `~380 MiB`).
  - Verification: C++ `32×2048` `eval_wt2` PPL **`8.3846`** vs PyTorch `8.3973` (`Δ = -0.0127`), Mixed KLD improved, `36/36` multi-seed anti-loop clean (`0` loops), 17K QSA needle `ok=True`.
  - Previous `L0xRE-Muse-Glimmer-1.5-30B-V3-Mid-QSA.gguf` (v1) remains preserved in the same HuggingFace repo and is documented in [LEGACY-QUANTS.md](LEGACY-QUANTS.md).

### 3. Speed-preserving desktop display-headroom profiles & strict launcher CLI (`#54`)

Every Glimmer and Qwen4 profile now targets **`>= 1,200 MiB` free VRAM** for Windows WDDM / Linux compositors **without** regressing `-ub` or shrinking MoE caches on cards with headroom:

- **`glimmer-low`:** Full `-b 512 -ub 512` preserved (including `low_vram`, so `free=11,000 MiB` stays `-ub 512` at `11,227 MiB` single); tight non-ubatch trims in base (`HOT=64, STAGE=256, INIT=512, FRONT=8192, SCRATCH=128, INT8_CHUNK_MB=16, PAIR1_CHUNK_MB=16, DFLASH_MAX_UBATCH=128, TRIM=1, BF16=1`), restored at `>= 14,500 MiB`; `fanout.memory` `sm86` set honestly at `11,550 MiB`.
- **`glimmer-mid`:** Full `-b 512 -ub 512` preserved (`15,224 MiB` peak, `first_read_s=7.85 s`); `--low-vram on` last resort uses `-ub 256` (`15,100 MiB` peak, `1,276 MiB` free on 16 GB); tight `fanout.memory` `sm89`/`sm120` `max: 2` added at `15,300 MiB` (`ROW_BUDGET=8, STAGE_RUNS=4`, verified `15,232 MiB`, `195.3 t/s`, `leaks=0`); full values restored at `>= 17,000 MiB`.
- **`qwen4-high-16gb`:** Base `--moe-cache-mib 2560` (`14,610 MiB` peak, `1,766 MiB` free, `202.0 t/s` `--fanout 4`), stepping up to **`2816 MiB`** at `>= 15,000 MiB` free (`14,896 MiB` peak, `1,480 MiB` free, `wall_s 7.08 s`).
- **`qwen4-mid-12gb`:** Tiered `2688 / 2880 MiB` on `sm86` (`10,900 / 11,200`) and `2688 / 2880 / 3024 MiB` on `sm89`/`sm120` (`11,450 / 11,650 / 12,000`; measured `2880` `--fanout 4` peak `11,668 MiB` on `sm89`, `210.1 t/s`).
- **`qwen4-8gb`:** Tiered `1504 / 1792 / 2048 MiB` (`7,050 / 7,350 / 7,650`; measured `--fanout 4`: `1504` = `124.4 t/s` @ `6,994 MiB`, `2048` = `148.1 t/s` @ `7,552 MiB`).
- **`qwen4-mid-{1m,512k}`:** Base `L0XRE_KV_HOT_BLOCKS=64`, stepping up to `2048` at `>= 16,500 MiB`.
- **`launch.py` strict CLI (`#54`):** Sets `allow_abbrev=False` alongside strict `--` forwarding so launcher flag typos fail immediately instead of forwarding silently.

### Verification scope

- **G0 (governance & configs):** `check.sh` PASS (`4,418 / 4,484` hook lines), `audit_profiles.py --check-launch` (`17` profiles, `0` errors), `test_launcher.py` + `test_governance.py` (`26/26` OK).
- **G1 (build, PTXAS, cubins):** `79` kernels × 3 arches (`sm_86`, `sm_89`, `sm_120a`), **`0` spills / stack frames**. All 6 archives contain **`204` cubins**, `17` profiles, and embedded WebUI. Isolated Linux `llama-server --version` PASS (`sm86`, `sm89`, `sm120`) and native Windows `llama-server.exe --version` PASS (`sm86`, `sm89`, `sm120`).
- **Live GPU vs build-only scope:** Linux `sm86` (RTX 3060) and Linux `sm89` (RTX 4090) were qualified live across Glimmer V3 speed, `f16`-KV parity, leak isolation, `V3-Mid-v2` 6-gate verification, and tight-VRAM fan-out peaks. Linux `sm120` and Windows `sm86`/`sm89`/`sm120` are build-, cubin-, checksum-, and `--version`-verified.

### SHA-256 checksums

| File | Size (bytes) | SHA-256 |
|---|---:|---|
| `L0xRE-v0.3.3-linux-sm86.tar.zst` | 436,051,852 | `e068b97f0d58eacce439ac4103bad1136a686330e7cb49ebb9bca60d79256d18` |
| `L0xRE-v0.3.3-linux-sm89.tar.zst` | 436,322,562 | `f92e76896adb5a27bdce20ad348f8cff8787cec608197f47477f822f5fe5e19f` |
| `L0xRE-v0.3.3-linux-sm120.tar.zst` | 474,665,527 | `2c632f8ec4e4bf314f7076875fb3c5d9e626f0ba676dde82ebf91c6922389759` |
| `L0xRE-v0.3.3-windows-sm86.zip` | 432,944,715 | `acf744dd8bdc4b6b7a5ff71e49afb8a1108c534c2ee074ce25ee1edfd2432573` |
| `L0xRE-v0.3.3-windows-sm89.zip` | 434,134,733 | `18d98bfbaf1aa5dae2971c1d750eccbacc2bd197906da3aaa664b3772f7f9382` |
| `L0xRE-v0.3.3-windows-sm120.zip` | 471,496,599 | `baeb944568204be3256744640690f21fb8570039946dd8eb219d0e8b551b7725` |
| `release-manifest-v0.3.3.json` | — | `2a4d8d27cb935567130969a31a1c46dc64fff06441f9a4ebe2659cf91e79da6c` |

Built from `ee41a87546fff6aec8af9551ecad147aca100f5c` with the clean-room `l0xre-kv` library at `9c7591c31bf0cb9683385aab52b65bc8e0f3a0da` and CUDA 13.3.
