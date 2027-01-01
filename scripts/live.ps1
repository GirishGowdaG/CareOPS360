param([ValidateSet('start','stop','show','index','stack','build','web','api','feed')][string]$Action='start')
$ErrorActionPreference='Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$env:PYTHONPATH="$pwd;$pwd\src"
$env:PYTHONDONTWRITEBYTECODE='1'
$env:NEXT_TELEMETRY_DISABLED='1'
$dir="$env:LOCALAPPDATA\CareOps360\live"
$python="$env:LOCALAPPDATA\CareOps360\runtime\Scripts\python.exe"
$node="$dir\node.exe"
function Invoke-LocalModule($mode) {
    & $python -m deployment.local_network $mode
    if($LASTEXITCODE){throw "Failed $mode"}
}
function Start-CareOpsComponent($name,$exe,$arguments,$folder) {
    $state="$dir\$name.json"
    if(Test-Path $state) {
        $record=Get-Content $state -Raw | ConvertFrom-Json
        $process=Get-Process -Id $record.id -ErrorAction SilentlyContinue
        if($process -and $process.StartTime.ToFileTimeUtc().ToString() -eq $record.started) {
            if($Action -eq 'stop'){
                Get-CimInstance Win32_Process -Filter "ParentProcessId=$($record.id)" |
                    Where-Object { $_.Name -eq 'python.exe' -and $_.CommandLine -match 'deployment.local_network (serve|feed)' } |
                    ForEach-Object { Stop-Process -Id $_.ProcessId }
                if(-not $process.HasExited){ Stop-Process -Id $record.id -ErrorAction SilentlyContinue }
            }
            return
        }
    }
    if($Action -eq 'stop'){return}
    $proc=Start-Process -FilePath $exe -ArgumentList $arguments -WorkingDirectory $folder -WindowStyle Hidden -PassThru -RedirectStandardError "$dir\$name.err" -RedirectStandardOutput "$dir\$name.log"
    @{id=$proc.Id;started=$proc.StartTime.ToFileTimeUtc().ToString()} | ConvertTo-Json | Set-Content $state
    Start-Sleep -Seconds 2
    if($proc.HasExited){throw "Check $dir\$name.err"}
}
if($Action -in 'show','index','stack'){Invoke-LocalModule $Action;return}
if($Action -eq 'build'){
    Copy-Item web\app "$dir\web" -Recurse -Force
    Copy-Item web\package*.json,web\next.config.mjs "$dir\web" -Force
    Set-Location "$dir\web"
    & $node node_modules/next/dist/bin/next build --webpack
    if($LASTEXITCODE){throw 'Build failed'}
    return
}
if($Action -eq 'start'){
    Invoke-LocalModule stack
    docker start careops360-ollama
    if($LASTEXITCODE){Write-Warning 'Ollama offline. Only census and alerts are available.'}
}
if($Action -in 'api','start','stop'){Start-CareOpsComponent api $python '-m deployment.local_network serve' $pwd.Path}
if($Action -in 'web','start','stop'){Start-CareOpsComponent web $node 'node_modules/next/dist/bin/next start --hostname 127.0.0.1 --port 3000' "$dir\web"}
if($Action -in 'feed','start','stop'){Start-CareOpsComponent feed $python '-u -m deployment.local_network feed' $pwd.Path}
