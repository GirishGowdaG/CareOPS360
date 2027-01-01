# Databricks notebook source
"""Finite Auto Loader ingestion of reconciled PostgreSQL delivery ranges."""

import hashlib
import json
import re
from pathlib import Path

if "spark" not in globals():
    from databricks.sdk.runtime import dbutils, spark

schema = dbutils.widgets.get("schema")
if not re.fullmatch("careops_run_[a-f0-9]{12}", schema):
    raise ValueError("Unexpected namespace")
ns = "workspace." + schema
volume = f"/Volumes/workspace/{schema}/landing"
root = volume + "/live/v1"
end = 0
for manifest in sorted(Path(root).glob("*/manifest.json")):
    m = json.loads(manifest.read_bytes())
    data = (manifest.parent / "events.jsonl").read_bytes()
    if (
        m["start"] != end
        or m["end"] != end + m["deliveries"] - 1
        or len(data.splitlines()) != m["deliveries"]
        or hashlib.sha256(data).hexdigest() != m["sha256"]
        or m["topic"] != "careops360.network.live.v1"
        or m["partition"] != 0
        or manifest.parent.name != f"{end:012}-{m['end']:012}"
    ):
        raise ValueError("Unverified live manifest")
    end = m["end"] + 1
if end == 0:
    raise ValueError("No committed batches")

stream = (
    spark.readStream.format("cloudFiles")
    .option("cloudFiles.format", "text")
    .option("pathGlobFilter", "events.jsonl")
    .load(root)
    .selectExpr(
        "value as raw", "_metadata.file_path as source_file", "current_timestamp() as received"
    )
)
query = (
    stream.writeStream.option("checkpointLocation", volume + "/checkpoints/ward_v1")
    .trigger(availableNow=True)
    .toTable(ns + ".bronze_ward")
)
query.awaitTermination()
q = spark.sql
q(f"""CREATE OR REPLACE TEMP VIEW ward_candidate AS
  WITH parsed AS (SELECT from_json(raw,'offset BIGINT,status STRING,occupied INT,staffed INT,event STRUCT<hospital_id:STRING,event_id:STRING,encounter_id:STRING,source_version:INT,bed_id:STRING,event_type:STRING,occurred_at:STRING>') x,source_file
  FROM {ns}.bronze_ward)
  SELECT x.offset AS pos,x.status,x.occupied,x.staffed,x.event.hospital_id AS site,
  x.event.event_id AS event_id,x.event.encounter_id AS encounter,x.event.source_version AS version,
  x.event.event_type AS kind,x.event.bed_id AS bed,try_cast(x.event.occurred_at AS timestamp) AS occurred,source_file
  FROM parsed""")
valid = """site RLIKE '^H(0[1-9]|10)$' AND status IN ('applied','duplicate')
AND kind IN ('ADMIT','DISCHARGE','TRANSFER') AND event_id IS NOT NULL AND version>0
AND occupied BETWEEN 0 AND 10 AND staffed=10 AND occurred IS NOT NULL"""
q(f"""CREATE OR REPLACE VIEW {ns}.ward_quality AS SELECT count(*) AS deliveries,
 count(distinct get_json_object(raw,'$.offset')) AS offsets FROM {ns}.bronze_ward""")
bad = q(f"SELECT * FROM ward_candidate WHERE NOT coalesce({valid},false)")
if bad.take(1):
    bad.write.mode("append").saveAsTable(ns + ".ward_quarantine")
    raise ValueError("Quarantined invalid events")
counts = q("""SELECT count(*),count(distinct pos),min(pos),max(pos),count(distinct site),
 count_if(status='applied'),count(distinct IF(status='applied',event_id,null)) FROM ward_candidate""").first()
if tuple(counts[:5]) != (end, end, 0, end - 1, 10) or counts[5] != counts[6]:
    raise ValueError("Gap, duplicate or incomplete ward batch")
q(
    f"""CREATE TABLE IF NOT EXISTS {ns}.silver_ward USING DELTA AS SELECT * FROM ward_candidate WHERE false"""
)
q(f"""MERGE INTO {ns}.silver_ward t USING (SELECT * FROM ward_candidate WHERE status='applied') s
 ON t.site=s.site AND t.event_id=s.event_id WHEN NOT MATCHED THEN INSERT *""")
if q(f"SELECT count(*) FROM {ns}.silver_ward").first()[0] != counts[5]:
    raise ValueError("Silver mismatch")
key = dbutils.widgets.get("inputs")
if not re.fullmatch("[a-f0-9]{64}", key):
    raise ValueError("Invalid input key")
payload = Path(volume + "/ward_inputs/" + key + ".json").read_bytes()
if hashlib.sha256(payload).hexdigest() != key:
    raise ValueError("Changed sources")
rows = json.loads(payload)
if sorted(r["site"] for r in rows) != [f"H{i:02}" for i in range(1, 11)] or any(
    r["staffed"] != 10 or min(r["due"], r["stock"], r["on_shift"]) < 0 for r in rows
):
    raise ValueError("Invalid operations snapshot")
spark.createDataFrame(rows).createOrReplaceTempView("incoming_support")
q(
    f"CREATE TABLE IF NOT EXISTS {ns}.silver_ward_support USING DELTA AS SELECT * FROM incoming_support WHERE false"
)
q(f"""MERGE INTO {ns}.silver_ward_support t USING incoming_support s ON t.site=s.site
WHEN MATCHED AND t.as_of<=s.as_of THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *""")
dbutils.notebook.exit(json.dumps({"deliveries": end, "accepted": counts[5]}))
