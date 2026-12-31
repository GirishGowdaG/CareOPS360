# CareOps 360 | Network release operations

This design is for synthetic data on Free Edition. H01–H10 each contribute five simulated feeds. No patient or employee information belongs in this workspace.

## Data flow

```mermaid
flowchart TD
  A[00:30 IST Lakeflow job] --> B[Volume snapshot or synthetic generator]
  B --> C[Bronze daily JSON and digest]
  C --> D[Validation and event reconciliation]
  D -->|Rejected batch| Q[Quarantine and failed job]
  D -->|Accepted| S[Silver daily site records]
  S --> G[Gold release gate]
  G --> V[7 facts and 7 dimensions]
  G --> M[365 days of daily admissions]
  M --> R[Random Forest and weekly baseline]
  R --> T[MLflow and Unity Catalog model version]
  T --> P[Delta forecasts for days 1 to 7]
  P --> F[Accuracy and drift monitoring]
  G --> F
  P --> BI[AI/BI dashboard]
  F --> BI
  P --> W[01:00 IST Windows verifier]
  W --> DB[PostgreSQL reports]
  DB --> APP[React and FastAPI Databricks App]
  Q --> E[Owner failure email]
```

## Comparison with the supplied high-level designs

| Path | Implemented scope | Remaining difference |
|---|---|---|
| Live events | Separate local Kafka, PostgreSQL, FastAPI and Next.js demonstration | The ten-site dashboard reports completed days. Its source is independent of the local ward stream. No ten-site five-second latency claim. |
| Batch | Immutable synthetic inputs, Delta merges, checked Silver, quarantine, Gold views and SCD Type 2 department periods | A generated snapshot represents the five feeds. It is not a live export from independent hospital systems. Validation uses Python with Spark SQL. Quarantine isolates entire failed batches. |
| Forecast | One 32-tree model trained across ten sites, weekly baseline, horizons 1–7, model tracking and observed errors | There are 365 days of admissions, not 365 days of retrospectively scored forecasts. Accuracy appears only after an actual day is available. |
| Policy assistant | Local retrieval demonstration plus hosted role-aware guides and numerical reports | Hosted chat uses Databricks inference and a fallback. It does not call the local Ollama and pgvector stack. |

## Workspace map

Open **CareOps360 / Start here - network operations** for read-only monitoring queries. Use the existing active run schema in the workspace catalog. The earlier simulation, development and release-lab schemas are historical evidence. They are deliberately retained. Under the owner's CareOps360 folder, releases are named by build digest. Use Admissions daily for MLflow, CareOps360 lakehouse validation for manual trials and CareOps360 network daily for scheduled work. Keep workspace-specific identifiers and credentials in the protected Windows configuration.

Bronze retains a daily bundle with its file reference, checksum and ingestion time. Historical synthetic bundles are marked synthetic. Silver keeps reconciled arrays at hospital-day grain. The Gold release ledger joins on cutoff and digest. Facts include encounters, bed occupancy, lab tests, inventory movements, invoice lines, payments and claims. Dimensions include hospital, date, patient, department, doctor, insurer and item. Use hospital_code and snapshot_day to scope local identifiers. Patient codes are day-scoped examples. Join departments using hospital_code and department_sk against sk. Validity starts are inclusive and ends exclusive. The July 2026 department rename is fictional.

Use gold_daily to count admissions. Summing the JSON admissions value across seven horizons in network_daily multiplies admissions by seven. forecast_accuracy matches each origin and horizon to the target hospital day. forecast_monitor compares the latest seven-day mean with the preceding 28-day mean. A change of at least 20% triggers review, as does model MAE above baseline. These are review heuristics, not promotion criteria. Monitor matched forecast count before drawing conclusions.

## Release and recovery

From a configured project checkout with the private Python environment and PYTHONPATH including the repo and src, run these commands separately.

```powershell
python -m deployment.lakeflow --trial
python -m deployment.lakeflow
python -m deployment.verify_lake
python -m deployment.network_dashboard
python -m deployment.lakeflow --promote
python -m deployment.lakeflow --index
```

Wait for a successful trial before promotion. Inspect the row counts, the MLflow run and registry version. Promotion checks the candidate digest and current checkpoint. Keep the protected pre-lake and before-monitor backups. Never copy those files into Git. The AI/BI dashboard uses the latest forecast cutoff. The Windows app can lag until the PC runs. Windows checks the same snapshot, reuses a matching job output or requests a catch-up job, then verifies local reports before advancing its checkpoint.

For a failed run, inspect the job task output and quarantine_daily first. Do not overwrite a conflicting raw file or advance a cursor manually. Repair the producer or validation code, test an isolated build and replay the affected cutoff. Validated snapshots and forecasts use insert-only merge keys. A failure after Gold validation can leave new actuals available before forecasts. Inspect both cutoffs. If a rollback is needed, pause the new trigger, restore the previous saved job settings and dashboard definition from the protected backups, and revert the Windows task action to the previous installed directory. Retain Delta history for investigation.

## Verification on 1 January 2027

The release cutoff was 31 December 2026. Read-only SQL checked all 365 calendar dates, 3,650 distinct hospital-days and 68,039 admissions. The 363 earlier daily bundles were reconstructed from the deterministic generator. The last two were already in the project Volume. All seven fact and seven dimension views returned rows. No encounters lacked a valid department version. The quarantine table had zero rejected batches. Local rejection tests cover missing sites and a changed event.

| Check | Observation |
|---|---|
| AI/BI | Six counters and three tables. Query returned ten hospitals, 194 daily admissions and 1,306 forecast admissions rounded across the next week. |
| Delta replay | Both forecast cutoffs retained 70 distinct hospital and horizon combinations each. |
| MLflow | The new daily run logged 15 metrics. Registry version 1 was READY and linked to that run. Replay returned the same run ID and version. |
| Accuracy | Ten one-day comparisons. Mean absolute error was 0.869 admissions against 1.500 for the weekly baseline. H01 and H09 exceeded their local baseline errors. |
| Drift | Maximum absolute change of 4.846% using the illustrative 20% threshold. |
| Recovery | Cloud automatic-mode replay matched the validated output. The local handoff reused the result with new submission disabled. The installed worker returned 0 on a same-day repeat. |

The two older forecast releases retain their original model identifiers. The registered version was fitted again and reproduced the latest predictions. It did not create the original historical forecasts. Failure notification settings were read back from the job. No failure email was sent as a test. The first scheduled 00:30 execution is pending. Free Edition limits and lack of a production SLA remain relevant.

## Deployment limits

Free compute can stop or exhaust quota. Windows must be available for local synchronization. The shared accounts are for demonstration. Production use requires separate identities, secret rotation, access reviews, load tests, backup restoration drills, tested notification delivery and monitored infrastructure. Do not use the sample model for clinical decisions.
