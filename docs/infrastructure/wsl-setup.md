# WSL setup and recovery

**Before continuing** check the [host blocker](../step-summaries/step-02B-container-runtime.md). Protect data and resolve storage errors first. Never start a second install while one is pending.

In PowerShell inspect the current state.

```powershell
wsl.exe --status
wsl.exe --version
wsl.exe --list --verbose
```

Look for WSL package 2.1.5 or newer, kernel availability and version 2 for Docker's managed distribution once running. A list without a user distribution is expected for this design. It does not by itself establish failure.

Only if still absent after recovery and no installation is running, use **PowerShell as Administrator** and run `wsl.exe --install --no-distribution`. Approve the Microsoft prompt personally. This can enable Virtual Machine Platform and install WSL without Ubuntu. A restart may be needed for Windows to load virtualization components. Save work and perform it yourself after resolving the disk issue. Repeat the three inspections before [Docker setup](docker-setup.md). If an installed version is too old, review Microsoft's update instructions first.

References checked 2026-12-26: [Microsoft installation](https://learn.microsoft.com/en-us/windows/wsl/install) and [WSL commands](https://learn.microsoft.com/en-us/windows/wsl/basic-commands).
