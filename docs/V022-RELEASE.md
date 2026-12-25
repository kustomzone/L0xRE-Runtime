# L0xRE-NEXT v0.2.2 release notes

> **Known problem:** with two or more users on long prompts, a Glimmer server can crash. It is fixed in [v0.2.3](V023-RELEASE.md).

[Download](https://github.com/seanyourhighness/L0xRE-Runtime/releases/tag/l0xre-v0.2.2) · [v0.2.1 release notes](V021-RELEASE.md) · [Installer](../install/README.md)

A speed and memory update for Muse Glimmer 1.5, plus faster decoding for Qwen3.8 Low on RTX 30 cards. Same commands as v0.2.1: replace the old folder with the new one.

- **Glimmer Low on a 12 GB RTX 3060:** 62 t/s on an essay and 90 on code, 30% and 25% more than v0.2.1.
- **New low-memory setting for Glimmer Low:** 11,175 MiB at the peak of an 83,000-token prompt instead of 11,469, and still faster than v0.2.1. Use `--low-vram on`.
- **Long prompts:** Glimmer is read 34% to 65% faster on the RTX 4090 and RTX 5090, and 14% faster on the RTX 3060.

### Choose your download

Use `.zip` for native Windows or `.tar.zst` for Linux and WSL2. Choose **SM86** for RTX 30, **SM89** for RTX 40, and **SM120** for RTX 50. The archives are self-contained: no CUDA Toolkit is needed. Verify downloads with `SHA256SUMS`.

Start with `python3 launch.py --profile glimmer-low` on Linux or `py -3 launch.py --profile glimmer-low` on Windows, then open **http://127.0.0.1:8080/**. Settings files and profile names from v0.2.1 keep working.

**Glimmer downloads two new files at the first start (1.85 GB):** a smaller draft model and a small copy of the output layer that the draft uses. The main model is unchanged. The old draft, `dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf`, is no longer used and can be deleted if you do not go back to v0.2.1.

### Decode speed against v0.2.1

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

### The low-memory setting

`--low-vram on` with `glimmer-low`. The launcher also picks it on its own when a 12 GB card has less than 11,450 MiB free at the start, for example with a desktop on the same card.

- Peak on the RTX 3060: 11,175 MiB after 83,000 tokens, 11,225 after 253,000, 11,159 with images.
- Cost against the standard setting: prompts are read 12% slower, and a drafted round takes about 2% longer after long prompts.

### What changed

- **New kernel for 2-bit and 3-bit matrices** on RTX 30 cards, for Glimmer Low and Qwen3.8 Low. Its 2-bit part also runs on RTX 40 and 50 for Glimmer Low.
- **Draft trees with four branches** for Glimmer: more drafted tokens are accepted per round.
- **A small output layer for the draft:** it finds candidates, and the real output layer still scores them. The main model checks every token as before.
- **Long context:** page scores are computed on tensor cores, and the first 131,072 tokens of the page index stay on the GPU (65,536 in the low-memory setting).
- **Larger prompt batches where memory allows:** 1,024 tokens on the RTX 3060 and for Mid on 16 GB cards, 2,048 above.
- **Memory:** buffers follow the batch size, and unused recorded GPU graphs are freed.

### Checked

- With our settings off, output is identical to upstream llama.cpp: 6 of 6 prompts on two stock models, on the RTX 3060, 4090 and 5090.
- 8,903 ggml operator tests pass with our settings off and on, on the RTX 3060 and the RTX 4090.
- L0xRE tests: 71 of 71 on the RTX 5090, 66 of 66 on the RTX 3060 and on the RTX 4090.
- Quality is level with v0.2.1 for the three models whose settings change, by distance to a full-batch reference (KLD) and perplexity: Glimmer Low at 8,000 and 16,000 tokens, Glimmer Mid and Qwen3.8 Low at 8,000. The new kernels round differently, so greedy text can differ.
- Four users at once on Glimmer Low and Glimmer Mid: 32 of 32 answers right each, nothing leaked between them.
- Images, text and web UI: 14 checks on the RTX 5090 under Linux and 7 under Windows, 11 on the RTX 3060 and 5 on the RTX 4090. All pass.

### Known limits

- **12 GB RTX 40 and RTX 50 cards** were not available for tests. They start with the small batch and page cache.
- **RTX 3060, standard setting:** 11,481 MiB at a 253,000-token prompt, just inside our limit of 11,488. For longer prompts, or with other programs on the card, use the low-memory setting.
- **Glimmer Mid** takes 1% to 2% longer per round than v0.2.1 after long prompts on the RTX 4090 and RTX 5090. It still gives more tokens per second there, because more drafted tokens are accepted.
- **`qwen38-mid` on 16 GB cards** still exceeds our own memory limit by 84 MiB after a 20,000-token prompt, as in v0.2.1.
- **Windows:** the RTX 50 archive was tested on a GPU. Against v0.2.1 there: `glimmer-low` 180 / 269 → 199 / 328 t/s, `glimmer-mid` 176 / 254 → 194 / 292. The RTX 30 and RTX 40 archives were only checked for completeness. The faster Qwen4 n-gram reader of v0.2.1 is still for Linux only.
- **Inkling** still serves one user at a time in its long-context mode.

### SHA-256 checksums

| File | Size (bytes) | SHA-256 |
|---|---:|---|
| `L0xRE-v0.2.2-linux-sm120.tar.zst` | 472,740,304 | `8561cdad3d01c8f9caa5afd7d8ba831be7c9458819489cbba3672ba830ebb483` |
| `L0xRE-v0.2.2-linux-sm89.tar.zst` | 468,548,774 | `6e9f5ad41d26083a396cf62cd919717f8edf96b67f5123d64aab95ea649d007a` |
| `L0xRE-v0.2.2-linux-sm86.tar.zst` | 469,179,787 | `5326d4e29eec1738c73dd37eb881e05d1b104f9189c5288d81022ea933ecc37f` |
| `L0xRE-v0.2.2-windows-sm120.zip` | 473,570,061 | `2f2ee9856bece37f9cbf5a05f718433c31d8e3f95cb4d74284c43748b94fe046` |
| `L0xRE-v0.2.2-windows-sm89.zip` | 436,548,818 | `538e08c8a41118bfead1c9bc5b1245229a5900df5c63d8f177fe32e3bccf3eb2` |
| `L0xRE-v0.2.2-windows-sm86.zip` | 436,362,308 | `270d4218003809a8717b73abbf14c832a9f66bcd0c921ae0efd38c9e806a71a7` |

Built from `b330d0aed466` with the clean-room `l0xre-kv` library at `bb77b2c3160f` and CUDA 13.3.

