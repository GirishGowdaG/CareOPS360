# CareOps 360 | CO-003. Run on Windows as an ordinary user.
# Read-only inventory. Discovered applications are not started.
try {
    $computer = Get-CimInstance -ClassName Win32_ComputerSystem -ErrorAction Stop
    $operatingSystem = Get-CimInstance -ClassName Win32_OperatingSystem -ErrorAction Stop
    [pscustomobject]@{
        Windows = $operatingSystem.Caption
        Version = $operatingSystem.Version
        Architecture = $operatingSystem.OSArchitecture
        RAM_GiB = [math]::Round($computer.TotalPhysicalMemory / 1GB, 1)
        Free_RAM_GiB = [math]::Round($operatingSystem.FreePhysicalMemory / 1MB, 1)
        Logical_CPUs = $computer.NumberOfLogicalProcessors
        Hypervisor_present = $computer.HypervisorPresent
    } | Format-List
    Get-CimInstance -ClassName Win32_LogicalDisk -Filter 'DriveType = 3' |
        Select-Object DeviceID, @{Name='Free_GiB';Expression={[math]::Round($_.FreeSpace / 1GB, 1)}} |
        Format-Table -AutoSize
} catch {
    Write-Warning 'Check System > About and Storage in Windows Settings for missing details.'
}
$inventory = foreach ($tool in 'python','py','git','docker','psql','ollama','node','npm','code','wsl','java','databricks') {
    $candidate = Get-Command -Name $tool -CommandType Application -ErrorAction SilentlyContinue |
        Select-Object -First 1
    $state = 'Missing from PATH'
    $version = ''
    if ($candidate) {
        $state = 'Found'
        if ($candidate.Path -like '*\Microsoft\WindowsApps\*') { $state = 'Possible launcher alias' }
        if ($candidate.Version) { $version = $candidate.Version.ToString() }
    }
    [pscustomobject]@{Tool=$tool; Discovery=$state; FileVersion=$version}
}
$inventory | Format-Table -AutoSize
