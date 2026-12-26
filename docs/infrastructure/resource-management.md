# Memory and disk budget

See the [evidence table](../step-summaries/step-02B-container-runtime.md) for observed values. Measure Windows free RAM and disk before launch, after Docker settles and immediately after each smoke run. In Task Manager observe Docker Desktop and VmmemWSL working sets at idle. WSL may serve other distributions. A drop in free memory cannot be attributed entirely to Docker. Engine MemTotal is capacity, not consumption.

The [example](../../infra/wsl/wslconfig.example) proposes a 4 GiB ceiling, four logical CPUs and 2 GiB swap for later evaluation. With about four GiB available to Windows, a four GiB limit alone cannot preserve headroom. Keep roughly two GiB available as a planning margin. Voluntarily close unneeded browser tabs and editors if memory is low. Defer service tests if paging persists.

Do not apply the example automatically. A real .wslconfig affects all WSL 2 workloads and changes require a separate decision. Do not shut down other distributions. Measure first. Later, start PostgreSQL by itself before adding Kafka. Keep Ollama separate until measured. No project services belong in this step.

[Microsoft WSL configuration](https://learn.microsoft.com/en-us/windows/wsl/wsl-config) checked 2026-12-26.
