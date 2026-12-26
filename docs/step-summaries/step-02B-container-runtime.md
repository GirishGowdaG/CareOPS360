# Step 02B | CO-004B | In progress

**Hold further installations.** The Windows host reported repeated disk bad-block events and a reproducible CRC read failure in a system module. Both local volumes share the affected physical drive. Back up important data to independent storage and resolve the storage issue before rebooting or resuming. A pending restart indicator was observed. Its cause is unconfirmed.

## Evidence | 2026-12-26 UTC

| Check | Command | Expected | Actual | Status | Environment | Remaining action |
|---|---|---|---|---|---|---|
| Baseline | scripts/run-tests.ps1 | Green | 20 Python tests and Node passed | PASS | Windows, existing venv | Retained |
| Admission correction | scripts/run-tests.ps1 | Fail duplicate names without disclosure | 21 tests, 55 subtests, 147/147 statements, Ruff, mypy, Node and pip passed | PASS | Windows | Keep regressions |
| Local application | scripts/run-smoke.ps1 | One valid H01 | 1 valid, 0 rejected | PASS | Windows | None |
| Compatibility | CIM and Windows version | Supported x64 host | 26H2 Pro, SLAT and firmware virtualization enabled, hypervisor inactive | WARNING | Windows | Resolve host issue |
| Capacity before Docker | scripts/check-runtime.ps1 | Record baseline | 3.67 GiB free RAM, 197.44 GiB system and 486.42 GiB project disk free | WARNING | Windows | Recheck headroom |
| WSL | wsl --status, --version, --list --verbose | WSL 2 available | Exit 50, 1 and 1. Launcher reports missing. Elevated no-distribution install still pending at last check | FAIL | Windows | Recheck after host recovery |
| Desktop | Get-AuthenticodeSignature | Valid Docker publisher | Downloaded official x64 installer 4.103.0.249122, valid Docker Inc signature. Installation deferred | SKIPPED | Windows | Revalidate after recovery |
| Docker and Compose | scripts/check-runtime.ps1 | Local Linux server and plugin | CLI missing, exit 2. Context and server unverified | FAIL | Windows | Install and verify |
| Container and Compose | scripts/run-container-smoke.ps1 | Two successful runs, no leftovers | Exit 2 before execution. No image pulled or container created | SKIPPED | Windows | Validate YAML and repeat both checks |
| CPU, memory and disk after start | Docker info and Task Manager | Record capacity and idle usage | No running engine measured | UNVERIFIED | Windows | Measure later |
| Runtime fixtures | pwsh -NoProfile -File tests/runtime.tests.ps1 | Correct exits and fail-closed behavior | 10 simulated scenarios passed | PASS | PowerShell 7 | Live tests separate |

## Resume in order

1. Resolve the [storage warning](../infrastructure/troubleshooting.md) and check the existing installer state. Do not stack installations. Only the owner restarts the computer.
2. Review the [decision](../infrastructure/container-runtime-decision.md), [WSL checks](../infrastructure/wsl-setup.md) and [Desktop steps](../infrastructure/docker-setup.md).
3. Repeat [runtime verification](../infrastructure/runtime-verification.md), record [resource measurements](../infrastructure/resource-management.md) and review the [container lifecycle](../infrastructure/docker-commands.md).
4. Update results and Git history. Leave step-02b-v0.4.1 unpublished until all live checks pass. Step 02C has not begun.
