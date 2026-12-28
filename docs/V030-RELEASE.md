# L0xRE-NEXT v0.3.0 release notes

[Download](https://github.com/seanyourhighness/L0xRE-Runtime/releases/tag/l0xre-v0.3.0) · [v0.2.3 release notes](V023-RELEASE.md) · [Installer](../install/README.md)

**Muse Glimmer 1.5 30B V2 quants, fan-out & multi-user serving by default on 24 GB+ GPUs, fractional half-bit + INT8-folded ESCHA kernels, a three-tier correctness audit sweep, and experimental host-backed sparse KV for ordinary GGUFs.**

> **Qwen4 note:** Updated Qwen4 V3/V4 quants are intentionally held back for a follow-up release. Existing Qwen4 Low v2.1 and Qwen4 Mid profiles remain unchanged in `assets.json` and `install/catalog.json`, and gain all runtime concurrency, speed, and stability improvements in v0.3.0.

### New: Muse Glimmer 1.5 30B V2 (`glimmer-low`, `glimmer-mid`, `glimmer-high`)

Three new V2 QSA checkpoints built with fractional half-bit ESCHA + INT8 fold (`L0XRE_ESCHA_HALF_FAST=1`, `L0XRE_ESCHA_INT8_FOLD=1`), cutting quantization KLD by ~2x versus V1 while preserving V1 GGUFs in the same HuggingFace repos so `v0.2.0`–`v0.2.3` installs keep working:

| Profile | HF Repo & V2 File | Size | Stage-5 WT2 KLD / Top-1 | Club 3090 N/150 (`low` / `xhigh`) | Notes |
| --- | --- | ---: | --- | --- | --- |
| `glimmer-low` | `L0xRE-Muse-Glimmer-1.5-30B-V2-Low-QSA.gguf` (`Low-QSA`) | 10.75 GB (`8.98 GiB` GPU) | `0.0557` / `90.89%` (V1: `0.0911`) | **`134/150`** / **`133/150`** (p@3 `138`) | `-19.1%` scored tokens vs V1 Low `xhigh`; `150–164 t/s` on RTX 4090; 100% ESCHA trunk |
| `glimmer-mid` | `L0xRE-Muse-Glimmer-1.5-30B-V2-Mid-QSA.gguf` (`Mid-16GB-QSA`) | 14.97 GB (`12.92 GiB` GPU) | `0.0109` / `95.93%` (V1: `0.0224`) | **`132/150`** / **`128/150`** (p@3 `136`) | `199.1 t/s` on RTX 5090; 100% ESCHA trunk |
| `glimmer-high` *(new)* | `L0xRE-Muse-Glimmer-1.5-30B-V2-High-QSA.gguf` (`SweetSpot-QSA`) | 18.41 GB (`16.12 GiB` GPU) | `0.0063` / `96.64%` (V1: `0.0098`) | **`132/150`** / **`127/150`** (p@3 `135`) | 24 GB+ GPUs; `131.5 t/s` on RTX 5090; alias `glimmer-sweetspot` |

- All three V2 tiers passed the 36-run multi-seed anti-loop gate (`0` loops) and share the existing `v0.2.2+` DFlash2 draft (`dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K-v2.gguf`, `draft-head-Muse-Glimmer-1.5-30B.gguf`) and INT4 vision projector (`mmproj-Muse-Glimmer-1.5-30B-INT4.gguf`), now also mirrored into `SweetSpot-QSA` so `glimmer-high` is self-contained.

### New: Fan-out & multi-user serving by default (`--fanout N`, `--serve N`, `--preset`)

On 24 GB+ GPUs (RTX 4090 / RTX 5090), `launch.py` now starts a **16-slot fanout-compatible server by default** (`L0XRE_SERVER_FANOUT=1`, `L0XRE_SERVER_HOST_SHARE=1`, `L0XRE_TREE_SOLO_ONLY=1`):

- **1 active user:** keeps full single-user peak speed — speculative tree verification (`--spec-draft-best-tree`) stays active whenever only one slot is decoding (`L0XRE_TREE_SOLO_ONLY=1`), switching smoothly to linear chain drafting when 2+ slots are active.
- **Orchestrator + parallel helpers (`--fanout N`):** child requests sharing a common prefix borrow the orchestrator's KV pages instead of re-prefilling them. Put shared material (system prompt, tools, files) first and each child's task last.
- **High-concurrency serving (`--serve N --preset max-throughput|low-latency`):** scales Qwen4 profiles up to 50 concurrent slots on 24 GB+ cards (`--preset auto` selects `low-latency` for `N <= 24` and `max-throughput` above `24`), with automatic host-RAM guards for PLE reads.
- **12 GB & 8 GB GPUs:** tight 12 GB cards automatically fall back to `-np 1` by default, or use `--fanout 4` on `glimmer-low`, `inkling-1m`, `qwen4-reduced-12gb`, `qwen4-mid-12gb`, and `qwen4-8gb`. Pass `--single-user` (or `--serve 0`) anywhere to force legacy single-slot mode.

Measured fan-out speedup (RTX 4090 at 300 W, 20,000 shared tokens, 200 tokens/answer):
- `glimmer-low` (8 children): `100.6 s` (v0.2.3) → **`7.0 s`**
- `qwen4-mid-1m` (8 children): `49.4 s` (v0.2.3) → **`6.5 s`**
- `qwen38-low` (4 children): `208 s` (v0.2.3) → **`7.7 s`**
- RTX 3060 12 GB (4 children, all `< 11,350 MiB`): `glimmer-low` **`11.4 s`**, `qwen4-reduced-12gb` **`8.5 s`**, `inkling-1m` **`16.4 s`**.

### Kernel & runtime improvements

- **Half-bit ESCHA routed MoE walk & INT8-folded kernels:** Parameterized `escha_route_walk<K2X>` across `K=1.5/2.5/3.5` with `0` PTXAS register spills across `sm_86`/`sm_89`/`sm_120a`, plus `L0XRE_ESCHA_HALF_FAST=1` and `L0XRE_ESCHA_INT8_FOLD=1` enabled across Glimmer V2 and Qwen4 profiles.
- **Three-tier correctness & stability audit fixes:**
  - Fixed a server abort when KV cache pressure paused/resumed a slot while another slot was decoding with a draft tree.
  - Evict idle slots to reclaim KV space before returning HTTP 500 on cache pressure.
  - Fixed missing logprobs on greedy requests under `--backend-sampling`.
  - Fixed negative-sign `NaN` survival in the GPU top-k verifier.
  - Fixed WSL2 1M-context startup stalls (`L0XRE_KV_THP` automatically disables `cudaHostRegister` THP registration under `/usr/lib/wsl` while keeping THP enabled on native Linux).
  - Fixed multi-slot page-cache isolation and Qwen4/Qwen3.8 shared-page overwrites.
- **Experimental universal host + sparse KV (`L0XRE_KV_HOST=1`, `L0XRE_KV_SPARSE=1`):** Opt-in host-backed paged KV and sparse page selection (`> 65K` tokens) for ordinary GGUFs (Llama, Qwen2/3/3.5, Gemma 3/4 26B, GLM 4 / 4.7 Flash, gpt-oss, Phi 4 mini, SmolLM3, Granite 3.3, OLMo 2; text-only, `q4_0` or `bf16` cache).

### Choose your download

Use `.zip` for native Windows or `.tar.zst` for Linux and WSL2. Choose **SM86** for RTX 30, **SM89** for RTX 40, and **SM120** for RTX 50. Every archive bundles CUDA 13.3 and compiler runtime libraries — no separate CUDA Toolkit is required. Verify downloads with `SHA256SUMS`.

### Verification scope & known limits

- **All 6 packed archives (`linux-{sm86,sm89,sm120}.tar.zst`, `windows-{sm86,sm89,sm120}.zip`):** Extracted, `SHA256SUMS`-verified, manifest-checked (`14` profiles), and cubin-verified (`203` cubins each for `sm_86`, `sm_89`, `sm_120a` with CUDA 13.3 and embedded WebUI).
- **Standalone binary & launcher checks:** Linux `sm120` `bin/llama-server --version` verified using only bundled `bin:vendor`, Windows `sm120` `bin/llama-server.exe --version` verified natively, and `launch.py` verified all Glimmer V2 SHA-256 digests and `--print-command` outputs (`24/24` launcher & governance unit tests passing; `check.sh: PASS`).
- **GPU runtime qualification:** The Linux CUDA/C++ runtime at `72c916e` is identical to `6dae074` (only launcher JSONs and an `#if defined(_MSC_VER)` pause intrinsic were added after `6dae074`), which passed full Club 3090 N/150 runs on RTX 5090 (`glimmer-mid` and `glimmer-high` V2) and `d6ad2e4` passed full RTX 4090 / RTX 3060 qualification on `glimmer-low` V2. Live GPU smoke tests directly on the newly packed `v0.3.0` archives were deferred while the local RTX 5090 runs a separate Qwen4 V4 quantization job, so the installer catalog marks the `v0.3.0` archives `build-verified` with full provenance.

### SHA-256 checksums

| File | Size (bytes) | SHA-256 |
|---|---:|---|
| `L0xRE-v0.3.0-linux-sm120.tar.zst` | 468,596,805 | `a46ab31a62950b19ef693d6116c3872ad383af8e7c46d6f71ddef2cf5188b8b7` |
| `L0xRE-v0.3.0-linux-sm89.tar.zst` | 464,234,085 | `2ba419e43cbc5d5a436e29e94b7935d669b115a8b996e3d9f6c202e7fd8718ea` |
| `L0xRE-v0.3.0-linux-sm86.tar.zst` | 465,336,346 | `f89cbd2f960b740331f838b2a56726e06806cc56a4cd00f6c811d248f2101ac7` |
| `L0xRE-v0.3.0-windows-sm120.zip` | 469,782,962 | `9282b7ba20d0a5ae4c731d45d55d39236c6ad0cecdbe23bac419fffad855f6bb` |
| `L0xRE-v0.3.0-windows-sm89.zip` | 433,000,808 | `f5cdb5c100e0f28fc9dc06e47532fba6fd84d930828cd4dc6d2739e5051a3c9d` |
| `L0xRE-v0.3.0-windows-sm86.zip` | 431,777,701 | `0d7e5ff9a7f08deb7a47b3d0530a9fec2141dab11ba5b77643dfbd806ab01a58` |

Built from `72c916e87def` with the clean-room `l0xre-kv` library at `9c7591c31bf0` and CUDA 13.3.
