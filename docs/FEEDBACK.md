# Get help with L0xRE

Check the [FAQ](FAQ.md) and [existing issues](https://github.com/seanyourhighness/L0xRE-Runtime/issues) first. If a thread matches your release, platform and symptom, add your results there.

[Report a problem](https://github.com/seanyourhighness/L0xRE-Runtime/issues/new?template=runtime-problem.yml) · [Share a hardware result](https://github.com/seanyourhighness/L0xRE-Runtime/issues/new?template=hardware-validation-report.yml)

## Useful details

- Include the release, OS, native or WSL2, exact GPU, driver and free VRAM before launch. This command works in a terminal on Windows and Linux.

```text
nvidia-smi --query-gpu=name,memory.total,memory.free,driver_version --format=csv
```

- Include the shortcut, profile, vision setting and first error. For download problems include the filename and observed SHA-256. For connection failures include the HTTP status from the [API check](API.md).
- For performance comparisons record prompt length, generated tokens, prefill and decode separately, and whether other applications used the GPU.

GitHub issues are public. Remove personal paths, API keys, private prompts, customer data and machine identifiers. Review commands and logs before sharing excerpts.
