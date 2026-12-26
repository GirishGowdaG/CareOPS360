# Python setup | Step 02A

Use Windows PowerShell from the existing repository root. Python 3.13 and Node.js 18+ must already be available. The first install needs access to PyPI. A virtual environment keeps this project's dependencies separate from global packages and other projects.

```powershell
./scripts/setup-dev.ps1
./scripts/run-smoke.ps1
./scripts/run-tests.ps1
```

Setup checks the project interpreter, creates .venv only if absent, installs pinned wheels and registers the source in editable mode. Repeating setup reuses a compatible environment. If the interpreter check fails, inspect pyvenv.cfg and the launcher before making changes. Never delete an unknown environment. If downloads fail, verify connectivity to PyPI. Do not switch interpreters or disable certificate checks.

If scripts are restricted, leave policy unchanged. For a new checkout without .venv, run the first command once. For an existing environment, verify isolation before installing.

```powershell
py -3.13 -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -I -c "import sys,pathlib; p=pathlib.Path('.venv').resolve(); assert sys.version_info[:2]==(3,13) and sys.prefix!=sys.base_prefix and pathlib.Path(sys.prefix).resolve()==p and pathlib.Path(sys.executable).resolve().is_relative_to(p)"
& $py -I -m pip --isolated install --index-url https://pypi.org/simple --only-binary=:all: -r requirements-dev.lock
& $py -I -m pip --isolated install --no-index --no-build-isolation -e '.[dev]'
& $py -m pip check
& $py -m careops360 smoke --input examples/H01_admission.json
```

Stop at any error. No activation, private .env, service or cloud connection is needed. An import error usually means the editable installation was skipped or the wrong interpreter ran. See [dependencies](dependency-management.md) and [tests](testing.md).
