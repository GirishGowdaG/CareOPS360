# CareOps 360 · Engineering handover

31 December 2026. Based on careops-cloud-review at e5715d9. This branch is under review. The earlier [cloud audit](cloud-audit.md) documents a different test run. The acceptance CSV keeps prior lab results separate from fresh end-to-end evidence.

## Reproduce the lightweight checks

Run from the checkout containing pyproject.toml in Windows PowerShell with Python 3.13 and Node 24. Keep the virtual environment on NTFS if the project drive cannot create links. The test run used an isolated temporary environment and PYTHONPATH.

~~~powershell
py -3.13 -m venv .venv
$python = '.\.venv\Scripts\python.exe'
$env:PYTHONPATH = "$PWD\src"
& $python -m pip install -r requirements-services.lock
& $python -m pip check
& $python -m careops360 smoke --input examples/H01_admission.json
node tests/demo.cjs
& $python -m pytest -q --cov=careops360 --cov-report=term-missing
& $python -m pytest -q integration/test_api.py
& $python -m ruff check .
& $python -m ruff format --check .
& $python -m mypy src/careops360
npm --prefix web ci --ignore-scripts
npm --prefix web run build
& $python scripts/check_evidence.py docs/acceptance.csv
~~~

The evidence checker deliberately exits 1 while any record lacks sufficient proof. It cannot run a service test.

## Observed evidence

| Check | Result | Boundary |
|---|---|---|
| Windows Python 3.13.18 | 26 passed, 65 subtests, 345 of 348 package statements | Coverage excludes adapters, browsers and notebooks |
| Smoke and Node 24.19 | One valid H01 admission at 04:30 UTC. Demo discharge, replay, bed reuse and six reconciliation cases passed | Local examples |
| FastAPI | Two tests passed. All twelve paths denied anonymous and unauthorized identities. Cross-site capacity and questions denied. Seven report reads exercised | In-process ASGI with database and model doubles |
| Next.js 16.5.3 | Single-worker production build passed with React 19.3.1 | No connected browser latency claim |
| Databricks Free Edition | Fresh managed Volume, 54-byte synthetic line and 64-byte checksum. Delta returned B09, B09, B10, B10 at versions 1, 1, 2, 2. One row remained and history showed MERGE | Private completion probe, equivalent to databricks/00_volume.py. The earlier cloud notebooks were not rerun after formatting |
| Docker Desktop | WSL 2 and Compose present. Linux engine pipe unavailable and under 1 GiB free RAM with active paging | No smoke, container or model deployment claim |

The first local Python install failed creating a version link on the project filesystem. The separate temporary environment succeeded. The first Next build used a short Windows path and missed package.json. Running npm with the full project prefix resolved it. The first sandbox TestClient probe stalled. The explicit ASGI transport test passed outside that sandbox.

## Live path and access

1. On a machine with sufficient free memory, start with `pwsh -NoProfile -File scripts/check-runtime.ps1`. Verify Docker Desktop licensing and engine readiness first. Run scripts/run-container-smoke.ps1 twice. Review [runtime prerequisites](runtime-preflight.md) before using scripts/infra.ps1. Never reset existing storage or delete volumes to fix a failed run.
2. Only in a fresh dedicated careops database, inspect and apply migrations 001, 005 and 008 once in order as the bootstrap administrator with psql ON_ERROR_STOP enabled. The roles are NOLOGIN groups. Provision separate private logins with the appropriate membership. Set CAREOPS_APP_DSN and CAREOPS_WRITER_DSN through private process configuration. A checksum migration ledger and database-level tenant controls remain open.
3. Create the topic careops360.stays.v1 on the loopback broker. Start `python -m services.live consume`, then `python -m services.live produce examples/H01_flow.jsonl` against a fresh synthetic database with a single partition for deterministic inter-stay order. For a formatted JSON file, convert it to one compact line first. The consumer stores the delivery and bed changes in one transaction before committing the offset. Run `python -m services.live mail` for due alerts in local Mailpit. Delivery may repeat after a crash between SMTP and database acknowledgement.
4. CAREOPS_ACCOUNTS is a private JSON map from randomly generated bearer tokens of at least 24 characters to arrays of actor, hospital and role. Do not use patient identifiers. Run `python -m uvicorn services.api:app --host 127.0.0.1 --port 8000` and `npm --prefix web run start`. Open http://127.0.0.1:3000. Use Ctrl+C to stop each worker. Run scripts/infra.ps1 stop only for this project's services.
5. Operations reads capacity, live events, alerts, approved guidance, dashboard, labs, inventory and forecasts. Finance reads claims and revenue. Analysts read dashboard, labs, inventory, data quality and forecasts. Report reads require a scoped co.reports snapshot. Policy readers currently receive no approved operations excerpt. The assistant reads capacity directly. Policy answers require the local Ollama service, CAREOPS_EMBED, CAREOPS_CHAT and matching _DIGEST settings, plus an approved indexed guide. No paid fallback.

## Cloud and recovery

Use an isolated Free Edition workspace. Run databricks/00_probe.sql to inspect the context, then 00_volume.py once per disposable probe. Record its unique schema. A retry of the entire probe creates another schema. Keep the original notebook untouched. For release_checks.py supply a new lab suffix and select the matching schema in sql/release_quality.sql. The default is workspace.careops_dev_review01. Rerun the same lab to test idempotence. A wrong total must leave the previous Gold visible. Never advance a source cursor manually. Inspect quarantine before retrying the original immutable files.

## Open gates

- FR-01–06 require real broker ordering, crash recovery, persisted duplicate and late-event controls, scoped live refresh and a 100-event latency measurement.
- FR-07–13 require real five-source connectors, restart across sessions, complete candidate and control totals and concurrent promotion proof. The current manifest function accepts supplied bytes and controls.
- FR-14–18 require durable integrated warehouse history, scoped BI, four alert rules, actual email capture, retries and acknowledgement evidence.
- FR-19–21 need admission-level lineage, publication-time features, late corrections and reproducible model reload. The prior daily synthetic lab is not this integration.
- FR-22–26 need approved policy indexing, model and access verification, revocation, citation checks, live API and browser exercise.
- Recovery, scheduling, scale tests and clean-machine reproduction remain open. Roll back code by switching to the original review branch after preserving pending edits. Do not move main or overwrite shared cloud objects.

## Interview demonstration

Show the synthetic H01 admission, compare the independent CSV with the event and explain why replay must not change occupancy twice. Show the Databricks version check and the historical forecast comparison. Demonstrate the UI build separately. A passing mocked API test proves a permission rule in the handler. It does not prove a deployed hospital workflow.
