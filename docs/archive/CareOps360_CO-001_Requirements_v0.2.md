> Archived GitHub draft. [Use CO-001 v0.2.1 for development](../CareOps360_CO-001_Requirements_v0.2.1.md).

# CareOps 360 | CO-001 | Requirements v0.2

Hospital Operations and Revenue Intelligence Platform. Step 0 is a draft for a synthetic learning project. The 26 acceptance tests below are planned tests. The software has not been deployed.

## 1. Business scope

Ten fictional hospitals in India need current bed availability, reconciled collections, claims decisions, stock levels, demand forecasts and accessible policies. Start at H01 and expand toward ten sites and about three million records only if measured resources allow. The target is ₹0 in extra spending. Use fictional data exclusively. A commercial rollout would need its own security, privacy and cost assessment.

### Which systems provide the data?

| Source | Format | Purpose |
|---|---|---|
| Patient management | PostgreSQL | Incremental patient history with stable keys |
| Admissions and discharges | CSV | Reconcile each encounter with its live events |
| Billing and payments | JSON | Invoice lines, allocations and settled payments |
| Insurance claims | JSON | Claim status, insurer and decision date |
| Laboratory | CSV | Orders, specimen receipts, due times and results |
| Pharmacy | REST API | Item availability and reorder levels |
| Live activity | Apache Kafka | Admissions, transfers and discharges |
| Operating procedures | Documents | Approved, versioned policies with access rules |

### One admission at 10 am

H01 starts with eight occupied beds out of ten. An admission raises the count to nine and opens one capacity alert. The same stay appears again in the daily CSV. Preserve both inputs and count the admission once. Use confirmed stays for planning. Use approved policies to explain who reviews the alert.

## 2. Proposed architecture

[Editable Draw.io](CareOps360_HLD_v0.2.drawio) · [Diagram preview](CareOps360_HLD_v0.2.png) · [Mermaid source](CareOps360_HLD_v0.2.mmd)

### Local services

Run synthetic Python Faker generators, Kafka, PostgreSQL, pgvector, Ollama, FastAPI and Next.js locally. Use Docker Engine and local scheduling. Keep the live path independent of a cloud batch run. Cache approved aggregate exports with timestamps when direct API access is unavailable.

### Databricks Free Edition

Upload immutable source files, the event log and the completed manifest to Unity Catalog Volumes. Use finite Lakeflow Jobs, Delta Lake, PySpark and SQL. Use Auto Loader with AvailableNow where supported, with ordinary batch reads as the fallback. Keep training local if cloud quotas interfere.

### Development and governance

Use VS Code, Git, GitHub, Pytest and GitHub Actions within free allowances. Test email delivery only in Mailpit. Isolate hospitals and roles, keep secrets out of logs and expose no local databases to the public internet. Use Databricks AI/BI on approved releases.

## 3. Live and batch requirements

### Live operations

| ID | Required behaviour | Acceptance test |
|---|---|---|
| FR-01 | Generate synthetic admissions, transfers and discharges in Python and publish to Kafka. | Three events for one H01 stay use distinct IDs and one partition key. |
| FR-02 | Store events and bed state in PostgreSQL before acknowledging offsets. | After a database commit, stop and replay. The log and current state agree. |
| FR-03 | Deduplicate event IDs and flag conflicting copies. | Two identical deliveries change occupancy once. Altered copies go to review. |
| FR-04 | Retain late events and apply versions within each stay. | A late version 1 admission cannot reopen a version 2 discharge. |
| FR-05 | Refresh Next.js bed counts automatically through FastAPI. | With 8 of 10 occupied, one admission shows 9 occupied and 1 free. |
| FR-06 | Trigger capacity alerts on a configured threshold crossing. | At 85%, moving from 80% to 90% opens one alert. Replay opens none. |

### Daily ingestion and quality

| ID | Required behaviour | Acceptance test |
|---|---|---|
| FR-07 | Extract PostgreSQL, CSV, JSON, REST records and the event log. | A test manifest lists source, file and row count for all five input types. |
| FR-08 | Keep immutable raw files and incremental watermarks. | Fail an upload. The previous cursor stays valid and no file is overwritten. |
| FR-09 | Keep source rows and provenance in Bronze Delta. | Trace a sampled row to file, source, batch ID and ingestion time. |
| FR-10 | Validate schemas, types and foreign keys in Silver. | A bad date and unknown hospital receive rejection reasons and stay out of Gold. |
| FR-11 | Reconcile versions by hospital and encounter with Delta MERGE. | One admission in Kafka and CSV yields one stay. A correction updates it. |
| FR-12 | Schedule recoverable jobs with checkpoints and run logs. | Interrupt after Bronze. A retry gives the same Gold counts and totals. |
| FR-13 | Check counts and money before publishing a release. | A payment mismatch blocks release and leaves the prior views readable. |

## 4. Reporting, predictions and access

### Warehouse and alerts

| ID | Required behaviour | Acceptance test |
|---|---|---|
| FR-14 | Build seven facts and seven dimensions at defined grains. | Enforce row uniqueness and preserve totals after payment allocation. |
| FR-15 | Use SCD Type 2 for changes that need history. | A department change creates two distinct validity periods. Each fact matches one. |
| FR-16 | Filter six AI/BI metrics by date and hospital. | Recalculate six examples. A zero denominator returns unavailable. |
| FR-17 | Detect payment mismatches, low stock and late tests. | Three exceptional fixtures alert. A normal fixture does not. |
| FR-18 | Test delivery in Mailpit and keep alert history. | Acknowledge once and record actor, time and status. Repeating is harmless. |

### Admission forecasting

| ID | Required behaviour | Acceptance test |
|---|---|---|
| FR-19 | Build dated features using published admissions. | Changing future values cannot affect earlier lag, mean or weekday features. |
| FR-20 | Compare random forest and previous-week MAE in MLflow. | Both scores use identical test dates. Log the cutoff, features and parameters. |
| FR-21 | Store seven daily predictions per site and run in Delta. | H01 has seven dates, non-negative values and a model version. Retry adds no rows. |

### Policy assistant and access

| ID | Required behaviour | Acceptance test |
|---|---|---|
| FR-22 | Index approved versions with scope and section metadata. | Unapproved documents yield no chunks. Reindexing adds no duplicates. |
| FR-23 | Embed locally with Ollama and store in pgvector. | The matching section is found using compatible query and document models. |
| FR-24 | Apply hospital and role authorisation to APIs and retrieval. | H01-only users cannot see H02 text, citations, counts or forecasts. |
| FR-25 | Cite permitted evidence or state that it is missing. | Cite the guide, version and section. Decline unsupported policy requests. |
| FR-26 | Route live figures to data APIs and policy questions to RAG. | Bed counts change without reindexing. A procedure question gets a citation. |

## 5. One stay, two source records

[Live event](../../examples/H01_admission.json) · [Daily CSV](../../examples/H01_encounters.csv)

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

### Processing rules

| Situation | Expected handling |
|---|---|
| Admission and replay | Commit the log and state atomically. Check the event ID before changing occupancy. B09 fills once and B10 stays free. |
| Daily copy | Keep both raw records. Collapse compatible H01, ENC-009, version 1 inputs before MERGE. Count one encounter in Gold. |
| Transfer and discharge | Move beds atomically without adding a stay. A later discharge releases the bed. Older messages cannot reverse it. |
| Conflicting versions | Quarantine equal versions that disagree. Resolve version gaps using authoritative history before changing state. |
| Interrupted delivery | Keep file checksums, source counts and cursor bounds. Advance extraction after a durable manifest. Publish separately after reconciliation. |

### Timing and recovery

Store UTC instants and use Asia/Kolkata reporting days. On one clock measure emission to visible update for 100 valid unique events. Sort delays and require the 95th value to be at most five seconds. Count missing updates as failures. Document the load and verify final state after restart.

## 6. Warehouse and KPI definitions

### Seven facts

| Fact | Grain | Use |
|---|---|---|
| fact_encounters | One hospital encounter | Admissions and stay length |
| fact_invoice_lines | One invoice line | Eligible billed amount |
| fact_payments | One payment transaction | Collections and refunds |
| fact_claims | One claim and its current decision | Claims outcomes |
| fact_lab_tests | One ordered test | Turnaround time |
| fact_inventory | One item per hospital and snapshot | Stock availability |
| fact_bed_occupancy | One bed per hospital at a census | Capacity and occupancy |

### Seven shared dimensions

dim_patient, dim_doctor, dim_hospital, dim_department, dim_item, dim_insurer and dim_date. Use start-inclusive and end-exclusive validity periods for historical changes. Keep payment allocations separate so joins cannot multiply payments. Add supporting event, alert, audit, prediction, document and run tables.

### Proposed business definitions

| KPI | Calculation | Example |
|---|---|---|
| Bed occupancy | Occupied staffed beds / staffed beds at census | 9 / 10 = 90% |
| Average stay | Completed stay hours / 24 / completed stays | 72 h / 24 / 2 = 1.5 days |
| Collection rate | Net allocated payments / eligible billed amount | ₹800 / ₹1,000 = 80% |
| Rejection rate | Rejected claims / decided claims | 2 / 10 = 20% |
| Lab turnaround | Mean time from specimen receipt to verified result | (2 h + 4 h) / 2 = 3 h |
| Stock-out rate | Zero-stock snapshots / eligible item snapshots | 3 / 60 = 5% |

Confirm census, refunds, billing cohorts, sampling intervals and thresholds with owners. Return unavailable for zero denominators. Audit each opening, notification, acknowledgement and resolution by hospital, rule and affected subject.

## 7. Seven days of demand

[Illustrative counts](../../examples/H01_forecast_example.csv)

### Build training examples

Create a daily calendar for each hospital. Separate missing feeds from confirmed zero days. Use confirmed admissions, historical lags, past rolling means and the target weekday. Save the source release and cutoff for reproducibility.

### Test future dates

Train one scikit-learn random forest regressor for each of seven horizons. Use only outcomes available by the training cutoff. Evaluate on later dates against the same weekday of the previous week. Never use future actuals as inputs.

### Measure the difference

If Monday has 27 admissions, an estimate of 25 misses by 2 and last Monday's 18 misses by 9. Mean absolute error (MAE) averages absolute differences over all test days. Keep the baseline available when it performs better. Sample values are illustrative.

### Record the release

Log parameters, scores, feature version and cutoff in MLflow. Save hospital, target date, forecast, cutoff, run ID and model version in Delta. Display seven dates per site in AI/BI. Do not publish duplicate rows on a retry.

## 8. Policy answers and live numbers

[Sample policy](../../examples/H01_capacity_guide.md)

### Who reviews a high occupancy alert?

The duty operations manager reviews the capacity alert for the assigned hospital and records the acknowledgement in the operations log. Source - Capacity review guide v1.0, section 2. This example uses a fictional H01 document.

### Retrieval-augmented generation

Clean approved text, split by section, record version and access scope, and create local Ollama embeddings. Store the chunks and vectors in PostgreSQL with pgvector. Embed questions with the same model. Derive permissions from authenticated identity and rank only permitted current sections.

### Evidence and access tests

Generate answers from the retrieved excerpts and cite the originating section. If unsupported, say “I could not find an approved source for that.” Never disclose a restricted title. Treat document text as data. Keep mixed policy and numerical answers separate.

### Proposed FastAPI endpoints

| Route | Response or effect |
|---|---|
| GET /v1/hospitals/{id}/beds | Staffed, occupied, available, as-of time and freshness |
| GET /v1/hospitals/{id}/kpis | Released measures, dates and release ID |
| GET /v1/hospitals/{id}/forecasts | Seven dates, values, cutoff and model version |
| POST /v1/alerts/{id}/ack | Authorised actor and acknowledgement time |
| POST /v1/assistant/query | Sourced answer, live result or insufficient evidence |

Ask for free beds before and after the admission. Expect two and then one with a fresh timestamp, without reindexing policies. Mark disconnected feeds stale.

## 9. Delivery roadmap

| Step | Work | Exit evidence |
|---|---|---|
| 00 | Requirements and architecture | Draft scope, diagrams, test cases and synthetic examples |
| 01 | Environment and feasibility | Hardware, reusable versions, grants and unresolved constraints |
| 02 | Project and repository | Python environment, container definitions and smoke tests in Git |
| 03 | Data modelling | ER diagram, dictionary, contracts and small H01 samples |
| 04 | Batch engineering | Incremental load, MERGE, quarantine and replay tests |
| 05 | Streaming | Kafka, PostgreSQL and live dashboard latency under load |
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

[Readiness checklist](../../checks/CO-003_readiness.md) · [PowerShell inventory](../../checks/CO-003_windows.ps1) · [Databricks SQL](../../checks/CO-003_databricks.sql)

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
