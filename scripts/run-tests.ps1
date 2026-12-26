$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
try {
    $python = '.\.venv\Scripts\python.exe'
    & $python -m pip check
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
    & $python -m unittest discover -s tests -v
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
    node tests/demo.cjs
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
    & $python -m pytest -v --cov=careops360 --cov-report=term-missing
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
    & $python -m ruff check .
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
    & $python -m ruff format --check .
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
    & $python -m mypy src/careops360
    exit $LASTEXITCODE
} finally { Pop-Location }
