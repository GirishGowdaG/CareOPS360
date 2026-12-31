[CmdletBinding()]
param([switch]$Stop)
$ErrorActionPreference='Stop'
$state=Join-Path (Split-Path $PSScriptRoot -Parent) 'checks/private/app.json'
if (-not (Test-Path -LiteralPath $state)) {Write-Output 'No saved app processes.';return}
foreach ($entry in (Get-Content -LiteralPath $state -Raw | ConvertFrom-Json)) {
    $process=Get-Process -Id $entry.pid -ErrorAction SilentlyContinue
    if (-not $process) {continue}
    if ($process.StartTime.ToUniversalTime().Ticks.ToString() -ne $entry.started -or $process.Path -ne $entry.path) {throw 'Process identity changed. Refusing to stop it.'}
    $command=(Get-CimInstance Win32_Process -Filter "ProcessId=$($entry.pid)").CommandLine
    if ($command -notmatch 'uvicorn services\.api:app|node_modules/next/dist/bin/next start') {throw 'Unexpected command. Inspect manually.'}
    if ($Stop) {Stop-Process -InputObject $process} else {Write-Output "Preview process $($process.Id)"}
}
if ($Stop) {Remove-Item -LiteralPath $state}
