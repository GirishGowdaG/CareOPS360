# Repeat the assessment safely

## On the target Windows PC

1. From the repository root in PowerShell, review and run `./checks/CO-003_windows.ps1`. It queries Windows CIM for capacity, discovers executables without launching them, checks PostgreSQL services and compares local TCP listeners with the proposed ports.
2. Expect hardware totals, discovery rows and seven listening flags. A blank field or a warning means unknown. Check Settings → System → About and Storage or Task Manager → Performance if CIM fails. Keep execution policy unchanged. If scripts are blocked, use the GUI or review individual read-only commands.
3. For recognised installations only, use `python --version`, `py --version`, `python -m pip --version`, `git --version`, `code --version`, `java -version`, `node --version`, `npm.cmd --version` and `wsl --status`. Ignore install prompts. Record versions only. A launcher can exist without its runtime.
4. For a known local Docker context check client, Compose and server separately with `docker --version`, `docker compose version` and `docker version`. A missing server result leaves the Engine unverified. Likewise `psql --version` checks the client only. If Ollama is already running locally, check `ollama list` for model availability without downloading anything.

## In the browser

1. Open your existing Databricks Free Edition workspace from your saved sign-in. Confirm Free Edition. Select **SQL → SQL Warehouses** and identify the existing starter warehouse. Stop on paid or upgrade prompts.
2. Select **SQL Editor**. Use an authorised empty query and the existing free warehouse. Avoid overwriting saved work. Open [the SQL file](../../checks/CO-003_databricks.sql). Select one statement at a time and click **Run selected**. Metadata checks reveal scope without reading patient rows.
If the legacy Hive catalog is disabled, use the query catalog picker to select the visible workspace catalog and default schema. Accept a new SQL session for that query. Never enable legacy access.

3. Record the following without names or screenshots of account details.

| Statement | Expected result | Keep |
|---|---|---|
| SELECT current_catalog(), current_schema(), 1 with aliases | One row showing active context | Catalog and schema present yes/no, sql_ok equals 1 |
| SHOW CATALOGS | Visible catalogs | Count |
| SHOW SCHEMAS | Schemas in current catalog | Count |
| SHOW VOLUMES | Volumes in current schema | Count |
| SHOW TABLES | Tables in current schema | Count |

4. Empty results can reflect visibility. For errors check active context and warehouse status, record only the error class and continue independent checks. Wait for a quota reset if needed. Do not upgrade.
5. In **Catalog** inspect existing catalog and schema **Permissions**. Note USE CATALOG, USE SCHEMA, CREATE VOLUME and CREATE TABLE. For existing objects check READ VOLUME, WRITE VOLUME, SELECT and MODIFY. Use optional commented metadata statements only with confirmed existing names. Keep only grant flags and table format.
6. Check visibility of notebooks, Jobs & Pipelines, Experiments and Dashboards. Record any quota warning. Do not run jobs, upload data, create objects or change permissions. Never share credentials, URLs, principals, paths or raw logs.
