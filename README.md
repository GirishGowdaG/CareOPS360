# CareOps 360

CareOps 360 is a hospital operations demo using synthetic data. It combines live bed occupancy, local policy search and daily reporting with seven-day forecasts for ten hospitals.

See the [delivery review](docs/delivery-review.md) for verified pipelines, tool choices and remaining customer release gates.

## Live desktop dashboard

Follow the [local network guide](docs/live-network.md) for H01 through H10. A Python simulator sends admissions, transfers and discharges through Kafka to PostgreSQL. Staff can watch bed counts and acknowledge alerts in Next.js. Staff and patients can ask the local Ollama assistant questions using separate pgvector policy collections. The Windows task reconciles PostgreSQL deliveries and uploads them to a Unity Catalog Volume. Auto Loader, Delta and [dbt](analytics/dbt_project.yml) turn the events into daily ward counts. The admin summary and AI/BI show the latest checked ward results.

## Online dashboard

Open **careops360-network** in Databricks Apps and sign in with the workspace owner account. The private React and FastAPI app covers ten synthetic hospitals. Explore patient flow, labs, finance, inventory, a simulated maintenance calendar, seven-day ML forecasts and data quality. Choose Admin, Hospital staff or Patient after workspace sign-in. The three demo accounts span all ten sites. Admin opens a network summary with attendance reports, duty coverage, occupied beds, collections, estimated costs and operating alerts. Staff and patients each have five main sections. Hospital staff can check a seven-day duty roster, simulate attendance, review assigned cases, complete daily tasks and hand over open work. The patient portal includes fictional visit timelines, reports, appointments, prescriptions and itemised bills. Ask free-text questions and follow-ups with source citations. The Windows task publishes each new daily report. Free Edition can stop the app after 24 hours. See the [access and deployment guide](docs/online-dashboard.md).

## Daily operations

At 00:30 IST the [Lakeflow job](databricks/07_lakehouse.py) processes the previous day for H01 through H10. It generates synthetic inputs if needed and validates 365 days in Delta. Seven fact and seven dimension views support analysis. MLflow tracks the shared Random Forest, weekly baseline comparison and demand drift. Unity Catalog stores model versions.

At 01:00 IST Windows verifies five simulated feeds per hospital and reuses a matching successful cloud run or requests catch-up. See the [current architecture, diagram comparison and recovery guide](docs/lakehouse.md).

The job writes 70 predictions to Delta. The AI/BI dashboard reads the latest reporting date. PostgreSQL receives seven report sections for each hospital. Repeating the same day checks the saved results without duplicating them.

| Task | Start here |
|---|---|
| Run or troubleshoot the daily workflow | [Windows deployment](docs/desktop-deployment.md) |
| Inspect the transfer and forecasting code | [Worker](deployment/network.py), [Lakeflow notebook](databricks/07_lakehouse.py), [model](pipeline/network_model.py) |
| Review the published dashboard queries | [AI/BI definition](deployment/network_dashboard.py) |
| Run the connected services and H01 demo | [Operator guide](docs/operations.md) |
| Review the data model and architecture | [Tables and relationships](docs/model/README.md), [architecture diagram](docs/CareOps360_HLD_v0.2.1.png) |
| Check the 26 acceptance scenarios | [Requirements](docs/CareOps360_CO-001_Requirements_v0.2.1.md), [results](docs/acceptance.csv) |
| Check model evaluation and recovery | [Model card](docs/model-card.md), [Lakeflow evidence](docs/lakeflow-evidence.md) |

## Verification

The [connected tests](https://github.com/GirishGowdaG/CareOPS360/actions/runs/53007960984) and [local model evaluation](https://github.com/GirishGowdaG/CareOPS360/actions/runs/52995157124) passed on synthetic examples. The daily network run and replay are documented in the Windows guide. These exercises do not establish clinical suitability.

For a quick local check with Python 3.13 and Node.js installed, run these PowerShell commands from the repository root.

```powershell
./scripts/setup-dev.ps1
./scripts/run-smoke.ps1
./scripts/run-tests.ps1
```

Expect one synthetic admission at 04:30 UTC. See the [Python setup guide](docs/development/python-setup.md) for prerequisites.

## Reproduce the discharge check

Open [the offline H01 simulation](CareOps360_H01_demo.html) in a browser.

1. Click **Admit patient** twice. ENC-009 occupies B09 and ENC-010 occupies B10.
2. Select **ENC-009** and click **Discharge patient**, then **Replay event**. B09 stays free, ENC-010 stays in B10 and occupancy remains 9/10.
3. Choose **Two admissions** and **Check daily file**. Both historical admissions count once even though one patient has left.

## Check the independent inputs

The daily sample is a separate synthetic input. Use **Inspect sample rows** to view its contents. The button recalculates a preview for the selected sample. No preview changes beds or persists to a warehouse.

| Start after Reset | Daily CSV sample | Expected check |
|---|---|---|
| Admit once | One admission | One confirmed stay |
| Admit once | Empty file | Missing CSV row |
| No admission | One admission | Missing live event |
| Admit once | Correction | Version 2 at 09:55 replaces version 1 at 10:00 in the preview |
| Admit once | Conflict | Same-version disagreement is quarantined |
| Admit once and replay | Duplicate | Four raw deliveries across both sources yield one stay |

The offline simulator covers sample comparisons. See the operator guide for the connected workflow.

## Project records

See the [changelog](CHANGELOG.md) for changes and the [engineering handover](docs/continuation.md) for experiment details. Superseded design files, planning notes and the original cloud simulation remain in [Git history](https://github.com/GirishGowdaG/CareOPS360/tree/b258dff2e9a9e2a1049acc6564d7508fa50538f2).
