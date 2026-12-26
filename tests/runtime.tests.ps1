#Requires -Version 7.0
# No Docker or WSL invocation. Only the CLI boundary and hardware discovery are replaced.
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '../checks/CO-004B_runtime.ps1')
function Show-CareOpsCapacity {}
function Invoke-CareOpsProbe {
    param($Tool, $Arguments, $Seconds)
    $command = $Arguments -join ' '
    $calls.Add($command)
    $reply = @{Code=0;Text=''}
    switch -Regex ($command) {
        '^--version$' {
            if ($Tool -eq 'wsl.exe') { $reply.Text = 'WSL version: 2.6.1.0' }
            elseif ($case -eq 'missing') { $reply.Code = 127 }
        }
        '^compose version' {
            $reply.Text='v2.40.1'
            if ($case -eq 'plugin') { $reply.Code=1 }
        }
        '^context show' { $reply.Text='desktop-linux' }
        '^context inspect' {
            $reply.Text = if ($case -eq 'remote') { 'tcp://example.invalid:1234' }
                else { 'npipe:////./pipe/dockerDesktopLinuxEngine' }
        }
        ' version --format' {
            $reply.Text='28.0.0 28.0.0'
            if ($case -eq 'offline') { $reply.Code=1 }
        }
        ' info --format' {
            $reply.Text = if ($case -eq 'windows') { 'windows 4 4294967296 Docker Desktop' }
                else { 'linux 4 4294967296 Docker Desktop 6.6-WSL2' }
        }
        ' config --quiet' { if ($case -eq 'config') { $reply.Code=1 } }
        ' run --rm' {
            $reply.Text='Hello from Docker!'
            if ($case -eq 'failed' -or ($case -eq 'compose' -and $command -match ' compose ')) {
                $reply.Code=1
            }
        }
        ' ps -aq' { if ($case -eq 'leftover') { $reply.Text='fixture' } }
    }
    return $reply
}

foreach ($name in 'DOCKER_HOST','DOCKER_TLS','DOCKER_TLS_VERIFY') {
    [Environment]::SetEnvironmentVariable($name,$null,'Process')
}
$cases = @{missing=2;plugin=2;remote=2;offline=2;windows=2;config=3;failed=3;compose=3;leftover=3;success=0}
foreach ($case in $cases.Keys) {
    $calls = [Collections.Generic.List[string]]::new()
    $code = Test-CareOpsRuntime -Smoke 6>$null
    if ($code -ne $cases[$case]) { throw "Unexpected status for $case ($code)" }
    if ($case -eq 'remote' -and ($calls -match '^--host')) { throw 'Remote endpoint contacted' }
    if ($case -in 'config','windows','missing','plugin','offline','remote' -and
        ($calls -match ' run --rm')) { throw "Unsafe execution for $case" }
    if ($case -eq 'success' -and @($calls -match ' run --rm').Count -ne 2) {
        throw 'Both smoke commands required'
    }
}
Write-Host "PASS $($cases.Count) simulated runtime scenarios"
