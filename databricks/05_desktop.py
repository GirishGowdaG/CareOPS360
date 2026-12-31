# Databricks notebook source
"""Finite desktop transfer. The job caller supplies the exact manifest fingerprint."""

import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

if "spark" not in globals():
    from databricks.sdk.runtime import dbutils, spark

param = dbutils.widgets.get
schema = param("schema")
assert re.fullmatch(r"careops_run_[a-f0-9]{12}", schema)
ns = "workspace." + schema
day = date.fromisoformat(param("business_day"))
root = Path("/Volumes/workspace") / schema / "landing"
folder = root / "desktop" / str(day)
manifest = folder / "batch-1.json"
digest = hashlib.sha256(manifest.read_bytes()).hexdigest()
assert digest == param("manifest_hash")
for filename in ["core.zip", "settings.json", "controls.json"]:
    assert (
        hashlib.sha256((root / filename).read_bytes()).hexdigest()
        == json.loads(param("hashes"))[filename]
    )
sys.path.insert(0, str(root / "core.zip"))


def calculate():
    from pipeline.extract import verify
    from pipeline.release import build, validate

    raw = verify(manifest)
    groups, bad = validate(raw)
    if bad:
        raise ValueError("Rejected rows")
    result = build(groups, day, json.loads((root / "settings.json").read_bytes()))
    expected = json.loads((root / "controls.json").read_bytes())[1]
    entries = json.loads(manifest.read_bytes())
    assert all(e["business_date_ist"] == str(day) for e in entries)
    assert {e["source_id"]: e["row_count"] for e in entries} == expected["rows"]
    assert len(result["fact_encounters"]) == expected["stays"]
    assert sum(x["occupied"] for x in result["fact_bed_occupancy"]) == expected["occupied"]
    assert sum(x["paise"] for x in result["fact_invoice_lines"]) == expected["paise"]
    return result["metrics"][0], len(raw)


metrics, count = calculate()
body = json.dumps(metrics, sort_keys=True, allow_nan=False)
spark.sql(
    f"""MERGE INTO {ns}.daily_metrics d USING
 (SELECT 'H01' site,CAST(:day AS DATE) business_day,:body body,:digest digest) s
 ON d.site=s.site AND d.business_day=s.business_day
 WHEN NOT MATCHED THEN INSERT (site,business_day,body,digest,received)
 VALUES (s.site,s.business_day,s.body,s.digest,current_timestamp())""",
    args={"day": str(day), "body": body, "digest": digest},
).collect()
(record,) = spark.sql(
    f"SELECT digest,body FROM {ns}.daily_metrics WHERE site='H01' AND business_day=CAST(:day AS DATE)",
    args={"day": str(day)},
).collect()
assert record.digest == digest and record.body == body
dbutils.notebook.exit(
    json.dumps({"digest": digest, "rows": count, "metrics": json.loads(record.body)})
)
