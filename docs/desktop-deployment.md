# Windows daily operations

The installed task also publishes the [private React and FastAPI dashboard](online-dashboard.md) from network-online-v9 after the network release. The original network-v1 instructions below describe the preceding installation.

## Active ten-hospital workflow

The existing **CareOps360-H01-Local** task now covers H01 through H10. It runs at 01:00 IST under the signed-in Windows account. Keep the computer awake and online with Docker Desktop available. Windows can start a missed run later. Each invocation processes up to three outstanding dates in order. Failures retry twice at 20-minute intervals. Free Edition compute limits and an expired login can delay processing.

1. At 00:30 IST **CareOps360 network daily** processes completed days in the cloud. The [lakehouse guide](lakehouse.md) describes the star schema, training, monitoring and promotion checks. This job uses generated hospital feeds and runs independently of the local Kafka demo.
2. At 01:00 IST Windows independently verifies the completed day's synthetic feeds, checks the Volume bundle and reads a matching release from recent successful job outputs. It submits a date-specific catch-up job only if no matching output is found.
3. The job verifies all 70 hospital and date combinations before a single Delta merge into `network_daily`. Each row carries the site metrics, so filter to horizon 1 when adding up actual admissions. On replay the job reads back the saved predictions. The worker verifies the results and commits seven report sections per hospital in one PostgreSQL transaction before advancing its own checkpoint.
4. Open **CareOps360 - Daily operations and forecasts** in Databricks Dashboards. The query selects the latest cutoff. Refresh an open tab to see new results. Days +1 through +7 follow the date shown in each row. The weekly card rounds the sum of all 70 predictions. Values are synthetic learning examples and have no clinical use.

On 31 December 2026 the first run and a replay verified the 30 December release. Chrome showed 10 hospitals, 191 admissions and 1,304 predicted admissions for 31 December through 6 January. PostgreSQL returned 70 reports after replay. A manual same-day task start returned 0. The first Windows automatic trigger completed successfully on 1 January. The new 00:30 job was verified by an automatic-mode replay.

### Original bootstrap only

For an existing upgraded deployment, use the [lakehouse runbook](lakehouse.md). The commands below refer to a new workspace after H01 setup.

After the original setup below, use the project Python runtime in the repository root with the repository and src on PYTHONPATH.

~~~powershell
python -m deployment.network --setup
python -m deployment.network
python -m deployment.lakeflow --trial
# Wait for successful validation before the following commands.
python -m deployment.lakeflow --promote
python -m deployment.network_dashboard
.\scripts\upgrade-network.ps1 -Install
Get-ScheduledTaskInfo -TaskName CareOps360-H01-Local
~~~

Run these steps in order and stop on failure. The upgrade checks the existing action and installs a verified private copy in network-v1. It keeps the old app directory for rollback. To revert, point the same task back to the original app working directory and worker without the --network argument. To restore the H01 dashboard run `python -m deployment.dashboard`. Keep both checkpoints and the protected workspace configuration private.

For a failed day check daily.log under the user project directory and the Lakeflow run. Resolve the cause and start the same task again. An already completed date is skipped. A conflicting file or existing report stops the run for inspection.

## Original H01 installation and historical checks

On 31 December 2026 the private Windows installation ran a full H01 transfer. The original task was **CareOps360-H01-Local**. The original private Databricks dashboard was **CareOps360 - H01 daily operations**. The original cloud job was **CareOps360 desktop daily**. Find them under Dashboards and Jobs & Pipelines in the same Free Edition workspace. No workspace URL, token, local account name or data export belongs in Git.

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

The original daily task was a synthetic demonstration. It verifies the first 13 persisted Kafka deliveries against the H01 example and preserves their original stay timestamps. It generates matching synthetic CSV, finance, patient and pharmacy inputs locally. Lab dates, billing dates and a sample collection amount move with the business date. It does not pull new hospital records or retrain the forecast each night. Separate connected tests cover genuine REST pagination, patient table extraction and ten-hospital forecasts.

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
