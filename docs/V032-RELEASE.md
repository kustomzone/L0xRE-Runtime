# L0xRE-NEXT v0.3.2 release notes

[Download](https://github.com/seanyourhighness/L0xRE-Runtime/releases/tag/l0xre-v0.3.2) · [v0.3.1 release notes](V031-RELEASE.md) · [Installer](../install/README.md) · [Legacy quants](LEGACY-QUANTS.md)

**Qwen4-35B-A3B V4 ragged MoE hybrid CPU-offload beating legacy uniform-K parity (`8 GB` and `12 GB`), restored and uploaded Qwen4-35B-A3B V4-High (`16 GB` hybrid & `24 GB+` all-GPU), Muse Glimmer 1.5 30B V3 (`Low`, `Mid`, `High` — `PAIR1-W18`/`W16` `1/8`-bpw STQ `escha_version=2`), and `escha_pair1_dense_quad_wide_kernel` (`n_rows=9..16`, `0` spills across `sm_86`/`sm_89`/`sm_120a`).**

### New: Qwen4-35B-A3B V4 hybrid offload & V4-High (`17` profiles)

`llama_moe_cache_ragged_layout(...)` in `src/l0xre/moe-experts.h` adds ragged MoE device-cache slab layout support (collapsing safely to 1-slab before allocation if any slab `< 64`, last `< 96`), unlocking CPU-expert offload for Qwen4 V4 checkpoints and moving `qwen4-8gb`, `qwen4-reduced-12gb`, and `qwen4-mid-12gb` onto V4.

- **New HF repo:** `YourHighnessLA/L0xRE-Qwen4-35B-A3B-High` @ `0448c0ef245c0c6c5bf7db57858d0702b5b19090`
  - `L0xRE-Qwen4-35B-A3B-V4-High-00001-of-00002.gguf`: `17,326,292,000` B (`0ef9c09ab76aa4cf942eb65a4d54d751fa1aa5f50b0026627f5cd7a2f98f4335`)
  - Shared host-mapped `Q8_0` Engram shard `00002-of-00002.gguf`: `21,760,487,616` B (`ac01d34247616a01ccf3c513686664f4b99faf5ecef41813fc38946bd83f7f11`)
  - `gpu_body_head`: `15.17881 GiB` · WT2 PPL `7.34348` (`|Δ| = 0.00813`, Top-1 `56.75%`) · `36/36` anti-loop (`0` loops)
- **Measured hybrid parity & V4-High results:**
  - **`qwen4-mid-12gb` (`V4-Mid`, RTX 3060 `sm_86`, `2880 MiB` cache, `s24`, `11,469 MiB`):** essay `102.5 t/s` (`+1.6%` vs legacy uniform-K `Mid`), prime `1,498.7 t/s` (`+9.8%`), `--fanout 4` wave 1 `114.7` (`+21.2%`), wave 2 `145.4 agg t/s` (`+13.9%`, `3.253 s`).
  - **`qwen4-8gb` (`V4-Low`, RTX 3060 `sm_86`, `2048 MiB` cache, `s32`, `7,349 MiB`):** essay `98.5 t/s` (`+32.9%` vs legacy `Low-v2.1`), prime `1,417.3 t/s` (`+9.5%`), `--fanout 4` wave 1 `95.1` (`+17.0%`), wave 2 `116.5 agg t/s` (`+7.0%`).
  - **`qwen4-reduced-12gb` (`V4-Low`, RTX 3060 `sm_86`, `-c 1048576`, `512 MiB` cache, `s6`, `11,079 MiB`):** code `158.7 t/s`, prime `1,865.4 t/s`, `--fanout 4` wave 2 `147.3 agg t/s` (`3.129 s`).
  - **`qwen4-high-16gb` (`V4-High`, RTX 4090 `sm_89`, `2560 MiB` cache, `s18`, `13,664 MiB` peak):** essay `151.8 / 186.3 t/s`, code `179.7 / 210.3 t/s`, prime `2,369.2 t/s`, `--fanout 4` wave 1 `185.2`, wave 2 `210.5 agg t/s` (`2.262 s`), vision smoke `red`.
  - **`qwen4-high-1m` (all-GPU, RTX 4090):** `17,796 MiB` loaded (`> 6.3 GiB` free).
- **Multi-user isolation (`leak.py --share`):** `qwen4-mid-12gb` (`V4-Mid`) and `qwen4-high-16gb` (`V4-High`) both passed bit-identically (`max diff 0`, `96/96` top-1, `0/13,824` draft score diffs).

### New: Muse Glimmer 1.5 30B V3 (`Low`, `Mid`, `High`)

All three tiers upgrade to `PAIR1-W18`/`W16` `1/8`-bpw STQ encoding (`escha_version=2`). Legacy V1 and V2 checkpoints remain preserved in the same HuggingFace repositories.

| Profile & HF Pin | GPU Body+Head | Stage-5 WT2 KLD (vs V2) | Stage-5 Mixed KLD (vs V2) | C++ `32×2048` WT2 PPL (`\|Δ\|`) | 36-Run Anti-Loop | 17K QSA Needle & Vision |
| --- | ---: | ---: | ---: | --- | --- | --- |
| `glimmer-low` (`V3-Low-QSA`, `24a1baed`) | `8.9886 GiB` | **`0.04771`** (`-14.4%`) | **`0.03042`** (`-27.0%`) | **`8.5490`** (`0.0120`) | **36/36** raw (`0` loops) | PASS (`17,243` tok) · Vision PASS |
| `glimmer-mid` (`V3-Mid-QSA`, `6a6e3d26`) | `12.8887 GiB` | **`0.00987`** (`-9.4%`) | `0.00842` (vs `0.00781`) | **`8.3834`** (`0.0092`) | **36/36** raw (`0` loops) | PASS (`AMBER-7392-KILO`, `17,472` tok) · Vision `red` |
| `glimmer-high` (`V3-High-QSA`, `beecc23e`) | `16.0799 GiB` | **`0.00481`** (`-23.1%`) | **`0.00396`** (`-28.3%`) | **`8.3077`** (`0.0150`) | **36/36** `--chat --jinja` (`0` loops)* | PASS (`AMBER-7392-KILO`, `17,328` tok) · Vision `red` |

\* *Anti-loop note for `glimmer-high`:* In bare non-chat `-no-cnv` mode, `1/36` runs (`json_schema`, `cons`, `seed=777`) continued the instruction prompt text without emitting a chat turn header. In proper `--chat --jinja` mode (`loop_gate_v3_high.json`), all `36/36` runs passed cleanly with `0` loops.

**Matched V3 vs V2 speed & VRAM (`v0.3.2`):**
- **`glimmer-low`:**
  - RTX 3060 (`HOT_BLOCKS=512`, `b=1024`, `CH=32`): `code=67.1` vs `74.7 t/s`, `prime=1,023.9` vs `1,035.6 t/s` (`-1.1%`), `--fanout 4` `84.6` vs `97.0 agg t/s`, peak VRAM `11,443` vs `11,231 MiB` (`10,931 MiB` at base `b=512`).
  - RTX 4090 (`CH=0`): `essay pp=287.5` vs `251.0` (`+14.5%`), `tg=122.3` vs `134.8`; `code pp=202.8` vs `189.4` (`+7.1%`), `tg=237.9` vs `297.6`; `long pp=4,168.8` vs `4,193.2` (`-0.6%`); VRAM `13,402` vs `13,214 MiB`.
  - `leak.py --share`: PASS (`max diff 0`, `96/96` top-1, `0/39,936` draft score diffs).
- **`glimmer-mid` (RTX 4090, `-b 4096 -ub 2048`, `CH=0`):** `essay pp=316.2` vs `265.7` (`+19.0%`), `tg=114.4` vs `120.0` (`-4.7%`); `code pp=331.2` vs `258.5` (`+28.1%`), `tg=130.8` vs `136.9` (`-4.5%`); `long` (`20,208` tok) `pp=4,200.4` vs `4,255.8` (`-1.3%`); idle VRAM `16,752` vs `16,782 MiB` (16 GB tier default profile: `15,640 MiB` idle, `15,924 MiB` at 17K).
- **`glimmer-high` (RTX 4090, `-b 4096 -ub 2048`, `CH=0`):** `essay pp=285.6` vs `260.3` (`+9.7%`), `tg=85.7` vs `98.7`; `code pp=296.7` vs `261.1` (`+13.6%`), `tg=101.2` vs `116.9`; `long` (`17,328` tok) `pp=3,800.6` vs `3,788.9` (`+0.3%`); idle VRAM `20,020` vs `20,060 MiB` (`20,842 MiB` at 17K).

### Runtime & kernel upgrades (`c0e85fbe808f`, `4,418 / 4,484` upstream hook lines)

- **Ragged MoE device cache (`src/l0xre/moe-experts.h`, `moe-device-cache.cuh`, `l0xre-moe-prefetch.cuh`, `l0xre-moe-cache-ops.cu`):** Enables hybrid CPU-expert offload on Qwen4 V4 ragged models; Linux-only proc-address guards (`#if defined(__linux__)`) keep native Windows `ggml-cuda.dll` linking cleanly.
- **PAIR1 dense kernels (`escha-pair1-common.cuh`, `escha-pair1.cu`):** Added `escha_pair1_dense_quad_kernel<0..5>` (`n_rows=2..8`) and `escha_pair1_dense_quad_wide_kernel<0..5>` (`n_rows=9..16`), `bfe.u32` decode, SM-scaled split-K (`escha_pair1_quad_pick_splits`), and `L0XRE_ESCHA_PAIR1_CHUNK_MB` chunking with `row_step = n_rows`.
- **Launcher & config governance:** Expanded from 14 to **17 profiles** (added `qwen4-high-16gb`, `qwen4-high-1m`, `qwen4-high-512k`, moved hybrid profiles to V4, pinned all 3 Glimmer V3 checkpoints, eliminated all `/resolve/main/` URLs in `assets.json`, aligned Qwen3.8 HF pins to newer model-card commits `26b8c450` / `88598140` with identical LFS OIDs). Added `L0XRE_ESCHA_PAIR1_QUAD`, `L0XRE_ESCHA_PAIR1_CHUNK_MB`, `L0XRE_MOE_SLABS`, and `L0XRE_MOE_SLAB_BIAS` to `l0xre/KNOBS.md`.
- **Untouched profile smokes (RTX 4090):** `inkling-1m` (`89.2 t/s`, `10,916 MiB`), `qwen38-low` (`88.7 t/s`, `11,636 MiB`), `qwen38-mid` (`100.9 t/s`, `15,436 MiB`) — all PASS (`801`).

### Verification scope

- **G0 (governance & configs):** `check.sh` PASS (`4,418 / 4,484` hook lines), `audit_profiles.py --check-launch` (`17` profiles, `0` errors), `test_launcher.py` + `test_governance.py` (`24/24` OK).
- **G1 (build, PTXAS, cubins):** Direct `nvcc -Xptxas=-v` on `escha-pair1.cu`: `58` kernels × 3 arches (`sm_86`, `sm_89`, `sm_120a`), **`0` spills / stack frames** (max regs `96 / 96 / 116`). All 6 archives contain **`204` cubins**, `17` profiles, and embedded WebUI. Isolated Linux `llama-server --version` PASS (`sm86`, `sm89`, `sm120`); native Windows `sm120` `llama-server.exe --version` PASS; `verify_archives.py --extract-check` **`0` errors**.
- **G2 (unit tests, Linux RTX 4090):** `test-l0xre-escha-pair1` (default & `L0XRE_ESCHA_PAIR1_I8=1`, `rel_l2=3.160e-07 / 2.379e-07`), `test-l0xre-escha-ragged`, `test-l0xre-escha-halfbit` — all PASS.
- **Live GPU vs build-only scope:** Linux `sm86` (RTX 3060) and Linux `sm89` (RTX 4090) were qualified live across Qwen4 V4 hybrid/High and Glimmer V3 Low/Mid/High. Linux `sm120` and Windows `sm86`/`sm89`/`sm120` are build-, cubin-, checksum-, and `--version`-verified (Windows `sm120` `--version`).

### SHA-256 checksums

| File | Size (bytes) | SHA-256 |
|---|---:|---|
| `L0xRE-v0.3.2-linux-sm86.tar.zst` | 431,359,321 | `29d5b5469770adb00e70b29b7fbb7a8fc1e7b2c8ed8acd4a86fb4d45a4905692` |
| `L0xRE-v0.3.2-linux-sm89.tar.zst` | 431,458,566 | `4d6a8bf361954a5feb8fb276f421fc51882070e9e17073de2f3abf2ad8c1fbc6` |
| `L0xRE-v0.3.2-linux-sm120.tar.zst` | 469,860,491 | `8447c2ee931d9d0b2db14a405b3d442945db7bec9cbf6578ea07b37ebf0e3a25` |
| `L0xRE-v0.3.2-windows-sm86.zip` | 432,827,071 | `0ecd6fab228cefbbf463caa24eee21f905ad520cb3dfa372dd6ec48d9436e77c` |
| `L0xRE-v0.3.2-windows-sm89.zip` | 434,050,467 | `5f4a73d55d5fd4d0a6ce1bc40d142d5cba1fce0fd4f6237a74fdf1fc8bd4d296` |
| `L0xRE-v0.3.2-windows-sm120.zip` | 471,406,378 | `2db5f2799498bf8ad5cbcc263290d4da6455b9b692fd07f9949ce9be6ae46af1` |
| `release-manifest-v0.3.2.json` | — | `47434b45ad3f19221980d14b2dee03777529c3d2278aca5cbef14e9c3f7c8418` |

Built from `c0e85fbe808f6f18e9464cfdf246d27914322c37` with the clean-room `l0xre-kv` library at `9c7591c31bf0cb9683385aab52b65bc8e0f3a0da` and CUDA 13.3.
