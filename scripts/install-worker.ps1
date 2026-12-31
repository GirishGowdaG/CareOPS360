[CmdletBinding()]
param([switch]$Install,[switch]$Network,[switch]$Online)
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
$root=Join-Path $env:LOCALAPPDATA 'CareOps360\app'
if ($Network) { $root=Join-Path $env:LOCALAPPDATA 'CareOps360\network-v1' }
if ($Online) { $root=Join-Path $env:LOCALAPPDATA 'CareOps360\network-online-v9' }
if (-not $Install) { Write-Output 'Preview only. Installs project code in the current user profile.'; return }
if (Test-Path -LiteralPath $root) {throw 'Existing worker detected. Review before replacing it.'}
$files=@('integration/fixture.py','infra/compose.yaml','infra/desktop.yaml','infra/images.env','examples/H01_flow.jsonl','examples/release_controls.json','databricks/05_desktop.py','databricks/06_network.py','databricks/07_lakehouse.py')
if ($Online) { $files+=@('hosted/app.yaml','hosted/server.py','hosted/requirements.txt','hosted/index.html','hosted/app.css','hosted/assistant.py','hosted/guide.json') }
foreach($folder in @('deployment','src/careops360','pipeline','services','migrations')) {
    foreach ($file in (Get-ChildItem -LiteralPath (Join-Path $repo $folder) -File -Recurse | Where-Object {$_.Extension -in '.py','.sql'})) {
        $files+=$file.FullName.Substring($repo.Length+1)
    }
}
foreach($relative in $files) {
    $source=Join-Path $repo $relative
    $dest=Join-Path $root $relative
    New-Item -ItemType Directory -Path (Split-Path $dest -Parent) -Force | Out-Null
    Copy-Item -LiteralPath $source -Destination $dest -ErrorAction Stop
    if ((Get-FileHash -LiteralPath $source).Hash -ne (Get-FileHash -LiteralPath $dest).Hash) { throw 'Installation checksum failure.' }
}
Write-Output "Verified $($files.Count) worker files."
