# Read-only. No applications launched and no identifiers or paths printed.
function Read-InventoryClass([string]$Class) {
    try { Get-CimInstance -ClassName $Class -ErrorAction Stop }
    catch { Write-Warning "$Class unavailable" }
}
function ConvertTo-InventoryGiB($Bytes) {
    if ($null -ne $Bytes) { [math]::Round($Bytes / 1GB, 2) }
}
$system = Read-InventoryClass Win32_ComputerSystem
$os = Read-InventoryClass Win32_OperatingSystem
$processors = Read-InventoryClass Win32_Processor
[pscustomobject]@{
    PowerShell = $PSVersionTable.PSVersion.ToString()
    Windows = $os.Caption
    Version = $os.Version
    Architecture = $os.OSArchitecture
    CPU = $processors.Name -join ', '
    Cores = if ($processors) { ($processors | Measure-Object NumberOfCores -Sum).Sum }
    Logical_CPUs = $system.NumberOfLogicalProcessors
    RAM_GiB = ConvertTo-InventoryGiB $system.TotalPhysicalMemory
    Free_RAM_GiB = if ($os) { ConvertTo-InventoryGiB ($os.FreePhysicalMemory * 1KB) }
    Hypervisor = $system.HypervisorPresent
    Firmware_virtualization = $processors.VirtualizationFirmwareEnabled
    GPU = (Read-InventoryClass Win32_VideoController).Name -join ', '
} | Format-List
# AdapterRAM can truncate large values. Leave VRAM unknown.
Read-InventoryClass Win32_LogicalDisk | Where-Object DriveType -eq 3 |
    Select-Object DeviceID, @{Name='Total_GiB';Expression={ConvertTo-InventoryGiB $_.Size}},
        @{Name='Free_GiB';Expression={ConvertTo-InventoryGiB $_.FreeSpace}} | Format-Table

$inventory = foreach ($tool in 'python','py','pip','git','code','docker','docker-compose',
    'psql','pg_isready','postgres','kafka-server-start','kafka-topics','java','node','npm',
    'ollama','wsl','databricks','nvidia-smi') {
    $app = Get-Command $tool -CommandType Application -ErrorAction SilentlyContinue |
        Select-Object -First 1
    $state = 'Undetected on PATH'
    if ($app) {
        $state = 'Found'
        if ($app.Path -like '*\WindowsApps\*') { $state = 'Possible alias' }
    }
    [pscustomobject]@{Tool=$tool; Discovery=$state; FileVersion=$app.Version}
}
$inventory | Format-Table -AutoSize
try {
    $services = Get-Service -Name 'postgres*' -ErrorAction Stop
    if ($services) { $services | Select-Object @{Name='Service';Expression={'PostgreSQL candidate'}},Status }
    else { 'No matching PostgreSQL service' }
} catch { 'PostgreSQL service discovery unavailable' }
try {
    $listeners = [Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners()
    foreach ($port in 5432,9092,8000,3000,11434,1025,8025) {
        "TCP $port listening = $($listeners.Port -contains $port)"
    }
} catch { 'Local listener information unavailable' }
