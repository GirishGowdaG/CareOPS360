# H01 Lakeflow recovery record

On 31 December 2026 a session-only SDK login reached the existing Free Edition workspace. The job has the prefix **CareOps360 H01** under Jobs & Pipelines. Its only task is `release`. Open the run and expand both attempts to see the interruption and retry. Workspace identifiers and private links are omitted from this public record.

The numbers below are from the serverless run. This is a synthetic replay prepared by [cloud_fixture.py](../integration/cloud_fixture.py). The disposable Linux integration separately read PostgreSQL, the Kafka delivery log, local files and a loopback REST server.

| Check | Observed |
|---|---|
| Local manifest dry run | 50 and 54 records across five sources, including duplicate deliveries |
| SDK upload | Ten payloads, three supporting files and two manifests read back byte for byte |
| Attempt 0 | Planned interruption after durable Bronze |
| Attempt 1 | Successful completion of release 2 with ten encounters |
| Returned H01 measures | Occupancy 90%, collections 80%, rejection 20%, lab median 3 hours and P90 4.6 hours |
| Short example stay | Three minutes, or 0.00208333 days |
| Inventory | Zero stock-outs in this one-day example |

The six standalone KPI examples use different inputs. Their stay duration is 1.5 days and their stock-out rate is 5%. Never use those two values as expected results for this replay.

## How the lab works

[04_release.py](../databricks/04_release.py) checks the archive, controls and manifest digests. Every file is verified before use. Each batch retains individual Bronze records, reconciled Silver stays and Gold entities in separate managed Delta tables. The Gold rows use a common entity and JSON body format. The seven typed fact tables and seven typed dimensions are materialised separately in the Linux Delta exercise. A one-row control table identifies the visible batch and all source bounds. The published view selects only that batch. A whole-job retry will verify existing rows and keep the later pointer.

The first job run intentionally fails once after writing the first Bronze table. Do not remove the checkpoint or change source bounds to force a retry. Check the preceding attempt and its release pointer. A checksum or record conflict requires a corrected, separately reviewed snapshot.

## Repeat or inspect

Use the existing job's **Run now** only within the remaining Free Edition quota. A repeat uses the existing immutable files. To create a separate lab, prepare a fresh folder with the commands in [the runbook](continuation.md), then call the SDK helper below in an already authenticated temporary environment. The helper creates a private notebook, managed schema, Volume and one unscheduled job. Keep the same Python session to poll. Use only the reviewed package generated locally. Do not accept executable archives from other sources.

~~~python
from databricks.sdk import WorkspaceClient
from scripts.cloud_lab import run

w = WorkspaceClient()
me = w.current_user.me()
run(w, me, "checks/private/h01")
# After submission, repeat the same call to read the task status.
~~~

If automation is unavailable, inspect the existing job's notebook source and parameters. In Catalog Explorer open the isolated schema and its landing Volume. For a fresh isolated lab, upload the source folders preserving their paths, the reviewed core archive, settings and controls, then both manifests last. Use a fresh schema matching the notebook guard. Supply the schema, the five SHA-256 hashes as the hashes JSON parameter and interrupt set to once. Configure one retry. Never reuse a volume with changed content.

The original replay remains on demand. The later [Windows daily worker](desktop-deployment.md) triggers a separate job. This run used finite manifest reads. It did not test Auto Loader, a Databricks AI/BI dashboard or automatic transfer from the Windows host.
