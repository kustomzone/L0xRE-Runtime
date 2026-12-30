# L0xRE-NEXT v0.3.4 release notes

[Download](https://github.com/seanyourhighness/L0xRE-Runtime/releases/tag/l0xre-v0.3.4) · [v0.3.3 release notes](V033-RELEASE.md) · [Installer](../install/README.md) · [Legacy quants](LEGACY-QUANTS.md) · [`/fanout` v2 skill](../skills/fanout/SKILL.md)

**Multi-slot concurrency and shared-prefix fan-out hardening, `~11 GB` desktop headroom across 12 GB profiles (including the smaller `dflash-Muse-Glimmer-1.5-30B-Q2K-FFN-v2.gguf` draft for `glimmer-low`, `-523 MB` VRAM & download), Windows MoE device cache + cubin-only `sm_120a` (`-34 MB` archive), tuned RTX 4090 `HOT=8192` & RTX 3060 `glimmer-low --fanout 4` `T423–T434` + `HOT=1024` profiles, and the upgraded `/fanout` v2 orchestrator skill.**

### 1. Multi-slot concurrency, isolation & fan-out hardening (`27a0ba7..b287951`)

- **Shared-prefix fan-out & QSA isolation:** Deduplicated shared-prefix pools, skipped redundant `seq_cp` repooling, unlocked `identity_layout`, fixed fan-out slot hopping and stale draft reuse, capped unified `kpool` reserve, and kept vision restore non-fatal (`27a0ba7`, `1a82ae1`, `d21cd5b`).
- **Concurrency state & adapter guards:** Hardened `batch_greedy` reuse isolation, Glimmer QSA index/ring fixes, concurrency state handling, non-thinking backend sampling, and skipped futile vision reclaim (`8c46f37`, `733df0f`).
- **Launcher & Windows portability:** Added Windows `GlobalMemoryStatusEx` detection, fail-safe `L0XRE_QWEN4_PLE_READ` fallback, `--fanout 0` / `--no-fanout`, alignment across 7 profiles, Windows MoE device cache, cubin-only `sm_120a` (`0` PTX blobs across all 6 archives, shrinking `linux-sm120` by `39 MB` and `windows-sm120` by `34 MB`), and MSVC macro portability (`c65d00b`, `57c3e6d`, `b287951`).

### 2. `~11 GB` desktop headroom across 12 GB profiles & `glimmer-low` `Q2K-FFN-v2` draft (`16c8ce4`)

- **New pinned `glimmer-low` draft:** `dflash-Muse-Glimmer-1.5-30B-Q2K-FFN-v2.gguf` (`1,257,517,472` B, `55c02700cd621abe5955283f90a4aabebe49038967910ec722518dc0e34a5380`, `YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Low-QSA` @ `c3a3d58b35a69c7ecafa754ef45fd5655021e5f0`), reducing `glimmer-low` download size from `14.26 GB` to **`13.74 GB`** (`-523 MB` VRAM & download). `dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K-v2.gguf` remains pinned and active for `glimmer-mid` and `glimmer-high`.
- **Chunked compact SwiGLU & 12 GB desktop reserve:** Tuned `glimmer-low`, `inkling-1m`, `inkling-512k`, `qwen38-low`, `qwen4-1m`, `qwen4-512k`, `qwen4-mid-12gb`, and `qwen4-reduced-12gb` to keep `~11 GB` peak footprint on 12 GB cards with desktop display headroom.

### 3. Tuned RTX 4090 & RTX 3060 fan-out profiles (`b5cbec4`)

- **`qwen4-mid-1m` (`sm89` / `sm120` `serve.memory`):** Raised `page_cache.per_slot` from `128` to **`1024`** (`min: 2048`, `max: 8192`, `kib_per_block: 100`) so 24 GB GPUs scale to **`HOT=8192`** while tight `17.5 GiB` VRAM clamps cleanly to `2048`.
  - **8-worker 25K-prefix burst (`--serve 9`, RTX 4090):** `412.4 → 482.7 agg t/s` (**`+17.0%`**), avg `57.9 → 64.3 t/s`/stream (**`+11.1%`**), TTFT `0.465s → 0.223s` (**`2.09×` faster**), `99.9%` cache hit, `0` cold misses, peak `18,112 MiB`.
  - **15-worker 25K-prefix burst (`--serve 16 HOT=8192`, RTX 4090):** `517.4 → 606.1 agg t/s` (**`+17.1%`**), avg `40.0 → 48.27 t/s`/stream (**`+20.7%`**), TTFT avg `0.521s` (`0.244–0.633s`), `99.9%` cache hit, `0` cold misses, vision PNG OK (`1.18s`), peak **`18,396 MiB`** (`6,168 MiB` free vs `24,564 MiB`).
- **`glimmer-low` (`--fanout 4`):** Added zero-VRAM `T423–T434` fan-out stack (`BATCH_GREEDY`, `RESULT_THREAD`, `KEEP_RESERVE`, `EVEN_DRAFTS`, `CKPT_MAX_ACTIVE=4`, `CKPT_HUGE=0`, `BATCH_INJECT`, `DRAFT_PREFILL_SKIP`, `TOPK1_ARGMAX`, `DRAFT_TRIM`, `MASK_ONLY=2`, `SET_ROWS_QUANT_COOP`, `SKIP_SPEC_PROMPT`, `DRAFT_MAX_ACTIVE=8`, `--ctx-checkpoints 2`, `--threads-http 16`) plus `sm86` tier 2 (`min_free_mib: 11450`, **`L0XRE_KV_HOT_BLOCKS=1024`**; tier 1 `11250` stays at `"64"`).
  - **RTX 3060 12 GB (`HOT=1024`, full `B1–B6` stress):** peak **`11,097 MiB`** (`2,845` samples, `p99=11,097`, **`1,191 MiB` free vs `12,288`**, `-46 MiB` vs prior baseline), `B1` flat `11,055 MiB`, `B2` `4/4 foreign=0`, `B4` `JSON_512` `2/2`, `B5` `32/32` exact (`first_diff=-1`), `B6` **`62.74 t/s`** (`+1.46%`).
  - **4-worker 23K-prefix burst w/ `/fanout` v2 auto-`low`:** `520.844s` (`xhigh`, `1/4` ok) → **`78.055s` (`6.67×` faster, `4/4` ok, `0` trunc/repairs, `123.1 agg t/s`, `98.7%` hit)**.

### 4. Upgraded `/fanout` v2 skill & helper (`#57`)

Landed in [`skills/fanout/`](../skills/fanout/SKILL.md) (pure Python 3 stdlib, Windows + POSIX): `depends_on` DAG wave scheduling, `--validate-cmd` bounded warm-KV self-repair (Windows/POSIX-safe quoting), pure-stdlib JSON schema validation (`--schema-file`, `--strict-json`), `best-of` oracle + disagreement-aware judge, `--from-csv` / `--glob` safe `{identifier}` templates, `--resume`, `--stall-timeout` + transient retry, and `/props` capability-aware reasoning detection (auto-defaulting Muse Glimmer to `low` instead of template default `xhigh`).

### Verification scope

- **G0 (governance & configs):** `check.sh` PASS (`4,396 / 4,481` hook lines across `80` upstream files), `audit_profiles.py --check-launch` (`17` profiles, `0` errors), `test_launcher.py` (`18/18` OK), `knobs-scan.py` (`176` knobs, exit `0`).
- **G1 (archives, cubins, standalone boot):** All 6 archives built from `b5cbec4223e2cfd9ea83a626288509a3336a421a` (`l0xre-kv` `9c7591c31bf0cb9683385aab52b65bc8e0f3a0da`, CUDA 13.3, embedded WebUI, `17` profiles), each with **`204` target cubins and `0` PTX blobs**. `verify_archives.py --extract-check` reported `0` errors (`--version OK` on Linux `sm86`/`sm89`/`sm120`); extracted Windows `llama-server.exe --version` passed with bundled DLLs only on all 3 (`sm86`/`sm89`/`sm120`).
- **G4 (isolation, stress & fan-out):**
  - `test-l0xre-leak` on RTX 4090 (`sm_89`) with all new `glimmer-low` `fanout.env` flags + `HOT=1024`: **`18/18 OK`, `0 FAIL`**, bit-identical (`max diff 0`, `168` draft tokens equal, `0/39,936` draft score diffs) across Pass A (`--share`, `STAGE_BLOCKS=512`, `93s`) and Pass B (private, `STAGE_BLOCKS=256`, `111s`); controls reacted.
  - Known non-blocking note: RTX 3060 (`sm_86`) `test-l0xre-leak --share` retains a pre-existing `tp.split_k=1` float reduction-order diff on shared-prefix users 0/1 (private user 2 is `0/39,936` bit-identical).
  - Full adversarial stress PASS on RTX 4090 (`A1–A7`, `qwen4-mid-1m --serve 9 HOT=8192`) and RTX 3060 (`B1–B6`, `glimmer-low --fanout 4 HOT=1024`).
  - Live `/fanout` v2 smokes `5/5` PASS across RTX 4090 and RTX 3060 (DAG+schema+strict-JSON, warm self-repair, `--from-csv`+`--resume`, `--glob --inline-glob-file`, Glimmer auto-`low`).
- **G5 (live GPU vs build-only scope):** Linux `sm86` (RTX 3060), Linux `sm89` (RTX 4090), and native Windows `sm120` (RTX 5090, live chat smoke from packed zip returning exact reply in `1.02s`) were tested live. Linux `sm120` and Windows `sm86`/`sm89` are build-, cubin-, checksum-, and isolated `--version`-verified. Note: GitHub Free CI runners were stalled (`QUEUED`), so the full `Launcher configuration checks` Linux + native Windows PowerShell 5.1 suite (`29/29`, `18/18`, `6/6`, `28/28`, `220` Windows checks) was verified locally prior to merge.

### SHA-256 checksums

| File | Size (bytes) | SHA-256 |
|---|---:|---|
| `L0xRE-v0.3.4-linux-sm86.tar.zst` | 431,539,537 | `1da287bffc24f807b219669f38bb6c8ab5f7a6212487a6ac5943da55fc87bef6` |
| `L0xRE-v0.3.4-linux-sm89.tar.zst` | 431,604,498 | `a33f9d2e341355f91c2a614e633ad6610f9b2aa82a925496fbe4edc56bb1d842` |
| `L0xRE-v0.3.4-linux-sm120.tar.zst` | 435,676,489 | `1a38e93230c90f885e173698c8bff7956883284194639209794be1354de6a433` |
| `L0xRE-v0.3.4-windows-sm86.zip` | 433,030,206 | `34371d1927b26c50ab3cdeda29ce8f885bd8fa0e83d42dfd435d5990dea967ff` |
| `L0xRE-v0.3.4-windows-sm89.zip` | 434,219,962 | `30e9ba7026c8214e231888118912412227e7fdd747f3c5e0e5a18ff437a82fb5` |
| `L0xRE-v0.3.4-windows-sm120.zip` | 437,197,817 | `36aa8b6f95c9ec8508a289b541e7ba73d8a4d93951103da61fbe619deda1b1d4` |
| `release-manifest-v0.3.4.json` | 21,405 | `2b10ff682312a3d060f5dc2954efbf7b13c3b314888c77c49ea7b8423ca77e07` |

Built from `b5cbec4223e2cfd9ea83a626288509a3336a421a` with the clean-room `l0xre-kv` library at `9c7591c31bf0cb9683385aab52b65bc8e0f3a0da` and CUDA 13.3.
