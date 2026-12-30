# L0xRE benchmarks

> **New (2026-12-29): [N/150 Head-to-Head Competitor Benchmarks — L0xRE STQ `PAIR1-W18` vs. Unsloth Dynamic vs. ISTA-DASLab `GSQ-RCO`](BENCHMARKS-N150.md)**
>
> 19 verified runs (`2,850` agentic evals) on one RTX 4090 (`v0.3.3` `sm_89`, `-c 131072` `q8_0` KV, shared `Q8_0` Engram, DFlash2): **`Glimmer V3-Low`** `#1` `xhigh` (`134/150`, `236.0 tok/s` `low`, `1,691s` `xhigh`), **`Qwen4 V4-Low`** `#1` Low tier (`128/150`, `#1` Non-CLI `99/110`, `-28%` tokens vs `UD-IQ1_M`), and `#1` DFlash2 acceptance on **`V4-Mid` (`53.70%`)** and **`V3-Mid-v2` (`44.70%` `xhigh`)** with `0` graph reallocs.

## v0.2.2

Tokens per second, essay / code, short prompts, one user. Published v0.2.1 package against v0.2.2 on Linux, sampled at temperature 0.6.

| GPU | Profile | v0.2.1 | v0.2.2 | Change | Time per drafted round | Seeds |
|---|---|---:|---:|---:|---:|---:|
| RTX 3060 | `glimmer-low` | 47.8 / 72.4 | 62.3 / 90.2 | +30% / +25% | 55.9 → 46.5 ms | 12 |
| RTX 3060 | `qwen38-low` | 50.2 / 96.1 | 60.6 / 106.6 | +21% / +11% | 57.9 → 50.8 ms | 5 |
| RTX 4090 | `glimmer-low` | 130 / 212 | 156 / 228 | +20% / +8% | 20.2 → 18.7 ms | 12 |
| RTX 4090 | `glimmer-mid` | 122 / 187 | 131 / 195 | +8% / +4% | 22.6 → 21.6 ms | 12 |
| RTX 5090 | `glimmer-low` | 170 / 271 | 200 / 301 | +17% / +11% | 15.4 → 14.4 ms | 8 |
| RTX 5090 | `glimmer-mid` | 170 / 271 | 193 / 289 | +13% / +7% | 15.8 → 15.1 ms | 8 |

t/s depends on how many drafted tokens the text accepts, so single runs vary by several percent. Qwen4, Inkling and Qwen3.8 Mid keep their v0.2.1 speeds: none was slower than our 2% limit in repeated runs.

### After a prompt of 83,000 tokens

| GPU | Profile | Prompt, t/s | Time per drafted round | Peak MiB |
|---|---|---:|---:|---:|
| RTX 3060 | `glimmer-low` | 933 → 1,063 | 61.3 → 51.9 ms | 11,469 → 11,421 |
| RTX 3060 | `glimmer-low --low-vram on` | 933 → 938 | 61.3 → 52.8 ms | 11,469 → **11,175** |
| RTX 4090 | `glimmer-low` | 2,443 → 4,008 | 24.8 → 22.3 ms | 12,412 |
| RTX 4090 | `glimmer-mid` | 2,429 → 4,016 | 25.0 → 25.2 ms | 15,004 → 15,432 |
| RTX 4090, 16 GB settings | `glimmer-mid` | 2,429 → 3,448 | 25.0 → 24.7 ms | 15,004 → 15,032 |
| RTX 5090 | `glimmer-low` | 3,324 → 4,441 | 18.0 → 17.0 ms | 12,160 → 12,644 |
| RTX 5090 | `glimmer-mid` | 3,228 → 4,751 | 18.0 → 18.2 ms | 15,230 → 15,664 |

`qwen38-low` on the RTX 3060, 89,000 tokens: 68.0 → 62.5 ms per round, prompt speed and memory unchanged.

[v0.2.2 release notes and limits](V022-RELEASE.md)

## v0.2.1

Measured with the published v0.2.0 package against v0.2.1, each through its own launcher on Linux: sampled essay and code prompts, 5 seeds, two starts of each version. The percentages compare the time per drafted round, essay / code. RTX 3060 at 212 W, RTX 4090 at 300 W. — means not measured.

| GPU | Profile | Decode, essay / code (t/s) | Against v0.2.0, short prompt | Against v0.2.0, after 20K tokens | 10K prompt (t/s) | Peak MiB |
|---|---|---:|---:|---:|---:|---:|
| RTX 5090 | `qwen4-1m` | 273 / 428 | +40% / +50% | +62% / +63% | 6,283 | 11,878 |
| RTX 5090 | `qwen4-mid-1m` | 268 / 414 | +41% / +62% | +40% / +46% | 6,329 | 15,012 |
| RTX 5090 | `inkling-1m` | 207 / 309 | +38% / +49% | +38% / +44% | 4,497 | 11,278 |
| RTX 5090 | `glimmer-low` | 178 / 268 | +33% / +35% | +51% / +50% | — | 12,128 |
| RTX 5090 | `glimmer-mid` | 175 / 262 | +25% / +25% | +34% / +33% | — | 15,142 |
| RTX 5090 | `qwen38-mid` | 173 / 288 | +35% / +32% | 2.9x | — | 16,060 |
| RTX 4090 | `qwen4-1m` | 217 / 327 | +24% / +29% | +44% / +46% | 6,716 | 11,766 |
| RTX 4090 | `qwen4-mid-1m` | 228 / 312 | +26% / +28% | — | 6,731 | 14,680 |
| RTX 4090 | `inkling-1m` | 160 / 243 | +26% / +29% | +21% / +24% | 4,006 | 11,138 |
| RTX 4090 | `glimmer-low` | 133 / 203 | +24% / +26% | +37% / +37% | 2,410 | 11,918 |
| RTX 4090 | `glimmer-mid` | 121 / 186 | +18% / +21% | +26% / +27% | 2,401 | 14,934 |
| RTX 4090 | `qwen38-mid` | 118 / 205 | +6% / +6% | 2.5x | 2,760 | 15,870 |
| RTX 3060 | `qwen4-1m` | 125 / 178 | +13% / +15% | +21% / +22% | 1,975 | 11,375 |
| RTX 3060 | `qwen4-mid-12gb` | 105 / 150 | +11% / +14% | — | — | 10,165 |
| RTX 3060 | `qwen4-reduced-12gb` | 114 / 161 | +12% / +15% | — | — | 10,227 |
| RTX 3060 | `qwen4-8gb` | 88 / 118 | +9% / +10% | — | — | 5,871 |
| RTX 3060 | `inkling-1m` | 78 / 131 | +31% / +30% | +26% / +24% | 953 | 10,757 |
| RTX 3060 | `glimmer-low` | 48 / 74 | +5% / +5% | +12% / +12% | 863 | 11,437 |
| RTX 3060 | `qwen38-low` | 53 / 100 | +1% / +1% | +65% / +64% | 855 | 11,449 |

[v0.2.1 release notes and limits](V021-RELEASE.md) · [v0.2.0 measurements](V020-RELEASE.md#measured-speeds-real-text-benchsh-pp--16-seed-decode)

## v0.1.8.2

R6 single-slot runtime optimizations, CUDA 13.3 `top-k` prefill fix, and embedded WebUI. Z840 Linux 1M median decode rates (six measurements per workload, version and GPU) and 10,008-token prefill means (tokens/s):

| GPU & OS | Model & Profile | Story decode (R4 → R6) | Code decode (R4 → R6) | 10K prefill (R4 → R6) |
| --- | --- | ---: | ---: | ---: |
| RTX 3060 12 GB (Linux) | Qwen4 Low v2.1 `1M` | 91.2 → **99.2** (+8.85%) | 133.9 → **144.8** (+8.11%) | 1,336 → **1,534** (+14.80%) |
| RTX 4090 24 GB (Linux) | Qwen4 Mid `1M` | 273.5 → **280.2** (+2.45%) | 228.2 → **233.8** (+2.46%) | 5,559 → **5,883** (+5.83%) |

RTX 5090 qualification (`v0.1.8.1 → v0.1.8.2`, two-request 238 + ~10K fresh wall time and 10K prefill tok/s):

| Platform | Model | Wall s (before → after) | 10K prefill tok/s (before → after) |
| --- | --- | ---: | ---: |
| RTX 5090 (Linux WSL2) | Qwen4 Low `1M` | 4.913 → **4.134** (-15.9%) | 5,227 → **6,987** |
| RTX 5090 (Linux WSL2) | Qwen4 Mid `1M` | 4.418 → 4.438 (+0.5%) | 6,293 → **6,957** |
| RTX 5090 (Linux WSL2) | Inkling `1M` | 4.437 → **4.279** (-3.6%) | 4,690 → 4,590 |
| RTX 5090 (Windows WDDM) | Qwen4 Low `1M` | 6.467 → **3.813** (-41.0%) | 3,335 → **7,879** |
| RTX 5090 (Windows WDDM) | Qwen4 Mid `1M` | 6.383 → **4.048** (-36.6%) | 3,298 → **8,008** |
| RTX 5090 (Windows WDDM) | Inkling `1M` | 4.418 → **3.682** (-16.7%) | 3,613 → **5,024** |

[v0.1.8.2 release notes and limits](V0182-RELEASE.md)

## v0.1.8.1

Linux RTX 3060, one 12 GB card, Qwen4-35B-A3B, DFlash2 depth three. Each 512K hybrid preset ran the canonical bench.sh with thinking disabled. The 14 measured requests include five narrative, five code, three fresh 10K prompts and one fresh 90K prompt. Wall time excludes server startup, calibration and warmups. Rates are tokens per second. VRAM is the peak change from the starting budget, sampled every 40 ms.

| Text preset | Launch budget MiB | Peak MiB | Narrative | Code | 10K prefill | 90K prefill | Total wall s |
|---|---:|---:|---:|---:|---:|---:|---:|
| Low v2.1 8 GB | 7,500 | 6,317 | 65.71 | 82.28 | 905.90 | 850.00 | 271.78 |
| Mid 12 GB | 11,400 | 10,693 | 72.69 | 100.53 | 910.63 | 848.74 | 256.65 |

Low used a CUDA reservation to approximate available memory on an 8 GB desktop. The measured card was a 12 GB 3060. Throughput depends on CPU, PCIe bandwidth and memory pressure. The tests did not fill 512K. [Setup and hardware coverage](V0181-RELEASE.md)

## v0.1.8

[Million-token retrieval on the RTX 3060 12 GB](1M-RETRIEVAL.md) covers two separate full-length requests. Inkling and Qwen4 Low each recovered 5/5 codes, with 1,043,011 and 1,039,941 prompt tokens respectively.

Prompt processing (pp) measures input tokens per second. Decode measures generated tokens per second. The 90K column shows both rates after a long prompt. The profile name gives the configured context limit. Compare rows using the same workload and environment.

Rates below are canonical `bench.sh` / matched A/B measurements (`tok/s`, `ENABLE_THINKING=0` on `bench.sh`):

| GPU & OS | Model & Profile | Narrative / Code decode | 10K pp | 90K pp / decode | Peak VRAM |
| --- | --- | ---: | ---: | ---: | ---: |
| RTX 3060 12 GB (Linux) | Qwen4 Low v2.1 `1M` (`n_max=3`) | `69.9` / `106.8` | `1,262` | `1,176` / `90.0` | `11,217 MiB` |
| RTX 3060 12 GB (Linux) | Inkling V4.1 `s2` `1M` (`n_max=7`) | `55.1` / `90.7` | `904` | `706` / `47.6` | `11,229 MiB` |
| RTX 3060 12 GB (Linux) | Inkling V4.1 `s2` `512K` (`n_max=7`) | `55.3` / `93.2` | `856` | `769` / `55.0` | `11,081 MiB` |
| RTX 5090 (Linux WSL2) | Qwen4 Low v2.1 `1M` (`n_max=3`) | `116.8` / `135.5` | `5,020` | `5,436` / `128.9` | `11,612 MiB` |
| RTX 5090 (Windows WDDM) | Qwen4 Low v2.1 `1M` (`n_max=3`) | `114.6` / `144.9` | `3,834` | `5,404` / `118.8` | `11,650 MiB` |
| RTX 5090 (Linux WSL2) | Inkling V4.1 `s2` `1M` (`n_max=7`) | `146.3` / `182.0` | `4,608` | `3,245` / `119.2` | `11,752 MiB` |
| RTX 5090 (Windows WDDM) | Inkling V4.1 `s2` `1M` (`n_max=7`) | `160.7` / `172.0` | `3,766` | `3,524` / `162.4` | `11,812 MiB` |

*Coverage note:* Linux `sm86` & `sm120` and native Windows `sm120` passed live GPU qualification; Linux `sm89` and Windows `sm86`/`sm89` are build-verified (`cuobjdump` cubin + DLL checks passed) awaiting RTX 40 / 30 Windows user validation.

[Release notes and measurement details](V018-RELEASE.md) · [Hardware coverage](FAQ.md#which-gpus-have-been-tested)

## v0.1.6 Sparse

These runs used the v0.1.6 RC5d runtime with L0xRE-V2-27b-Low, DFlash2 and the 12 GB profile. Prefill and decode rates come from the server's prompt and generation timings. [v0.1.6 release notes](V016-RELEASE.md)

### Peak decode by card

The transformer attention essay and Python quicksort are the short `bench.sh` prompts. Both are 25 tokens here and run with thinking off, seed 17, temperature 0.6, top-p 0.95 and top-k 20. The native Linux RTX 3060 was measured on the running RC5d service. One measured request per prompt yielded 54.71 tok/s for the essay (935 output tokens) and 98.36 tok/s for quicksort (631 output tokens). Quicksort had one warmup. Both requests used zero cached prompt tokens. The headline rounds those rates to whole tokens per second. The RTX 5090 Windows peaks are the fastest of five measured requests after three warmups per workload. The essay generated 1,000 tokens per run and quicksort generated 438. The medians were 181.3 tok/s for the essay and 318.5 tok/s for quicksort.

The RTX 3060, Linux RTX 4090 and WSL2 RTX 5090 also ran agent qualification requests for a librarian story and a Python function that merges overlapping intervals. The RTX 3060 peak is from six 192-token responses per prompt (three seeds, two RC5d boots). The RTX 4090 and WSL2 RTX 5090 peaks are from two 192-token responses per prompt (seeds 1000 and 1001), with 2,341 story and 2,345 code prompt tokens. These requests had thinking enabled, and decode includes reasoning tokens.

### RTX 5090 decode at depth

Deep runs inserted filler before the same essay and quicksort instructions and disabled prompt caching. The 261,120-token rows left 1,024 positions for generation within the 262,144-token context.

The depth comparison below uses the first measured result for each case on the same RTX 5090. Native Windows had prior warmups through 128K. The full-depth Windows cases and the WSL2 cases ran with zero warmups. Both platforms produced identical output token IDs in the 14 paired cases.

| Prompt tokens | Windows narrative | WSL2 narrative | Windows code | WSL2 code |
|---:|---:|---:|---:|---:|
| 4,096 | 168.1 | 157.5 | 315.7 | 290.1 |
| 8,192 | 139.8 | 130.8 | 268.2 | 248.3 |
| 32,768 | 120.1 | 113.8 | 235.0 | 222.0 |
| 65,536 | 128.2 | 121.8 | 205.2 | 196.3 |
| 131,072 | 122.6 | 118.1 | 233.8 | 226.9 |
| 261,120 | 126.5 | 122.4 | 224.5 | 225.7 |

### Throughput by card

- **RTX 3060, native Linux.** The two RC5d arms of the release qualification averaged 803 tok/s prefill and 54.8 tok/s decode with a 131,072-token prompt and 64 greedy output tokens. At 250,000 prompt tokens, the same sweep measured 795 tok/s prefill and 40.8 tok/s decode.
- **RTX 4090, native Linux, and RTX 5090, WSL2.** Each ran the release installer's 131,700-token needle smoke test once and generated 372 tokens. The 4090 measured 2,472 tok/s prefill and 136.6 tok/s decode. The 5090 measured 3,662 tok/s prefill and 139.9 tok/s decode.
- **RTX 5090, native Windows.** The first measured 131,072-token quicksort run generated 480 tokens at 233.8 tok/s after prefill at 3,809 tok/s. At 261,120 prompt tokens it generated 353 tokens at 224.5 tok/s after prefill at 3,697 tok/s. This is the same quicksort workload as in the depth table.

## Historical benchmarks through v0.1.5

These results record earlier runtimes, benchmarks and memory profiles. Each section identifies the version used.

## L0xRE vs Ternary Bonsai 2 27B on an RTX 4070 Ti 12 GB

Both runtimes ran on the same RTX 4070 Ti 12 GB under native Windows 11, on 2026-11-05. L0xRE was v0.1.3 at the 2048 MiB arena. Each figure is one run, verified by the maintainer.

**Full context:** a 130,048-token prompt, 1,023 tokens generated, in a 131,072-token context.

| Metric | L0xRE | Bonsai MTP |
|---|---:|---:|
| Reading the prompt (prefill) | 883 tok/s | 714 tok/s |
| Decode | 54.1 tok/s | 29.8 tok/s |
| Total time | 166 s | 217 s |

Bonsai's token IDs were incomplete in this run, so its output could not be checked token by token. Its timings are the server's own.

**Short prompts** (`bench.sh`):

| Metric | L0xRE | Bonsai |
|---|---:|---:|
| Code decode | 118 tok/s | 86 tok/s |
| Narrative decode | 68.4 tok/s | 72.0 tok/s |

Bonsai is ahead on short narrative decode on this card. With the v0.1.3.1 desktop default (1856 MiB arena), the same card measured 921 tok/s prefill and 53.4 tok/s decode on a 130,048-token prompt.

## L0xRE vs Ternary Bonsai 2 27B on an RTX 3060 12 GB

Both ran on the same RTX 3060 12 GB under native Linux, with the same `bench.sh` script (the Club-3090 prompt set) and thinking off. Bonsai ran on PrismML's llama.cpp fork (club pin b12128-d7b2896). Each Bonsai figure is its fastest configuration for that metric:

| Metric | L0xRE | Bonsai (best config) | Bonsai configs measured |
|---|---:|---:|---|
| Code decode | ~77 tok/s | 54.4 tok/s (MTP, q8 KV) | MTP q4 54.2 · MTP q8 54.4 · pq2 q8 38.4 |
| Narrative decode | ~44 tok/s | 39.4 tok/s (MTP, q4 KV) | MTP q4 39.4 · MTP q8 39.2 · pq2 q8 38.4 |
| First token, short prompt | ~0.19 s | 0.57 s (MTP, q4 KV) | MTP q4 0.568 · pq2 q8 0.578 · MTP q8 0.670 |
| Prefill, ~90K-token prompt | ~480 tok/s | 370 tok/s (pq2, q8 KV) | pq2 q8 370.1 · MTP q4 359.8 |

- **L0xRE code, narrative, first-token and 90K prefill numbers** come from two `bench.sh` runs of v0.1.5 with the L0xRE-V2-27b-Low model on the 3060, on 2026-11-18:
  - code 78.1 and 79.5 tok/s
  - narrative 43.9 and 45.2 tok/s
  - short first token 182–200 ms
  - 10K prefill 718–721 tok/s
  - 90K prefill 479–482 tok/s

  The v0.1.3 runtime with the v1 model measured code 69–75, narrative 40–41 and first token about 230 ms.
- **The Bonsai numbers** were measured on the same RTX 3060 in an earlier session, alongside L0xRE v0.1.2, which prefilled 444 tok/s at 90K.
- Narrative decode is close: L0xRE is about 12% ahead, in this comparison.
- **Quality** is the Club-3090 8-pack, /150, thinking off, pass@1. L0xRE scores 121 (v0.1.5 with L0xRE-V2-27b-Low on the RTX 3060; v1 scored 120). Bonsai pq2 scores 108 and Bonsai MTP 102, from Club-3090 discussion #1700, measured on an RTX 5090. With thinking on (two full passes, RTX 5090), v1 scored 125/127 and Bonsai 123/118. V2 scored 127 and 125 pass@1 at medium effort with an 8K thinking budget, on an RTX 4090.

## What to expect on your card

| Card | Story / chat | Code | 128K prompt in | Decode at 128K | Source |
|---|---:|---:|---:|---:|---|
| RTX 3060 12 GB, native Linux, headless | ~44 tok/s | ~77 tok/s | ~400 tok/s | 35.9 tok/s | `bench.sh` as above (v0.1.5, V2); 128K figures from the shipped v0.1.3 deep selftest with v1, not re-measured (130,048-token prompt, 1,023 tokens generated: 394 tok/s in, 35.9 tok/s out; one run). The v0.1.1 release gate, with a different depth workload, measured 395.6 tok/s in and 32.06 tok/s out (10 runs) |
| RTX 4070 Ti 12 GB, native Windows 11, drives the display, with Hermes, a browser and WhatsApp open | ~67 tok/s | ~100–118 tok/s | ~920 tok/s | ~53 tok/s | v0.1.3.1 selftest at the 1856 MiB desktop arena (192-token samples: 66.9 / 102.2; 130,048-token prompt: 921 tok/s in, 53.4 tok/s out); 117.9 tok/s on a 2,048-token code sample ([report](https://github.com/seanyourhighness/L0xRE-Runtime/issues/13)) |

The 4070 Ti numbers are single runs on a working desktop, not a clean benchmark. The 3060 has no display attached.

## Desktop arena in earlier releases

On a 12 GB card that also drives your monitor, L0xRE picks a smaller working memory area (1856 MiB) so the desktop, a browser and messaging apps fit next to it. Short decode does not change. Decode with a full 128K context costs about 2% on the RTX 3060. To trade headroom back for deep-context speed, start with `--arena-mib 2048` or `--arena-mib 1920`.

## Full records

Per-target release gates, paired v0.1.2 comparisons and accepted exceptions are in the [v0.1.3 release notes](V013-RELEASE.md). Older qualification records are in [details](DETAILS.md).
