# Step 1 | CO-003 environment checks

**Pending.** These instructions inspect the target Windows PC and learning workspace before installation. The report should contain only sanitised findings.

## Windows

Open PowerShell as your usual user. Review [the Windows inventory](CO-003_windows.ps1) and paste its contents into the shell. If your existing policy allows scripts, you can also run `./checks/CO-003_windows.ps1` from the repository root. Keep your existing execution policy.

Expect Windows version, CPU, installed and free memory, local disk space and executable discovery. If CIM fails, check System > About and Storage. A missing executable can still exist inside WSL or a container. A launcher alias or a file version of zero is inconclusive.

For familiar installed programs only, run the corresponding lines to verify versions. Skip launcher aliases or prompts to install.

```powershell
python --version
git --version
docker --version
docker compose version
node --version
psql --version
ollama --version
wsl --status
```

## Databricks Free Edition

Run the first five statements in [the SQL inventory](CO-003_databricks.sql) individually in an existing SQL context. Skip paid compute or upgrade prompts. Expect the active catalog and schema followed by visible objects. If a command fails, check the selected catalog and schema, record the sanitised error class and continue independent checks.

Use Catalog Explorer to inspect existing grants. Check USE CATALOG, USE SCHEMA, READ VOLUME, WRITE VOLUME, CREATE TABLE, SELECT and MODIFY. A missing volume may require CREATE VOLUME. Check existing table format, job and MLflow availability, AI/BI access, free quota and finite ingestion support. A read-only listing cannot prove write or MERGE permissions.

## Record only observed evidence

| Check | Result |
|---|---|
| CPU, Windows version, memory and disk headroom | Pending |
| Reusable software and verified versions | Pending |
| Edition, quota, catalog, schema, volume and Delta availability | Pending |
| Grants, finite jobs, MLflow and dashboards | Pending |
| Concurrent Kafka, PostgreSQL and Ollama load | Later test |
| Disposable sandbox writes and replay | Later test |

Start with H01. If resources are limited, separate Ollama and Kafka sessions, use finite batches and consider local ML training. Do not commit account details, machine names, raw logs or secrets. Keep the step open until you record the evidence and remaining constraints.
