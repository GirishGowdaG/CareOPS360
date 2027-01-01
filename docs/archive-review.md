# Historical review before the ward integration

Superseded by the [current delivery review](delivery-review.md).

Reviewed 1 January 2027 against the [26 functional requirements](CareOps360_CO-001_Requirements_v0.2.1.md) and the proposed technology stack. Scope is a ten-site synthetic demo. Customer production release is blocked.

## Follow one admission

| Path | Where the data goes | Result |
|---|---|---|
| Live ward | Python → Kafka → PostgreSQL → FastAPI → Next.js | Staff can see the local census change. All ten hospitals recorded admissions, transfers and discharges. |
| Event archive | PostgreSQL deliveries + accepted events + changes → checks → Unity Catalog Volume | Verified separate ranges 0–129 and 130–229. The first 230 events were read back. The Windows worker calls the exporter after app publication. The scheduled run with this new step remains to be observed. |
| Daily analytics | Synthetic daily JSON → Volume → Bronze → Silver → Gold → SQL and AI/BI | Uses landing/network/v1. The job can generate its daily file when missing. It does not ingest the landing/live/v1 archive. |
| Online app | Checked daily output → local report snapshots → Databricks App | The hosted React dashboard shows daily releases. It does not subscribe to the PC's Kafka stream. |
| Forecasting | Daily Gold admissions → scikit-learn random forest → MLflow → Delta forecasts | Seven dates at each hospital. Model error exceeded the weekly baseline at H01 and H09 in the latest monitor. |
| Policy assistant | Approved handbooks → Ollama → pgvector → scoped retrieval → local model → cited excerpt | Separate from the hosted assistant. [Local operation and checks](live-network.md). |

A new PostgreSQL admission has no demonstrated path to the hosted daily KPIs. Before merging the two paths, establish an authoritative event feed for each hospital and a consistent staffed-bed inventory. The ten-bed local training wards and daily generated hospitals use different populations. Simply adding counts would risk double counting.

## Databricks evidence

[Read-only verification](../deployment/verify_lake.py) for the 365 days ending 31 December 2026 checked the following objects.

| Object | Observed result |
|---|---|
| bronze_daily | 365 daily batches |
| silver_daily | 3,650 hospital-days |
| quarantine_daily | Zero rejected batches at review time. This alone does not prove rejection handling. |
| gold_releases | 365 approved dates |
| gold_daily | 3,650 hospital-days and 68,039 admissions. This SQL view joins Silver to checked release records. |
| Reporting views | Seven populated facts and seven populated dimensions |
| network_daily | 70 forecast rows for the cutoff, seven unique horizons per hospital |
| AI/BI dataset | Ten sites, 194 admissions on the last reporting day |
| Lakeflow | Network daily schedule enabled, last run successful. Validation, desktop and H01 jobs were on demand. |

## Requirements and stack

| Plan | Evidence and scope |
|---|---|
| FR-01 to FR-06 | Kafka projection, version checks, alerts and reconnecting streams implemented. The local test measured the 95th percentile at 1.30 seconds rounded up across 100 events through the Next.js proxy. Browser paint time under customer load is unverified. |
| FR-07 to FR-13 | PostgreSQL, CSV, JSON, REST and event extraction exist in [the extractor](../pipeline/extract.py) and test fixtures. The scheduled network release uses finite synthetic batches. It does not run the complete five-source flow for all ten hospitals. The network job uses batch reads, not Auto Loader. Rehearse interruption, rejection and replay with customer-shaped synthetic data. |
| FR-14 to FR-18 | Spark SQL views, historical dimensions, KPI logic, rules and Mailpit tests exist. Capacity delivery and repeat acknowledgement were checked locally. Mailpit is a test inbox. Customer escalation and response procedures are unverified. |
| FR-19 to FR-21 | Checked forecast coverage and monitoring. Resolve the two accuracy warnings and agree acceptance thresholds before operational use. |
| FR-22 to FR-26 | Scoped local policy and numeric routing are separate from hosted demo chat. Twenty role/site accounts passed access checks. Require a customer-approved policy corpus, role tests and an answer-quality review. |

Draw.io and Mermaid files, Git, GitHub, Docker, FastAPI, Pydantic, React, Next.js, pytest and GitHub Actions are present. The project uses Python generators without a verified Faker dependency. Swagger UI is available on the local API. No Bruno collection, GitHub Projects board or specific editor workflow was verified. GitHub Actions runs checks. Deployment uses scripts and scheduled tasks.

The [lakehouse implementation](../pipeline/lake.py) uses PySpark, Delta and SQL directly. No dbt project, models or dbt run were found. The requirements allow SQL and PySpark in place of dbt. A dbt migration is a separate decision if the customer requires that tool.

## Release gates

1. Use a commercial environment with agreed availability and support. [Databricks Free Edition restrictions](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations) prohibit commercial use.
2. Trace a single admission and correction from the source to a published report. Replay the files, prove a single effect, isolate invalid records, and retain the previous release on failure.
3. Replace shared demo access with individual identities, hospital-specific authorisation, audit records and a reviewed privacy and retention design. Do not process real patient data in this demo.
4. Remove dependence on a personal PC for unattended customer workloads. Test backup restoration, outages, capacity, monitoring, notifications and recovery objectives.
5. Complete customer acceptance testing for KPI definitions, forecasting, role isolation, chatbot refusals and the live screen latency target. Obtain sign-off before release.
