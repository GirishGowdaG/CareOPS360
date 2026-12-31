# Databricks notebook source
"""Finite, isolated H01 Volume replay. Requires the prepared core archive and manifest hashes."""

import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

if "spark" not in globals():
    from databricks.sdk.runtime import dbutils, spark

schema = dbutils.widgets.get("schema")
assert re.fullmatch("careops_run_[a-f0-9]{12}", schema)
ns = "workspace." + schema
root = Path("/Volumes/workspace") / schema / "landing"
bundle = json.loads(dbutils.widgets.get("hashes"))
for name in ["core.zip", "settings.json", "controls.json", "batch-1.json", "batch-2.json"]:
    assert hashlib.sha256((root / name).read_bytes()).hexdigest() == bundle[name]
sys.path.insert(0, str(root / "core.zip"))


def transform(manifest, day):
    from pipeline.extract import verify
    from pipeline.release import build, validate

    raw = verify(manifest)
    groups, bad = validate(raw)
    if bad:
        raise ValueError("quarantined rows")
    return raw, build(groups, day, json.loads((root / "settings.json").read_bytes()))


def persist(name, records):
    path = f"{ns}.{name}"
    if not spark.catalog.tableExists(path):
        spark.createDataFrame(
            records, "batch int, entity string, ordinal int, body string"
        ).write.format("delta").mode("error").saveAsTable(path)
    stored = spark.sql(f"SELECT batch,entity,ordinal,body FROM {path}").collect()
    assert sorted(tuple(r) for r in stored) == sorted(records)


sql = spark.sql
expected = json.loads((root / "controls.json").read_bytes())
sql(
    f"CREATE TABLE IF NOT EXISTS {ns}.release_control USING DELTA AS SELECT 0 AS batch,-1 AS predecessor,'' AS digest,'{{}}' AS bounds"
)


def pointer():
    (row,) = sql(f"SELECT * FROM {ns}.release_control").collect()
    return row


for batch in (1, 2):
    manifest = root / f"batch-{batch}.json"
    entries = json.loads(manifest.read_bytes())
    digest = bundle[manifest.name]
    from pipeline.extract import verify

    bronze = verify(manifest)
    persist(
        f"bronze_{batch}",
        [(batch, row["source"], row["ordinal"], json.dumps(row, sort_keys=True)) for row in bronze],
    )
    if (
        batch == 1
        and dbutils.widgets.get("interrupt") == "once"
        and not spark.catalog.tableExists(ns + ".checkpoint")
    ):
        sql(f"CREATE TABLE {ns}.checkpoint USING DELTA AS SELECT 1 AS bronze_ready")
        raise RuntimeError("Planned interruption after durable Bronze")
    raw, tables = transform(manifest, date(2026, 4, 6))
    assert raw == bronze
    observed = {
        "rows": {entry["source_id"]: entry["row_count"] for entry in entries},
        "stays": len(tables["fact_encounters"]),
        "occupied": sum(x["occupied"] for x in tables["fact_bed_occupancy"]),
        "paise": sum(x["paise"] for x in tables["fact_invoice_lines"]),
    }
    assert observed == expected[batch - 1]
    persist(
        f"silver_{batch}",
        [
            (batch, "stay", i, json.dumps(row, sort_keys=True))
            for i, row in enumerate(tables["fact_encounters"])
        ],
    )
    persist(
        f"gold_{batch}",
        [
            (batch, name, i, json.dumps(row, sort_keys=True))
            for name, rows in tables.items()
            for i, row in enumerate(rows)
        ],
    )
    prior = pointer()
    if prior.batch == batch - 1:
        bounds = json.dumps(
            {e["source_id"]: int(e["upper_inclusive"]) for e in entries}, sort_keys=True
        )
        assert all(
            e["lower_exclusive"]
            == json.loads(prior.bounds).get(e["source_id"], -1 if e["source_id"] == "events" else 0)
            for e in entries
        )
        sql(
            f"UPDATE {ns}.release_control SET batch={batch}, predecessor={batch - 1},digest=:digest,bounds=:bounds WHERE batch={batch - 1}",
            args={"digest": digest, "bounds": bounds},
        ).collect()
    active = pointer()
    assert active.batch > batch or (active.batch == batch and active.digest == digest)
sql(
    f"CREATE OR REPLACE VIEW {ns}.published AS SELECT g.* FROM (SELECT * FROM {ns}.gold_1 UNION ALL SELECT * FROM {ns}.gold_2) g JOIN {ns}.release_control c ON g.batch=c.batch"
)
assert sql(f"SELECT count(*) FROM {ns}.published WHERE entity='fact_encounters'").first()[0] == 10
summary = sql(f"SELECT body FROM {ns}.published WHERE entity='metrics'").first()[0]
assert json.loads(summary)["occupancy"] == 0.9
dbutils.notebook.exit(
    json.dumps({"release": pointer().batch, "encounters": 10, "metrics": json.loads(summary)})
)
