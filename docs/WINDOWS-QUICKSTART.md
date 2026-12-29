# Windows quickstart

Use native x64 Windows 10 or 11 with 64-bit Python 3.10+, a CUDA 13.3-compatible driver and [a supported GPU](FAQ.md#which-gpus-have-been-tested). The installer checks access to logical processors 0–7. Open PowerShell in a writable folder.

```powershell
nvidia-smi
curl.exe -fL --retry 3 -o install.cmd https://raw.githubusercontent.com/seanyourhighness/L0xRE-Runtime/main/install/install.cmd
.\install.cmd -DryRun
```

Review the GPU, selected package, model directory and `selection.storage`. The default is Inkling with vision. For a different choice, add the same options to both preview and setup, for example `-Profile qwen4-512k -NoVision`.

```powershell
.\install.cmd
Set-Location "$env:LOCALAPPDATA\L0xRE"
.\start.cmd
```

For a custom `-InstallDir`, open that directory instead. Leave the server window open and [test the API](API.md). Stop with **Ctrl+C** before switching models or updating.

- If PowerShell blocks scripts, use the `.cmd` entry points. They run PowerShell with a process-specific execution policy.
- If Python cannot be found, check `py -3 --version` or `python --version`. Reopen PowerShell after installing native 64-bit Python.
- To inspect a launcher, run `.\start.cmd --dry-run`. It may resolve model files first. Use the installer’s `-DryRun` to preview setup before downloading any models.
- To pass extra `llama-server` flags, put them after `--` using the `.cmd` shortcut (for example `.\start-glimmer-low.cmd --host 0.0.0.0 --port 8090 -- --metrics`).

[All shortcuts and update commands](../install/README.md) · [Troubleshooting](FAQ.md)
