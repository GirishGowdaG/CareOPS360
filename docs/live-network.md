# Ten-hospital desktop guide

Use synthetic data only. This is a private Windows demo. The hosted Databricks app still uses its own daily snapshots, three network logins and hosted assistant.

## Open the local dashboard

On the configured PC, open PowerShell in the repository. Start Docker Desktop and use these commands.

```powershell
.\scripts\live.ps1 start
.\scripts\live.ps1 show
```

Open [CareOps on this PC](http://127.0.0.1:3000). Use the exact address for the session origin check. The second command displays the 20 local accounts in a private terminal. Never paste the passwords into tickets or GitHub. Windows protects them under the current user. Each account is tied to one role and hospital. Sign out to switch hospitals.

| Account | Try it |
|---|---|
| staff-H01 through staff-H10 | Watch staffed, free and occupied counts. Open Alerts to acknowledge a capacity incident. Ask “How many beds are free?” or “Who reviews capacity alerts?” |
| patient-H01 through patient-H10 | Ask “Where can I collect my lab reports?” or “How can I get an itemised bill?” |

Use `.\scripts\live.ps1 stop` when finished. This stops the feed and web processes. Docker services remain available to the scheduled worker. The feed produces 10 events about every 15 seconds while running. Stop it outside demonstrations to limit disk use. The feed does not start automatically after a reboot. Check the log and error files under `%LOCALAPPDATA%\CareOps360\live` if a component stops.

## How occupancy works

1. A single Python writer reads ten staffed beds per hospital and the latest stays. It rotates synthetic admissions, transfers and discharges. The H01 fixture retains its own topic and history.
2. Kafka uses one ordered partition on `careops360.network.live.v1` with a hospital and encounter key. The producer requests all acknowledgements. The desktop broker is a single point of failure.
3. PostgreSQL stores delivery offsets, accepted events, stay versions, assignments, census changes and alerts. A transaction protects each projection. Duplicate delivery cannot change the census twice. A missing broker range stops the feed. Investigate rejected offsets in co.deliveries and conflicting transitions in co.review before restarting.
4. FastAPI enforces the session role and hospital. Next.js streams changes using the last sequence for reconnect. An incident opens above 85% occupancy. Demonstration email goes only to local Mailpit.
5. Before daily app publication, the Windows worker compares each new delivery with the accepted event and census change. It writes JSON Lines and a checksum manifest to the existing Volume under landing/live/v1 and reads both back before advancing its private cursor. Retries reuse the pending offset range. Keep the Volume and cursor together. Investigate a mismatch before retrying. The ten-bed training wards have a different scale from the historical forecasting dataset. Auto Loader reads the checked ranges into Bronze. dbt builds dedicated ward Gold views and the ward model estimates admissions over the next ten movements. See the [delivery review](delivery-review.md).

## How policy answers work

The two versioned synthetic handbooks in examples/network have fixed file hashes and expire on 1 January 2030. The Windows indexer verifies the file, splits section 2 into paragraphs and embeds them with Ollama. It reuses identical embeddings across hospitals. PostgreSQL stores 80 scoped chunks. The pgvector function checks hospital, role, validity, document and embedding model before ranking. The API account can execute the function without reading the policy table directly.

Only the nearest eligible passage within the distance limit goes to the local chat model. The server checks the model's selection and supplies the source version and section. Unsupported requests can return a missing-source message. Each question stands alone. The page keeps up to six recent answers until sign-out. Live bed counts come from the database. Never submit names, identifiers or medical details.

## Rebuild on a configured Windows workstation

Requires the existing [desktop setup](operations.md), migrated careops database, private Python runtime with the service dependencies and pywin32, and Docker Desktop. Use the same Windows account as the desktop setup. Keep ports 3000, 8000, 11434, 15432 and 19092 on loopback. For a fresh web runtime, install Node 24 and npm, then run the following from the repository root. Skip container creation if the named container already exists.

```powershell
$dir="$env:LOCALAPPDATA\CareOps360\live"
New-Item -ItemType Directory -Force "$dir\web"
Copy-Item (Get-Command node.exe).Source "$dir\node.exe"
Copy-Item web\package*.json "$dir\web"
npm --prefix "$dir\web" ci --ignore-scripts
.\scripts\live.ps1 build
.\scripts\live.ps1 stack
docker run --detach --name careops360-ollama --publish 127.0.0.1:11434:11434 --volume careops360-ollama-models:/root/.ollama --memory 1350m --cpus 2 --env OLLAMA_NUM_PARALLEL=1 --env OLLAMA_MAX_LOADED_MODELS=1 --env OLLAMA_KEEP_ALIVE=2m --env OLLAMA_CONTEXT_LENGTH=1024 ollama/ollama:latest
docker exec careops360-ollama ollama pull all-minilm:latest
docker exec careops360-ollama ollama pull qwen2.5:0.5b
.\scripts\live.ps1 index
.\scripts\live.ps1 start
```

First indexing pins the installed model digests locally. A replacement model needs review and reindexing. A changed handbook needs a new version and reviewed hash. This PC loads one model at a time to limit memory use. Cold answers can be slow.

## Repeat the checks

Stop the background feed first. Use a dedicated synthetic database because the checks add events. With Docker and Ollama running, use these commands.

```powershell
.\scripts\live.ps1 stop
.\scripts\live.ps1 web
.\scripts\live.ps1 api
$env:PYTHONPATH="$pwd;$pwd\src"
$python="$env:LOCALAPPDATA\CareOps360\runtime\Scripts\python.exe"
& $python -m integration.network_check
& $python -m integration.network_check --chat
.\scripts\live.ps1 start
```

Wait for the API startup message before testing. The first check opens ten streams and verifies 100 unique deliveries. It compares whole-second event time with client receipt through Next.js, including up to one second of timestamp rounding. It excludes screen rendering. The second uses both roles at every site. These checks do not establish a production service guarantee.
