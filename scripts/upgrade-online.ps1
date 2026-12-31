[CmdletBinding()]
param([Parameter(Mandatory)][string]$Bundle,[switch]$Install)
$ErrorActionPreference='Stop'
$name='CareOps360-H01-Local'
$homeDir=Join-Path $env:LOCALAPPDATA 'CareOps360'
$python=Join-Path $homeDir 'runtime\Scripts\python.exe'
$root=Join-Path $homeDir 'network-online-v9'
$worker=Join-Path $root 'deployment\worker.py'
$previous=@('network-v1','network-online-v1','network-online-v2','network-online-v3','network-online-v4','network-online-v5','network-online-v6','network-online-v7','network-online-v8') |
    ForEach-Object { Join-Path $homeDir $_ }
if (-not $Install) { Write-Output "Preview upgrade of $name to include online publishing, preserving the trigger."; return }
$task=Get-ScheduledTask -TaskName $name -TaskPath '\'
if ($task.State -ne 'Ready' -or $task.Actions.Count -ne 1 -or $task.Actions[0].Execute -ne $python -or $task.Actions[0].WorkingDirectory -notin $previous) { throw 'Review existing task before upgrade.' }
if (-not (Test-Path -LiteralPath (Join-Path $homeDir 'online.bin'))) { throw 'Run and verify the initial online deployment first.' }
& (Join-Path $PSScriptRoot 'install-worker.ps1') -Install -Online
$dest=Join-Path $root 'hosted\app.js'
Copy-Item -LiteralPath $Bundle -Destination $dest
if ((Get-FileHash -LiteralPath $Bundle).Hash -ne (Get-FileHash -LiteralPath $dest).Hash) {throw 'App bundle checksum failed.'}
$action=New-ScheduledTaskAction -Execute $python -Argument ('-I -B "'+$worker+'" --network --online') -WorkingDirectory $root
Set-ScheduledTask -TaskName $name -TaskPath '\' -Action $action | Select-Object TaskName,State
