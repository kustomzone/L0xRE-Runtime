# L0xRE v0.1.8.1

[Download the release](https://github.com/seanyourhighness/L0xRE-Runtime/releases/tag/l0xre-v0.1.8.1) · [Checksums](https://github.com/seanyourhighness/L0xRE-Runtime/releases/download/l0xre-v0.1.8.1/SHA256SUMS) · [Benchmarks](BENCHMARKS.md) · [Update and rollback](../install/README.md#updates-and-rollback)

Existing v0.1.8 model files work with this runtime. Stop the old server before upgrading. Keep its installation and receipt until the replacement passes a local test. Point the new launcher at your existing models with `--models-dir` to reuse verified files. Start a new process and rebuild prompt caches.

## 512K text presets

Download and extract the archive for your operating system and GPU. Use SM86 for RTX 30, SM89 for RTX 40 and SM120 for RTX 50. Verify the archive against the release checksum. The guided installer still requires 12,000 MiB and launches standard profiles. For the new hybrid settings, run **one** of the following commands from the extracted runtime folder.

| Model | Windows | Linux |
|---|---|---|
| Qwen4 Low v2.1, 8 GB target | `py -3 launch.py --settings presets/low-8gb-hybrid.json --gpu 0` | `python3 launch.py --settings presets/low-8gb-hybrid.json --gpu 0` |
| Qwen4 Mid, 12 GB target | `py -3 launch.py --settings presets/mid-12gb-hybrid.json --gpu 0` | `python3 launch.py --settings presets/mid-12gb-hybrid.json --gpu 0` |

Choose the correct GPU index if your system has several GPUs. These presets set up one 524,288-token text slot with vision disabled. The launcher downloads the pinned target and draft files on first use. Allow space in system RAM for mapped weights and attention data. The runtime keeps expert weights for 32 Low layers or 24 Mid layers on the host and uses 1,504 or 3,024 MiB of GPU expert cache, respectively. Other workloads and display memory usage can change the available headroom.

The [RTX 3060 test](BENCHMARKS.md) used a physical 12 GB card with 7,500 MiB available for Low and 11,400 MiB for Mid. The 8 GB target is a memory-budget test. Physical 8 GB behavior and fully occupied 512K performance remain unverified.

## Runtime changes

- The DFlash2 selector graph stays resident during small feature updates on supported single-slot paths. Pure DFlash decoding avoids repeated full-prompt copies.
- Compatible Qwen4 host attention profiles skip the duplicate FP32 index pool when a complete GPU mirror exists. This saves 640 MiB of host allocation at 512K and about 1.25 GiB at 1M. Raw keys and the partial-mirror fallback remain available.
- Qwen4 restores compatible prompt boundaries on exact text repeats after short replies. Native draft checkpoints preserve sliding-window placement. Inkling preserves recent index keys across partial checkpoints.
- The two hybrid presets enable `--stable-prefill block`. On ordinary single-slot Qwen4 text profiles choose `block` for growing conversations or `tail` for short appends. Standard profiles keep the previous scheduling default. Replaying more prompt rows can increase time to first token.
- Routing, position handling, sampling and numerical corrections can change seeded responses relative to v0.1.8. Different batch widths and GPU placements can also produce different text. Greedy decoding with and without DFlash can differ.

## 1M desktop profiles

The reduced Low settings distribute six layers of expert weights across host memory and use 352 MiB of GPU cache. The 32,768-cell staging buffer remains in place. Reduced Mid on the 12 GB tier uses 6,400 MiB of GPU expert cache. The Windows 12 GB Mid tier changes how the host weights load. Reduced Inkling uses smaller prefill batches and a smaller hot cache.

Run `launch.py --print-command` with your profile options to inspect the selected settings. Use `--low-vram on` to request the reduced settings for the active tier, or `--low-vram off` to restore regular settings. Offload can slow inference when all the weights fit on the GPU. The [Windows RTX 4070 Ti report](https://github.com/seanyourhighness/L0xRE-Runtime/issues/50) still needs a retest on the original hardware.

## Hardware coverage

Linux inference was exercised on RTX 3060 and 4090, and under WSL2 on RTX 5090. Native Windows inference was exercised on RTX 5090. The Windows SM86 and SM89 executables passed package and startup checks. Live inference on those Windows GPUs remains unverified for this release.

### Replay limits

In a native Windows RTX 5090 test, Inkling reproduced all four immediate warm replies from their respective cold references at 9,870 prompt tokens. The v0.1.8 control matched none of the four. Separate cold runs still varied on both builds with the same seed and temperature 0.7. A seed alone does not guarantee identical text.
