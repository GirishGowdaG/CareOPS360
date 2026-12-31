# Operator guide

## Reproduce the two snapshots

Use a clean checkout of the completion branch, Python 3.13 and an external virtual environment. Start in the repository root. The analytics lock targets Linux x86-64. Keep its environment separate from the service lock. The disposable [CI workflow](../.github/workflows/verify.yml) runs the connected tests on that platform. Use a fresh directory for every fixture generation.

~~~powershell
$env:PYTHONPATH = "$PWD/src"
python -m pip install -r requirements-services.lock
python -m integration.cloud_fixture checks/private/h01
python -m pipeline.daily checks/private/h01 checks/private/lake
~~~

The dry run checks two manifest files containing 50 and 54 source records. On a Linux analytics environment installed from requirements-data.lock, use the same daily command with `--apply` to create the Delta releases. Repeat it to check idempotence. Read `audit.jsonl` in the lake directory. If publication fails, inspect the manifest digests and quarantine table. Preserve the old release, resolve the discrepancy and run again. Do not edit the pointer by hand. The prior snapshot is available under its own digest.

The [Lakeflow record](lakeflow-evidence.md) describes the separate managed Volume run. Serverless input files were reproduced from the same examples. No cloud server opens a connection into the PC.

## Optional Windows scheduling

The observed Windows dry run used the Python module directly. The three PowerShell launchers passed syntax checks only. No execution policy was changed. There is no installed recurring task. Use a dedicated Windows analytics environment with compatible Delta packages and a successful manual run before enabling writes.

1. In Task Scheduler choose Create Task. Name it CareOps360-H01-Local. Keep the current user's normal privileges. Choose a daily trigger at 01:00 India time, adjusted for the PC time zone.
2. Use the absolute virtual environment Python executable as the action. Set Start in to the checkout root. Set the arguments to `-m pipeline.daily checks/private/h01 checks/private/lake`. Install the repository package in that environment so imports work without an interactive shell.
3. Enable running after a missed start, skip overlapping starts and retry once after five minutes. Inspect history. Add `--apply` only for the local analytics run after dry-run verification. The command processes prepared manifests in order. It does not generate a new feed every day.
4. To stop the schedule, locate the exact task, verify the action and owner, and disable it. Remove only that task if it is no longer needed. Keep staged inputs and Delta history.

## Application and access

Use the [service setup](continuation.md) on a machine with sufficient memory. With a private CAREOPS_APP_DSN for a restricted login, run `python -m services.sessions`. It prompts for a temporary password for the fictional H01 operator. Use `npm --prefix web run start` after a production build. Visit http://127.0.0.1:3000 and sign in as operator. Close both foreground servers with Ctrl+C. Run only on loopback.

The optional Windows start and stop scripts default to preview. Start requires explicit executable paths, a built UI and a private CAREOPS_USERS hash map. The session helper's account function produces a salted hash from a supplied password. Never save passwords or tokens to Git. Browser sessions expire after 15 minutes and are lost on server restart. This single-worker demonstration has no external identity provider.

| View | Route under /v1 | Source | Role |
|---|---|---|---|
| Overview | dashboard | Published measures | Operations, analyst |
| Capacity | hospitals/{id}/capacity and live/events | Changes and SSE cursor | Operations |
| Revenue | revenue | Settled allocations and eligible lines | Finance |
| Claims | claims | Decided claims | Finance |
| Inventory | inventory | Closing stock | Operations, analyst |
| Labs | labs | Completed tests | Operations, analyst |
| Data quality | data-quality | Release and source counts | Analyst |
| Alerts | alerts and alerts/{id}/acknowledge | Alert history | Operations |
| Forecast | forecasts/admissions | Seven scoped scores | Operations, analyst |
| Policy | assistant/ask | Live census and approved guide | Operations, restricted reader |

All roles are hospital scoped. A restricted policy reader cannot read capacity or the operations-only guide. The API rejects unexpected query filters. Report fixtures built during the HTTP smoke test are superseded by the released snapshot. The browser reads the latest published record. The forecast release is tied to the same data fingerprint.

## Five-minute demonstration

1. Open the GitHub Actions summary for the release workflow. Show all 100 DOM observations and explain the difference between event identity and Kafka position.
2. Walk through B09 and B10 in the H01 example. Show why the duplicate admission and late replay have no second effect.
3. Open the private Lakeflow run. Compare the two attempts and the published metrics. Explain why the first attempt left no visible partial batch.
4. Compare the seasonal baseline and fitted forest in the [model card](model-card.md). Explain which days are generated and why missing dates cannot be treated as zero.
5. Show the real Ollama job and its refusal cases. Explain how the question about free beds reads live data without regenerating embeddings.

## Limits for deployment

The Linux lab is disposable. It uses one Kafka partition and one hospital for the connected daily workflow. The ten-site history and separate storage benchmark are synthetic. Daily source automation, cloud-to-PC publication of actual cloud aggregates, Databricks AI/BI and a production security review are outside the evidence. A connection failure after SMTP acceptance can still produce an uncertain delivery. The restore drill compares five PostgreSQL tables in a second database on the same runner. It is not a remote disaster-recovery exercise.
