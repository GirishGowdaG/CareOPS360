param([ValidateSet('check','up','verify','stop')][string]$Action='check')
$ErrorActionPreference='Stop'
$compose=Join-Path $PSScriptRoot '../infra/compose.yaml'
function Invoke-CareOpsCompose { docker compose -f $compose @args; if ($LASTEXITCODE) { throw 'Compose failed' } }
if ($Action -eq 'stop') { Invoke-CareOpsCompose stop; return }
foreach ($digest in @($env:PG_DIGEST,$env:KAFKA_DIGEST,$env:MAILPIT_DIGEST)) { if ($digest -cnotmatch '^[0-9a-f]{64}$') { throw 'Verify and set all three SHA256 image digests' } }
Invoke-CareOpsCompose config --quiet
if ($Action -in 'check','up') {
  Get-CimInstance Win32_OperatingSystem | Select-Object FreePhysicalMemory
  Get-PSDrive -PSProvider FileSystem | Select-Object Name,Free
  if (Get-NetTCPConnection -State Listen | Where-Object { $_.LocalPort -in 15432,19092,11025,18025 }) { throw 'A project port is occupied' }
  if (Invoke-CareOpsCompose ps -aq) { throw 'Existing project detected. Inspect before starting.' }
}
if ($Action -eq 'up') { Invoke-CareOpsCompose up -d --no-recreate --wait --wait-timeout 120 }
if ($Action -in 'up','verify') {
  Invoke-CareOpsCompose exec -T db pg_isready -U postgres -d careops
  Invoke-CareOpsCompose exec -T kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:29092 --list
  Invoke-RestMethod 'http://127.0.0.1:18025/api/v1/info' | Out-Null
}
