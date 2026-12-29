# FAQ and troubleshooting

[User guide](README.md) · [Installer](../install/README.md) · [Client setup](API.md) · [Report a problem](FEEDBACK.md)

## Which GPUs have been tested?

For Qwen4 Low on 8 GB, use the [manual 512K text preset](V0181-RELEASE.md#512k-text-presets). The guided installer requires at least 12,000 MiB of VRAM. Run `nvidia-smi --query-gpu=name,memory.total,compute_cap,driver_version --format=csv` to check your card.

| Series | Build | Linux | Native Windows |
| --- | --- | --- | --- |
| RTX 30 | `sm86` | RTX 3060 12 GB measured | Build verified |
| RTX 40 | `sm89` | RTX 4090 measured | Build verified |
| RTX 50 | `sm120` | RTX 5090 measured under WSL2 | RTX 5090 measured |

“Build verified” means the package was checked, with a live hardware run still pending for this release. A measurement applies to the specific GPU and environment shown. WSL2 on RTX 30 and 40 remains unverified. [Issue #48](https://github.com/seanyourhighness/L0xRE-Runtime/issues/48) describes an earlier RTX 3060 WSL2 startup crash. Include the exact version if it happens to you.

## Why is the download larger than my VRAM?

Disk stores the target model, a smaller draft model for speculative decoding and, by default, a vision projector. Qwen4 uses two shards and maps the Engram split-2 shard into host memory (`21.76 GB` `Q8_0` on V4, `15.36 GB` `Q5_1` on legacy uniform-K). Keep both shards together. `qwen4-mid-1m` (`V4-Mid`) keeps all MoE layers on a 16 GB+ GPU; if you need CPU-expert offload on 8 GB or 12 GB cards, use the legacy hybrid profiles (`qwen4-8gb`, `qwen4-reduced-12gb`, `qwen4-mid-12gb`) documented in [Legacy quants](LEGACY-QUANTS.md). Choose Inkling for the smallest footprint.

## Should I use 512K or 1M?

These are context limits of 524,288 and 1,048,576 tokens. Leave room for the response, conversation history, tools and system messages. Try 512K if your workload fits. The profiles also change caching and batching, so halving context does not halve VRAM use. The [benchmarks](BENCHMARKS.md) show both Inkling settings on the same GPU.

## Can I skip vision or reuse files?

Use `-NoVision` on Windows or `--no-vision` on Linux during setup. Both launchers accept `--no-vision` for an individual run. Point the installer at existing files using `-ModelsDir` or `--models-dir`. Files need the exact [catalog](../install/catalog.json) names and hashes. Switching between 512K and 1M for the same model reuses those files.

## What if the download fails verification?

Check free space and compare the file to [the model hashes](../MODEL-SHA256SUMS) or the release's `SHA256SUMS` for archives. Confirm you selected the correct version and OS. The kit can move a failed model file to a `.bad` name before downloading it again. Back up any local changes first. If the same file fails repeatedly, [report the filename and hashes](FEEDBACK.md). Keep verification enabled.

## What if the GPU runs out of memory?

Stop any other model server and check `nvidia-smi` for competing workloads. A desktop display also consumes VRAM. Try `./start-inkling.sh --low-vram on --no-vision` or `.\start-inkling.cmd --low-vram on --no-vision`. If it fails, record free VRAM immediately before launch and the first allocation error.

## Why can't my client connect?

1. Check that the launcher is still running and has finished loading. Open [the health endpoint](http://127.0.0.1:8080/health) on the server machine. A 503 can mean the model is loading.
2. Open [the model list](http://127.0.0.1:8080/v1/models). Use the returned ID, even if your client has an old model name saved.
3. If port 8080 is busy, run `./start.sh --port 8190` or `.\start.cmd --port 8190`. Update the client URL and run the [connection check](API.md) with `--port 8190`.
4. A 404 can indicate a duplicated `/v1`. A 401 means you should check the client's authentication settings. A client in a container can have its own loopback interface. Test from the server machine first.

## Which file should I download manually?

Select the [release](https://github.com/seanyourhighness/L0xRE-Runtime/releases/latest) asset with your OS and GPU build from the table above. Windows uses `.zip` and Linux uses `.tar.zst`. The automatic GitHub source archives contain the repository files. For a runnable server use the named runtime archive. Models download separately.

## How do I update or go back?

Use the [update and rollback commands](../install/README.md#updates-and-rollback) from the installation folder. Keep the previous runtime and its receipt until you have tested the new version. If an older updater fails to fetch the installer, use the [current download](../README.md#install-and-start) with `-Update` or `--update` and the original installation path.
