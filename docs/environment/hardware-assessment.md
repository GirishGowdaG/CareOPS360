# Windows host | 2026-12-25 UTC

Read-only CIM queries ran directly under Windows on the PC holding the checkout, outside the restricted shell. Windows reports a desktop chassis. These results describe only this PC. The owner confirmed this is the development PC.

| Observation | Result |
|---|---|
| OS and shell | Windows 11 Pro 10.0.26300, 64-bit, PowerShell 7.6.9 |
| Processor | Ryzen 5 8500G, six physical cores, twelve logical processors |
| Memory | Installed modules total 16 GiB. Windows reports 15.11 GiB physical, 4.67 GiB free at inspection |
| System disk | 452.17 GiB total, 194.73 free |
| Project disk | 500 GiB total, 486.66 free |
| Virtualisation | Firmware enabled, hypervisor absent, WSL status reports not installed |
| Graphics | Radeon 740M and GeForce RTX 4060. NVIDIA reported 8188 MiB total and 6069 MiB free. Integrated memory unverified |

The [Windows script](../../checks/CO-003_windows.ps1) reports OS-visible memory and converts free KiB to bytes first. Supplementary checks summed Win32_PhysicalMemory Capacity and ran `nvidia-smi --query-gpu=name,memory.total,memory.free --format=csv`. Free space and memory change throughout the day. No concurrent workload or GPU inference was measured.

The 2026-12-26 UTC repeat found 3.73 GiB RAM free, 188.94 GiB free on the system disk and 486.66 GiB free on the project disk. All seven proposed ports still had no TCP listener.
