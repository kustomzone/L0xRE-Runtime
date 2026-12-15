# L0xRE v0.1.8.2

[Download the release](https://github.com/seanyourhighness/L0xRE-Runtime/releases/tag/l0xre-v0.1.8.2) · [Checksums](https://github.com/seanyourhighness/L0xRE-Runtime/releases/download/l0xre-v0.1.8.2/SHA256SUMS) · [Benchmarks](BENCHMARKS.md) · [Update and rollback](../install/README.md#updates-and-rollback)

Existing v0.1.8 and v0.1.8.1 model files work with this runtime. Stop the old server before upgrading. Keep its installation and receipt until the replacement passes a local test. Point the new launcher at your existing models with `--models-dir` to reuse verified files.

## What changed

- **Faster Qwen4 decode and prefill (Free R6):** Optimized four-token routed expert verification (`L0XRE_FREE_VERIFY_GEMV=1`) packs matching expert routes in a warp and completes the ordered eight-split FP32 reduction and Hadamard output transform in registers, paired with compact MoE prefill (`L0XRE_FREE_MOE_COMPACT=1`), GPU-resident DFlash2 hidden feature injection, fast cached prompt resume, and hugepage-backed mapped host KV on Linux. Arithmetic order is preserved.
- **CUDA 13.3 prefill fix:** Disabled the CCCL >= 3.2 per-row CPU `CUB DeviceTopK` fallback in `top-k.cu` that added tens of thousands of extra kernel launches and async memsets per prefill step, restoring batched deterministic selection. On native Windows RTX 5090, 10K prefill rose from 3,335 to 7,879 tok/s on Qwen4 Low and 3,298 to 8,008 tok/s on Qwen4 Mid.
- **Embedded WebUI restored:** Built-in WebUI assets (302 pre-gzipped assets) are embedded directly into `llama-server-impl` across all six archives and enabled by default in all eight profiles. Open `http://127.0.0.1:8080/` once the server is ready, or pass `-- --no-webui` for API-only headless serving.
- **Single-slot Free runtime:** The Free build enforces one generation slot (`-np 1`) and disables continuous batching (`-np > 1` is rejected at startup) so single-user speed paths remain isolated from concurrent multi-slot deployments.

## Measured speeds

### Z840 Linux single-slot 1M (R4 → R6)

Median decode rates (tokens/s) across six measurements per workload, version and GPU on pinned four-thread Z840 trials (1M context, Qwen4 DFlash2 depth 3, seed 54). Prefill is the mean of two 10,008-token prompts per arm. All 72 benchmark token arrays and 10 sampler smoke arrays matched exactly.

| GPU | Workload | R4 | R6 (v0.1.8.2) | Gain |
| --- | --- | ---: | ---: | ---: |
| RTX 3060 Low | Story decode | 91.2 | **99.2** | +8.85% |
| RTX 3060 Low | Code decode | 133.9 | **144.8** | +8.11% |
| RTX 3060 Low | 10K prefill | 1,336 | **1,534** | +14.80% |
| RTX 4090 Mid | Story decode | 273.5 | **280.2** | +2.45% |
| RTX 4090 Mid | Code decode | 228.2 | **233.8** | +2.46% |
| RTX 4090 Mid | 10K prefill | 5,559 | **5,883** | +5.83% |

On the RTX 3060 Low, `v0.1.8.2` also retains R5's prefill improvement (1,534 vs 1,533 tok/s in R5, and up from 1,197 tok/s on v0.1.8.1).

### RTX 5090 qualification (v0.1.8.1 → v0.1.8.2)

Two-request qualification sum (238-token + ~10K-token fresh prompt, fixed output lengths, excluding startup) and 10K prefill tokens/s on the same RTX 5090:

| Platform | Model | v0.1.8.1 wall s | v0.1.8.2 wall s | Wall change | 10K prefill before → after |
| --- | --- | ---: | ---: | ---: | ---: |
| Linux WSL2 | Qwen4 Low 1M | 4.913 | **4.134** | -15.9% | 5,227 → **6,987** |
| Linux WSL2 | Qwen4 Mid 1M | 4.418 | 4.438 | +0.5% | 6,293 → **6,957** |
| Linux WSL2 | Inkling 1M | 4.437 | **4.279** | -3.6% | 4,690 → 4,590 |
| Native Windows | Qwen4 Low 1M | 6.467 | **3.813** | -41.0% | 3,335 → **7,879** |
| Native Windows | Qwen4 Mid 1M | 6.383 | **4.048** | -36.6% | 3,298 → **8,008** |
| Native Windows | Inkling 1M | 4.418 | **3.682** | -16.7% | 3,613 → **5,024** |

All six Linux WSL2 and native Windows `v0.1.8.2` profiles (`qwen4-1m`, `qwen4-mid-1m`, `inkling-1m`, `qwen4-1m --low-vram on`, `presets/low-8gb-hybrid.json`, `presets/mid-12gb-hybrid.json`) produced bit-for-bit identical token digests across Linux and Windows, passed exact prompt replay (including 91,407-token Qwen4 Low regular and reduced), read `VISION 742` on all three vision profiles, and served the embedded WebUI.

## Hardware coverage

Linux inference was exercised on RTX 3060 (`sm86`), RTX 4090 (`sm89`), and under WSL2 on RTX 5090 (`sm120`). Native Windows inference was exercised on RTX 5090 (`sm120`). Windows `sm86` and `sm89` passed archive checksum, `cuobjdump` architecture, executable startup, single-slot guard, and embedded WebUI checks; live inference on Windows RTX 30 and 40 cards remains build-verified pending user reports.
