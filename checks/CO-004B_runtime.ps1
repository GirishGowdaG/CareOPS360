# PowerShell 7. Helpers return only status and captured text. Never print raw CLI errors.
function Invoke-CareOpsProbe {
    param([string]$Tool, [string[]]$Arguments, [int]$Seconds = 12)
    $app = Get-Command $Tool -CommandType Application -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if (-not $app) { return @{Code=127; Text=''} }
    $proc = [Diagnostics.Process]::new()
    try {
        $info = $proc.StartInfo
        $info.FileName = $app.Source
        $info.UseShellExecute = $false
        $info.CreateNoWindow = $true
        $info.RedirectStandardOutput = $true
        $info.RedirectStandardError = $true
        if ($Tool -eq 'wsl.exe') { $info.StandardOutputEncoding = [Text.Encoding]::Unicode }
        foreach ($arg in $Arguments) { $info.ArgumentList.Add($arg) }
        if ($Arguments[0] -eq '--host') {
            [void]$info.Environment.Remove('DOCKER_CONTEXT')
        }
        $info.Environment['COMPOSE_DISABLE_ENV_FILE'] = '1'
        [void]$info.Environment.Remove('COMPOSE_ENV_FILES')
        [void]$proc.Start()
        $out = $proc.StandardOutput.ReadToEndAsync()
        $err = $proc.StandardError.ReadToEndAsync()
        if (-not $proc.WaitForExit($Seconds * 1000)) {
            $proc.Kill()
            return @{Code=124; Text=''}
        }
        return @{Code=$proc.ExitCode; Text=$out.GetAwaiter().GetResult().Trim()}
    } catch {
        return @{Code=126; Text=''}
    } finally { $proc.Dispose() }
}

function Show-CareOpsCapacity {
    try {
        $os = Get-CimInstance Win32_OperatingSystem -ErrorAction Stop
        $free = [Math]::Round($os.FreePhysicalMemory / 1MB, 2)
        $status = if ($free -lt 4) { 'WARNING' } else { 'PASS' }
        Write-Host "$status Windows available RAM $free GiB"
        $disk = Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3' -ErrorAction Stop
        foreach ($volume in $disk) {
            Write-Host "PASS $($volume.DeviceID) free $([Math]::Round($volume.FreeSpace/1GB,2)) GiB"
        }
    } catch { Write-Host 'UNVERIFIED Windows capacity' }
}

function Test-CareOpsRuntime {
    param([switch]$Smoke)
    if (-not $IsWindows) { Write-Host 'FAIL Windows host required'; return 2 }
    Show-CareOpsCapacity
    $version = Invoke-CareOpsProbe wsl.exe @('--version')
    $status = Invoke-CareOpsProbe wsl.exe @('--status')
    $ready = $version.Code -eq 0 -and $status.Code -eq 0 -and
        $version.Text -match '(\d+\.\d+\.\d+(?:\.\d+)?)' -and [version]$Matches[1] -ge [version]'2.1.5'
    if ($ready) { Write-Host "PASS WSL $($Matches[1]) and status" }
    else { Write-Host 'FAIL WSL status or minimum package version 2.1.5' }

    $client = Invoke-CareOpsProbe docker.exe @('--version')
    if ($client.Code) {
        Write-Host 'FAIL Docker CLI unavailable'
        Write-Host 'SKIPPED Docker context, Engine, Compose and containers'
        return 2
    }
    Write-Host 'PASS Docker CLI'
    $compose = Invoke-CareOpsProbe docker.exe @('compose','version','--short')
    if ($compose.Code) { Write-Host 'FAIL Compose unavailable'; return 2 }
    if ($compose.Text -notmatch '^v?[0-9]+[.][0-9]+[.][0-9]+') {
        Write-Host 'FAIL Unknown Compose version'
        return 2
    }
    Write-Host "PASS Compose $($Matches[0])"
    if ($env:DOCKER_HOST -or $env:DOCKER_TLS_VERIFY -or $env:DOCKER_TLS) {
        Write-Host 'FAIL Docker endpoint override detected'
        return 2
    }
    $context = Invoke-CareOpsProbe docker.exe @('context','show')
    if ($context.Code -or $context.Text -notin 'default','desktop-linux') {
        Write-Host 'FAIL Unrecognised local context'
        return 2
    }
    $endpoint = Invoke-CareOpsProbe docker.exe @('context','inspect',$context.Text,
        '--format','{{.Endpoints.docker.Host}}')
    if ($endpoint.Code -or $endpoint.Text -notin 'npipe:////./pipe/docker_engine',
        'npipe:////./pipe/dockerDesktopLinuxEngine') {
        Write-Host 'FAIL Expected a local Docker Desktop named pipe'
        return 2
    }
    Write-Host "PASS Local context $($context.Text)"
    # Pin all subsequent calls to the verified local pipe.
    $local = @('--host', $endpoint.Text)
    $engine = Invoke-CareOpsProbe docker.exe ($local + @('version','--format',
        '{{.Client.Version}} {{.Server.Version}}'))
    if ($engine.Code -or $engine.Text -notmatch '^([\d.]+) ([\d.]+)$') {
        Write-Host 'FAIL Docker server unavailable'
        return 2
    }
    Write-Host "PASS Client $($Matches[1]) server $($Matches[2])"
    $info = Invoke-CareOpsProbe docker.exe ($local + @('info','--format',
        '{{.OSType}} {{.NCPU}} {{.MemTotal}} {{.OperatingSystem}} {{.KernelVersion}}'))
    if ($info.Code -or $info.Text -notmatch '^linux ([1-9]\d*) ([1-9]\d*) Docker Desktop .*WSL2') {
        Write-Host 'FAIL Linux Docker Desktop WSL 2 backend unverified'
        return 2
    }
    Write-Host "PASS Linux on WSL 2, CPUs $($Matches[1]), capacity $([math]::Round([double]$Matches[2]/1GB,2)) GiB"
    if (-not $ready) { return 2 }
    if (-not $Smoke) { Write-Host 'SKIPPED Container execution (opt in separately)'; return 0 }
    return Invoke-CareOpsSmoke $local
}

function Invoke-CareOpsSmoke {
    param([string[]]$LocalArgs)
    $file = Join-Path $PSScriptRoot '../infra/compose/compose.smoke.yaml'
    $project = 'careops360-smoke-' + [guid]::NewGuid().ToString('N')
    $compose = $LocalArgs + @('compose','-p',$project,'-f',$file)
    $config = Invoke-CareOpsProbe docker.exe ($compose + @('config','--quiet'))
    if ($config.Code) { Write-Host 'FAIL Compose configuration'; return 3 }
    Write-Host 'PASS Compose configuration'
    $image = 'docker.io/library/hello-world@sha256:5e22040d441e5fb3aed38368acbe8486b575d7018df38dbdfbc7311fbb2ef3a9'
    foreach ($mode in 'Docker','Compose') {
        $command = if ($mode -eq 'Docker') {
            $LocalArgs + @('run','--rm','--network','none','--read-only','--cap-drop','ALL',$image)
        } else {
            $compose + @('run','--rm','--no-deps','-T','hello')
        }
        $result = Invoke-CareOpsProbe docker.exe $command 120
        if ($result.Code -or $result.Text -notmatch 'Hello from Docker!') {
            Write-Host "FAIL $mode smoke (exit $($result.Code)), check project $project"
            return 3
        }
        Write-Host "PASS $mode exit 0, Hello from Docker!"
    }
    # --rm removes each one-shot container. No network or volume is declared.
    $remaining = Invoke-CareOpsProbe docker.exe ($LocalArgs + @('ps','-aq','--filter',
        "label=com.docker.compose.project=$project"))
    if ($remaining.Code -or $remaining.Text) {
        Write-Host "FAIL Verify cleanup for $project"
        return 3
    }
    Write-Host 'PASS No Compose smoke containers remain'
    return 0
}
