# Runtime troubleshooting

| Symptom | Safe response |
|---|---|
| Disk bad blocks or CRC read failures | Stop new installations. Back up irreplaceable files to separate storage, verify copies and seek hardware support before restart or repair. See [Microsoft storage guidance](https://support.microsoft.com/en-us/windows/experience/storage-filemanagement/what-to-do-about-a-critical-warning-for-a-storage-device). |
| WSL launcher exists but returns missing | Check for a pending installation and restart requirement. Follow [WSL recovery](wsl-setup.md) after storage clearance. |
| CLI missing | Check Desktop installation and open a fresh PowerShell window. |
| Server timeout | Start Desktop manually. Check the WSL backend and bounded retry steps. Avoid factory reset. |
| Context rejected | Review environment overrides and select a known local Desktop connection yourself. Never run the smoke test on a remote daemon. |
| Compose missing or config invalid | Confirm Desktop's Compose plugin and compare the tracked YAML with Git. |
| Wrong OS or kernel | Inspect Linux container mode and the WSL 2 backend before continuing. |
| Pull or container failure | Check Docker Hub connectivity and the reported exit code. A timeout can leave server-side work pending. |
| Interrupted smoke | Inspect only the reported project with Docker Desktop or the Compose project label. Stop and remove only confirmed test containers by their exact IDs. Do not prune or remove shared images or volumes. |
