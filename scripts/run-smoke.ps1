param([string]$InputPath = 'examples/H01_admission.json')
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
try {
    & '.\.venv\Scripts\python.exe' -m careops360 smoke --input $InputPath
    exit $LASTEXITCODE
} finally { Pop-Location }
