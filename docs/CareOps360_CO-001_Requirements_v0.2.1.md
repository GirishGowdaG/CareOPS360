# CareOps 360 | CO-001 | Requirements v0.2.1

**Authoritative planning baseline for Step 0.** Use this document for development. It supersedes the [reconstructed GitHub v0.2 draft](archive/CareOps360_CO-001_Requirements_v0.2.md). The 26 acceptance tests describe planned behaviour. The application and its pipelines are not deployed.

[Requirement ID mapping and change notes](CO-001_requirement_mapping_v0.2.1.md) · [Printable guide](../pdf/CareOps360_Step_0_v0.2.1.pdf) · [Offline demo](../CareOps360_H01_demo.html)

## 1. Business scope

Ten fictional hospitals in India need current bed availability, reconciled collections, claims decisions, stock levels, demand forecasts and accessible policies. Start at H01 and expand toward ten sites and about three million records only if measured resources allow. The target is ₹0 in extra spending. Use fictional data exclusively. A commercial rollout would need its own security, privacy and cost assessment.

### Which systems provide the data?

| Source | Format | Purpose |
|---|---|---|
| Patient management | PostgreSQL | Incremental patient history with stable keys |
| Admissions and discharges | CSV | Reconcile each encounter with its live events |
| Billing and payments | JSON | Invoice lines, allocations and settled payments |
| Insurance claims | JSON | Claim status, insurer and decision date |
| Laboratory | CSV | Order and completion times, due times and results |
| Pharmacy | REST API | Item movements, locations and reorder levels |
| Live activity | Apache Kafka | Admissions, transfers and discharges |
| Operating procedures | Documents | Approved, versioned policies with access rules |

### One admission at 10 am

H01 starts with eight occupied beds out of ten. An admission raises the count to nine and opens one capacity alert. The same stay appears again in the daily CSV. Preserve both inputs and count the admission once. Use confirmed stays for planning. Use approved policies to explain who reviews the alert.

## 2. Proposed architecture

[Editable Draw.io](CareOps360_HLD_v0.2.1.drawio) · [Diagram preview](CareOps360_HLD_v0.2.1.png) · [Mermaid source](CareOps360_HLD_v0.2.1.mmd)

### Local services

Run Faker, Kafka, PostgreSQL, pgvector, Ollama, FastAPI and Next.js locally with Docker Engine and a scheduler. Track active bed assignments per encounter. Keep live counts available during batch failures.

### Databricks Free Edition

Upload immutable source files, the event log and the completed manifest to Unity Catalog Volumes. Use finite Lakeflow Jobs, Delta Lake, PySpark and SQL. Use Auto Loader with AvailableNow where supported, with ordinary batch reads as the fallback. Keep training local if cloud quotas interfere.

### Development and governance

Use VS Code, Git, GitHub, Pytest and GitHub Actions within free allowances. Test email delivery only in Mailpit. Isolate hospitals and roles, keep secrets out of logs and expose no local databases to the public internet. Use Databricks AI/BI on approved releases.

## 3. Live and batch requirements

### Live operations

| ID | Required behaviour | Acceptance test |
|---|---|---|
| FR-01 | Generate synthetic admissions, transfers and discharges in Python and publish to Kafka. | Three events for one H01 stay use distinct IDs and one partition key. |
| FR-02 | Store events and encounter-to-bed assignments before acknowledging offsets. | Discharge ENC-009 first. B09 is free. ENC-010 stays in B10 after replay. |
| FR-03 | Deduplicate event IDs and flag conflicting copies. | Two identical deliveries change occupancy once. Altered copies go to review. |
| FR-04 | Retain late events and apply versions within each stay. | A late version 1 admission cannot reopen a version 2 discharge. |
| FR-05 | Refresh Next.js bed counts automatically through FastAPI. | With 8 of 10 occupied, one admission shows 9 occupied and 1 free. |
| FR-06 | Trigger capacity alerts on a configured threshold crossing. | At 85%, moving from 80% to 90% opens one alert. Replay opens none. |

### Daily ingestion and quality

| ID | Required behaviour | Acceptance test |
|---|---|---|
| FR-07 | Extract PostgreSQL, CSV, JSON, REST records and the event log. | A test manifest lists source, file and row count for all five input types. |
| FR-08 | Keep immutable files, a manifest and separate extraction and publication checkpoints. | Fail publication. Reuse staged files and retain the last published cursor. |
| FR-09 | Keep source rows and provenance in Bronze Delta. | Trace a sampled row to file, source, batch ID and ingestion time. |
| FR-10 | Validate schemas, types and foreign keys in Silver. | A bad date and unknown hospital receive rejection reasons and stay out of Gold. |
| FR-11 | Reconcile independent events and CSV rows by hospital, encounter and version before MERGE. | Pass all six cases in section 5. Keep unresolved encounters out of the new release. |
| FR-12 | Schedule recoverable jobs with checkpoints and run logs. | Interrupt after Bronze. A retry gives the same Gold counts and totals. |
| FR-13 | Gate publication on control totals and quarantined exceptions. | A mismatch blocks the release. Prior views and the committed cursor stay intact. |

## 4. Reporting, predictions and access

### Warehouse and alerts

| ID | Required behaviour | Acceptance test |
|---|---|---|
| FR-14 | Build seven facts and seven dimensions. Derive daily stock from movements. | Each movement affects one item-location balance once. No-movement days carry it forward. |
| FR-15 | Use SCD Type 2 for changes that need history. | A department change creates two distinct validity periods. Each fact matches one. |
| FR-16 | Report six KPI families by date and hospital, including median and P90 lab time. | Check section 6 examples. For ratios with zero denominators return unavailable. |
| FR-17 | Detect payment mismatches, low stock and late tests. | Three exceptional fixtures alert. A normal fixture does not. |
| FR-18 | Test a live capacity email and a daily low-stock email separately in Mailpit and keep alert history. | Acknowledge once and record actor, time and status. Repeating is harmless. |

### Admission forecasting

| ID | Required behaviour | Acceptance test |
|---|---|---|
| FR-19 | Build dated features using published admissions. | Changing future values cannot affect earlier lag, mean or weekday features. |
| FR-20 | Fit one random forest with a horizon feature. Compare MAE with last week in MLflow. | One model scores all seven horizons. Log per-horizon and overall MAE on the same dates. |
| FR-21 | Store seven daily predictions per site and run in Delta. | H01 has seven dates, non-negative values and a model version. Retry adds no rows. |

### Policy assistant and access

| ID | Required behaviour | Acceptance test |
|---|---|---|
| FR-22 | Index approved versions with scope and section metadata. | Unapproved documents yield no chunks. Reindexing adds no duplicates. |
| FR-23 | Embed locally with Ollama and store in pgvector. | The matching section is found using compatible query and document models. |
| FR-24 | Apply hospital and role authorisation to data APIs and retrieval. | H01 users cannot read H02 data or approve its alerts. Test all 12 routes in section 8. |
| FR-25 | Cite permitted evidence or state that it is missing. | Cite the guide, version and section. Decline unsupported policy requests. |
| FR-26 | Route live figures to data APIs and policy questions to RAG. | Bed counts change without reindexing. A procedure question gets a citation. |

## 5. One stay, two source records

[Live event](../examples/H01_admission.json) · [Daily CSV](../examples/H01_encounters.csv)

### Example admission

```json
{
  "event_id": "EV-H01-009-01",
  "hospital_id": "H01",
  "encounter_id": "ENC-009",
  "event_type": "ADMIT",
  "bed_id": "B09",
  "source_version": 1,
  "occurred_at": "2026-04-06T10:00:00+05:30"
}
```

### Admission and discharge

Store the raw event before acknowledging its offset. Assign a free bed by hospital and encounter. Release only that encounter’s bed on discharge. Keep its admission history. At H01, admit ENC-009 to B09 and ENC-010 to B10. Discharge ENC-009 twice. B09 is free, B10 remains occupied and the census is 9/10.

### Six reconciliation cases

| Independent inputs | Expected action |
|---|---|
| Event and matching CSV | Confirm one encounter for the hospital and encounter key. |
| Event only | Flag a missing CSV row and hold the stay for review. |
| CSV only | Investigate a missing event. Do not invent a live admission. |
| Version 1 and valid version 2 | Use the higher authoritative version once. Preserve both inputs. |
| Equal version, different values | Quarantine with source references and a reason. Never pick by arrival time. |
| Duplicates on both sides | Collapse identical records per key and version. Replays leave totals unchanged. |

### Replay and publication

Keep immutable inputs, checksums, counts and cursor bounds. For H01 the extraction checkpoint is the last published source position. The immutable landing manifest records a candidate range. Track Bronze ingestion by file, transformation by batch and reconciliation by pass/fail with exceptions. These intermediate checkpoints only resume work. Publish a single Gold release pointer with the committed position after checks pass. An independent landing cursor is deferred until durable pending-batch tracking and guaranteed replay exist. Advance the committed source cursor and publication checkpoint only when the release succeeds. If a run fails, replay the staged range from the last publication and block later releases across gaps.

Steps 4 and 5 will validate schemas, keys and source versions in Silver. Resolve conflicts before Delta MERGE. Update only when a validated version is newer. Check unique stays and money before releasing Gold. The demo previews one pair of inputs at a time and never publishes.

### Timing

Store UTC instants. Report in Asia/Kolkata. For 100 unique events, target at least 95 visible within five seconds of emission on a common clock. Include missed updates as failures.

## 6. Warehouse and KPI definitions

### Seven facts

| Fact | Grain | Use |
|---|---|---|
| fact_encounters | One hospital encounter | Admissions and stay length |
| fact_invoice_lines | One invoice line | Eligible billed amount |
| fact_payments | One payment transaction | Collections and refunds |
| fact_claims | One claim and its current decision | Claims outcomes |
| fact_lab_tests | One ordered test | Turnaround time |
| fact_inventory | One signed item-location movement | Stock changes |
| fact_bed_occupancy | One bed per hospital at a census | Capacity and occupancy |

### Seven shared dimensions

dim_patient, dim_doctor, dim_hospital, dim_department, dim_item, dim_insurer and dim_date. Use start-inclusive, end-exclusive validity for changing dimensions. Keep payment allocations separate.

### Daily inventory snapshots

Deduplicate movement IDs within each hospital and location. Add signed receipts, issues, transfers and adjustments to opening stock. Use one transfer leg per location. Derive one closing balance per hospital, item, location and local day. Carry forward known balances on days without movement. Flag missing or negative balances for review.

### Six KPI families

| KPI | Calculation | Example |
|---|---|---|
| Bed occupancy | Occupied staffed beds / staffed beds at census | 9 / 10 = 90% |
| Average stay | Completed stay hours / 24 / completed stays | 72 h / 24 / 2 = 1.5 days |
| Collection rate | Net allocated payments / eligible billed amount | ₹800 / ₹1,000 = 80% |
| Rejection rate | Rejected claims / decided claims | 2 / 10 = 20% |
| Lab turnaround | Median and P90 of order-to-completion time | 1, 2, 3, 4, 5 h give 3 h and 4.6 h |
| Stock-out rate | Zero-stock item-location days / eligible item-location days | 3 / 60 = 5% |

Use completed tests only. Compute elapsed time per test from order to completion and use continuous percentiles with linear interpolation. Flag negative durations. Count every monitored item-location day, including days without movement. If a closing balance is unknown, report the gap and withhold the rate until reconciliation. A zero denominator gives unavailable.

## 7. Seven days of demand

[Illustrative counts](../examples/H01_forecast_example.csv)

### Build training examples

Create a daily calendar for each hospital. Separate missing feeds from confirmed zero days. Use confirmed admissions, historical lags, past rolling means and the target weekday. Save the source release and cutoff for reproducibility.

### One model, seven horizons

Train one shared scikit-learn random forest regressor. Each row represents a hospital, a forecast origin and a forecast horizon from 1 to 7 days. Include horizon as a feature and predict admissions on origin plus horizon. At inference, score seven rows with the same model version.

The shared model pools evidence across lead times and simplifies tracking. Train only on outcomes known at the cutoff. Compute lags and rolling averages as of each origin. Validate on a later period, then test on a final untouched period against the same weekday one week earlier. Log MAE by horizon as well as overall.

### Measure the difference

If Monday has 27 admissions, an estimate of 25 misses by 2 and last Monday's 18 misses by 9. Mean absolute error (MAE) averages absolute differences over all test days. Keep the baseline available when it performs better. Sample values are illustrative.

### Record the release

Log model version, parameters, scores, feature version and cutoff in MLflow. Save hospital, target date, forecast, cutoff, run ID and model version in Delta. Display seven dates per site in AI/BI. Do not publish duplicate rows on a retry.

## 8. Policy answers and live numbers

[Sample policy](../examples/H01_capacity_guide.md)

### Who reviews a high occupancy alert?

The duty operations manager reviews the capacity alert for the assigned hospital and records the acknowledgement in the operations log. Source - Capacity review guide v1.0, section 2. This example uses a fictional H01 document.

### Retrieval-augmented generation

Clean approved text, split by section, record version and access scope, and create local Ollama embeddings. Store the chunks and vectors in PostgreSQL with pgvector. Embed questions with the same model. Derive permissions from authenticated identity and rank only permitted current sections.

### Evidence and access tests

Generate answers from the retrieved excerpts and cite the originating section. If unsupported, say “I could not find an approved source for that.” Never disclose a restricted title. Treat document text as data. Keep mixed policy and numerical answers separate.

### Twelve proposed FastAPI routes

Use [the revised route mapping](requirement-traceability.md) for migration. Scope data by authenticated hospital and role. Check alert ownership before acknowledgement. Never expose restricted document metadata.

| Method and path | Response or effect |
|---|---|
| GET /v1/dashboard | Visible hospitals, reconciled admissions, length of stay and released KPIs by date and release |
| GET /v1/revenue | Net collections, eligible charges and discrepancies |
| GET /v1/hospitals/{id}/capacity | Live staffed, occupied and available beds with freshness |
| GET /v1/claims | Decisions and rejection rate |
| GET /v1/inventory | Balances, low stock and item-location days |
| GET /v1/labs | Median and P90 turnaround and overdue tests |
| GET /v1/data-quality | Release status, mismatches and quarantine counts |
| GET /v1/alerts | Active and resolved alerts with history |
| POST /v1/alerts/{id}/acknowledge | Idempotent acknowledgement with actor and time |
| GET /v1/live/events | Authorised event stream with timestamps and replay IDs |
| GET /v1/forecasts/admissions | Seven dates, estimates, cutoff and model version |
| POST /v1/assistant/ask | Sourced policy answer, live result or insufficient evidence |

Test the live bed count before and after admission without reindexing documents. Mark disconnected feeds stale. Audit alert opening, delivery, acknowledgement and resolution.

## 9. Delivery roadmap

| Step | Work | Exit evidence |
|---|---|---|
| 00 | Requirements and architecture | Draft scope, diagrams, test cases and synthetic examples |
| 01 | Environment and feasibility | Hardware, reusable versions, grants and unresolved constraints |
| 02 | Project and repository | Python environment, container definitions and smoke tests in Git |
| 03 | Data modelling | ER diagram, dictionary, contracts and small H01 samples |
| 04 | Batch engineering | Test independent CSV and event inputs, MERGE, quarantine and both checkpoints |
| 05 | Streaming | Kafka replay, discharge order, daily reconciliation and display latency |
| 06 | Warehouse and BI | Seven facts, seven dimensions, six KPIs and four alert types |
| 07 | Machine learning | Baseline comparison, MLflow run and seven forecasts per site |
| 08 | Generative AI and RAG | Citation, abstention and cross-hospital permission tests |
| 09 | Application and scheduling | FastAPI, Next.js, jobs, access controls, Mailpit and audit history |
| 10 | Testing and handover | CI, recovery tests, performance evidence and demonstration |

### Assessment decision

Confirm acceptance of Unity Catalog Volumes, Delta and Databricks SQL, Lakeflow Jobs with local scheduling, and PySpark with SQL as alternatives to GCS, BigQuery, Airflow and dbt respectively. Check non-commercial conditions and free allowances before setup.

### What to record in Git

Save each finished step with dated notes, checks and open issues. Use separate follow-up commits for corrections. Keep source files and synthetic test fixtures, and leave secrets, real patient records and raw exports out of Git.

## 10. Check feasibility before installation

[Readiness checklist](../checks/CO-003_readiness.md) · [PowerShell inventory](../checks/CO-003_windows.ps1) · [Databricks SQL](../checks/CO-003_databricks.sql)

### Run in Windows PowerShell

```powershell
Get-CimInstance Win32_OperatingSystem |
    Select-Object Caption, OSArchitecture, Version
Get-CimInstance Win32_ComputerSystem |
    Select-Object TotalPhysicalMemory, NumberOfLogicalProcessors
Get-PSDrive -PSProvider FileSystem | Select-Object Name, Free
Get-Command python, py, git, docker, psql, ollama, node, code, wsl -ErrorAction SilentlyContinue |
    Select-Object Name, Version
```

Expect OS, CPU, memory, disk and tool details. Divide bytes by 1,073,741,824 for GiB. If CIM fails, check Windows Settings under System, About and Storage. A launcher may be present without a working runtime.

### Run in an existing Databricks Free Edition SQL editor

```sql
SELECT current_catalog() AS active_catalog,
       current_schema() AS active_schema;
SHOW CATALOGS;
SHOW SCHEMAS;
SHOW VOLUMES;
SHOW TABLES;
```

Run one statement at a time. Confirm the current catalog and schema, then inspect visible volumes and tables. An empty list can reflect access restrictions. Skip paid compute prompts. Listing objects cannot establish write permissions.

### Record gaps before installation

Check Jobs, MLflow, AI/BI, available quota, READ VOLUME, WRITE VOLUME, CREATE TABLE and MODIFY rights. Later, measure local Kafka and PostgreSQL load with and without Ollama. Keep results pending until observed. Share only sanitised resource totals and availability flags.
