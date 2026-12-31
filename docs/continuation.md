# CareOps 360 · Engineering handover

31 December 2026. Based on careops-cloud-review at e5715d9. This branch is under review. The earlier [cloud audit](cloud-audit.md) documents a different test run. The acceptance CSV keeps prior lab results separate from fresh end-to-end evidence.

## Latest results

[Run 53002038784](https://github.com/GirishGowdaG/CareOPS360/actions/runs/53002038784) passed after the replay worker change. Both the package and service jobs succeeded. Chrome verified all seven published report screens and denied the operations account access to claims. It displayed 100 of 100 live changes at P95 0.797 seconds and maximum 0.801 seconds. The three-million-row storage test took 1.06 seconds on this run. These figures describe a paced, single-browser lab. The tracker records 26 passing scenarios. PASS applies only to the named scenario and its negative case. It does not certify all operational requirements for a production installation.

See the [operator guide](operations.md), [managed Volume and Lakeflow retry](lakeflow-evidence.md), [model evaluation](model-card.md) and [scenario tracker](acceptance.csv). Earlier results below are retained for comparison. The prior cloud audit has not been changed.

[Run 52995157010](https://github.com/GirishGowdaG/CareOPS360/actions/runs/52995157010) observed all 100 changes in Chrome. P95 was 0.793 seconds and maximum latency was 0.795 seconds. The same job wrote and counted 3,000,000 synthetic admission records in 50,000-row chunks across ten sites. The storage exercise used 19,680,304 bytes and took 0.74 seconds. Peak process memory was 533,136 KiB. This excludes the cost of sending three million events through Kafka or the browser. The database restore compared five tables in an isolated second database.

The first service run failed before Kafka storage was initialized. A later reporting run failed while writing an all-null measure. Explicit column types fixed that case. Run 52995470564 failed in the replay worker after an earlier pass. The next revision uses synchronous dataset reads and reports the worker exit status.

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
& $python -m pytest -q integration/test_api.py integration/test_reporting.py
& $python -m ruff check .
& $python -m ruff format --check .
& $python -m mypy src/careops360
npm --prefix web ci --ignore-scripts
npm --prefix web run build
& $python scripts/check_evidence.py docs/acceptance.csv
~~~

The evidence checker validates field completeness only. Inspect the tests, observations and remaining limitations for each scenario.

## Earlier Windows and cloud evidence

| Check | Result | Boundary |
|---|---|---|
| Windows Python 3.13.18 | 26 passed, 65 subtests, 345 of 348 package statements | Coverage excludes adapters, browsers and notebooks |
| Smoke and Node 24.19 | One valid H01 admission at 04:30 UTC. Demo discharge, replay, bed reuse and six reconciliation cases passed | Local examples |
| FastAPI | Two tests passed. All twelve paths denied anonymous and unauthorized identities. Cross-site capacity and questions denied. Seven report reads exercised | In-process ASGI with database and model doubles |
| Next.js 16.5.3 | Single-worker production build passed with React 19.3.1 | No connected browser latency claim |
| Databricks Free Edition | Fresh managed Volume, 54-byte synthetic line and 64-byte checksum. Delta returned B09, B09, B10, B10 at versions 1, 1, 2, 2. One row remained and history showed MERGE | Private completion probe, equivalent to databricks/00_volume.py. The earlier cloud notebooks were not rerun after formatting |
| Docker Desktop | WSL 2 and Compose present. Linux engine pipe unavailable and under 1 GiB free RAM with active paging | No smoke, container or model deployment claim |

The first local Python install failed creating a version link on the project filesystem. The separate temporary environment succeeded. The first Next build used a short Windows path and missed package.json. Running npm with the full project prefix resolved it. The first sandbox TestClient probe stalled. The explicit ASGI transport test passed outside that sandbox.

## Earlier GitHub integration evidence

[Run 52990835668](https://github.com/GirishGowdaG/CareOPS360/actions/runs/52990835668) passed both jobs at 2049df2. Chrome opened the Next.js capacity screen. The test interrupted its first live request. The client reconnected without a page reload and showed 9, 8, 9, 9 and 8 occupied beds. The transfer changed the sequence even though occupancy stayed at nine. The earlier browser run failed on the first update. The retry disabled compression, restricted the simulated interruption to one request and checked the sequence on the visible heading.

That earlier run covered eight scenarios. See the current tracker for later results.

[Run 52990034463](https://github.com/GirishGowdaG/CareOPS360/actions/runs/52990034463) passed on a disposable Ubuntu runner. Review the services job and the assertions in [real_stack.py](../integration/real_stack.py). The first package run failed, then passed with an absolute source path. The service job passed after the Kafka data directory was initialized. Those changes also improved diagnostics. The first failure did not establish a unique cause.

- The first 13 H01 messages caused 11 census changes. The consumer stopped before confirming offset 8. Its replacement received that offset again and left occupancy at nine. A late admission left ENC-009 closed and B09 available. ENC-010 retained B10.
- Six more messages tested a late copy, an altered copy and a reordered H02 stay. The database kept conflict and gap records. The missing steps had to be supplied before replaying the final discharge.
- A restricted database login handled all 12 routes through Uvicorn. Another hospital could neither see nor acknowledge the H01 alert. The seven reports used test fixtures. Browser evidence is tracked separately.
- The stock rule triggers below the reorder level. Lab duration and absolute settlement difference trigger above their limits in seconds and paise. The test supplies final daily values directly. A simulated connection refusal left one retry. Mailpit captured separate capacity and stock messages. Ambiguous failures after SMTP acceptance still need investigation.
- The vector extension stored a real guide paragraph. Reindexing retained one row. Draft, expired, incompatible model and revoked cases returned no usable evidence. Fixed vectors and a quote echo replaced local model calls.

To reproduce on a fresh isolated Ubuntu runner, use the [verification workflow](../.github/workflows/verify.yml). It provisions disposable services and runs `python -m integration.real_stack`. Never run this exercise against a shared database. It creates roles and synthetic test records. Use the [requirement tracker](acceptance.csv) for claim boundaries. PASS covers the named scenario only. LAB refers to earlier evidence. A blank commit means the historical test revision was not established.

## Live path and access

1. On a machine with sufficient free memory, start with `pwsh -NoProfile -File scripts/check-runtime.ps1`. Verify Docker Desktop licensing and engine readiness first. Run scripts/run-container-smoke.ps1 twice. Review [runtime prerequisites](runtime-preflight.md) before using scripts/infra.ps1. Never reset existing storage or delete volumes to fix a failed run.
2. Only in a fresh dedicated careops database, inspect and apply migrations 001, 005, 008, 009 and 010 once in order as the bootstrap administrator with psql ON_ERROR_STOP enabled. The roles are NOLOGIN groups. Provision separate private logins with the appropriate membership. Set CAREOPS_APP_DSN and CAREOPS_WRITER_DSN through private process configuration. A checksum migration ledger and database-level tenant controls remain open.
3. Create the topic careops360.stays.v1 on the loopback broker. Start `python -m services.live consume`, then `python -m services.live produce examples/H01_flow.jsonl` against a fresh synthetic database with a single partition for deterministic inter-stay order. For a formatted JSON file, convert it to one compact line first. The consumer stores the delivery and bed changes in one transaction before committing the offset. Run `python -m services.live mail` for due alerts in local Mailpit. Delivery may repeat after a crash between SMTP and database acknowledgement.
4. Start the browser session using the [operator guide](operations.md). CAREOPS_ACCOUNTS is optional for non-browser test clients. Use generated credentials only. Never share database passwords or access tokens.
5. Operations reads capacity, live events, alerts, approved guidance, dashboard, labs, inventory and forecasts. Finance reads claims and revenue. Analysts read dashboard, labs, inventory, data quality and forecasts. Report reads require a scoped co.reports snapshot. Policy readers currently receive no approved operations excerpt. The assistant reads capacity directly. Policy answers require the local Ollama service, CAREOPS_EMBED, CAREOPS_CHAT and matching _DIGEST settings, plus an approved indexed guide. No paid fallback.

## Cloud and recovery

Use an isolated Free Edition workspace. Run databricks/00_probe.sql to inspect the context, then 00_volume.py once per disposable probe. Record its unique schema. A retry of the entire probe creates another schema. Keep the original notebook untouched. For release_checks.py supply a new lab suffix and select the matching schema in sql/release_quality.sql. The default is workspace.careops_dev_review01. Rerun the same lab to test idempotence. A wrong total must leave the previous Gold visible. Never advance a source cursor manually. Inspect quarantine before retrying the original immutable files.

## Release boundaries

This is a synthetic learning project. The H01 job is on demand. Its input is a controlled replay. The separate Linux integration uses real disposable services. The Windows launchers have been parsed and the Python dry run was executed. The later [Windows deployment](desktop-deployment.md) adds a scheduled synthetic round trip, a verified Docker stack and a published Databricks dashboard. The first clock-triggered execution and production hardening remain unverified. See the operator guide for the demo, local setup and limitations.
