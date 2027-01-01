# CareOps 360 change history

## 2027-01-01 | Submission links 05

Verified the corrected connected browser checks for seven report views and staff finance denial. All 100 Chrome events arrived with p95 of 0.794 seconds. The documentation checker rejected a directory target in the new delivery review. Linked the dbt schema file directly and repeated the checks. No application code changed.

## 2027-01-01 | Desktop report navigation 04

The browser regression timed out because the local staff menu omitted four allowed reports. Restored Overview, Inventory, Labs and Forecast. The connected check now verifies that Claims is absent from the staff menu and a direct authenticated request returns 403. The earlier GitHub run failed at the published report browser check. Rebuilt the Next.js application and checked the updated test script locally.

## 2027-01-01 | Submission evidence 03

The installed Windows worker completed a second full publication. Verified the active app snapshot readback against all ten Gold rows and 70 planning estimates. Admissions rose from 234 to 244. Verified 80 approved pgvector passages and 20 cited answers with the two local Ollama models. The timed trigger and customer acceptance remain separate checks.

## 2027-01-01 | Ward integration 02

Connected incremental PostgreSQL exports to Auto Loader, Delta Bronze and Silver, four dbt models, Databricks AI/BI and the hosted admin summary. Added synthetic shift CSV, equipment JSON and pharmacy REST sources, named site access, a grant audit and an additional movement forecast. H01 and H09 retain accuracy warnings and use a planning fallback. The first reconciliation found a local control query reading the wrong JSON level. Corrected it to read the original event and join the committed census. Confirmed 234 admissions across 570 accepted movements before publishing. The next ingestion reached 600 deliveries.

Verified 61 tests plus 65 subtests, React admin, staff and patient suites, Ruff, seven dbt build steps, the private app deployment, ten dashboard widgets and a PostgreSQL restore with equal hashes. No broad direct grants were visible. See the [submission review](docs/delivery-review.md) for delivery scope. Free Edition excludes commercial use. No customer acceptance or real patient processing is claimed.

## 2027-01-01 | Live network 01

Added ten-site Kafka and PostgreSQL occupancy, role-scoped Next.js navigation, local policy indexing and a verified event archive. Tested 20 accounts, ten parallel streams and 100 changes with p95 of 1.30 seconds rounded up through Next.js. Tested Mailpit delivery and repeat acknowledgement. Verified 230 archived deliveries in two incremental batches. The ten-site daily worker includes the export. Its next scheduled execution remains unobserved.

Passed 60 tests and 65 subtests, Ruff and the web build. Rechecked the 365-day lakehouse, 14 views and 70 forecasts. See the delivery review for missing live-to-Gold integration and customer release gates. Local Ollama model acceptance is pending after an interrupted image download.

## 2027-01-01 | Lakehouse 01

Promoted the ten-site medallion notebook after a saved validation run. The initial temporary submission used an incompatible Pydantic environment and stopped before ingestion. A saved validation job completed the full 365-day backfill. Verified 3,650 site-days, 68,039 admissions, 14 populated reporting views, no missing department joins, 70 unique predictions and model version 1. The automatic-mode replay returned the same output and model version. Published nine AI/BI widgets and configured 00:30 IST scheduling and failure notification to the workspace owner. Windows worker v9 verified reuse and passed a same-day restart. Local tests passed 48 checks and 65 subtests.

See [the architecture and evidence](docs/lakehouse.md) for differences from the proposed diagrams. The next timed cloud run, failure email delivery and longer-term model performance still need observation.

## 2027-01-01 | Staff and patient navigation 02

Simplified each portal to five sections. Staff can find the duty roster and attendance together under Schedule. Hospital reports use a separate selector. Patient Home prioritises the next appointment with four shortcuts. Visits and Records group related details. Checked 360 staff views, 80 patient views, 66 admin views and 16 operations and chat screens. Shared demo data and access limits remain unchanged.

## 2027-01-01 | Admin portal 02

Reduced 16 primary admin tabs to five sections. Removed the duplicate overview, grouped detailed reports, moved assistant previews under Operations and collapsed bed assignments. Checked all 15 report selections, 66 admin views with both fixtures and release data, 360 staff views and 80 patient views. Expense and attendance simulations remain unchanged.

## 2027-01-01 | Admin portal 01

Published a network summary, shift attendance, a seven-day duty roster, patient assignments, collections and expense estimates, and operating alerts. The latest staff status and task count are available to admins until the server restarts. Costs use documented sample rates. A persistent attendance store and recorded operating expenses remain outside this demo.

Passed 66 admin views with both fixtures and the daily release, 360 staff views, 80 patient views and 22 API, reporting and planning tests. Checked all 60 staff reporting slots. Observed the existing scheduled task finish successfully at 01:00 IST and verified deployment coverage for ten hospitals and 70 forecasts.

## 2027-01-01 | Staff portal 01

Published My duty, duty roster, attendance, assigned patients, daily tasks and handover for ten hospitals. Each shift has two fictional coordinators. Shared demo actions last for the current login and reporting day. Real staff records, payroll and patient assignments remain outside this simulation.

Verified 360 staff views, 60 shift workflows, 80 patient views and 21 API, reporting and planning checks. Walked through a simulated shift in Chrome. Confirmed live role filtering, published frontend files, 70 forecasts and a successful repeat of the upgraded daily worker. The next unattended run remains to be observed.

## 2027-01-01 | Patient portal

Published eight patient views for ten sites, including file progress, treatment history, appointments, reports, prescription status, billing and help desk. All files are fictional. Verified 80 renders, 30 site/date checks, live patient API scope, published UI checksums and the updated daily worker. Individual identity and real medical records remain outside the shared demo.

## 2027-01-01 | Shared demo access

Added three role logins behind Databricks sign-in, server-side filtering, a local password viewer and free-text evidence selection with one-question context. Verified all three role logins, H10 chat responses, session revocation and ten-site role filtering through the deployed API. Corrected ordinal forecast questions. Passed 31 tests, 65 subtests and 13 API and reporting tests. Shared demo accounts do not identify individual users.

## 2026-12-31 | Online dashboard 02

Published eight operating views and two chat views across ten synthetic sites. Added 30 simulated equipment service dates and role-specific retrieval with a cited fallback. The signed-in Chrome app showed the network totals, equipment register and forecast table. Both chats returned model answers with sources. Verified 108 local render combinations, 30 unit tests, 65 subtests, 12 API and reporting tests and a same-day Windows task repeat. No chat-only accounts were assigned. The first unattended daily run remains pending.

## 2026-12-31 | Online dashboard 01

Deployed an owner-restricted React and FastAPI app on Databricks Free Edition with ten synthetic sites and 70 predictions. Connected the existing Windows task and verified a same-day repeat with result 0. Ten API and reporting tests passed and the locked React rebuild matched the deployed bundle. The first overnight update is pending. See [online operations](docs/online-dashboard.md) for access and free compute limits.

## 2026-12-31 | Repository cleanup 01

Kept the current architecture, requirements and connected implementation. Retired older diagrams, duplicate planning documents, interim step notes and the original standalone simulation to Git history. Updated the project guide and checks for the current design. Ruff passed along with 28 tests and 65 subtests. Core package coverage was 99.14%. The first unattended daily run still needs observation.

## 2026-12-31 | Network daily 01

Upgraded the existing Windows schedule to process 10 synthetic hospitals. Added checked Volume delivery, shared daily training, a Delta merge, PostgreSQL reports and a private AI/BI dashboard. Verified a real Lakeflow run and replay, 70 predictions, 70 local report sections, both tables in Chrome and a successful manual task start. Local tests passed with 99.14% coverage of the core package. The first unattended start is pending. See [daily operations](docs/desktop-deployment.md).

## 2026-12-31 | Windows daily deployment

Verified Docker Desktop, Kafka, PostgreSQL and Mailpit on the personal PC. The new finite Lakeflow job received 54 synthetic source rows and returned six checked reports. All six AI/BI cards rendered in Chrome. Task Scheduler registered the 01:00 IST trigger and returned 0 on a manual same-day repeat. See the [deployment record](docs/desktop-deployment.md).

## 2026-12-31 | Completion branch handover

The connected [GitHub workflow](https://github.com/GirishGowdaG/CareOPS360/actions/runs/53002038784) passed the five-source integration, recovery, forecasting, seven browser reports and restore drill. A previous fresh-worker run failed. Synchronous reads and diagnostic reporting were added before the successful rerun. The [model workflow](https://github.com/GirishGowdaG/CareOPS360/actions/runs/52995157124) passed real Ollama evaluation. All 26 scenario records have evidence. Added the model card, access map, operator guide and syntax-checked Windows app launchers. No recurring task or production deployment was enabled.

## 2026-12-31 | Lakeflow retry and fresh-worker recovery

The Free Edition serverless job verified ten synthetic payloads, failed once after Bronze and recovered on its configured retry. Release 2 showed ten encounters. Added a dry-run entry point, separate worker test, concurrent promotion test and a bounded storage measurement. Real Ollama generation and 100 Chrome observations passed on the preceding revision.

## 2026-12-31 | Five sources, Delta controls and local policy generation

Added scoped guide retrieval, two local model checks, separate data dependencies and an H01 batch exercise. Four reporting tests passed locally. The integration workflow uses disposable Linux storage for Delta, separate from the Databricks workspace.

## 2026-12-31 | Live workflow verification

GitHub Actions run 52990835668 passed both jobs. Chrome recovered after an interrupted stream and displayed four changes from Kafka through PostgreSQL, FastAPI and Next.js. Scoped policy tests used real pgvector with fixed model responses. Recorded eight passing scenarios and 18 open requirements in the [tracker](docs/acceptance.csv).

## 2026-12-31 | Live checks and daily alerts

Verified Kafka, PostgreSQL, pgvector installation and Mailpit on GitHub Actions run 52989320638. Added daily threshold tracking, recovery, a repeat-safe acknowledgement and HTTP integration checks. The daily rules accept prepared controls. Source extraction remains open.

## 2026-12-31 | Steps 02B, 02C and 10 | Isolated integration checks

Pinned four registry manifests and added separate package and service jobs. The service exercise requires a fresh runner and reads no repository secrets. CI outcome must be checked separately before acceptance.

## 2026-12-31 | Steps 02B–10 | Completion branch in progress

- Added ward transitions, reconciliation and manifest staging, PostgreSQL migrations, Kafka and Mailpit workers, a local policy adapter, FastAPI routes and a Next.js client.
- Verified 26 Python package tests and 65 subtests, two ASGI and policy contract tests using doubles, Node demo, build, lint, strict package typing and an isolated Volume and Delta replay. See [open checks](docs/continuation.md).
- Docker engine unavailable. No release, integration sign-off or changes to main.

Dates use UTC and show when the work was recorded in Git. Earlier designs are reconstructions from the planning briefs. Original creation dates are unknown.

## 2026-12-31 | Steps 02B–10 | Cloud prototype review in progress

- Recorded [CO-001 evidence](docs/cloud-audit.md) for all 26 requirements, including simulated routes, policy retrieval and ward events.
- Verified two synthetic Delta releases with 3,650 hospital days, 64,150 admissions, two rejection reasons and repeatable publication. The chronological forecast test returned 32 MLflow metrics and 70 unique scores after retry.
- Added SQL diagnostics and a Python forecast validator. Prepared local Compose, SQL migration and PowerShell drafts. Checked YAML structure and Python syntax in Databricks. Windows, Kafka, database, Mailpit, application, RAG and deployment acceptance remain open. No milestone tag.

## 2026-12-26 | Step 02B (CO-004B) | Runtime preparation in progress

- Added guarded local runtime checks, Linux hello-world Compose fixture, optional WSL budget example and [verification notes](https://github.com/GirishGowdaG/CareOPS360/blob/b258dff2e9a9e2a1049acc6564d7508fa50538f2/docs/step-summaries/step-02B-container-runtime.md).
- Ten simulated runtime scenarios passed. Host checks stopped at missing WSL and Docker. Storage errors block further setup. Live smoke tests and completion tag remain pending.

## 2026-12-26 | Step 02B (CO-004B) | Admission parsing

- Reject duplicate JSON names before validating the admission. Added CLI checks for conflicting, identical, nested and escaped names, zero counters and sanitised errors.
- Verified 21 Python tests, Node, smoke, coverage, Ruff, mypy and dependencies. Container checks remain separate.

## 2026-12-26 | Step 02A (CO-004A) | v0.4.0

- Rejected invalid calendar dates before demo reconciliation. Added the isolated Python package, pinned Windows dependencies, typed settings, structured logs and a synthetic admission smoke command.
- Verified a second installation, 20 tests, 100% statement coverage, Node regressions, Ruff, mypy, pip checks and non-zero failure exits. See [validation](https://github.com/GirishGowdaG/CareOPS360/blob/b258dff2e9a9e2a1049acc6564d7508fa50538f2/docs/step-summaries/step-02A-python-foundation.md).
- Container decisions and service setup remain deferred to later steps.

## 2026-12-26 | Step 01 (CO-003) | Environment assessment

- Recorded target PC capacity, reusable versions, local ports, resource estimates, costs and 17 risks. WSL is absent and available memory is limited.
- Verified five Free Edition SQL results after selecting Unity Catalog. Reviewed group grants without writing data. See [assessment](docs/environment/environment-assessment.md).
- Ten Python tests, the Node demo, PowerShell parsing and inventory execution passed. Setup, isolated write tests, job runs and concurrent workloads remain deferred. Milestone `step-01-v0.3` covers assessment only.

## 2026-12-25 | Step 00A (CO-002A) | Review follow-up

- Separated delivery IDs from stays and tested old admission replay and conflicting event IDs. Aligned twelve proposed routes, recovery, monitored days, delivery tests and forecast evaluation.
- Eight Python tests and the Node demo passed. The existing tag remains at the imported baseline. Live integrations remain pending.

## 2026-12-25 | Step 00 import (CO-001) | v0.2.1

- Verified the bundle and fast-forwarded `main` from `dbd8c03` to `a8165bf`. Recorded the local update, test, commit and GitHub verification workflow in AGENTS.md.
- All eight Python tests and the H01 demo checks passed, including all six reconciliation cases. CO-003 environment checks remain pending.

## 2026-12-25 | Step 00 review (CO-001) | v0.2.1

**Git tag** - `step-00-v0.2.1`

- Corrected discharge and replay by tracking the bed assigned to each encounter. An additional admission can reuse the released bed without moving other patients.
- Replaced copies of the live admission IDs with independent offline CSV samples. The demo checks six outcomes, quarantines malformed corrections and leaves current beds unchanged.
- Made [CO-001 v0.2.1](docs/CareOps360_CO-001_Requirements_v0.2.1.md) authoritative. Updated the guide and architecture, and archived the former draft. Restored lab percentiles, inventory movements, daily stock-out grain and a shared forecasting model. Separated durable extraction progress from successful publication.
- Added [an ID mapping](docs/CO-001_requirement_mapping_v0.2.1.md) for all 26 GitHub requirements. Seven of the twelve proposed API paths are new. The pre-reconstruction ID list and exact missing paths remain unavailable.
- Updated Markdown checks to skip dependency and build trees. Tested the H01 UI, independent inputs, replay, ID and API coverage, diagram connectivity and the PDF guide.
- Pending work includes actual environment checks, Kafka and Delta processing, deployment and measurement. No real hospital records are involved.

## 2026-12-24 | Step 00 (CO-001) | Planning draft v0.2

**Git tag** - `step-00-v0.2`

- Reconstructed [the Step 0 guide](https://github.com/GirishGowdaG/CareOPS360/blob/b258dff2e9a9e2a1049acc6564d7508fa50538f2/pdf/archive/CareOps360_Step_0_v0.2.pdf), [26 requirements](https://github.com/GirishGowdaG/CareOPS360/blob/b258dff2e9a9e2a1049acc6564d7508fa50538f2/docs/archive/CareOps360_CO-001_Requirements_v0.2.md) and the [v0.2 architecture](https://github.com/GirishGowdaG/CareOPS360/blob/b258dff2e9a9e2a1049acc6564d7508fa50538f2/docs/archive/CareOps360_HLD_v0.2.png) from the expanded brief. These files supersede the initial batch design.
- Added a live Kafka path, a daily reconciliation design, a seven-day forecast plan and an authorised policy assistant to the proposed architecture.
- Included the H01 simulation and synthetic examples. Added Windows and Databricks inspection commands for the next step.
- Verified the diagrams against the Mermaid edges, the sample inputs, the requirement IDs and the offline demo. Reviewed all ten rendered PDF pages. No production or cloud workload was tested.
- Next up is CO-003. Actual capacity, permissions and free workspace feasibility are still open.

## 2026-12-24 | Initial design v0.1

**Git tag** - `design-v0.1`

- Captured local incremental ingestion, the Databricks lakehouse, quarantine, quality checks and reporting in [an editable diagram](https://github.com/GirishGowdaG/CareOPS360/blob/b258dff2e9a9e2a1049acc6564d7508fa50538f2/docs/archive/CareOps360_HLD_v0.1.drawio).
- Added [the preview](https://github.com/GirishGowdaG/CareOPS360/blob/b258dff2e9a9e2a1049acc6564d7508fa50538f2/docs/archive/CareOps360_HLD_v0.1.png) and [Mermaid source](https://github.com/GirishGowdaG/CareOPS360/blob/b258dff2e9a9e2a1049acc6564d7508fa50538f2/docs/archive/CareOps360_HLD_v0.1.mmd) so future designs can be compared with this proposal.
- Checked the diagram structure and preview. This design was never deployed as part of this project.
