[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$PythonPath,
    [Parameter(Mandatory)][string]$Stage,
    [Parameter(Mandatory)][string]$Lake,
    [switch]$Apply
)
$ErrorActionPreference = 'Stop'
$prior = $env:PYTHONPATH
Push-Location -LiteralPath (Split-Path $PSScriptRoot -Parent)
try {
    $env:PYTHONPATH = Join-Path (Get-Location) 'src'
    $arguments = @('-m','pipeline.daily',$Stage,$Lake)
    if ($Apply) { $arguments += '--apply' }
    & $PythonPath @arguments
    if ($LASTEXITCODE -ne 0) { throw "Batch failed. Keep the staged files for recovery." }
} finally {
    $env:PYTHONPATH = $prior
    Pop-Location
}
