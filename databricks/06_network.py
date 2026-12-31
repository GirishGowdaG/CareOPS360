# Databricks notebook source
"""One atomic Delta release with seven predictions per hospital."""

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
core = param("core_hash")
day = date.fromisoformat(param("business_day"))
if not re.fullmatch(r"careops_run_[a-f0-9]{12}", schema) or not re.fullmatch("[0-9a-f]{64}", core):
    raise ValueError("invalid network configuration")
root = Path("/Volumes/workspace") / schema / "landing/network/v1"
archive = root / (core + ".zip")
payload = (root / (str(day) + ".json")).read_bytes()
digest = hashlib.sha256(payload).hexdigest()
if digest != param("manifest_hash") or hashlib.sha256(archive.read_bytes()).hexdigest() != core:
    raise ValueError("network input mismatch")
sys.path.insert(0, str(archive))
table = f"workspace.{schema}.network_daily"
columns = "site STRING, cutoff DATE, horizon INT, target DATE, forecast DOUBLE, baseline INT, model STRING, body STRING, digest STRING"


def read_day():
    return spark.sql(
        f"SELECT * FROM {table} WHERE cutoff=DATE '{day}' ORDER BY site,horizon"
    ).collect()


def run():
    from sklearn.ensemble import RandomForestRegressor

    from pipeline.network import calculate, verify_scores
    from pipeline.network_model import predict

    metrics = calculate(json.loads(payload), day)
    spark.sql(f"CREATE TABLE IF NOT EXISTS {table} ({columns}) USING DELTA")
    rows = read_day()
    if not rows:
        prior = spark.sql(f"""SELECT site,cutoff,body FROM {table} WHERE horizon=1
          AND cutoff BETWEEN date_sub(DATE '{day}',364) AND date_sub(DATE '{day}',1)""").collect()
        history = {(r.site, r.cutoff): json.loads(r.body)["admissions"] for r in prior}
        estimator = RandomForestRegressor(n_estimators=32, max_depth=10, random_state=360, n_jobs=1)
        scores = predict(day, metrics, history, f"rf360-{day}-{core[:12]}", estimator)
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
                digest,
            )
            for s in scores
        ]
        spark.createDataFrame(values, columns).createOrReplaceTempView("network_candidate")
        spark.sql(f"""MERGE INTO {table} d USING network_candidate s
            ON d.cutoff=s.cutoff AND d.site=s.site AND d.horizon=s.horizon
            WHEN NOT MATCHED THEN INSERT *""").collect()
        rows = read_day()
    if any(r.digest != digest or json.loads(r.body) != metrics[r.site] for r in rows):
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
    return {"digest": digest, "metrics": metrics, "scores": result}


dbutils.notebook.exit(json.dumps(run()))
