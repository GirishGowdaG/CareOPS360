# Databricks notebook source
"""One atomic Delta release with seven predictions per hospital."""

import hashlib
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

if "spark" not in globals():
    from databricks.sdk.runtime import dbutils, spark

param = dbutils.widgets.get
schema = param("schema")
core = param("core_hash")
auto = param("business_day") == "auto"
day = (
    datetime.now(timezone(timedelta(hours=5, minutes=30))).date() - timedelta(days=1)
    if auto
    else date.fromisoformat(param("business_day"))
)
if not re.fullmatch(r"careops_run_[a-f0-9]{12}", schema) or not re.fullmatch("[0-9a-f]{64}", core):
    raise ValueError("invalid network configuration")
root = Path("/Volumes/workspace") / schema / "landing/network/v1"
archive = root / (core + ".zip")
if hashlib.sha256(archive.read_bytes()).hexdigest() != core:
    raise ValueError("code mismatch")
sys.path.insert(0, str(archive))
table = f"workspace.{schema}.network_daily"
columns = "site STRING, cutoff DATE, horizon INT, target DATE, forecast DOUBLE, baseline INT, model STRING, body STRING, digest STRING"


def read_day():
    return spark.sql(
        f"SELECT * FROM {table} WHERE cutoff=DATE '{day}' ORDER BY site,horizon"
    ).collect()


def run():
    from pipeline.extract import encode
    from pipeline.lake import digest, ingest, sample, train, views
    from pipeline.network import verify_scores

    path = root / (str(day) + ".json")
    if auto and not path.exists():
        path.write_bytes(encode(sample(day)))
    payload = path.read_bytes()
    token = digest(payload)
    if not auto and token != param("manifest_hash"):
        raise ValueError("network input mismatch")
    ns = f"workspace.{schema}"
    print("Begin medallion processing", day)
    metrics = ingest(spark, ns, root, day, payload)
    if param("install_views") == "yes":
        views(spark, ns, day)
    print("Checked history", day)
    scores, run_id, version = train(spark, ns, day, metrics, core, param("experiment"))
    print("Tracked", version)
    rows = read_day()
    if not rows:
        values = [
            (
                s["site"],
                day,
                s["horizon"],
                date.fromisoformat(s["day"]),
                s["forecast"],
                s["baseline"],
                s["model"],
                json.dumps(metrics[s["site"]]),
                token,
            )
            for s in scores
        ]
        spark.createDataFrame(values, columns).createOrReplaceTempView("network_candidate")
        spark.sql(f"""MERGE INTO {table} d USING network_candidate s
            ON d.cutoff=s.cutoff AND d.site=s.site AND d.horizon=s.horizon
            WHEN NOT MATCHED THEN INSERT *""").collect()
        rows = read_day()
    if any(r.digest != token or json.loads(r.body) != metrics[r.site] for r in rows):
        raise ValueError("conflicting release")
    result = [
        {
            "site": r.site,
            "cutoff": str(r.cutoff),
            "day": str(r.target),
            "horizon": r.horizon,
            "forecast": r.forecast,
            "baseline": r.baseline,
            "model": r.model,
        }
        for r in rows
    ]
    verify_scores(result, day)
    if any(
        a["forecast"] != b["forecast"] or a["baseline"] != b["baseline"]
        for a, b in zip(result, scores, strict=True)
    ):
        raise ValueError("Replayed prediction mismatch")
    return {
        "digest": token,
        "metrics": metrics,
        "scores": result,
        "run_id": run_id,
        "version": version,
    }


dbutils.notebook.exit(json.dumps(run()))
