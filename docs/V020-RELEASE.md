# L0xRE-NEXT v0.2.0 Release Notes

- **Tag:** `l0xre-v0.2.0` (**Latest**)
- **Source commit (`l0xre-next`):** `4ebd689d443ee455c9c3c15b4483333eb50bb7be`
- **Pinned `l0xre-kv` commit:** `deee2345a8c1d418c02f86ec61624189364e57db`
- **Upstream `llama.cpp` base:** `6a72ead8115d17ffe8d37bd32d49cd1135548f96`
- **Release archives:** self-contained CUDA 13.3 bundles for Linux (`.tar.zst`) and Windows (`.zip`) on `sm86` (RTX 30), `sm89` (RTX 40), and `sm120` (RTX 50)

## Cleanup onto upstream `llama.cpp` `main`

`l0xre-v0.2.0` ships the new `l0xre-next` architecture — a thin, rebaseable fork layered cleanly onto upstream `llama.cpp` (`6a72ead8115d`) instead of the legacy monolithic branch:

- **Marked hooks only:** Every edit to an upstream-owned file is marked with `L0XRE-HOOK(<topic>)` (≤ 20 added lines per hunk), keeping future upstream rebases small and predictable.
- **Ratchet-only hook-budget ledger:** Per-file upstream line counts are tracked in `l0xre/hook-budget.json` and only go down — **4,841 added lines across 77 upstream files** at `4ebd689d443e`.
- **Owned subsystems:** Runtime logic lives in L0xRE-owned directories (`src/l0xre/`, `tools/server/l0xre/`, `ggml/src/ggml-cuda/exl3/`) and the pinned clean-room `l0xre-kv` library (`deee2345`).
- **Mechanical gates (G0–G5):**
  - **G0:** `scripts/l0xre/check.sh` enforces hook markers, hook budgets, file ownership, knob registration (`KNOBS.md`), and task-card lint.
  - **G1:** Reproducible pinned CUDA build (`scripts/l0xre/build.sh`) with JSON build receipt.
  - **G2:** Unit & behavior `ctest` suite (`test-l0xre-*`, sampling, reasoning, chat, QSA, vision).
  - **G3:** Stock upstream parity + real-model greedy/image parity.
  - **G4–G5:** Multi-GPU VRAM and real-text speed qualification on RTX 3060 (`sm86`), RTX 4090 (`sm89`), and RTX 5090 (`sm120`, Linux & Windows).

## All supported models, quants, and profiles

| Model | Quant / Tier | Hugging Face repository | Pinned revision | Profiles | Download (w/ vision) |
| --- | --- | --- | --- | --- | ---: |
| Inkling 2 Mini | Low QSA v4.1 (12 GB) | [`YourHighnessLA/L0xRE-v4.1-Inkling-Mini-2-Low-QSA`](https://huggingface.co/YourHighnessLA/L0xRE-v4.1-Inkling-Mini-2-Low-QSA) | `1e60aaf3` | `inkling-1m` (default), `inkling-512k` | 11.00 GB |
| Qwen4 35B-A3B | Low v2.1 (8–12 GB) | [`YourHighnessLA/L0xRE-Qwen4-35B-A3B-Low-v2.1`](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Low-v2.1) | `4204a93a` | `qwen4-1m`, `qwen4-512k`, `qwen4-reduced-12gb`, `qwen4-8gb` | 27.27 GB |
| Qwen4 35B-A3B | Mid (12 GB hybrid / 16 GB) | [`YourHighnessLA/L0xRE-Qwen4-35B-A3B-Mid`](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Mid) | `343a2ae8` | `qwen4-mid-1m`, `qwen4-mid-512k`, `qwen4-mid-12gb` | 30.57 GB |
| Muse Glimmer 1.5 30B | Low QSA (12 GB) | [`YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Low-QSA`](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Low-QSA) | `a5b5fb81` | `glimmer-low` | 14.13 GB |
| Muse Glimmer 1.5 30B | Mid 16GB QSA (16 GB) | [`YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Mid-16GB-QSA`](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Mid-16GB-QSA) | `97ef1b8f` | `glimmer-mid` | 17.09 GB |
| Muse Glimmer 1.5 30B | SweetSpot QSA (24 GB+) | [`YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-SweetSpot-QSA`](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-SweetSpot-QSA) | `45f813bf` | manual / 24 GB+ | 19.69 GB |
| Qwen3.8 27B | Low QSA (12 GB) | [`YourHighnessLA/L0xRE-Qwen3.8-27B-Low-QSA`](https://huggingface.co/YourHighnessLA/L0xRE-Qwen3.8-27B-Low-QSA) | `bbdf868e` | `qwen38-low` | 13.33 GB |
| Qwen3.8 27B | Mid QSA (16 GB) | [`YourHighnessLA/L0xRE-Qwen3.8-27B-Mid-QSA`](https://huggingface.co/YourHighnessLA/L0xRE-Qwen3.8-27B-Mid-QSA) | `43657451` | `qwen38-mid` | 17.32 GB |

All 13 shipped launcher profiles enable on-demand vision (`L0XRE_VISION_ONDEMAND=1`, `L0XRE_VISION_RECLAIM_COMPUTE=1`), embedded WebUI at `http://127.0.0.1:8080/`, and DFlash2 speculative decoding. Compatibility with `v0.1.8.2` saved settings (`inkling-512k`, `qwen4-512k`, `qwen4-mid-512k`, `presets/`, `qwen` alias, `low_vram`, `attention_kv`, `stable_prefill`) is verified (**22/22** Linux + Windows launcher checks).

## Key fixes in v0.2.0

- **Qwen3.8 vision block selection (`T325`):** Enabled `indexer_kpool_by_order = true` for `LLM_ARCH_ESCHA` and moved order-mode `visible_pools`, `fill_window`, and `boost_recent_blocks` (keyed by cell rank `k_idxs` rather than `pos`) into `src/l0xre/qsa-interval.h`. Short-prompt `smoke.png` matches full dense (`-c 2048`) bit-identically (`3db0f416b88a24a8`) on Linux and Windows; 3,353-token image prompt reads `"VISION 742"` and all shapes accurately.
- **Safe on-demand vision pre-flight check & CPU fallback (`T328`):** Measures projector weight bytes on CPU (`use_gpu=false, warmup=false`) so tight cards never OOM during model load, then after `vision_release_compute()` checks `ggml_backend_dev_memory()` against `weights + 512 MiB` headroom before loading `mmproj` on GPU. Falls back cleanly to CPU encoding on insufficient VRAM, init/encode failure, or exception (always calling `gpu.reset()` before fallback or compute restore).
- **16 GB & 12 GB display headroom tuning:**
  - `glimmer-mid` (`L0XRE_DFLASH_LEAN=1`, `HOT=512`, `STAGE=2048`): **14,810 MiB** after 8.3K prefill on RTX 4090 (**1,574 MiB** display headroom; CPU fallback on 16 GB keeps vision peak at `~14,810 MiB`), **+1.2% decode**, **−0.03% 8.3K prefill**.
  - `qwen38-mid` (`HOT=64`, `STAGE=2048`, `-b/-ub 1024`): **15,544 MiB** peak WITH GPU vision on RTX 4090 (**840 MiB** headroom), **−1.6% decode**, **−0.6% 8.3K prefill**.
  - `qwen4-mid-1m` / `qwen4-mid-512k`: **14,470–14,830 MiB** (**1,554–1,914 MiB** headroom).
- **Native Windows `sm120` parity (`T301`):** Fixed MSVC reference-capture template mangling on `rms_norm_mul_rope` in `rope.cu`, restoring default PDL with **12/12 bit-exact text parity** and **100% bit-exact image-turn parity** vs Linux WSL2 `sm120a`.
- **Qwen3.8 dense 90K prefill fix (`T308`):** Coalesced `uint4` `stage_qsa_pages` (`L0XRE_QSA_PREFILL_GROUPS=1`) + `L0XRE_KV_STAGE_SPLIT`: RTX 5090 `2,638.8 → 3,809.4 t/s` (**+44.4%**), RTX 3060 `720.0 → 810.8 t/s` (−5.5% vs R7), RTX 4090 `1,631.8 → 2,738.3 t/s` (−10.2% vs R7, 10K +14.7%).

## Vision & VRAM headroom matrix (`smoke.png`, `text -> image -> text -> image`)

| Tier / GPU | Profile | Peak MiB | Display Headroom | Vision Mode | Result |
| --- | --- | ---: | ---: | --- | --- |
| 8 GB budget (3060) | `qwen4-8gb` | 6,065 | 1,327 MiB (vs 7,392) | GPU on-demand | PASS |
| 12 GB (RTX 3060) | `qwen4-reduced-12gb` | 10,153 | 2,135 MiB | GPU on-demand | PASS |
| 12 GB (RTX 3060) | `qwen4-mid-12gb` | 10,367 | 1,921 MiB | GPU on-demand | PASS |
| 12 GB (RTX 3060) | `inkling-512k` | 10,325 | 1,963 MiB | GPU on-demand | PASS |
| 12 GB (RTX 3060) | `inkling-1m` | 10,601 | 1,687 MiB | GPU on-demand | PASS |
| 12 GB (RTX 3060) | `qwen4-512k` | 10,797 | 1,491 MiB | GPU on-demand | PASS |
| 12 GB (RTX 3060) | `qwen4-1m` | 10,965 | 1,323 MiB | GPU on-demand | PASS |
| 12 GB (RTX 3060) | `qwen38-low` | 11,295 | 993 MiB | GPU on-demand (`1.56–1.58s`) | PASS |
| 12 GB (RTX 3060) | `glimmer-low` | 11,323 | 965 MiB | CPU fallback (`~16s`) | PASS |
| 16 GB (RTX 4090) | `qwen4-mid-512k` | 14,470 | 1,914 MiB | GPU on-demand | PASS |
| 16 GB (RTX 4090) | `qwen4-mid-1m` | 14,614 | 1,770 MiB | GPU on-demand | PASS |
| 16 GB (RTX 4090) | `glimmer-mid` | 14,810 (8.3K pf) | 1,574 MiB | CPU fallback on 16 GB / GPU on 24 GB+ | PASS |
| 16 GB (RTX 4090) | `qwen38-mid` | 15,544 (8.3K pf) | 840 MiB | GPU on-demand | PASS |
| Windows `sm120` (5090) | `qwen38-mid` | 15,626 | — | GPU on-demand (`3db0f416b88a24a8`, bit-exact) | PASS |
| Windows `sm120` (5090) | `glimmer-mid` | 16,158 | — | GPU on-demand (`c19a013137ddee07`, bit-exact) | PASS |

## Measured speeds (real-text `bench.sh` PP + 16-seed decode)

| GPU | Profile | 16-seed (essay / code) | 10K / 90K PP (t/s) | Peak MiB |
|---|---|---:|---:|---:|
| RTX 5090 (Linux `sm120`) | `qwen4-mid-1m` (`SHORT_CKPT=3`) | 205.3 / 286.0 | 6,868 / 7,059 | 15,044 |
| RTX 5090 (Linux `sm120`) | `glimmer-mid` | 157.5 / 192.4 | 3,215 / 3,515 | 15,497 |
| RTX 5090 (Linux `sm120`) | `qwen38-mid` (`T308`) | 134.9 / 231.5* | — / **3,809.4** | 15,990 |
| RTX 3060 (212 W) | `qwen4-1m` (`p3 s3`) | 105.8 / 150.9 | 2,156.3 / 1,851.6 | 11,189 |
| RTX 3060 (212 W) | `qwen4-8gb` (`p2`) | 86.0 / 110.3 | 1,775 / 1,609 | 6,183 |
| RTX 3060 (212 W) | `qwen4-mid-12gb` (`p3 s3`) | 96.5 / 133.7 | 1,919.9 / 1,723.7 | 10,527 |
| RTX 3060 (212 W) | `qwen4-reduced-12gb` (`p1`) | 107.5 / 146.9 | 2,041 / 1,769 | 10,373 |
| RTX 3060 (212 W) | `inkling-1m` (`p2`) | 60.03 / 86.81 | 932.4 / 820 | 10,713 |
| RTX 3060 (212 W) | `glimmer-low` (`p2`) | 52.01 / 62.82 | 803 / 920 | 11,397 |
| RTX 3060 (212 W) | `qwen38-low` (`T308`, `HOT=64`) | 48.41 / 89.67** | 854.3 / 810.8 | 11,395 |
| RTX 4090 (300 W) | `qwen38-mid` (`T308`, `HOT=256`) | 102.32 / 183.63** | 2,760.3 / 2,738.3 | 15,856 |

- **Glimmer 1.5 Low vs IST GSQ-RCO (RTX 3060, 212 W):** L0xRE Glimmer Low (`9.46 GB`) achieved Wiki KLD **`0.0911`** / Top-1 **`89.05%`**, **`217/225`** on 3×75 tasks, and **`52.0/62.8 t/s`** — beating both IST `IQ2_S` (KLD `0.1661`, `212/225`) and IST `IQ3_XXS` (KLD `0.1274`, `216/225`, `24.0 t/s` nodraft; draft OOMed at `11,791 MiB`).
- **Validation notes:** Single fixed-seed `bench.sh` (seed 17) shows Qwen4 Low 3–5% slower than R7 and Inkling code ~10% slower, while 16-seed Qwen4 Low is +8.3%/+1.8% faster and Inkling is +0.4%/−1.5% (+12.9% 90K PP, −358 MiB peak VRAM). `glimmer-mid` and `qwen38-mid` 90K real-text PP were not re-run after the 16 GB headroom retune (8.3K PP matched within −0.03% / −0.6%). Windows `sm86` and `sm89` passed roundtrip checksums, `cuobjdump.exe` (`194` cubins each), and `objdump -p` DLL closure (not GPU-tested).

## SHA-256 Checksums

| File | Size (bytes) | SHA-256 |
|---|---:|---|
| `L0xRE-v0.2.0-linux-sm120.tar.zst` | 471,258,485 | `5676c9fab1d1c50d6c531ed831c84f4f3f951e3986800658f553bea4937f18db` |
| `L0xRE-v0.2.0-linux-sm89.tar.zst` | 467,300,340 | `e0c7c0ccba52a2816995b8b2ed21334b86b19655345b411270a4fb417e40818e` |
| `L0xRE-v0.2.0-linux-sm86.tar.zst` | 467,575,487 | `b86ad5a861fae7248d90b154ce09aedc03a9b959dbcc4af4e37fc0696ba2c1be` |
| `L0xRE-v0.2.0-windows-sm120.zip` | 473,372,424 | `2473c4cfd34ccb3351afcff8fe314694c1f9ed00c237f257b03e0abb97cd157b` |
| `L0xRE-v0.2.0-windows-sm89.zip` | 435,671,042 | `414fcd7c3ad48fe9000f0fd01db286b1420270039e88be4d3e07678d035f6ccb` |
| `L0xRE-v0.2.0-windows-sm86.zip` | 435,460,601 | `7d0c3ab3a1ce53abe8de22efe7232958589eeee8f5430845e64ef4ac3b847c5e` |
| `release-manifest-v0.2.0.json` | — | `8170eca7d687be94f760fa30a44c2a31ed5ced22d7813b1c3679265e80da52b6` |
