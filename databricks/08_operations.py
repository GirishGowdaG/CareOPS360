# Databricks notebook source
# MAGIC %md
# MAGIC # CareOps 360 | Operations
# MAGIC Synthetic hospitals H01 to H10. Use this read-only notebook to investigate a daily release.
# MAGIC
# MAGIC * **Jobs & Pipelines** / CareOps360 network daily runs at 00:30 India time. Check its last successful task and failure history first.
# MAGIC * **Workspace** / CareOps360 / releases holds versioned code. The lakehouse validation job is manual.
# MAGIC * **Experiments** / Admissions daily records drift, errors and registry version. The catalog model is admissions_forest.
# MAGIC * **Dashboards** / CareOps360 - Daily operations and forecasts displays the latest complete forecast day.
# MAGIC * **Apps** / careops360-network receives its snapshot after the 01:00 Windows task. Check the PC if the dates disagree.
# MAGIC
# MAGIC The other project schemas are retained for development and prior release evidence. Never combine their metrics with this network.

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT 'Bronze' AS layer, max(cutoff) AS latest, count(*) AS rows_seen FROM workspace.CAREOPS_SCHEMA.bronze_daily
# MAGIC UNION ALL SELECT 'Silver',max(cutoff),count(*) FROM workspace.CAREOPS_SCHEMA.silver_daily
# MAGIC UNION ALL SELECT 'Gold',max(cutoff),count(*) FROM workspace.CAREOPS_SCHEMA.gold_daily
# MAGIC UNION ALL SELECT 'Forecast',max(cutoff),count(*) FROM workspace.CAREOPS_SCHEMA.network_daily

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT cutoff, count(DISTINCT site) AS hospitals, count(*) AS predictions,
# MAGIC count(DISTINCT site, horizon) AS unique_predictions, min(target) AS first_target, max(target) AS last_target
# MAGIC FROM workspace.CAREOPS_SCHEMA.network_daily GROUP BY cutoff ORDER BY cutoff DESC LIMIT 14

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT * FROM workspace.CAREOPS_SCHEMA.forecast_monitor
# MAGIC WHERE cutoff=(SELECT max(cutoff) FROM workspace.CAREOPS_SCHEMA.network_daily)
# MAGIC ORDER BY status DESC,site

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT cutoff, filename, reason, rejected_at FROM workspace.CAREOPS_SCHEMA.quarantine_daily
# MAGIC ORDER BY rejected_at DESC LIMIT 20
