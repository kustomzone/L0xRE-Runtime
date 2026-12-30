# N/150 Head-to-Head Competitor Benchmark (2026-12-29)

**2,850 verified agentic evaluations** (`19 arms × 150 scenarios`) comparing **L0xRE STQ `PAIR1-W18`** against **Unsloth Dynamic (`UD3.1` / `UD3.5`)** and **ISTA-DASLab `GSQ-RCO`** across **Muse Glimmer 1.5 30B** (Low & Mid tiers, `low` and `xhigh` reasoning) and **Qwen4-35B-A3B** (Low & Mid tiers, `high` thinking, shared `Q8_0` Engram).

Every run executed on a single **RTX 4090 (24 GB, Linux, CUDA 13.3, L0xRE `v0.3.3` `sm_89`)** with identical KV precision (`q8_0`, `-c 131072`), identical sampler, identical DFlash2 draft model, and pinned **Club 3090 / BenchLocal `0.11.0`** Docker sandboxes. All **19/19** runs passed strict `verify.py` (`150/150` unique scenarios, `validity=valid`, `sampling=server`, **`0` graph reallocs**, **`0` server errors**).

[← Back to Benchmarks](BENCHMARKS.md) · [Back to L0xRE Runtime README](../README.md) · [v0.3.3 Release Notes](V033-RELEASE.md) · [Interactive HF Blog](https://huggingface.co/spaces/YourHighnessLA/L0xRE-N150-Benchmarks) · [HF Collection](https://huggingface.co/collections/YourHighnessLA/l0xre-v033-n-150-benchmarks-and-active-quants-6b347a7b37628ae395c07475)

![L0xRE N/150 Head-to-Head Benchmark Summary](assets/n150-2026-12-29/n150-hero-summary.png)

## Headline Results

- **Muse Glimmer 1.5 30B — Low tier (`~9.1–10.2 GB` GPU weights):** **`L0xRE V3-Low` wins both efforts** — **`133/150` (`low`)** and **`134/150` (`xhigh`, #1 overall across all 5 `xhigh` contenders)**, fastest sustained decode (**`236.0 tok/s` `low` / `193.3 tok/s` `xhigh`**, **`+31–42%` faster** than rivals), best `low` token efficiency (**`429.2` total tok/pass**), and fastest wall time in both phases (`725s` `low` / **`1,691s` `xhigh`**, saving **3–7 minutes** over competitors on `xhigh`).
- **Muse Glimmer 1.5 30B — Mid tier (`~13.1–13.4 GB` GPU weights):** On `low`, `Unsloth UD-Q3_K_XL` led overall (`136/150` vs `V3-Mid-v2` `131/150`), while **`V3-Mid-v2`** led non-CLI (`103/110` vs `102/110`), fewest total server tokens (`57,032` vs `63,331`), and **`+14%` faster decode** (`204.5` vs `179.8 tok/s`). On `xhigh`, **`V3-Mid-v2` tied `Unsloth UD-Q3_K_XL` at `129/150`**, hit **`88/90`** on Core 6 (vs `87/90`), ran faster (`170.6` vs `155.3 tok/s`, `1,792s` vs `1,883s`), and used **`228 MiB` less VRAM**.
- **Qwen4-35B-A3B — Low tier (`~9.65–10.68 GB` GPU weights):** **`L0xRE V4-Low` wins cleanly** — **`128/150` pass@1** (vs `Unsloth UD-IQ1_M` `126/150` on `+1.03 GB` larger GPU weights), **#1 Non-CLI (`99/110`)**, **fewest total tokens (`170,551` vs `236,795`, `-28%`)**, best `tok/pass@1` (**`1,332.4`**), fastest wall time (**`1,150s`**), and lowest VRAM (**`12,246 MiB`**). Even against Unsloth's much larger `UD-IQ2_M` (`14.31 GB` GPU, `16,684 MiB`), `V4-Low` tied at `128/150` and beat it on Non-CLI (`99` vs `95`).
- **Qwen4-35B-A3B — Mid / upper tier (`~11.9–14.3 GB` GPU weights):** Single-run `temp=1.0` variance hit Mid+ models across vendors (`ISTA IQ2_S` `129/150` p@1 / `139` p@3, `Unsloth UD-IQ2_M` `128/150` p@1 / `137` p@3, `L0xRE V4-Mid` `122/150` p@1 / `135` p@3 vs prior `132/139` receipt, `ISTA Q2_K_XL` `121/150` p@1 / `138` p@3, `ISTA IQ3_XXS` `119/150` p@1 / `131` p@3).

---

## Methodology: Why We Match On-GPU Weight Bytes (Not Raw File Size)

Comparing raw `.gguf` file sizes is misleading across vendors:

- **Token embedding (`token_embd.weight`) lives in CPU RAM, not VRAM.** ISTA-DASLab keeps `BF16` embeddings (`2.69 GB` on Glimmer, `1.02 GB` on Qwen4), while Unsloth quantizes embeddings (`0.58–0.76 GB` on Glimmer, `0.29 GB` on Qwen4) and L0xRE uses `Q6_K` / `Q8_0` (`1.03–1.33 GB` on Glimmer) or `BF16` (`1.02 GB` on Qwen4).
- **MTP layer (`0.49 GB` on Unsloth/ISTA Qwen4)** is inactive when running DFlash2 speculative decoding.
- **Engram n-gram table (`21.76 GB` `Q8_0` on Qwen4)** lives in system RAM / SSD. **All 7 Qwen4 arms shared the exact same `Q8_0` Engram shard** (`ac01d34247616a01ccf3c513686664f4b99faf5ecef41813fc38946bd83f7f11`) so this benchmark isolates trunk quantization quality purely.

We therefore report **File GB**, **On-GPU Weight GB** (trunk + `output.weight` head loaded into VRAM), and **actual loaded RTX 4090 VRAM MiB** (including `-c 131072` `q8_0` KV cache and DFlash2 draft).

---

## Muse Glimmer 1.5 30B Results

All 7 `low` and 5 `xhigh` arms ran with dense `q8_0` GPU KV (`L0XRE_GLIMMER_QSA` and `L0XRE_KV_HOST` disabled for strict apples-to-apples parity), `--temp 1.0 --top-k 64 --top-p 0.95 --min-p 0.05`, and DFlash2 draft `dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K-v2.gguf` (`--spec-type draft-dflash2 --spec-draft-n-max 7 --spec-draft-best-tree`, `4` branches).

![Glimmer Quality vs VRAM Pareto and Sustained Decode Speed](assets/n150-2026-12-29/glimmer-pareto-speed-quality.png)

### Phase A — `low` reasoning effort (7/7 verified)

| Model | File GB | On-GPU GB | 4090 MiB | Pass@1 | Pass@3 | Core6 `/90` | `HA` | `CLI` | Non-CLI `/110` | `TC·IF·SO·DE·RM·BF·HA·CLI` | 1st-Att Tok | Total Tok | Tok/P@1 | Avg tok/s | DFlash2 Acc | Wall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| `Unsloth UD-Q3_K_XL` | 14.12 | 13.35 | 16,262 | **136/150** (90.7%) | 139/150 | 86 | 16 | 34 | 102 | `14·15·14·14·14·15·16·34` | 51,820 | 63,331 | 465.7 | **179.8** | 53.19% | 812s |
| **`L0xRE V3-Low`** | 10.75 | 9.65 | 12,726 | **133/150** (88.7%) | 139/150 | 84 | 16 | 33 | 100 | `13·15·14·14·13·15·16·33` | 46,954 | 57,083 | 429.2 | **236.0** | 55.27% | 725s |
| **`L0xRE V3-Mid-v2`** | 14.55 | 13.12 | 16,034 | **131/150** (87.3%) | 139/150 | 86 | 17 | 28 | 103 | `14·15·14·14·14·15·17·28` | 47,318 | 57,032 | 435.4 | **204.5** | 55.70% | 856s |
| `ISTA IQ3_S` | 13.44 | 10.75 | 13,718 | **131/150** (87.3%) | 138/150 | 82 | 16 | 33 | 98 | `13·15·12·14·14·14·16·33` | 48,994 | 60,612 | 462.7 | **179.5** | 55.26% | 776s |
| `ISTA IQ3_XXS` | 12.63 | 9.94 | 12,940 | **131/150** (87.3%) | 137/150 | 83 | 16 | 32 | 99 | `14·14·13·14·13·15·16·32` | 50,509 | 62,612 | 478.0 | **175.9** | 55.73% | 805s |
| `ISTA IQ2_S` | 11.81 | 9.12 | 12,156 | **130/150** (86.7%) | 137/150 | 86 | 17 | 27 | 103 | `15·14·14·14·15·14·17·27` | 47,857 | 58,493 | 449.9 | **166.7** | 53.56% | 788s |
| `Unsloth UD-IQ2_XXS` | 10.74 | 10.15 | 13,150 | **130/150** (86.7%) | 137/150 | 83 | 18 | 29 | 101 | `14·14·14·14·13·14·18·29` | 51,747 | 62,928 | 484.1 | **166.5** | 53.28% | 806s |

### Phase B — `xhigh` reasoning effort (5 contenders verified)

Selected top contenders: both L0xRE V3 tiers, both Unsloth tiers (`UD-Q3_K_XL` #1 `low`, `UD-IQ2_XXS` Low-tier), and ISTA's headline 3.00 bpw `IQ3_XXS` (matched `IQ3_S` at `131` with higher Core 6 and faster decode).

| Model | File GB | On-GPU GB | 4090 MiB | Pass@1 | Pass@3 | Δ vs `low` | Core6 `/90` | `HA` | `CLI` | Non-CLI `/110` | `TC·IF·SO·DE·RM·BF·HA·CLI` | 1st-Att Tok | Total Tok | Tok/P@1 | Avg tok/s | DFlash2 Acc | Wall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| **`L0xRE V3-Low`** | 10.75 | 9.65 | 12,726 | **134/150** (89.3%) | 137/150 | +1 | 88 | 15 | 31 | 103 | `15·15·14·14·15·15·15·31` | 191,761 | 231,818 | 1,730.0 | **193.3** | 43.44% | 1691s |
| `ISTA IQ3_XXS` | 12.63 | 9.94 | 12,940 | **131/150** (87.3%) | 140/150 | +0 | 87 | 15 | 29 | 102 | `15·15·14·14·15·14·15·29` | 155,781 | 221,154 | 1,688.2 | **144.1** | 43.71% | 2041s |
| **`L0xRE V3-Mid-v2`** | 14.55 | 13.12 | 16,034 | **129/150** (86.0%) | 138/150 | -2 | 88 | 14 | 27 | 102 | `15·15·14·14·15·15·14·27` | 169,240 | 217,510 | 1,686.1 | **170.6** | 44.70% | 1792s |
| `Unsloth UD-Q3_K_XL` | 14.12 | 13.35 | 16,262 | **129/150** (86.0%) | 137/150 | -7 | 87 | 15 | 27 | 102 | `14·15·14·14·15·15·15·27` | 170,616 | 212,463 | 1,647.0 | **155.3** | 44.40% | 1883s |
| `Unsloth UD-IQ2_XXS` | 10.74 | 10.15 | 13,150 | **127/150** (84.7%) | 135/150 | -3 | 88 | 14 | 25 | 102 | `15·15·14·14·15·15·14·25` | 167,053 | 216,294 | 1,703.1 | **140.4** | 43.87% | 2104s |

---

## Qwen4-35B-A3B Results

All 7 arms ran with `high` thinking (`--reasoning auto --reasoning-budget -1 --reasoning-preserve --reasoning-loop-guard off`), `--temp 1.0 --top-p 0.95 --top-k 20 --min-p 0.0 --presence-penalty 0.0 --repeat-penalty 1.0`, `q8_0` GPU KV (`L0XRE_KV_HOST` disabled), DFlash2 draft `qwen4-dflash2-q6_k.gguf` (`--spec-type draft-dflash --spec-draft-n-max 3 --spec-draft-sampling greedy`), and the identical local `Q8_0` Engram shard (`ac01d342…`).

![Qwen4 On-GPU Size vs Score and Token Economy](assets/n150-2026-12-29/qwen4-quality-efficiency.png)

### Phase C — `high` thinking (7/7 verified)

| Model | File GB | On-GPU GB | 4090 MiB | Pass@1 | Pass@3 | Core6 `/90` | `HA` | `CLI` | Non-CLI `/110` | `TC·IF·SO·DE·RM·BF·HA·CLI` | 1st-Att Tok | Total Tok | Tok/P@1 | Avg tok/s | DFlash2 Acc | Wall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| `ISTA IQ2_S` | 13.39 | 11.88 | 14,362 | **129/150** (86.0%) | 139/150 | 79 | 13 | 37 | 92 | `14·12·13·13·14·13·13·37` | 127,797 | 172,050 | 1,333.7 | **255.6** | 50.96% | 1188s |
| `Unsloth UD-IQ2_M` | 15.09 | 14.31 | 16,684 | **128/150** (85.3%) | 137/150 | 83 | 12 | 33 | 95 | `14·15·13·12·15·14·12·33` | 124,592 | 189,448 | 1,480.1 | **243.6** | 50.58% | 1249s |
| **`L0xRE V4-Low`** | 10.68 | 9.65 | 12,246 | **128/150** (85.3%) | 136/150 | 85 | 14 | 29 | 99 | `14·14·14·14·14·15·14·29` | 130,021 | 170,551 | 1,332.4 | **256.1** | 53.14% | 1150s |
| `Unsloth UD-IQ1_M` | 11.46 | 10.68 | 13,224 | **126/150** (84.0%) | 137/150 | 85 | 11 | 30 | 96 | `15·15·14·14·14·13·11·30` | 149,446 | 236,795 | 1,879.3 | **260.6** | 50.14% | 1418s |
| **`L0xRE V4-Mid`** | 14.33 | 13.30 | 15,728 | **122/150** (81.3%) | 135/150 | 79 | 13 | 30 | 92 | `14·12·13·13·14·13·13·30` | 139,320 | 207,216 | 1,698.5 | **250.3** | 53.70% | 1289s |
| `ISTA Q2_K_XL` | 14.46 | 12.96 | 15,390 | **121/150** (80.7%) | 138/150 | 79 | 12 | 30 | 91 | `12·13·13·13·14·14·12·30` | 133,542 | 192,833 | 1,593.7 | **252.5** | 53.27% | 1321s |
| `ISTA IQ3_XXS` | 15.54 | 14.03 | 16,414 | **119/150** (79.3%) | 131/150 | 79 | 13 | 27 | 92 | `13·13·13·12·14·14·13·27` | 134,862 | 250,089 | 2,101.6 | **249.5** | 52.25% | 1492s |

> **Prior receipt context:** Earlier RTX 4090 `v0.3.1` single-pass runs (`n_max=3`, `-c 524288`, `q4_0` KV) recorded `V4-Low` at `127/150` pass@1 (`135/150` pass@3) and `V4-Mid` at `132/150` pass@1 (`139/150` pass@3). Both `V4-Mid` (`122 → 135`) and `ISTA Q2_K_XL` (`121 → 138`) showed wide Pass@1→Pass@3 recovery under `temp=1.0`.

---

## Speed & Token Economy

![Speed and Compute Economy Across All 3 Phases](assets/n150-2026-12-29/efficiency-tokens-walltime.png)

- **Glimmer `low`:** **`L0xRE V3-Low`** generated the fewest 1st-attempt tokens (`46,954`), best total efficiency (**`429.2` tok/pass**), highest sustained decode (**`236.0 tok/s`**), and fastest wall time (**`725s`**). Both Unsloth quants emitted `~10–11%` more tokens (`62.9–63.3K`).
- **Glimmer `xhigh`:** `ISTA IQ3_XXS` had the fewest 1st-attempt tokens (`155,781`) and `Unsloth UD-Q3_K_XL` the fewest total server tokens (`212,463`). **`L0xRE V3-Low`** reasoned `~9%` deeper (`231,818` total tokens) to win **#1 (`134/150`)** — yet still finished **3–7 minutes faster** (`1,691s` vs `1,883–2,104s`) thanks to **`193.3 tok/s`** sustained decode.
- **Qwen4 `high`:** **`L0xRE V4-Low`** used the fewest total server tokens (**`170,551`**), best efficiency (**`1,332.4` tok/pass**), and fastest wall time (**`1,150s`**) — **`-28%` fewer tokens** than `Unsloth UD-IQ1_M` (`236,795`) and **`-32%` fewer** than `ISTA IQ3_XXS` (`250,089`).

---

## Runtime Correctness, DFlash2 Fidelity & Variance Analysis

![DFlash2 Acceptance Fidelity and 8-Pack Heatmap](assets/n150-2026-12-29/dflash-acceptance-pack-heatmap.png)

### Zero runtime bugs across all 19 runs

If a CUDA kernel or ESCHA decode path corrupted logits on any L0xRE quant, speculative acceptance against the unmodified reference DFlash2 draft model would fall sharply. Instead, **L0xRE ranked #1 in DFlash2 acceptance on Qwen4 (`V4-Mid` `53.70%`) and Glimmer `xhigh` (`V3-Mid-v2` `44.70%`)**, and virtually tied #1 on Glimmer `low` (`V3-Mid-v2` `55.70%` vs `ISTA IQ3_XXS` `55.73%`), with:

- **`0`** CUDA graph reallocations across all 19 server logs.
- **`0`** NaNs, crashes, or HTTP server errors.
- **`19/19`** `validity=valid` under strict thinking verification.

### Honest look at single-run `temp=1.0` dips

- **`Qwen4 V4-Mid` (`122/150` p@1 / `135` p@3 vs prior `132/139`):** Inspecting every missed response showed fully coherent text — no garble or degenerate loops. Misses were ordinary `temp=1.0` formatting slips that mostly passed on retry (`IF-02` 4 words instead of 3, `IF-05` polite footer breaking a 5-line check, `SO-13` one unescaped quote, `RM-01` exact math `$107.94 / $35.98` with a final-line string mismatch, `BF-08` hitting the 16K `<think>` cap while re-checking `23! × 24`). `ISTA Q2_K_XL` (`121/150` p@1 / `138` p@3) and `ISTA IQ3_XXS` (`119/150` p@1 / `131` p@3) dipped identically.
- **`Glimmer V3-Mid-v2` (`131` `low` / `129` `xhigh`):** Tied for **#1 on Core 6** in both efforts (`86/90` `low`, **`88/90` `xhigh`** — `TC 15 · IF 15 · SO 14 · DE 14 · RM 15 · BF 15`). Its entire gap vs `V3-Low` came from `CLI-40` (`27/40` vs `31/40` on `xhigh`, identical to `Unsloth UD-Q3_K_XL`'s `27/40`), where the model ran `commandCount=1` (`cat`/`ls`) to inspect the workspace before editing inside a one-shot CLI test.

---

## Reproducibility & Provenance

- **Runtime binary:** `l0xre-v0.3.3` Linux `sm_89` (`CUDA 13.3`, built from commit `ee41a87546ff`, `l0xre-kv` `9c7591c31bf0`).
- **Context / KV / batching:** `-c 131072 -np 1 -ngl 99 -fa on --fit off -ctk q8_0 -ctv q8_0 --backend-sampling --cache-ram 0` (Glimmer `-b 512 -ub 512`; Qwen4 `-b 1024 -ub 512`).
- **Shared Qwen4 `Q8_0` Engram shard:** `L0xRE-Qwen4-35B-A3B-engram-Q8_0-00002-of-00002.gguf` (`21,760,487,616` B, SHA-256 `ac01d34247616a01ccf3c513686664f4b99faf5ecef41813fc38946bd83f7f11`).
- **Harness & pinned Docker images:** `benchlocal-cli 0.11.0`, `club-3090 @ 6239eb57`, `benchlocal-sandbox-bugfind=d26dc9bdc7d7`, `benchlocal-sandbox-cli=7ec8f957bf3c`, `benchlocal-sandbox-hermes=78a9b7a8efc1`, packs `tc1.0.1·if2.0.0·so2.1.0·de1.2.0·rm1.1.0·bf1.0.1·hm1.0.0·cli1.0.2`.

### Competitor GGUFs (HuggingFace LFS SHA-256)

| Arm | Repository | Revision | File | Size (B) | SHA-256 |
|---|---|---|---|---:|---|
| `glimmer-unsloth-ud-iq2-xxs` | `unsloth/Muse-Glimmer-1.5-30B-GGUF` | `3fd47b68` | `Muse-Glimmer-1.5-30B-UD-IQ2_XXS.gguf` | 10,740,580,128 | `e47bd96abd79f277…` |
| `glimmer-ista-iq2-s` | `ISTA-DASLab/Muse-Glimmer-1.5-30B-GSQ-RCO-GGUF` | `910b6e20` | `Muse-Glimmer-1.5-30B-GSQ-RCO-IQ2_S.gguf` | 11,805,729,024 | `fe871ecf9420538c…` |
| `glimmer-ista-iq3-xxs` | `ISTA-DASLab/Muse-Glimmer-1.5-30B-GSQ-RCO-GGUF` | `910b6e20` | `Muse-Glimmer-1.5-30B-GSQ-RCO-IQ3_XXS.gguf` | 12,627,774,976 | `744d7b43e7b25604…` |
| `glimmer-unsloth-ud-q3-k-xl` | `unsloth/Muse-Glimmer-1.5-30B-GGUF` | `3fd47b68` | `Muse-Glimmer-1.5-30B-UD-Q3_K_XL.gguf` | 14,115,152,160 | `8a52c27e22b8b873…` |
| `glimmer-ista-iq3-s` | `ISTA-DASLab/Muse-Glimmer-1.5-30B-GSQ-RCO-GGUF` | `910b6e20` | `Muse-Glimmer-1.5-30B-GSQ-RCO-IQ3_S.gguf` | 13,442,362,880 | `646f88d3fc5837a5…` |
| `qwen4-unsloth-ud-iq1-m` | `unsloth/Qwen4-35B-A3B-GGUF` | `e1bd2361` | `Qwen4-35B-A3B-UD-IQ1_M-00001-of-00002.gguf` | 11,463,876,704 | `f531de246bfa3f7d…` |
| `qwen4-ista-iq2-s` | `ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF` | `5b8788d1` | `Qwen4-35B-A3B-GSQ-RCO-IQ2_S-00001-of-00002.gguf` | 13,386,391,840 | `d7d93422aa6c6dc9…` |
| `qwen4-unsloth-ud-iq2-m` | `unsloth/Qwen4-35B-A3B-GGUF` | `e1bd2361` | `Qwen4-35B-A3B-UD-IQ2_M-00001-of-00002.gguf` | 15,092,736,096 | `8d1e8959bfc6d831…` |
| `qwen4-ista-q2-k-xl` | `ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF` | `5b8788d1` | `Qwen4-35B-A3B-GSQ-RCO-Q2_K_XL-00001-of-00002.gguf` | 14,462,927,136 | `a8b4b6a39d44fb17…` |
| `qwen4-ista-iq3-xxs` | `ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF` | `5b8788d1` | `Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf` | 15,537,914,144 | `6c9edd5ee7913f23…` |

### Audit Checksums (`score.json`)

| Model | Mode | `score.json` SHA-256 (prefix) | Failure Modes |
|---|---|---|---|
| `Unsloth UD-Q3_K_XL` | `low` | `8dc6ed06617a` | `{'passed': 136, 'verifier_fail': 13, 'wrong_answer': 1}` |
| `L0xRE V3-Low` | `low` | `ee839d855263` | `{'passed': 133, 'verifier_fail': 15, 'wrong_answer': 2}` |
| `L0xRE V3-Mid-v2` | `low` | `b101ff02e4df` | `{'passed': 131, 'verifier_fail': 18, 'wrong_answer': 1}` |
| `ISTA IQ3_S` | `low` | `fa569a816a3a` | `{'passed': 131, 'verifier_fail': 18, 'wrong_answer': 1}` |
| `ISTA IQ3_XXS` | `low` | `f9faeb16c5a2` | `{'passed': 131, 'verifier_fail': 17, 'wrong_answer': 2}` |
| `ISTA IQ2_S` | `low` | `a487e0e47280` | `{'passed': 130, 'verifier_fail': 20}` |
| `Unsloth UD-IQ2_XXS` | `low` | `9d13ff3ff92d` | `{'passed': 130, 'verifier_fail': 18, 'wrong_answer': 2}` |
| `L0xRE V3-Low` | `xhigh` | `2bf24205d7d9` | `{'passed': 134, 'verifier_fail': 16}` |
| `ISTA IQ3_XXS` | `xhigh` | `5123a6452c00` | `{'passed': 131, 'verifier_fail': 19}` |
| `L0xRE V3-Mid-v2` | `xhigh` | `f8c6f6678155` | `{'passed': 129, 'verifier_fail': 21}` |
| `Unsloth UD-Q3_K_XL` | `xhigh` | `ca017910494d` | `{'passed': 129, 'verifier_fail': 21}` |
| `Unsloth UD-IQ2_XXS` | `xhigh` | `c67abbe34584` | `{'passed': 127, 'verifier_fail': 23}` |
| `ISTA IQ2_S` | `high` | `f5fef535ce7c` | `{'passed': 129, 'verifier_fail': 19, 'wrong_structure': 1, 'wrong_answer': 1}` |
| `Unsloth UD-IQ2_M` | `high` | `1d8eb999964c` | `{'passed': 128, 'verifier_fail': 22}` |
| `L0xRE V4-Low` | `high` | `ca4e05122b01` | `{'passed': 128, 'verifier_fail': 20, 'wrong_answer': 1, 'timeout': 1}` |
| `Unsloth UD-IQ1_M` | `high` | `c03dd15413a8` | `{'passed': 126, 'verifier_fail': 22, 'wrong_answer': 1, 'token_limit': 1}` |
| `L0xRE V4-Mid` | `high` | `5609a4671bc7` | `{'passed': 122, 'verifier_fail': 25, 'invalid_json': 1, 'wrong_answer': 1, 'token_limit': 1}` |
| `ISTA Q2_K_XL` | `high` | `44ca7909dbf5` | `{'passed': 121, 'verifier_fail': 27, 'wrong_answer': 2}` |
| `ISTA IQ3_XXS` | `high` | `47e18ba73f9d` | `{'passed': 119, 'verifier_fail': 30, 'wrong_answer': 1}` |

*(Note: Muse Glimmer 1.5 `V3-High` and Qwen4 `V4-High` were outside this Low/Mid tier sweep; see the [README](../README.md) and [v0.3.3 release notes](V033-RELEASE.md) for their WT2 PPL, KLD, speed, and 36/36 anti-loop verification receipts.)*
