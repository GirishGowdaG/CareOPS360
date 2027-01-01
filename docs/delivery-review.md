# CareOps 360 | Submission review

1 January 2027 / H01 through H10 / Synthetic data only

## What to demonstrate

Open the private Databricks app **careops360-network** and choose Admin, then Summary. The PostgreSQL table shows each training ward's latest event timestamp in India, counts for that event day, beds, staffing, inventory, maintenance and a movement forecast. The separate planning table shows seven daily estimates per hospital. Open **CareOps360 - Daily operations and forecasts** in AI/BI for the ten-site comparison and the new ward table.

The local Next.js screen streams bed changes. The hosted app shows the last successful batch. A report can be older than the ward events. Read the dates on the tables before comparing them.

## Acceptance evidence

| Check | Observed result |
|---|---|
| First admin release | 570 accepted PostgreSQL events and 234 admissions across H01 through H10 |
| Repeat through the installed daily worker | 30 additional events, one new admission at each site. The deployed admin snapshot contained 244 admissions. H01 moved from 18 to 19. |
| End-to-end check | Compared the active deployment ID and its release.json with the checked Gold results. All ten site rows and all 70 planning estimates matched. |
| dbt on Databricks | Four views and three data tests passed on both runs. dbt Core 1.12.0 and dbt-databricks 1.13.2. |
| Second ward training run | 410 examples, ten event-horizon estimates. The source has 600 accepted network events plus 11 earlier fixture events outside this topic. |
| Ollama and pgvector | Indexed 80 approved passages with all-minilm. Qwen 2.5 0.5B returned an exact cited excerpt for staff and patients at all ten sites. The test covered two questions repeated across 20 accounts. |
| Connected browser | GitHub Chrome saw all 100 H01 events with p95 of 0.794 seconds. All seven report views and the staff finance denial passed. |
| Application tests | 61 Python tests and 65 subtests passed. The React checks covered admin, staff and patient views. |
| Job timing | The installed Windows worker was invoked manually with the scheduled arguments. Completion took about 3 minutes 17 seconds. The next unattended trigger has not been observed. |

The local assistant uses the two approved handbooks. The hosted assistant still uses the Databricks deployment. A passing sample does not establish answer quality on other questions.

## Trace a transaction

~~~mermaid
flowchart LR
  A[Python simulator] --> K[Kafka] --> P[PostgreSQL]
  P --> L[Local FastAPI and Next.js]
  P --> E[Checked incremental export] --> V[Unity Catalog Volume]
  V --> B[Auto Loader and Bronze Delta] --> S[Silver events]
  X[CSV shifts, JSON equipment, REST stock and PostgreSQL beds] --> U[Silver support]
  S --> G[dbt ward Gold]
  U --> G
  G --> M[Random Forest movement forecast]
  G --> D[AI/BI]
  M --> R[PostgreSQL reconciliation and app publication]
  G --> R
  N[365 days of network history] --> H[Network Gold and MLflow] --> F[Seven-day planning] --> R
~~~

1. The [exporter](../deployment/live_export.py) checks contiguous offsets against accepted events and the census. It commits a private archive cursor only after reading back the uploaded files and manifest.
2. [Auto Loader](../databricks/09_ward.py) runs with availableNow and a persistent checkpoint. A second run retained 540 earlier deliveries and added 30. Silver merges accepted events by hospital and event ID. Uncommitted files, malformed data, gaps and duplicates block publication or enter quarantine.
3. [Source collection](../deployment/ward_sources.py) uses the configured PostgreSQL inventory and synthetic daily CSV, JSON and loopback FastAPI stock inputs for every hospital. Faker generates the fixtures. The operational support snapshot uses a separate Silver merge.
4. Four [dbt models](../analytics/models/schema.yml) build daily movements, current wards, rolling model features and network planning. The [release gate](../deployment/ward_release.py) compares counts and current beds with PostgreSQL, verifies every site has a matching prediction and checks the network cutoff and horizons. A changed aggregate changes the hosted build fingerprint even on a same-day release.
5. The [ward model](../databricks/10_ward_forecast.py) uses previous movements and occupied beds to estimate admissions in the next ten movements. The first 570 events yielded 380 training examples and ten estimates. There is only one observed ward day. This model has no demonstrated out-of-sample accuracy.
6. The seven-day Random Forest uses the original 365-day network history. The ten-bed simulator is a different population. Mixing the totals would inflate admissions. H01 and H09 use the weekly baseline in the planning view while their accuracy flags remain visible. This is a fallback, not evidence of improved model accuracy.

## Run and verify

Use the configured Windows account and Docker Desktop. The existing network job runs at 00:30 IST. The 01:00 Windows task runs the network handoff, exports ward events, triggers the two Lakeflow tasks around dbt, reconciles and deploys. Keep the PC available. If the feed is stopped, there are no new events to publish. A failed release leaves the last app snapshot in place. Inspect daily.log, the two ward jobs and dbt results before replaying. AI/BI reads current SQL views and can refresh independently.

Use [the local guide](live-network.md) for a simulation. The Windows runtime needs [desktop dependencies](../requirements-desktop.in) and a separate virtual environment at %LOCALAPPDATA%\CareOps360\dbt with [these packages](../analytics/requirements.txt). A configured OAuth login, private project files and workspace bootstrap are required. The profile obtains a short-lived credential from the Windows session. Keep logs, compiled models, snapshots and credentials outside source control.

~~~powershell
$root="$env:LOCALAPPDATA\CareOps360"
$python="$root\runtime\Scripts\python.exe"
& $python -I -B "$root\network-online-v9\deployment\worker.py" --network --online
~~~

To inspect published totals in the project schema, run the following SQL.

~~~sql
SELECT site, ward_day, admissions, transfers, discharges, occupied, free, last_pos
FROM gold_ward ORDER BY site;
SELECT site, method, status, count(*) AS days
FROM gold_outlook GROUP BY ALL ORDER BY site;
~~~

## Access and recovery

- The owner retains the demo role switcher. Named staff and patients require explicit workspace access and a private dashboard-access.bin mapping from lowercase workspace email to role and site. Chat-only grants stay separate. No customer accounts were invited. Twenty synthetic mappings were tested. Keep the identity proxy in place.
- Run python -m deployment.ward_audit from the configured desktop environment for visible broad grants. Check inherited access and external sharing separately. No patient identifiers are included in the new hosted ward aggregates.
- A local restore into an isolated database produced matching event hashes for 581 records across all ten sites. This was a point-in-time exercise. Schedule protected backups, define recovery targets and rehearse complete recovery before operational use.
- GitHub Actions validates code and has a separate dbt parse job. The manual cloud build requires a protected careops-lab environment and a separate authorized credential. It is not enabled with the owner's personal login. The working daily deployment uses Windows OAuth. VS Code 1.150.0 was verified. No public GitHub Projects board was confirmed.

## Delivery boundary

This is a non-commercial demonstration. [Databricks Free Edition limits](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations) prohibit commercial use. Before a customer pilot, obtain eligible hosting, replace synthetic interfaces with authorized sources, validate identities and data isolation, review privacy obligations, remove demo credentials, test outage alerts, assess sustained load and get customer acceptance. No live patient data or clinical decisions.

See the [historical review](archive-review.md) for the previous architecture and the original gaps.
