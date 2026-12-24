# L0xRE-NEXT v0.2.1 release notes

[Download](https://github.com/seanyourhighness/L0xRE-Runtime/releases/tag/l0xre-v0.2.1) · [v0.2.0 release notes](V020-RELEASE.md) · [Installer](../install/README.md)

A speed update for every shipped profile. Same models, same files on Hugging Face, same commands as v0.2.0: replace the old folder with the new one.

- **RTX 5090:** 25% to 62% faster on short prompts, 33% to 63% after a 20,000-token prompt, and Qwen3.8 there almost 3x.
- **RTX 4090:** 18% to 29% faster on short prompts, 21% to 46% after 20,000 tokens, and Qwen3.8 there 2.5x. Qwen3.8 on short prompts gains 6%.
- **RTX 3060:** Inkling 30%, Qwen4 9% to 15%, Glimmer Low 5% and Qwen3.8 Low 1% on short prompts. After 20,000 tokens 12% to 65%.

## Choose your download

Use `.zip` for native Windows or `.tar.zst` for Linux and WSL2. Choose **SM86** for RTX 30, **SM89** for RTX 40, and **SM120** for RTX 50. The archives are self-contained: no CUDA Toolkit is needed. Verify downloads with `SHA256SUMS`.

Start with `python3 launch.py --profile inkling-1m` on Linux or `py -3 launch.py --profile inkling-1m` on Windows, then open **http://127.0.0.1:8080/**. Settings files and profile names from v0.2.0 keep working.

## Decode speed against v0.2.0

Time per drafted round, published v0.2.0 package against v0.2.1, each through its own launcher. Sampled essay and code prompts, 5 seeds, two starts of each side. The two numbers are essay / code.

| GPU | Profile | Short prompt | After 20,000 tokens | t/s on short prompts | Peak MiB |
|---|---|---:|---:|---:|---:|
| RTX 5090 | `qwen4-1m` | +40% / +50% | +62% / +63% | 273 / 428 | 11,878 |
| RTX 5090 | `qwen4-mid-1m` | +41% / +62% | +40% / +46% | 268 / 414 | 15,012 |
| RTX 5090 | `inkling-1m` | +38% / +49% | +38% / +44% | 207 / 309 | 11,278 |
| RTX 5090 | `glimmer-low` | +33% / +35% | +51% / +50% | 178 / 268 | 12,128 |
| RTX 5090 | `glimmer-mid` | +25% / +25% | +34% / +33% | 175 / 262 | 15,142 |
| RTX 5090 | `qwen38-mid` | +35% / +32% | 2.9x | 173 / 288 | 16,060 |
| RTX 4090 | `qwen4-1m` | +24% / +29% | +44% / +46% | 217 / 327 | 11,766 |
| RTX 4090 | `qwen4-mid-1m` | +26% / +28% | not measured | 228 / 312 | 14,680 |
| RTX 4090 | `inkling-1m` | +26% / +29% | +21% / +24% | 160 / 243 | 11,138 |
| RTX 4090 | `glimmer-low` | +24% / +26% | +37% / +37% | 133 / 203 | 11,918 |
| RTX 4090 | `glimmer-mid` | +18% / +21% | +26% / +27% | 121 / 186 | 14,934 |
| RTX 4090 | `qwen38-mid` | +6% / +6% | 2.5x | 118 / 205 | 15,870 |
| RTX 3060 | `qwen4-1m` | +13% / +15% | +21% / +22% | 125 / 178 | 11,375 |
| RTX 3060 | `qwen4-mid-12gb` | +11% / +14% | not measured | 105 / 150 | 10,165 |
| RTX 3060 | `qwen4-reduced-12gb` | +12% / +15% | not measured | 114 / 161 | 10,227 |
| RTX 3060 | `qwen4-8gb` | +9% / +10% | not measured | 88 / 118 | 5,871 |
| RTX 3060 | `inkling-1m` | +31% / +30% | +26% / +24% | 78 / 131 | 10,757 |
| RTX 3060 | `glimmer-low` | +5% / +5% | +12% / +12% | 48 / 74 | 11,437 |
| RTX 3060 | `qwen38-low` | +1% / +1% | +65% / +64% | 53 / 100 | 11,449 |

The table is from Linux. On native Windows with the RTX 5090, short prompts, 3 seeds: `qwen4-mid-1m` +26% / +39%, `inkling-1m` +33% / +38%, `glimmer-mid` +24% / +27%, `qwen38-mid` +27% / +30%.

Peak is the highest board memory of both tests. t/s depends on how many drafted tokens the text accepts, so compare the percentages.

## Prompt speed

Prompts of about 10,000 tokens, the same ones for both versions, two starts of each. Change of the prompt speed against v0.2.0:

| GPU | Qwen4 Low | Qwen4 Mid | Inkling | Glimmer Low | Glimmer Mid | Qwen3.8 Mid |
|---|---:|---:|---:|---:|---:|---:|
| RTX 5090 | +8% | +20% | +9% | not measured | not measured | not measured |
| RTX 4090 | +10% | +8% | +2% | +24% | +6% | +1% |

On the RTX 3060, Glimmer Low reads prompts 4% faster. Qwen4 Low, Qwen3.8 Low and Inkling are level.

## What changed

- **Long conversations with Qwen3.8:** the tokens of a drafted round now share their page reads. Before, each token fetched its own pages over PCIe.
- **Larger GPU page cache** for Glimmer, Qwen3.8 and Qwen4 Low where memory allows.
- **Qwen4 and Inkling:** an expert that several tokens of a round need is unpacked once, when all experts are on the GPU.
- **Fewer, larger GPU launches:** norms, transforms, key and value preparation, small matrices and host inputs are joined.
- **Settings by card:** the launcher picks kernels by card family, and the size of the page cache by free GPU memory at the start.
- **Qwen4 prompts on Linux:** the n-gram table is read by several threads.

## Checked

- With our settings off, output is identical to upstream llama.cpp on a stock model (6 of 6 prompts), and 8,903 ggml operator tests pass with them off and on.
- The new kernels round differently, so greedy text can differ from v0.2.0. Quality is level where we scored it, by distance to a full-batch reference (KLD) and perplexity on the RTX 5090: Glimmer Low, Qwen4 Low and Inkling at 2,048 and 16,384 tokens, Glimmer Mid at 2,048, Qwen3.8 Mid at 16,384. Qwen4 Mid and Qwen3.8 Low were not scored.
- Four users at once on Glimmer Low, Qwen4 Low and Qwen3.8 Mid: 32 of 32 answers right, nothing leaked between them.
- Images, text and web UI: 12 checks on the RTX 5090 under Linux and 6 under Windows, 10 on the RTX 3060 and 4 on the RTX 4090. All pass.

## Known limits

- **12 GB RTX 40 and RTX 50 cards** were not available for tests. They keep the page cache size of v0.2.0.
- **`qwen38-mid` on 16 GB cards** keeps less memory free than our own limit asks for: up to 15,668 MiB in use after a 20,000-token prompt, 84 MiB over it, where v0.2.0 used 15,648. Measured on an RTX 4090 with the 16 GB settings. Close other programs that use the card.
- **Windows:** the RTX 50 archive was tested on a GPU. The RTX 30 and RTX 40 archives were only checked for completeness.
- **Qwen4 on Windows** reads its n-gram table as in v0.2.0. The faster reader is for Linux only.
- **Inkling** still serves one user at a time in its long-context mode, as in v0.2.0.

## SHA-256 checksums

| File | Size (bytes) | SHA-256 |
|---|---:|---|
| `L0xRE-v0.2.1-linux-sm120.tar.zst` | 472,531,530 | `38344674ea3add079e132e6e542deef0ab8cf3c21e974f1b2d08149968da74a9` |
| `L0xRE-v0.2.1-linux-sm89.tar.zst` | 468,659,390 | `51a4112a18f16d161c08199e0b5d386affa143878e06493c832919cf3dd2305e` |
| `L0xRE-v0.2.1-linux-sm86.tar.zst` | 469,009,339 | `5a1d8669d316569ac51d8bbc23600ec50b8c9b05bcd8dfaab95ae51c53cff1a9` |
| `L0xRE-v0.2.1-windows-sm120.zip` | 473,415,402 | `16690638c078e12bdf1bf372ad25f2ff716a3908ee2454cdba541ffc9fef76d4` |
| `L0xRE-v0.2.1-windows-sm89.zip` | 436,465,451 | `40521aacd8663f3173ec6f8faeee5d4f3ccc6702108cc101654ef7869a239d1f` |
| `L0xRE-v0.2.1-windows-sm86.zip` | 436,281,116 | `df2189bc0ef7390474e6a927cdf27b5ad838c6a1f98859897df89c56a9b3edab` |

Built from `298102b4f57f` with the clean-room `l0xre-kv` `bb77b2c3160f`.
