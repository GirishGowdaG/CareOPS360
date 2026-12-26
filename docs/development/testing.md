# Test and troubleshoot

From the project root run `./scripts/run-tests.ps1`. It stops at the first failed command. The following direct checks work without activating the environment.

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -m pip check
& $py -m unittest discover -s tests -v
node tests/demo.cjs
& $py -m pytest -v --cov=careops360 --cov-report=term-missing
& $py -m ruff check .
& $py -m ruff format --check .
& $py -m mypy src/careops360
```

Unittest and pytest discover the same Python cases. The Node suite runs real offline handlers against a simulated page. Coverage includes subprocesses because the smoke tests invoke a fresh interpreter. The minimum statement target is 85%. To diagnose a gap, read the Missing column. Fix lint findings and review formatting changes before committing.

Run `./scripts/run-smoke.ps1` twice. Expect one valid H01 event with different IDs for the two runs and an unchanged file. Run `./scripts/run-smoke.ps1 -InputPath examples/H01_encounters.csv` to exercise malformed JSON. Check `$LASTEXITCODE` immediately. Zero means success, one means input failure and two means invalid configuration or command usage. Check the path, file permissions, strict timestamp and field types first. For configuration errors compare your local settings with [.env.example](../../.env.example). Never paste private configuration into a report.
