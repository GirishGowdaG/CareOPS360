# Databricks notebook source
"""Estimate demand over the next ten local movements, independent of PC uptime."""

import json
import re

from sklearn.ensemble import RandomForestRegressor

if "spark" not in globals():
    from databricks.sdk.runtime import dbutils, spark

schema = dbutils.widgets.get("schema")
if not re.fullmatch("careops_run_[a-f0-9]{12}", schema):
    raise ValueError("Unexpected namespace")
ns = "workspace." + schema
features = spark.sql(f"""SELECT * FROM {ns}.gold_ward_features WHERE seen=10
QUALIFY row_number() OVER(PARTITION BY site ORDER BY pos DESC)<=500
ORDER BY pos""").collect()
train = [r for r in features if r.horizon == 10]
latest = [r for r in features if r.horizon == 0]
if len(latest) != 10 or len({r.site for r in train}) != 10:
    raise ValueError("Insufficient training history")


def vector(row):
    return [int(row.site[1:]), row.occupied, row.recent]


model = RandomForestRegressor(n_estimators=60, random_state=360, min_samples_leaf=3, n_jobs=1)
model.fit([vector(r) for r in train], [r.future for r in train])
values = [
    (r.site, r.pos, round(float(n), 2))
    for r, n in zip(latest, model.predict([vector(r) for r in latest]), strict=True)
]
spark.createDataFrame(values, ["site", "last_pos", "expected"]).createOrReplaceTempView(
    "ward_scores"
)
spark.sql(f"""CREATE OR REPLACE TABLE {ns}.ward_predictions USING DELTA AS
 SELECT *,current_timestamp() as trained_at FROM ward_scores""")
dbutils.notebook.exit(json.dumps({"estimates": len(values), "training_examples": len(train)}))
