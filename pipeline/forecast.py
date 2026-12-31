"""Point-in-time, seven-horizon forecasting against an immutable synthetic release."""

import hashlib
import platform
from collections import defaultdict
from datetime import date, timedelta
from statistics import mean

import joblib
import mlflow
import pyarrow as pa
import sklearn
from deltalake import DeltaTable
from sklearn.ensemble import RandomForestRegressor

from pipeline.extract import encode
from pipeline.release import freeze, read

NAMES = ["site", "horizon", "weekday", "t", "lag1", "lag7", "mean7", "mean28", "seasonal"]
SITES = [f"H{i:02}" for i in range(1, 11)]
SEED = 360
DAY = timedelta(days=1)


def features(history, origin, h):
    if h not in range(1, 8):
        raise ValueError("bad horizon")
    window = []
    for back in range(28):
        versions = history.get(origin - back * DAY, [])
        known = [(stamp, n) for stamp, n in versions if stamp <= origin]
        if not known:
            return None
        latest = max(known)[0]
        values = {n for stamp, n in known if stamp == latest}
        if len(values) != 1 or min(values) < 0:
            raise ValueError("conflicting history")
        window.append(values.pop())
    return [
        (origin + h * DAY).weekday(),
        window[0],
        window[1],
        window[7],
        mean(window[:7]),
        mean(window),
        window[7 - h],
    ]


def evaluate(rows, model):
    errors = defaultdict(list)
    residuals = []
    predictions = model.predict([r[0] for r in rows])
    for (x, y, day), pred in zip(rows, predictions, strict=True):
        for group in ["all", f"h{x[1]}", SITES[x[0]]]:
            errors[group + "_rf"].append(abs(float(pred) - y))
            errors[group + "_weekly"].append(abs(x[-1] - y))
        residuals.append(
            {
                "site": SITES[x[0]],
                "day": str(day),
                "h": x[1],
                "actual": y,
                "rf": float(pred),
                "weekly": x[-1],
            }
        )
    return {k: mean(v) for k, v in errors.items()}, residuals


def train(root, source, cutoff, release):
    history = {site: defaultdict(list) for site in SITES}
    for row in source:
        history[row["site"]][date.fromisoformat(row["day"])].append(
            (date.fromisoformat(row["known"]), row["count"])
        )
    fingerprint = hashlib.sha256(encode(sorted(source, key=encode))).hexdigest()
    logical = hashlib.sha256(
        encode([release, str(cutoff), fingerprint, SEED, "features-v1", sklearn.__version__])
    ).hexdigest()
    target = root / logical / "forecasts"
    if DeltaTable.is_deltatable(str(target)):
        rows = read(target)
        verify_scores(rows, cutoff)
        return rows
    training = []
    validation = []
    testing = []
    next_week = []
    for index, site in enumerate(SITES):
        series = history[site]
        for origin in sorted(series):
            if origin > cutoff:
                continue
            end = origin + 7 * DAY
            if origin == cutoff:
                split = None
            elif end <= cutoff - 56 * DAY:
                split = training
            elif origin >= cutoff - 56 * DAY and end <= cutoff - 28 * DAY:
                split = validation
            elif origin >= cutoff - 28 * DAY and end <= cutoff:
                split = testing
            else:
                continue
            for h in range(1, 8):
                data = features(series, origin, h)
                if data is None:
                    continue
                x = [index, h, *data]
                when = origin + h * DAY
                if split is None:
                    next_week.append(x)
                else:
                    label = [n for stamp, n in series.get(when, []) if stamp == when]
                    if len(label) == 1:
                        split.append((x, label[0], when))
    if len(next_week) != 70 or not training or not validation or not testing:
        raise ValueError("missing feed or cold start")
    if not max(r[2] for r in training) < min(r[2] for r in validation) or not max(
        r[2] for r in validation
    ) < min(r[2] for r in testing):
        raise ValueError("overlapping target dates")
    model = RandomForestRegressor(n_estimators=24, max_depth=9, random_state=SEED, n_jobs=1)
    model.fit([r[0] for r in training], [r[1] for r in training])
    val, _ = evaluate(validation, model)
    choice = "rf" if val["all_rf"] <= val["all_weekly"] else "weekly"
    metrics, residuals = evaluate(testing, model)
    mlflow.set_tracking_uri("sqlite:///" + str((root / "tracking.db").resolve()))
    mlflow.set_experiment("careops-synthetic")
    with mlflow.start_run(run_name=logical) as run:
        run_id = run.info.run_id
        mlflow.log_params(
            {
                "release": release,
                "cutoff": str(cutoff),
                "first_day": str(min(history["H01"])),
                "tz": "Asia/Kolkata",
                "fingerprint": fingerprint,
                "version": logical,
                "features": ",".join(NAMES),
                "seed": SEED,
                "choice": choice,
                "python": platform.python_version(),
                "sklearn": sklearn.__version__,
                "train_rows": len(training),
                "validation_rows": len(validation),
                "test_rows": len(testing),
                "depth": 9,
                "trees": 24,
            }
        )
        mlflow.log_metrics(
            {
                **metrics,
                "validation_rf": val["all_rf"],
                "validation_weekly": val["all_weekly"],
                **{f"n_{key}": sum(r["h"] == key for r in residuals) for key in range(1, 8)},
                **{"n_" + site: sum(r["site"] == site for r in residuals) for site in SITES},
            }
        )
        mlflow.log_dict({"rows": residuals}, "test-residuals.json")
        path = root / "trained.joblib"
        joblib.dump(model, path)
        mlflow.log_artifact(str(path))
        loaded = joblib.load(path)
        forecasts = loaded.predict(next_week)
        assert list(forecasts) == list(model.predict(next_week))
    assert set(metrics) <= mlflow.get_run(run_id).data.metrics.keys()
    scores = [
        {
            "site": SITES[x[0]],
            "day": str(cutoff + x[1] * DAY),
            "cutoff": str(cutoff),
            "horizon": x[1],
            "forecast": float(pred),
            "baseline": x[-1],
            "method": choice,
            "selected": float(pred) if choice == "rf" else float(x[-1]),
            "release": release,
            "model": logical,
            "run_id": run_id,
        }
        for x, pred in zip(next_week, forecasts, strict=True)
    ]
    verify_scores(scores, cutoff)
    freeze(target, scores)
    table = DeltaTable(str(target))
    table.merge(
        source=pa.Table.from_pylist(scores),
        predicate="t.site=s.site AND t.day=s.day AND t.model=s.model",
        source_alias="s",
        target_alias="t",
    ).when_not_matched_insert_all().execute()
    verify_scores(read(target), cutoff)
    print(
        f"""::notice::Forecast 70 rows. Selected {choice}. Test MAE RF {metrics["all_rf"]:.4f}, weekly {metrics["all_weekly"]:.4f}"""
    )
    return scores


def verify_scores(rows, cutoff):
    expected = {(site, str(cutoff + h * DAY)) for site in SITES for h in range(1, 8)}
    if (
        len(rows) != 70
        or {(r["site"], r["day"]) for r in rows} != expected
        or len({r["model"] for r in rows}) != 1
        or not all(0 <= r["forecast"] < float("inf") for r in rows)
    ):
        raise ValueError("invalid forecast snapshot")
