# Databricks Free Edition | CO-003

## Workspace evidence | 2026-12-26 UTC

The signed-in browser showed Free Edition. The existing 2X-Small serverless starter warehouse was started for the [five inspection statements](../../checks/CO-003_databricks.sql) in an approved empty query. The initial legacy Hive context failed with UC_HIVE_METASTORE_DISABLED_EXCEPTION (SQLSTATE 0A000). Selecting workspace → default in the editor and starting a fresh SQL session resolved it. No workspace setting, grant or database object changed.

| Executed statement | Observed result |
|---|---|
| SELECT context and constant | One row, workspace.default, sql_ok = 1 |
| SHOW CATALOGS | 4 visible |
| SHOW SCHEMAS | 2 in the selected catalog |
| SHOW VOLUMES | 0 visible in the selected schema |
| SHOW TABLES | 0 visible in the selected schema |

Catalog Explorer showed USE CATALOG for the workspace users group and USE SCHEMA, CREATE TABLE and CREATE VOLUME among six schema privileges. CREATE SCHEMA was not shown in that catalog grant list. Effective ownership and creation rights remain untested. No existing object in scope could establish SELECT, MODIFY, READ VOLUME or WRITE VOLUME. Do not borrow another project's storage. Prefer dedicated schemas if later permitted, otherwise assess isolated prefixed objects in the existing schema.

## Platform versus workspace

Official sources checked 2026-12-25 UTC. Listings reflect visibility at inspection time only.

| Documented feature | Observed here | Later verification |
|---|---|---|
| [Free Edition limits](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations) | Existing warehouse ran SQL. Jobs & Pipelines visible | One 2X-Small warehouse, up to five concurrent job tasks, limited serverless usage and restricted outbound destinations. Remaining allowance unknown. Run finite jobs serially and await reset on exhaustion |
| [SQL Editor](https://docs.databricks.com/aws/en/sql/user/sql-editor/) and [Unity Catalog volumes](https://docs.databricks.com/aws/en/volumes/) | Context, listing and grant evidence above | Test a tiny upload and checksum after setup approval |
| [Delta MERGE](https://docs.databricks.com/aws/en/delta/merge) | No target in assessed schema | Test one valid correction and replay with identical final counts |
| PySpark notebooks and [serverless constraints](https://docs.databricks.com/aws/en/compute/serverless/limitations) | No Python execution in cloud | Check runtime, packages and a small transformation later |
| [Auto Loader](https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/production) | No ingestion or job run | Test AvailableNow with a persistent checkpoint, fall back to manifest-driven batch reads |
| [MLflow](https://docs.databricks.com/aws/en/mlflow/) and [AI/BI](https://docs.databricks.com/aws/en/dashboards/) | Experiments and Dashboards menus visible | Verify run logging, model version tracking and dashboard permissions later |
| [Client OAuth](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-u2m) | Browser session worked. CLI undetected | Free Edition documents email OTP, Google or Microsoft sign-in. External OAuth and application access remain unverified. Plan local outbound transfer, never expose the local database |

No cloud workloads beyond SQL inspection. These results support assessment only. They do not establish job capacity, durable ingestion or write access.
