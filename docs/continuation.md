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

## GitHub integration evidence

[Run 52990835668](https://github.com/GirishGowdaG/CareOPS360/actions/runs/52990835668) passed both jobs at 2049df2. Chrome opened the Next.js capacity screen. The test interrupted its first live request. The client reconnected without a page reload and showed 9, 8, 9, 9 and 8 occupied beds. The transfer changed the sequence even though occupancy stayed at nine. The earlier browser run failed on the first update. The retry disabled compression, restricted the simulated interruption to one request and checked the sequence on the visible heading.

Eight scenarios have automated passing evidence. The remaining 18 include partial integrations, historical labs and missing checks. No release sign-off has been given.

[Run 52990034463](https://github.com/GirishGowdaG/CareOPS360/actions/runs/52990034463) passed on a disposable Ubuntu runner. Review the services job and the assertions in [real_stack.py](../integration/real_stack.py). The first package run failed, then passed with an absolute source path. The service job passed after the Kafka data directory was initialized. Those changes also improved diagnostics. The first failure did not establish a unique cause.

- The first 13 H01 messages caused 11 census changes. The consumer stopped before confirming offset 8. Its replacement received that offset again and left occupancy at nine. A late admission left ENC-009 closed and B09 available. ENC-010 retained B10.
- Six more messages tested a late copy, an altered copy and a reordered H02 stay. The database kept conflict and gap records. The missing steps had to be supplied before replaying the final discharge.
- A restricted database login handled all 12 routes through Uvicorn. Another hospital could neither see nor acknowledge the H01 alert. The seven reports used test fixtures. Browser evidence is tracked separately.
- The stock rule triggers below the reorder level. Lab duration and absolute settlement difference trigger above their limits in seconds and paise. The test supplies final daily values directly. A simulated connection refusal left one retry. Mailpit captured separate capacity and stock messages. Ambiguous failures after SMTP acceptance still need investigation.
- The vector extension stored a real guide paragraph. Reindexing retained one row. Draft, expired, incompatible model and revoked cases returned no usable evidence. Fixed vectors and a quote echo replaced local model calls.

To reproduce on a fresh isolated Ubuntu runner, use the [verification workflow](../.github/workflows/verify.yml). It provisions disposable services and runs `python -m integration.real_stack`. Never run this exercise against a shared database. It creates roles and synthetic test records. Use the [requirement tracker](acceptance.csv) for claim boundaries. PASS covers the named scenario only. LAB refers to earlier evidence. A blank commit means the historical test revision was not established.

## Live path and access

1. On a machine with sufficient free memory, start with `pwsh -NoProfile -File scripts/check-runtime.ps1`. Verify Docker Desktop licensing and engine readiness first. Run scripts/run-container-smoke.ps1 twice. Review [runtime prerequisites](runtime-preflight.md) before using scripts/infra.ps1. Never reset existing storage or delete volumes to fix a failed run.
2. Only in a fresh dedicated careops database, inspect and apply migrations 001, 005, 008 and 009 once in order as the bootstrap administrator with psql ON_ERROR_STOP enabled. The roles are NOLOGIN groups. Provision separate private logins with the appropriate membership. Set CAREOPS_APP_DSN and CAREOPS_WRITER_DSN through private process configuration. A checksum migration ledger and database-level tenant controls remain open.
3. Create the topic careops360.stays.v1 on the loopback broker. Start `python -m services.live consume`, then `python -m services.live produce examples/H01_flow.jsonl` against a fresh synthetic database with a single partition for deterministic inter-stay order. For a formatted JSON file, convert it to one compact line first. The consumer stores the delivery and bed changes in one transaction before committing the offset. Run `python -m services.live mail` for due alerts in local Mailpit. Delivery may repeat after a crash between SMTP and database acknowledgement.
4. CAREOPS_ACCOUNTS is a private JSON map from randomly generated bearer tokens of at least 24 characters to arrays of actor, hospital and role. Do not use patient identifiers. Run `python -m uvicorn services.api:app --host 127.0.0.1 --port 8000` and `npm --prefix web run start`. Open http://127.0.0.1:3000. Use Ctrl+C to stop each worker. Run scripts/infra.ps1 stop only for this project's services.
5. Operations reads capacity, live events, alerts, approved guidance, dashboard, labs, inventory and forecasts. Finance reads claims and revenue. Analysts read dashboard, labs, inventory, data quality and forecasts. Report reads require a scoped co.reports snapshot. Policy readers currently receive no approved operations excerpt. The assistant reads capacity directly. Policy answers require the local Ollama service, CAREOPS_EMBED, CAREOPS_CHAT and matching _DIGEST settings, plus an approved indexed guide. No paid fallback.

## Cloud and recovery

Use an isolated Free Edition workspace. Run databricks/00_probe.sql to inspect the context, then 00_volume.py once per disposable probe. Record its unique schema. A retry of the entire probe creates another schema. Keep the original notebook untouched. For release_checks.py supply a new lab suffix and select the matching schema in sql/release_quality.sql. The default is workspace.careops_dev_review01. Rerun the same lab to test idempotence. A wrong total must leave the previous Gold visible. Never advance a source cursor manually. Inspect quarantine before retrying the original immutable files.

## Open gates

- FR-01 to FR-06 still need a 100-event latency measurement and a hard process failure drill.
- FR-07 to FR-13 need real five-source extraction, cross-session checkpoints, independent controls and concurrent promotion. Start with one H01 business date and verify that a failed publication keeps the previous release visible.
- FR-14 to FR-18 need integrated warehouse history, measured BI results and alerts driven by the published controls.
- FR-19 to FR-21 need admission lineage, dated features, late corrections and a reproducible model reload.
- FR-22 to FR-26 need local Ollama verification, session hardening and combined policy and live-data tests.
- Recovery, scheduling, scale tests and clean-machine reproduction remain open. Roll back code by switching to the original review branch after preserving pending edits. Do not move main or overwrite shared cloud objects.

## Interview demonstration

Show the synthetic H01 admission, compare the independent CSV with the event and explain why replay must not change occupancy twice. Show the Databricks version check and the historical forecast comparison. Demonstrate the UI build separately. A passing mocked API test proves a permission rule in the handler. It does not prove a deployed hospital workflow.
