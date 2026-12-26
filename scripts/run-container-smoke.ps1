#Requires -Version 7.0
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '../checks/CO-004B_runtime.ps1')
exit (Test-CareOpsRuntime -Smoke)
