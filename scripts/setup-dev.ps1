$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
try {
    if (-not (Test-Path -LiteralPath .venv)) {
        py -3.13 -m venv .venv
        if ($LASTEXITCODE) { throw 'Python 3.13 environment creation failed' }
    }
    $python = '.\.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $python)) { throw 'Incomplete .venv. Inspect it before continuing.' }
    & $python -I -c "import sys,pathlib; p=pathlib.Path('.venv').resolve(); sys.exit(0 if sys.version_info[:2]==(3,13) and sys.prefix!=sys.base_prefix and pathlib.Path(sys.prefix).resolve()==p and pathlib.Path(sys.executable).resolve().is_relative_to(p) and 'include-system-site-packages = false' in (p/'pyvenv.cfg').read_text().lower() else 1)"
    if ($LASTEXITCODE) { throw 'Expected isolated Python 3.13 in .venv. Existing files preserved.' }
    & $python -I -m pip --isolated install --disable-pip-version-check --index-url https://pypi.org/simple --only-binary=:all: -r requirements-dev.lock
    if ($LASTEXITCODE) { throw 'Locked dependency installation failed' }
    & $python -I -m pip --isolated install --no-index --no-build-isolation -e '.[dev]'
    if ($LASTEXITCODE) { throw 'Local package installation failed' }
    & $python -I -m pip check
    if ($LASTEXITCODE) { throw 'Dependency check failed' }
} finally { Pop-Location }
