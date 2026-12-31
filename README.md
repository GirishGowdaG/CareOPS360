# CareOps 360

**26 synthetic acceptance scenarios have recorded passing evidence.** The [connected workflow](https://github.com/GirishGowdaG/CareOPS360/actions/runs/53002038784) and [local model evaluation](https://github.com/GirishGowdaG/CareOPS360/actions/runs/52995157124) passed. These are controlled learning exercises. See the [logical data model](docs/model/README.md) for scope and limitations.

## Completion branch • 31 December 2026

CareOps 360 is a synthetic hospital operations project. The H01 example takes admission messages through Kafka and PostgreSQL into a live Next.js bed display. The daily workflow reconciles five inputs, checks controls and publishes a Delta release. A shared random forest predicts seven days for ten fictional hospitals. Local Ollama searches an approved guide with pgvector.

Start with the [operator guide](docs/operations.md) and [scenario tracker](docs/acceptance.csv). Review the [Lakeflow recovery](docs/lakeflow-evidence.md), [forecast and policy results](docs/model-card.md) and [execution record](docs/continuation.md).

The [Windows deployment](docs/desktop-deployment.md) runs PostgreSQL, Kafka and Mailpit in Docker. At 01:00 IST it processes the previous day for H01 through H10. Lakeflow retrains a shared Random Forest, writes 70 forecasts to Delta and returns seven report sections per hospital to PostgreSQL. The private Databricks dashboard shows all ten hospitals and their next seven days. The live H01 Kafka demo remains separate.

## Cloud prototype • 31 December 2026

The [Databricks notebook](databricks/release_checks.py) processes 3,650 synthetic daily counts from ten hospitals. It keeps the original JSON lines in Bronze, validates them before Silver, and exposes a batch in Gold only after the totals match. Tests cover an interrupted load, replay, bad dates and unknown hospitals.

The seven-day forecast produced 70 predictions. On held-out synthetic dates, the random forest missed by 3.34 admissions on average versus 4.91 for the same weekday last week. MLflow returned 32 metrics. A second Delta write left all 70 predictions unchanged.

To reproduce the experiment, import the Python source as a Databricks notebook and run both cells in order in an isolated workspace with permission to create the lab schema and Volume. Use one writer at a time. Check [SQL diagnostics](sql/release_quality.sql) and the [26-requirement audit](docs/cloud-audit.md) for acceptance criteria and limits.

This earlier prototype used simulated events. The completion branch adds live services and a separate policy test. See the [Windows prerequisites](docs/runtime-preflight.md) and [logical model](docs/model/README.md).

## Step 02B | Container setup in progress

[Check the current host blocker and evidence](docs/step-summaries/step-02B-container-runtime.md) before setup. The Python command now rejects duplicate JSON names. Docker integration remains separate from the local test suite.

## Step 02A | Validate a synthetic admission

From the repository root on Windows with Python 3.13 and Node.js installed, run the following in PowerShell.

```powershell
./scripts/setup-dev.ps1
./scripts/run-smoke.ps1
./scripts/run-tests.ps1
```

Expect one valid H01 admission at 04:30 UTC. This is a local check. See the [setup guide](docs/development/python-setup.md) and [Step 02A results](docs/step-summaries/step-02A-python-foundation.md).

## Project history

Use the [commit timeline](https://github.com/GirishGowdaG/CareOPS360/commits/main/) to see what changed, who recorded it and when. Open a commit to inspect the changed lines. [Milestones](https://github.com/GirishGowdaG/CareOPS360/tags) identify the version saved after each completed step.

See [Working with Git](docs/git-history.md) for commands to compare versions, inspect a past snapshot and recover a file.

## Step 0 | Corrected plan v0.2.1

[CO-001 v0.2.1](docs/CareOps360_CO-001_Requirements_v0.2.1.md) is the authoritative plan. Use it for implementation. The [archived v0.2 draft](docs/archive/CareOps360_CO-001_Requirements_v0.2.md) is retained for comparison. All records are synthetic. No service or trained model is running.

![Live, batch, forecasting and policy data flows](docs/CareOps360_HLD_v0.2.1.png)

| Start here | What you can inspect |
|---|---|
| [Changelog](CHANGELOG.md) | Dates, completed work, checks and pending decisions |
| [Step 0 guide](pdf/CareOps360_Step_0_v0.2.1.pdf) | Historical tagged snapshot. Use the current Markdown for routes and recovery |
| [CO-001 requirements](docs/CareOps360_CO-001_Requirements_v0.2.1.md) | 26 proposed acceptance tests, warehouse grains and KPI definitions |
| [Draw.io diagram](docs/CareOps360_HLD_v0.2.1.drawio) and [Mermaid](docs/CareOps360_HLD_v0.2.1.mmd) | Editable architecture and version-controlled diagram source |
| [Requirement mapping](docs/CO-001_requirement_mapping_v0.2.1.md) | The 26 published IDs, changes to their meaning and outstanding source gaps |
| [Initial v0.1 design](docs/archive/CareOps360_HLD_v0.1.png) | Earlier batch design for comparison |
| [CO-003 readiness](checks/CO-003_readiness.md) | [Step 01 assessment](docs/environment/environment-assessment.md) and [validation](docs/step-summaries/step-01-environment-assessment.md). Container setup awaits review |

See [Step 00A](docs/step-summaries/step-00A-review-corrections.md) and [route traceability](docs/requirement-traceability.md).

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

## Verify the planning materials

After setup, use the project interpreter and Node.js 18 or later.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
node tests/demo.cjs
```

These planning checks cover diagram links, synthetic samples, requirements and simulated behaviour. Use the current tracker for service and data tests.
