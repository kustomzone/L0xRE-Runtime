# Million-token retrieval on a 12 GB RTX 3060

**Inkling 2 Mini Low QSA v4.1 and Qwen4 35B-A3B Low v2.1 each recovered all five hidden codes.** Each model processed over one million prompt tokens in one request on the same RTX 3060. Both runs finished with zero cached prompt tokens and no truncation.

[Check each answer on L0xRE.com](https://l0xre.com/#retrieval) · [Inkling JSON](../receipts/v0.1.8/inkling-1m-3060.json) · [Qwen4 JSON](../receipts/v0.1.8/qwen4-1m-3060.json)

## Results

| Measurement | Inkling 2 Mini Low QSA v4.1 | Qwen4 35B-A3B Low v2.1 |
| --- | ---: | ---: |
| Exact key-value matches | **5/5** | **5/5** |
| Log and question, tokens | 1,042,996 | 1,039,919 |
| Prompt including chat template, tokens | 1,043,011 | 1,039,941 |
| Peak sampled GPU memory | 11,211 MiB | 11,163 MiB |
| Prefill, tokens/s | 431.82 | 578.83 |
| Generation, tokens/s | 49.33 | 30.67 |
| Generated tokens, including reasoning | 151 | 126 |
| Reasoning tokens | 111 | 70 |
| Total request time | 40m 25s | 30m 02s |

Prefill measures the rate at which the server read the prompt. Generation includes reasoning and the visible answer. These rates describe the long retrieval requests. The [standard speed benchmarks](BENCHMARKS.md) use different workloads.

## What the models found

Each synthetic audit log contained five named records. Each record repeated its six-digit value twice. The question at the end asked for one line per key in `KEY=VALUE` format. We counted an exact match only when the correct value appeared on a single answer line for that key.

| Approximate position | Key | Expected | Inkling | Qwen4 |
| ---: | --- | ---: | ---: | ---: |
| 10% | ALPHA_CODE | 482917 | 482917 | 482917 |
| 30% | BETA_CODE | 739104 | 739104 | 739104 |
| 50% | GAMMA_CODE | 195842 | 195842 | 195842 |
| 70% | DELTA_CODE | 604279 | 604279 | 604279 |
| 90% | EPSILON_CODE | 851360 | 851360 | 851360 |

## Test conditions

- **Hardware and software.** One 12 GB RTX 3060 running Linux, with no display workload. Both tests used the [L0xRE v0.1.8 Linux SM86 release](https://github.com/seanyourhighness/L0xRE-Runtime/releases/tag/l0xre-v0.1.8) on December 12, 2026. We sampled total GPU memory every 500 ms.
- **Profiles.** `inkling-1m` and `qwen4-1m`, both with `--low-vram off`, a 1,048,576-token window, a 2,048-token batch and a 1,024-token microbatch. The profiles keep input embeddings and the long KV history in system memory.
- **Inputs.** Both runs used seed `20261209`, the same codes, approximate relative positions and question. Qwen4 counted Inkling’s 10,295-row log and question as 999,810 tokens. We extended the filler to 10,708 rows for Qwen4 so both inputs exceeded one million tokens. The input hashes therefore differ.
- **Generation.** Temperature 0, up to 1,024 generated tokens, low reasoning effort requested, prompt caching disabled. The JSON records contain the answers, timing checkpoints, model revisions, hashes and per-code scores.

This was one synthetic request per model. The scores measure exact retrieval of these five records. They do not establish general reasoning accuracy across a million tokens.
