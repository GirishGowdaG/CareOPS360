[CmdletBinding()]
param([Parameter(Mandatory)][string]$PythonPath,[Parameter(Mandatory)][string]$NodePath,[switch]$Start)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$web=Join-Path $root 'web'
$state=Join-Path $root 'checks/private/app.json'
$server=Join-Path $web 'node_modules/next/dist/bin/next'
if (Test-Path -LiteralPath $state) { throw 'A prior process record exists. Inspect that instance first.' }
if (-not $Start) { Write-Output 'Preview only. Starts the loopback API and Next.js on ports 8000 and 3000.'; return }
if (-not ($env:CAREOPS_USERS -and $env:CAREOPS_APP_DSN)) {throw 'Set private account hashes and restricted application DSN first.'}
foreach ($file in @($PythonPath,$NodePath,$server,(Join-Path $web '.next/BUILD_ID'))) {
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) {throw 'Missing executable or production build.'}
}
if (Get-NetTCPConnection -State Listen | Where-Object {$_.LocalPort -in 3000,8000}) {throw 'Project ports already in use.'}
New-Item -ItemType Directory -Path (Split-Path $state -Parent) -Force | Out-Null
$before=$env:PYTHONPATH
$owned=@()
try {
    $env:PYTHONPATH=Join-Path $root 'src'
    $api=Start-Process -FilePath $PythonPath -WorkingDirectory $root -ArgumentList '-m uvicorn services.api:app --host 127.0.0.1 --port 8000 --no-access-log' -PassThru -WindowStyle Hidden
    $owned+=@{pid=$api.Id;started=$api.StartTime.ToUniversalTime().Ticks.ToString();path=$api.Path}
    $ui=Start-Process -FilePath $NodePath -WorkingDirectory $web -ArgumentList 'node_modules/next/dist/bin/next start --hostname 127.0.0.1 --port 3000' -PassThru -WindowStyle Hidden
    $owned+=@{pid=$ui.Id;started=$ui.StartTime.ToUniversalTime().Ticks.ToString();path=$ui.Path}
} finally {
    $env:PYTHONPATH=$before
    if ($owned.Count) {ConvertTo-Json -InputObject $owned | Set-Content -LiteralPath $state}
}
Write-Output 'Open http://127.0.0.1:3000 after startup.'
