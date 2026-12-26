# Docker Desktop setup | Pending

First clear [host blockers](../step-summaries/step-02B-container-runtime.md) and verify [WSL](wsl-setup.md). Record RAM and disk using the runtime check before launch. Reserve several GiB for installation and further room for growing image storage. Actual usage depends on workloads.

1. Use the official [Docker x64 Windows installer](https://docs.docker.com/desktop/setup/install/windows-install/). Recheck the file after storage recovery. In PowerShell set $installer to the installer you downloaded. Inspect `Get-AuthenticodeSignature -LiteralPath $installer` and `(Get-Item -LiteralPath $installer).VersionInfo`. Require Valid, Docker Inc and Docker Desktop Installer. Stop on any mismatch.
2. Prefer per-user installation with WSL 2. The supported command is `Start-Process -FilePath $installer -ArgumentList 'install','--user','--backend=wsl-2' -Wait`. Review prompts personally. Do not supply automatic license acceptance.
3. Start Docker Desktop from Start. Review the agreement yourself. Use Linux containers. Keep Kubernetes, public TCP access, extensions and optional login startup off. No paid plan is required for this personal project.
4. When Desktop reports running, follow [runtime verification](runtime-verification.md). After testing, quit Desktop through its tray menu only when other workloads do not depend on it.

The [Compose installation guide](https://docs.docker.com/compose/install/) confirms Desktop includes the plugin. References checked 2026-12-26.
