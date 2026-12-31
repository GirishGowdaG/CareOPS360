"""Synthetic network lakehouse. Spark is supplied by a serverless notebook."""

import hashlib
import json
from statistics import mean

from pipeline.extract import encode
from pipeline.network import DAY, SITES, calculate, generate, verify_scores
from pipeline.network_model import predict


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def sample(day):
    return {s: generate(s, day) for s in SITES}


def pack(day, data):
    tables = {}
    metrics = calculate(data, day, collect=tables)
    return [
        (
            site,
            day,
            encode(tables[site]).decode(),
            encode(metrics[site]).decode(),
            metrics[site]["admissions"],
        )
        for site in SITES
    ]


def schema_of(records):
    types = {str: "STRING", int: "BIGINT", bool: "BOOLEAN", float: "DOUBLE", type(None): "STRING"}
    return (
        "ARRAY<STRUCT<" + ",".join(f"`{k}`:{types[type(v)]}" for k, v in records[0].items()) + ">>"
    )


def drift(values):
    if len(values) != 365:
        raise ValueError("Incomplete training window")
    return round((mean(values[-7:]) / mean(values[-35:-7]) - 1) * 100, 3)


def merge(spark, table, frame, keys):
    frame.createOrReplaceTempView("careops_stage")
    spark.sql(
        f"CREATE TABLE IF NOT EXISTS {table} USING DELTA AS SELECT * FROM careops_stage WHERE false"
    ).collect()
    condition = " AND ".join(f"d.{k}=s.{k}" for k in keys)
    spark.sql(
        f"MERGE INTO {table} d USING careops_stage s ON {condition} WHEN NOT MATCHED THEN INSERT *"
    ).collect()


def ingest(spark, ns, root, day, raw):
    q = spark.sql
    start = day - 364 * DAY
    q(
        f"CREATE TABLE IF NOT EXISTS {ns}.bronze_daily (cutoff DATE, filename STRING, digest STRING, payload STRING, ingested_at TIMESTAMP) USING DELTA"
    )
    q(
        f"CREATE TABLE IF NOT EXISTS {ns}.quarantine_daily (cutoff DATE, filename STRING, digest STRING, reason STRING, rejected_at TIMESTAMP) USING DELTA"
    )
    where = f"cutoff BETWEEN DATE '{start}' AND DATE '{day}'"
    known = {
        r.cutoff: r.digest
        for r in q(f"SELECT cutoff,digest FROM {ns}.bronze_daily WHERE {where}").collect()
    }
    if known.get(day, digest(raw)) != digest(raw):
        raise ValueError("Conflicting immutable day")
    # Backfill only missing partitions. The final two days can already exist in the Volume.
    incoming = []
    for i in range(365):
        d = start + i * DAY
        if d in known:
            continue
        path = root / (str(d) + ".json")
        if d == day:
            body = raw
        elif path.exists():
            body = path.read_bytes()
        else:
            body = encode(sample(d))
        incoming.append(
            (
                d,
                path.name if path.exists() else "synthetic/" + path.name,
                digest(body),
                body.decode(),
            )
        )
    for i in range(0, len(incoming), 36):
        batch = spark.createDataFrame(
            incoming[i : i + 36], "cutoff date, filename string,digest string,payload string"
        )
        merge(
            spark,
            ns + ".bronze_daily",
            batch.selectExpr("*", "current_timestamp() ingested_at"),
            ["cutoff"],
        )
    q(
        f"CREATE TABLE IF NOT EXISTS {ns}.silver_daily (site STRING, cutoff DATE, records STRING, body STRING, admissions INT, digest STRING) USING DELTA"
    )
    missing = q(f"""SELECT b.* FROM {ns}.bronze_daily b LEFT ANTI JOIN
        (SELECT cutoff,digest FROM {ns}.silver_daily GROUP BY cutoff,digest
         HAVING count(*)=10 AND count(distinct site)=10) s USING(cutoff,digest)
        WHERE b.{where}""")
    clean = []
    for row in missing.toLocalIterator():
        try:
            if digest(row.payload.encode()) != row.digest:
                raise ValueError("Digest mismatch")
            clean.extend((*r, row.digest) for r in pack(row.cutoff, json.loads(row.payload)))
        except (ValueError, KeyError, TypeError) as exc:
            bad = spark.createDataFrame(
                [
                    (
                        row.cutoff,
                        row.filename,
                        row.digest,
                        type(exc).__name__ + ": " + str(exc)[:140],
                    )
                ],
                "cutoff date,filename string,digest string,reason string",
            )
            merge(
                spark,
                ns + ".quarantine_daily",
                bad.selectExpr("*", "current_timestamp() rejected_at"),
                ["cutoff", "digest"],
            )
            raise
    for i in range(0, len(clean), 500):
        batch = spark.createDataFrame(
            clean[i : i + 500],
            "site string,cutoff date,records string,body string,admissions int,digest string",
        )
        merge(spark, ns + ".silver_daily", batch, ["site", "cutoff"])
    # Check the actual stored records before granting access to reporting views.
    checked = q(f"""SELECT s.site,s.cutoff,s.admissions,s.digest,s.body FROM {ns}.silver_daily s
      JOIN {ns}.bronze_daily b USING(cutoff,digest) WHERE s.{where}
      AND size(from_json(get_json_object(s.records,'$.fact_encounters'),'array<struct<patient:string>>'))=s.admissions
      AND s.admissions=cast(get_json_object(s.body,'$.admissions') as int)""").collect()
    history = {(r.site, r.cutoff): r.admissions for r in checked}
    if len(checked) != 3650 or set(history) != {
        (s, start + i * DAY) for i in range(365) for s in SITES
    }:
        raise ValueError("Silver coverage mismatch")
    if {r.digest for r in checked if r.cutoff == day} != {digest(raw)}:
        raise ValueError("Silver release mismatch")
    control = spark.createDataFrame(
        sorted({(r.cutoff, r.digest) for r in checked}), "cutoff date,digest string"
    )
    merge(
        spark,
        ns + ".gold_releases",
        control.selectExpr("*", "current_timestamp() published_at"),
        ["cutoff"],
    )
    return {r.site: json.loads(r.body) for r in checked if r.cutoff == day}


def views(spark, ns, day):
    def view(name, sql):
        spark.sql(f"CREATE OR REPLACE VIEW {ns}.{name} AS {sql}").collect()

    view(
        "gold_daily",
        f"SELECT s.* FROM {ns}.silver_daily s JOIN {ns}.gold_releases g USING(cutoff,digest)",
    )
    examples = json.loads(pack(day, sample(day))[0][2])
    for name, rows in examples.items():
        if not name.startswith(("fact_", "dim_")):
            continue
        fields = schema_of(rows)
        sql = f"""SELECT site AS hospital_code, cutoff AS snapshot_day, item.*
        FROM (SELECT site,cutoff,explode(from_json(get_json_object(records,'$.{name}'),'{fields}')) item
        FROM {ns}.gold_daily)"""
        if name == "dim_date":
            sql = f"SELECT DISTINCT day,weekday FROM ({sql})"
        elif name.startswith("dim_") and name != "dim_patient":
            sql = f"SELECT DISTINCT * EXCEPT(snapshot_day) FROM ({sql})"
        view(name, sql)
    view(
        "forecast_accuracy",
        f"""SELECT p.site,p.cutoff,p.target,p.horizon,p.model,p.forecast,p.baseline,
        a.admissions AS actual,abs(a.admissions-p.forecast) AS absolute_error,
        abs(a.admissions-p.baseline) AS baseline_error FROM {ns}.network_daily p
        JOIN {ns}.gold_daily a ON a.site=p.site AND a.cutoff=p.target""",
    )
    view(
        "forecast_monitor",
        f"""WITH rolling AS (SELECT site,cutoff,
      avg(admissions) OVER(PARTITION BY site ORDER BY cutoff ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) recent,
      avg(admissions) OVER(PARTITION BY site ORDER BY cutoff ROWS BETWEEN 34 PRECEDING AND 7 PRECEDING) reference_mean
      FROM {ns}.gold_daily), errors AS (SELECT site,target,count(*) n,avg(absolute_error) mae,
      avg(baseline_error) baseline_mae FROM {ns}.forecast_accuracy GROUP BY site,target)
      SELECT r.site,r.cutoff,n,mae,baseline_mae,round(100*(recent/reference_mean-1),3) drift_pct,
      CASE WHEN abs(recent/reference_mean-1)>=0.2 THEN 'Review demand'
      WHEN mae>baseline_mae THEN 'Review accuracy' WHEN n IS NULL THEN 'Awaiting actuals' ELSE 'OK' END status
      FROM rolling r LEFT JOIN errors e ON e.site=r.site AND e.target=r.cutoff""",
    )


def train(spark, ns, day, metrics, core, experiment):
    import mlflow
    import numpy as np
    from mlflow.models import infer_signature
    from sklearn.ensemble import RandomForestRegressor

    history = {
        (r.site, r.cutoff): r.admissions
        for r in spark.sql(
            f"SELECT site,cutoff,admissions FROM {ns}.gold_daily WHERE cutoff BETWEEN date_sub(DATE '{day}',364) AND DATE '{day}'"
        ).collect()
    }
    if len(history) != 3650:
        raise ValueError("Gold coverage mismatch")
    shifts = {s: drift([history[s, day - i * DAY] for i in reversed(range(365))]) for s in SITES}
    model_id = f"rf360-{day}-{core[:12]}"
    estimator = RandomForestRegressor(n_estimators=32, max_depth=10, random_state=360, n_jobs=1)
    scores = predict(day, metrics, history, model_id, estimator)
    verify_scores(scores, day)
    mlflow.set_registry_uri("databricks-uc")
    mlflow.set_experiment(experiment)
    client = mlflow.tracking.MlflowClient()
    name = ns + ".admissions_forest"
    existing = mlflow.search_runs(
        filter_string=f"tags.release_key = '{model_id}' AND attributes.status = 'FINISHED'",
        output_format="list",
    )
    if existing:
        return scores, existing[0].info.run_id, existing[0].data.tags["uc_version"]
    with mlflow.start_run(run_name=model_id, tags={"release_key": model_id}) as run:
        mlflow.log_params({"cutoff": str(day), "days": 365, "sites": 10, "trees": 32, "core": core})
        mlflow.log_metrics(
            {
                "predictions": len(scores),
                "max_abs_drift_pct": max(map(abs, shifts.values())),
                **{"drift_pct_" + s: v for s, v in shifts.items()},
            }
        )
        for r in spark.sql(
            f"SELECT horizon,avg(absolute_error) mae,avg(baseline_error) baseline,count(*) n FROM {ns}.forecast_accuracy WHERE target=DATE '{day}' GROUP BY horizon"
        ).collect():
            mlflow.log_metrics(
                {
                    f"mae_h{r.horizon}": r.mae,
                    f"baseline_h{r.horizon}": r.baseline,
                    f"observations_h{r.horizon}": r.n,
                }
            )
        example = np.array([[1.0, 1.0, 2.0, 15.0, 12.0, 13.0, 14.0, 15.0, 13.0]])
        artifact = mlflow.sklearn.log_model(
            estimator,
            artifact_path="forest",
            signature=infer_signature(example, estimator.predict(example)),
            pip_requirements=[
                "scikit-learn==" + __import__("sklearn").__version__,
                "numpy==" + np.__version__,
            ],
        )
        version = mlflow.register_model(artifact.model_uri, name, await_registration_for=120)
        client.set_model_version_tag(name, version.version, "training_cutoff", str(day))
        mlflow.set_tag("uc_version", str(version.version))
        return scores, run.info.run_id, str(version.version)
