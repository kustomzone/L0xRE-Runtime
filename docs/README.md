# L0xRE Runtime user guide

[Start here](../README.md) · [Latest download](https://github.com/seanyourhighness/L0xRE-Runtime/releases/latest) · [v0.3.1 release notes](V031-RELEASE.md)

## From download to first reply

1. **Check your machine.** Match the GPU and operating system to the [hardware coverage table](FAQ.md#which-gpus-have-been-tested). Check the free space on the drive where the models will live.
2. **Pick one profile.** [Compare the models](../README.md#choose-a-model). Inkling is the smallest. Use the [installer guide](../install/README.md) to preview the download, move the model directory or skip vision.
3. **Start the server.** Run `start.cmd` or `./start.sh` in the install folder. The terminal shows the selected profile and the files being checked. Keep it open.
4. **Get a reply.** [Connect a client](API.md) or send a test request directly. Discover the model ID again after switching profiles.

## Common tasks

| I want to… | Guide |
| --- | --- |
| Install on Windows or troubleshoot PowerShell | [Windows quickstart](WINDOWS-QUICKSTART.md) |
| Change context size, GPU, port or model directory | [Installer options and shortcuts](../install/README.md) |
| Check a download or recover from an update | [Verification and rollback](../install/README.md#updates-and-rollback) |
| Run parallel fan-out or multi-user serving | [Fan-out guide](../README.md#fan-out-and-multi-user-serving) · [`/fanout` skill](../skills/fanout/SKILL.md) |
| Find 8 GB / 12 GB hybrid-offload or legacy quants | [Legacy & hybrid-offload quants](LEGACY-QUANTS.md) |
| Understand memory use or fix startup problems | [FAQ and troubleshooting](FAQ.md) |
| Compare prompt processing and generation speed | [Benchmark results](BENCHMARKS.md) |
| Provide a useful bug report or hardware result | [Support and reporting](FEEDBACK.md) |
| Automate a guided install | [Agent instructions](AGENT-INSTALL.md) |

## Release files

The [catalog](../install/catalog.json) selects the build and model assets. [MANIFEST.json](../MANIFEST.json) mirrors the published release manifest. [MODEL-SHA256SUMS](../MODEL-SHA256SUMS) lists model hashes. To check that all three agree from a repository checkout, run `python3 tools/check_release.py`.

For older packages, match the documentation to the tag on the [release history](https://github.com/seanyourhighness/L0xRE-Runtime/releases). The [v0.1.2 manifest](archive/MANIFEST-v0.1.2.json) and earlier build and qualification reports describe historical packages.
