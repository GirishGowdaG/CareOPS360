# Verifying the local runtime

From the repository root in PowerShell 7 run:

```powershell
./scripts/check-runtime.ps1
$LASTEXITCODE
```

The [shared implementation](../../checks/CO-004B_runtime.ps1) inspects the Windows host, WSL version and status, CLI, Compose, local context, Linux Engine, WSL kernel and capacity. It never installs components. Probes time out after 12 seconds. If Desktop is starting, wait for its ready indicator, then retry up to three times about 15 seconds apart. Investigate persistent failure.

Once the read-only check passes, explicitly run twice:

```powershell
./scripts/run-container-smoke.ps1
$LASTEXITCODE
./scripts/run-container-smoke.ps1
$LASTEXITCODE
```

The first run may pull one official Linux hello-world image. Each run validates [Compose](../../infra/compose/compose.smoke.yaml), checks both Docker and Compose exit codes and greetings, then looks for leftover project containers. Each run command has a 120-second timeout. Expected exit codes are 0 for success, 2 for missing or unsupported runtime and 3 for configuration, execution or cleanup failures. WARNING and UNVERIFIED capacity messages require review. SKIPPED means no evidence was obtained.

Run `pwsh -NoProfile -File tests/runtime.tests.ps1` for simulated scenarios without Docker. Run the test in a child shell to isolate the fixtures. Existing Python tests remain independent. These mocks cannot certify Docker operation. See [troubleshooting](troubleshooting.md).
