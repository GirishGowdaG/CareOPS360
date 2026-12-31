[CmdletBinding()]
param([switch]$Install)
$ErrorActionPreference='Stop'
$name='CareOps360-H01-Local'
$homeDir=Join-Path $env:LOCALAPPDATA 'CareOps360'
$python=Join-Path $homeDir 'runtime\Scripts\python.exe'
$root=Join-Path $homeDir 'app'
$worker=Join-Path $root 'deployment\worker.py'
if (-not $Install) {
    Write-Output "Preview $name at 01:00 IST, current user only, missed starts enabled."
    return
}
if ((Get-TimeZone).Id -ne 'India Standard Time') { throw 'Review the schedule for this Windows time zone.' }
if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) {throw 'Task already exists. Review its action before changing it.'}
foreach ($path in @($python,$worker,(Join-Path $homeDir 'workspace.bin'),(Join-Path $homeDir 'oauth.bin'))) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw 'Missing project configuration.' }
}
$action=New-ScheduledTaskAction -Execute $python -Argument ('-I -B "'+$worker+'"') -WorkingDirectory $root
$trigger=New-ScheduledTaskTrigger -Daily -At '01:00'
$principal=New-ScheduledTaskPrincipal -UserId ([System.Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited
$settings=New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 85) -RestartCount 2 -RestartInterval (New-TimeSpan -Minutes 20) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName $name -Description 'CareOps360 synthetic H01 daily Volume sync and report verification' -Action $action -Settings $settings -Trigger $trigger -Principal $principal | Select-Object TaskName,State
