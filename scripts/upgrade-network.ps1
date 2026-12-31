[CmdletBinding()]
param([switch]$Install)
$ErrorActionPreference='Stop'
$name='CareOps360-H01-Local'
$homeDir=Join-Path $env:LOCALAPPDATA 'CareOps360'
$python=Join-Path $homeDir 'runtime\Scripts\python.exe'
$old=Join-Path $homeDir 'app'
$root=Join-Path $homeDir 'network-v1'
$worker=Join-Path $root 'deployment\worker.py'
if (-not $Install) { Write-Output "Preview upgrade of $name from H01 to ten hospitals, preserving the trigger."; return }
$task=Get-ScheduledTask -TaskName $name -TaskPath '\'
if ($task.State -ne 'Ready' -or $task.Actions.Count -ne 1 -or $task.Actions[0].Execute -ne $python -or $task.Actions[0].WorkingDirectory -ne $old) { throw 'Review existing task before upgrade.' }
if (-not (Test-Path -LiteralPath (Join-Path $homeDir 'network-checkpoint.bin'))) { throw 'Run and verify the initial network transfer first.' }
& (Join-Path $PSScriptRoot 'install-worker.ps1') -Install -Network
$action=New-ScheduledTaskAction -Execute $python -Argument ('-I -B "'+$worker+'" --network') -WorkingDirectory $root
Set-ScheduledTask -TaskName $name -TaskPath '\' -Action $action | Select-Object TaskName,State
