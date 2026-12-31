# Windows daily operations

On 31 December 2026 the private Windows installation ran a full H01 transfer. The installed task is **CareOps360-H01-Local**. The private Databricks dashboard is **CareOps360 - H01 daily operations**. The cloud job is **CareOps360 desktop daily**. Find them under Dashboards and Jobs & Pipelines in the same Free Edition workspace. No workspace URL, token, local account name or data export belongs in Git.

## What was measured

| Boundary | Observation |
|---|---|
| Docker Desktop | Linux engine 29.8.1 on WSL 2. Two pinned hello-world containers ran and were removed |
| Local services | PostgreSQL with pgvector, Kafka and Mailpit started on loopback in project careops360-pc |
| Event replay | 13 Kafka deliveries, 11 applied changes, nine of ten H01 beds occupied, one Mailpit message |
| Upload | Five synthetic files and their manifest transferred to a managed Volume and verified by reading them back |
| Cloud result | 54 input rows for 30 December 2026. A finite serverless notebook verified controls and merged one dated row into daily_metrics |
| Return path | Six scoped reports committed to local PostgreSQL. The application role read the published records |
| AI/BI | Published with viewer permissions. Six saved counters. Dataset SQL returned occupancy 90%, collections 78%, claims rejected 20%, median lab time 3 h, P90 4.6 h and zero stock-outs |
| Task Scheduler | Interactive user, normal privileges. Manual invocation returned 0. It recognized that the completed day was already current. First scheduled trigger was 1 January 2027 at 01:00 IST |

The daily task is a synthetic demonstration. It verifies the first 13 persisted Kafka deliveries against the H01 example and preserves their original stay timestamps. It generates matching synthetic CSV, finance, patient and pharmacy inputs locally. Lab dates, billing dates and a sample collection amount move with the business date. It does not pull new hospital records or retrain the forecast each night. Separate connected tests cover genuine REST pagination, patient table extraction and ten-hospital forecasts.

## Daily behavior

The worker processes the prior India-local day. It starts Docker Desktop if needed and brings up only the named Compose project. The configured memory limits are 480 MiB for Kafka, 224 MiB for PostgreSQL and 64 MiB for Mailpit. Keep the PC signed in, connected and awake at 01:00 IST for an on-time run. Missed starts are enabled. Each execution handles up to three outstanding dates. It skips a date only after a successful cloud comparison and local transaction. Two retries are configured at 20-minute intervals. Overlapping instances are ignored.

The worker runs from a private snapshot in `%LOCALAPPDATA%\CareOps360\app`. Its interpreter and Python installation live under the same parent. It does not execute a changing Git checkout. OAuth, local role passwords, workspace settings and the checkpoint are stored separately with Windows user encryption. The outbox contains synthetic data only. A stopped Docker stack will restart on the next pending task. No other Docker projects or WSL settings are managed here.

Check the task and the project log in PowerShell.

~~~powershell
Get-ScheduledTaskInfo -TaskName CareOps360-H01-Local
Get-Content "$env:LOCALAPPDATA\CareOps360\daily.log" -Tail 10
docker ps --filter label=com.docker.compose.project=careops360-pc
~~~

To retry a missed day, use `Start-ScheduledTask -TaskName CareOps360-H01-Local`. The task does not prompt for OAuth in the background. If access expires, run the following interactively from a reviewed checkout using the same workspace origin. Never paste an access token into the terminal.

~~~powershell
$env:PYTHONPATH = "$PWD;$PWD\src"
$python = "$env:LOCALAPPDATA\CareOps360\runtime\Scripts\python.exe"
& $python -m deployment.client $env:DATABRICKS_HOST
~~~

To pause or resume, use `Disable-ScheduledTask -TaskName CareOps360-H01-Local` or `Enable-ScheduledTask -TaskName CareOps360-H01-Local`. To retire the schedule, first inspect its action and owner, then use `Unregister-ScheduledTask -TaskName CareOps360-H01-Local` and review the prompt. Do not delete the project volumes or reset WSL. If reports disagree, keep the checkpoint and original outbox intact. Compare the job output, local report digest and source hashes before retrying. An existing different file is never overwritten.

## Provisioning notes

Use Python 3.13 in the private runtime and install requirements-desktop.in. The approved setup uses a user-scoped Python environment. Use the existing [Lakeflow lab](lakeflow-evidence.md) first. The desktop workflow requires exactly one matching H01 lab and one available serverless warehouse. The lab supplies its immutable archive and source controls.

1. Use deployment.client for the private sign-in. Use deployment.client.store from an interactive Python session to provision a new random database password under database.bin on a fresh installation only. Do not replace existing credentials.
2. Use the two Compose files infra/compose.yaml and infra/desktop.yaml together with infra/images.env, project name careops360-pc and a process-scoped PG_BOOTSTRAP_PASSWORD. On a new project prepare the isolated Kafka data folder for UID 1000 as in the verification workflow. The desktop containers use persistent named volumes.
3. Run `python -m deployment.bootstrap` once against the dedicated fresh project. This applies the schema, creates app and writer roles and verifies the synthetic Kafka flow. Run `python -m deployment.dashboard`, then `python -m deployment.daily --setup` and `python -m deployment.daily` to configure and exercise the transfer. Inspect the published dashboard through the authenticated workspace.
4. Run scripts/install-worker.ps1 and scripts/install-daily.ps1 with the Install switch only for the initial setup. Both refuse to replace an existing installation. After reviewed code updates, pause the task and verify the changed worker files before updating the private copy.

The application server, local model inference and the forecast training environment do not run as background desktop services. Databricks Free Edition quotas and availability can delay runs. The SQL, saved configuration and all six visible values were checked in the published dashboard in Chrome.
