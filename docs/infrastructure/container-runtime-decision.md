# CO-004B | Local runtime decision

Use Docker Desktop for Windows x64, WSL 2 and Linux containers when the host is cleared for installation. Docker packages software as images so each developer can start the same isolated services. Desktop manages the local Linux environment and bundles the Engine, command-line client and Compose. The Engine creates and runs containers. WSL 2 provides a Linux kernel on Windows. We can use the Windows CLI without installing a separate distribution or another Engine.

Checked 2026-12-26 against [Microsoft servicing](https://learn.microsoft.com/en-us/lifecycle/products/windows-11-home-and-pro), [build history](https://learn.microsoft.com/en-us/windows/release-health/windows11-release-information), [Docker requirements](https://docs.docker.com/desktop/setup/install/windows-install/) and the [WSL backend guide](https://docs.docker.com/desktop/features/wsl/). Windows 11 Pro 26H2 x64 build 26300.9550 is within servicing and above the 22631 minimum. The build is behind subsequent published updates. SLAT, firmware virtualization and 16 GiB installed RAM meet hardware requirements. WSL package 2.1.5 or newer and a working backend still need verification.

The [Desktop licensing page](https://docs.docker.com/subscription-billing/desktop-license/) includes personal and educational use in the free categories. Review the agreement personally at first launch. Reassess licensing before any organisational deployment. No paid trial, Kubernetes, additional engine or remote daemon is planned.

See [current status](../step-summaries/step-02B-container-runtime.md) before any setup.
