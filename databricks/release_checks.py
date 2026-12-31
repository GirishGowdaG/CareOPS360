# Databricks notebook source
# Synthetic only. Dedicated schema, immutable JSONL, insert-only Delta and gated publication.
import datetime as dt
import hashlib
import json
import re

import numpy as np

if "spark" not in globals() or "dbutils" not in globals():
    from databricks.sdk.runtime import dbutils, spark

dbutils.widgets.text('lab', 'review01')
lab = dbutils.widgets.get('lab')
if not re.fullmatch('[a-z][a-z0-9_]{1,28}', lab):
    raise ValueError('Invalid isolated lab name')
ns = 'workspace.careops_dev_' + lab


def run(stmt):
    return spark.sql(stmt.replace('@db', ns)).collect()


run('CREATE SCHEMA IF NOT EXISTS @db')
run('CREATE VOLUME IF NOT EXISTS @db.landing')
root = '/Volumes/' + ns.replace('.', '/') + '/landing/'
run(
    '''CREATE TABLE IF NOT EXISTS @db.bronze (batch INT, digest STRING, src STRING, file_name STRING, line_no INT, raw STRING, ingested TIMESTAMP) USING DELTA'''
)
run(
    '''CREATE TABLE IF NOT EXISTS @db.releases (batch INT, digest STRING, n BIGINT, total BIGINT, published TIMESTAMP) USING DELTA'''
)
run('''CREATE OR REPLACE VIEW @db.checked AS WITH parsed AS (
 SELECT *, get_json_object(raw,'$.site') hospital, try_cast(get_json_object(raw,'$.day') as date) day,
 try_cast(get_json_object(raw,'$.count') as int) admissions FROM @db.bronze)
 SELECT *, CASE WHEN hospital IS NULL OR hospital NOT RLIKE '^H(0[1-9]|10)$' THEN 'unknown hospital'
 WHEN day IS NULL THEN 'bad date' WHEN admissions IS NULL OR admissions<0 THEN 'bad count'
 WHEN count(*) OVER(PARTITION BY hospital,day,batch)>1 THEN 'duplicate key' END reason FROM parsed''')
run('CREATE OR REPLACE VIEW @db.quarantine AS SELECT * FROM @db.checked WHERE reason IS NOT NULL')
run(
    'CREATE TABLE IF NOT EXISTS @db.silver (batch INT,digest STRING,hospital STRING,day DATE, admissions INT) USING DELTA'
)
run(
    '''CREATE OR REPLACE VIEW @db.gold AS SELECT hospital, day, admissions, batch FROM @db.silver s JOIN @db.releases r USING(batch,digest)'''
)


def load(batch, rows, expected, stop=False):
    body = ''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows)
    digest = hashlib.sha256(body.encode()).hexdigest()
    file_name = digest + '.jsonl'
    if file_name not in {f.name for f in dbutils.fs.ls(root)}:
        dbutils.fs.put(root + file_name, body, False)
    staged = dbutils.fs.head(root + file_name, len(body.encode()) + 1)
    assert body == staged
    incoming = [
        (batch, digest, 'daily_counts', file_name, i, line)
        for i, line in enumerate(staged.splitlines(), 1)
    ]
    spark.createDataFrame(
        incoming, 'batch int,digest string,src string,file_name string,line_no int,raw string'
    ).createOrReplaceTempView('co_input')
    if run(f"SELECT 1 FROM @db.bronze WHERE batch={batch} AND digest<>'{digest}' LIMIT 1"):
        return 'changed input'
    run('''MERGE INTO @db.bronze b USING (SELECT *,current_timestamp() ingested FROM co_input) i
    ON b.batch=i.batch AND b.line_no=i.line_no WHEN NOT MATCHED THEN INSERT *''')
    if stop:
        return 'interrupted'
    n, errors, total = run(
        f'SELECT count(*),count(reason),sum(admissions) FROM @db.checked WHERE batch={batch}'
    )[0]
    if errors:
        return 'quarantine'
    if (n, total) != expected:
        return 'control mismatch'
    cursor = run('SELECT coalesce(max(batch),0) FROM @db.releases')[0][0]
    if batch <= cursor:
        return 'replay'
    if batch != cursor + 1:
        return 'gap'
    if run(
        f'SELECT 1 FROM @db.checked c JOIN @db.gold g USING(hospital,day) WHERE c.batch={batch} LIMIT 1'
    ):
        return 'overlap'
    run(f'''MERGE INTO @db.silver s USING (SELECT batch,digest,hospital,day,admissions FROM @db.checked WHERE batch={batch} AND reason IS NULL) c
    ON s.batch=c.batch AND s.hospital=c.hospital AND s.day=c.day WHEN NOT MATCHED THEN INSERT *''')
    assert (
        tuple(run(f'SELECT count(*),sum(admissions) FROM @db.silver WHERE batch={batch}')[0])
        == expected
    )
    run(f'''MERGE INTO @db.releases r USING (SELECT {batch} batch,'{digest}' digest,{n} n,{total} total,current_timestamp() published) i
    ON r.batch=i.batch WHEN NOT MATCHED THEN INSERT *''')
    return 'published'


rng = np.random.default_rng(42)
days = [dt.date(2025, 1, 1) + dt.timedelta(days=i) for i in range(365)]
rows = [
    {
        'site': f'H{site:02}',
        'day': str(day),
        'count': int(rng.poisson(10 + site + (day.weekday() < 5) * 3)),
    }
    for site in range(1, 11)
    for day in days
]
for batch, part in enumerate(
    ([r for r in rows if r['day'] < '2025-07-01'], [r for r in rows if r['day'] >= '2025-07-01']), 1
):
    expected = (len(part), sum(r['count'] for r in part))
    before = run('SELECT count(*),sum(admissions) FROM @db.gold')
    assert load(batch, part, expected, True) == 'interrupted'
    assert load(batch, part, (len(part), -1)) == 'control mismatch'
    assert before == run('SELECT count(*),sum(admissions) FROM @db.gold')
    assert load(batch, part, expected) in ('published', 'replay')
    print('Release', batch, expected)
assert load(2, part, expected) == 'replay'
bad = [
    {'site': 'H99', 'day': '2026-01-01', 'count': 1},
    {'site': 'H01', 'day': 'invalid', 'count': 2},
]
assert load(99, bad, (2, 3)) == 'quarantine'
assert {r.reason for r in run('SELECT reason FROM @db.quarantine')} == {
    'bad date',
    'unknown hospital',
}
assert tuple(
    run(
        'SELECT count(*),count(distinct hospital),count(distinct day),sum(admissions) FROM @db.gold'
    )[0]
) == (3650, 10, 365, sum(r['count'] for r in rows))
print('PASS: 3650 hospital days, 2 published releases, 2 quarantine reasons, retry and gate')

# COMMAND ----------

# Fixed-origin inputs, rolling backtest and a distinct run per snapshot and model specification
import mlflow
import sklearn
from sklearn.ensemble import RandomForestRegressor

frame = spark.sql(f'SELECT * FROM {ns}.gold ORDER BY hospital, day').toPandas()
assert len(frame) == 3650 and not frame.duplicated(['hospital', 'day']).any()
assert not frame.isna().any().any()
series = {s: g.admissions.to_numpy() for s, g in frame.groupby('hospital')}
assert len(series) == 10 and all(list(g.day) == days for _, g in frame.groupby('hospital'))


def features(y, t, h):
    return [
        h,
        (days[t] + dt.timedelta(days=h)).weekday(),
        y[t],
        y[t - 1],
        y[t - 7],
        y[t - 6 : t + 1].mean(),
        y[t - 27 : t + 1].mean(),
        y[t + h - 7],
    ]


examples = []
for site, y in series.items():
    for t in range(27, 358):
        part = (
            'train'
            if t + 7 < 270
            else 'val'
            if 269 <= t and t + 7 < 315
            else 'test'
            if t >= 314
            else None
        )
        if part is None:
            continue
        for h in range(1, 8):
            x = features(y, t, h)
            assert x == features(y[: t + 1], t, h)
            examples.append((part, t + h, [int(site[1:])] + x, y[t + h]))


def split(p):
    d = [(i, x, y) for part, i, x, y in examples if part == p]
    return tuple(np.array(col) for col in zip(*d))


a, X, Y = split('train')
b, V, W = split('val')
c, T, U = split('test')
assert a.max() < b.min() and b.max() < c.min()
model = RandomForestRegressor(n_estimators=40, max_depth=8, random_state=42, n_jobs=1).fit(X, Y)
metrics = {}


def evaluate(part, x, y):
    for name, pred in [('forest', model.predict(x)), ('baseline', x[:, -1])]:
        err = abs(pred - y)
        metrics[part + '_' + name] = float(err.mean())
        for h in range(1, 8):
            metrics[f'{part}_{name}_h{h}'] = float(err[x[:, 1] == h].mean())


evaluate('val', V, W)
choice = min(['forest', 'baseline'], key=lambda name: metrics['val_' + name])
evaluate('test', T, U)
version = 'rf40_d8_seed42_daily_v1_' + sklearn.__version__
logical = hashlib.sha256((frame.to_csv(index=False) + version).encode()).hexdigest()
with mlflow.start_run(run_name='CareOps published daily backtest') as trial:
    mlflow.log_params(
        {
            'model_version': version,
            'snapshot': logical,
            'selected': choice,
            'train_end': str(days[max(a)]),
            'validation_end': str(days[max(b)]),
        }
    )
    mlflow.log_metrics(metrics)
    mlflow.log_dict(
        {
            'features': [
                'hospital',
                'horizon',
                'weekday',
                'today',
                'lag1',
                'lag7',
                'mean7',
                'mean28',
                'last_week_target',
            ]
        },
        'features.json',
    )
record = mlflow.get_run(trial.info.run_id)
assert record.info.status == 'FINISHED' and all(
    abs(record.data.metrics[k] - v) < 1e-8 for k, v in metrics.items()
)
future = [
    (site, days[-1] + dt.timedelta(days=h), [int(site[1:])] + features(y, 364, h))
    for site, y in series.items()
    for h in range(1, 8)
]
preds = model.predict([x for _, _, x in future])
scores = [
    (logical, version, s, d, float(p), int(x[-1]), float(p if choice == 'forest' else x[-1]))
    for (s, d, x), p in zip(future, preds)
]
spark.createDataFrame(
    scores,
    'snapshot string,model_version string,hospital string,target date,forest double,baseline int,selected double',
).createOrReplaceTempView('release_scores')
run(
    'CREATE TABLE IF NOT EXISTS @db.forecasts USING DELTA AS SELECT * FROM release_scores WHERE false'
)
for attempt in range(2):
    run(
        '''MERGE INTO @db.forecasts f USING release_scores s ON f.snapshot=s.snapshot AND f.hospital=s.hospital AND f.target=s.target WHEN NOT MATCHED THEN INSERT *'''
    )
    saved = run(f"SELECT * FROM @db.forecasts WHERE snapshot='{logical}'")
    assert (
        len(saved) == 70
        and set(map(tuple, saved)) == set(scores)
        and min(r.selected for r in saved) >= 0
    )
print(
    'PASS published backtest',
    len(examples),
    len(metrics),
    choice,
    metrics['test_forest'],
    metrics['test_baseline'],
    '70 rows after retry',
)
