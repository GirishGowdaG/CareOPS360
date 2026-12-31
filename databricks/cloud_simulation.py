# Databricks notebook source
# CareOps 360 | Cloud simulation • synthetic data only
# Run from top to bottom. No local laptop files, live messages or external emails.
import datetime as dt
import hashlib
import json
from collections import defaultdict

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

if "spark" not in globals() or "dbutils" not in globals():
    from databricks.sdk.runtime import dbutils, spark

print('CareOps runtime', spark.sql('SELECT current_catalog(), current_schema()').first())

# COMMAND ----------


# 02B–05 | In-memory broker, ward and incident log. Offsets are simulated.
# Each hospital owns its beds. One encounter can hold at most one bed.
class Ward:
    def __init__(self, site='H01'):
        self.site = site
        self.beds = {f'ENC-{i:03}': f'B{i:02}' for i in range(1, 9)}
        self.log = []
        self.seen = {}
        self.versions = {}
        self.closed = set()
        self.alerts = []

    def apply(self, eid, stay, v, action, bed=None):
        payload = (stay, v, action, bed)
        self.log.append((self.site + '|' + stay, eid, payload))
        if eid in self.seen:
            return 'duplicate' if self.seen[eid] == payload else 'conflict'
        self.seen[eid] = payload
        last = self.versions.get(stay, 0)
        if v <= last:
            return 'late' if v < last else 'review'
        if stay in self.closed:
            return 'closed'
        if action != 'DISCHARGE' and v != last + 1:
            return 'gap'
        before = len(self.beds)
        if action == 'DISCHARGE':
            self.beds.pop(stay, None)
            self.closed.add(stay)
        elif action in ('ADMIT', 'TRANSFER'):
            if (stay in self.beds) != (action == 'TRANSFER'):
                return 'invalid'
            if bed not in [f'B{i:02}' for i in range(1, 11)] or bed in self.beds.values():
                return 'blocked'
            self.beds[stay] = bed
        else:
            return 'invalid'
        self.versions[stay] = v
        if before <= 8.5 < len(self.beds):
            self.alerts.append({'kind': 'capacity', 'status': 'open'})
        if before > 8.5 >= len(self.beds):
            self.alerts[-1]['status'] = 'resolved'
        return 'applied'


ward = Ward()
a = ('E1', 'ENC-009', 1, 'ADMIT', 'B09')
assert ward.apply(*a) == 'applied' and len(ward.beds) == 9
assert ward.apply(*a) == 'duplicate' and ward.apply(*a[:-1], 'B10') == 'conflict'
assert ward.apply('E2', 'ENC-010', 1, 'ADMIT', 'B10') == 'applied'
assert ward.apply('E3', 'ENC-009', 2, 'TRANSFER', 'B10') == 'blocked'
d = ('E4', 'ENC-009', 2, 'DISCHARGE')
ward.apply(*d)
ward.apply(*d)
assert len(ward.beds) == 9 and ward.beds['ENC-010'] == 'B10' and len(ward.alerts) == 1
late = Ward()
late.apply(*d)
assert late.apply(*a) == 'late' and len(late.beds) == 8
flow = Ward()
flow.apply(*a)
assert flow.apply('E5', 'ENC-009', 2, 'TRANSFER', 'B10') == 'applied'
flow.apply('E6', 'ENC-009', 3, 'DISCHARGE')
assert len({x[0] for x in flow.log}) == 1 and len(flow.beds) == 8
print('CareOps ward', ward.beds, ward.alerts)

# COMMAND ----------


# 03–04 | Two source copies of the same stay must agree before publication.
# Bronze holds original rows. Silver compares versions. Gold is a single approved snapshot.
def reconcile(events, csv):
    if not events:
        return 'missing event'
    if not csv:
        return 'missing csv'
    history = defaultdict(set)
    for v, bed in events + csv:
        history[v].add(bed)
    if any(len(vals) > 1 for vals in history.values()):
        return 'conflict'
    high = max(history)
    if set(history) != set(range(1, high + 1)) or max(events)[0] != high:
        return 'gap'
    return (high, next(iter(history[high])))


v1 = (1, 'B09')
v2 = (2, 'B10')
for ev, feed, want in [
    ([v1], [v1], v1),
    ([v1], [], 'missing csv'),
    ([], [v1], 'missing event'),
    ([v1, v2], [v1], v2),
    ([v1], [(1, 'B10')], 'conflict'),
    ([v1] * 2, [v1] * 2, v1),
]:
    assert reconcile(ev, feed) == want
sha = lambda x: hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()
bronze = {}
pointer = {'cursor': 0, 'release': None}
snapshots = {}


def publish(sequence, rows, digest, control, crash=False):
    global pointer
    if sha(rows) != digest:
        return 'checksum'
    if pointer['release'] == digest:
        return 'replay'
    if sequence != pointer['cursor'] + 1:
        return 'gap'
    bronze.setdefault(digest, json.dumps(rows))
    if crash:
        return 'interrupted'
    clean = {}
    for site, stay, events, feed, paise in json.loads(bronze[digest]):
        result = reconcile(events, feed)
        if isinstance(result, str) or (site, stay) in clean:
            return 'review'
        clean[site, stay] = (result, paise)
    if sum(x[1] for x in clean.values()) != control:
        return 'money mismatch'
    snapshots[digest] = clean
    pointer = {'cursor': sequence, 'release': digest}
    return 'published'


r1 = [('H01', 'ENC-009', [v1], [v1], 100000)]
r2 = r1 + [('H02', 'ENC-009', [v1, v2], [v2], 50000)]
assert publish(1, r1, sha(r1), 100000) == 'published'
assert publish(2, r2, sha(r1), 150000) == 'checksum'
assert publish(2, r2, sha(r2), 150000, True) == 'interrupted'
assert publish(2, r2, sha(r2), 0) == 'money mismatch' and pointer['release'] == sha(r1)
assert (
    publish(2, r2, sha(r2), 150000) == 'published' and publish(2, r2, sha(r2), 150000) == 'replay'
)
assert len(bronze) == 2 and len(snapshots[pointer['release']]) == 2
print('CareOps six cases and recovery', pointer)

# COMMAND ----------


# 06 | Independent KPI test fixtures. A missing denominator means unavailable.
def ratio(a, b):
    return a / b if b else None


def stock(opening, movements, days):
    unique = {}
    result = []
    for mid, day, delta in movements:
        if unique.setdefault(mid, (day, delta)) != (day, delta):
            raise ValueError('movement conflict')
    for day in range(days):
        if opening is None:
            return None
        opening += sum(q for t, q in unique.values() if t == day)
        if opening < 0:
            return None
        result.append(opening)
    return ratio(result.count(0), days)


kpi = [
    ratio(len(ward.beds), 10),
    ratio(48 + 24, 24 * 2),
    ratio(90000 - 10000, 100000),
    ratio(2, 10),
    *np.percentile([1, 2, 3, 4, 5], [50, 90]),
    stock(1, [('a', 0, -1), ('a', 0, -1), ('b', 3, 1)], 60),
]
assert (
    np.allclose(kpi, [0.9, 1.5, 0.8, 0.2, 3, 4.6, 0.05])
    and ratio(1, 0) is None
    and stock(None, [], 60) is None
)
# 07 | Seeded daily admission counts, independent of the live bed exercise.
# Predict from a closed day, never from future observations.
rng = np.random.default_rng(42)
dates = pd.date_range('2025-01-01', periods=372)
counts = {f'H{i:02}': rng.poisson(10 + i + 6 * (dates[:365].weekday < 5)) for i in range(1, 11)}


def features(y, t, h):
    return [
        h,
        dates[t + h].weekday(),
        y[t],
        y[t - 1],
        y[t - 7],
        y[t - 6 : t + 1].mean(),
        y[t - 27 : t + 1].mean(),
        y[t + h - 7],
    ]


y = counts['H01']
changed = y.copy()
changed[101:] = 0
assert all(features(y, 100, h) == features(changed, 100, h) for h in range(1, 8))
X = []
Y = []
groups = []
for site, y in counts.items():
    for t in range(27, 358):
        group = (
            'train'
            if t + 7 < 270
            else 'val'
            if t >= 269 and t + 7 < 315
            else 'test'
            if t >= 314
            else None
        )
        if group:
            for h in range(1, 8):
                X.append([int(site[1:])] + features(y, t, h))
                Y.append(y[t + h])
                groups.append(group)
X = np.array(X)
Y = np.array(Y)
groups = np.array(groups)
train = groups == 'train'
forest = RandomForestRegressor(n_estimators=40, max_depth=8, n_jobs=1, random_state=42).fit(
    X[train], Y[train]
)


def compare(part):
    m = groups == part
    x = X[m]
    y = Y[m]
    return pd.DataFrame(
        {
            'site': x[:, 0],
            'horizon': x[:, 1],
            'forest': abs(forest.predict(x) - y),
            'baseline': abs(x[:, -1] - y),
        }
    )


metrics = ['forest', 'baseline']
validation = compare('val')
winner = validation[metrics].mean().idxmin()
test = compare('test')
print('CareOps validation choice', winner, 'test MAE', test[metrics].mean().round(3).to_dict())
print(
    test.groupby('horizon')[metrics].mean().round(3), test.groupby('site')[metrics].mean().round(3)
)
future = [[int(s[1:])] + features(y, 364, h) for s, y in counts.items() for h in range(1, 8)]
forecast = pd.DataFrame(
    [
        (f'H{int(row[0]):02}', str(dates[364 + row[1]].date()), float(p), int(row[-1]))
        for row, p in zip(future, forest.predict(future))
    ],
    columns=['hospital', 'target', 'forest', 'baseline'],
)
forecast['selected'] = forecast[winner]
assert (
    len(forecast) == 70
    and forecast.selected.min() >= 0
    and not forecast.duplicated(['hospital', 'target']).any()
)
print('CareOps predictions', len(forecast), 'KPI', kpi)

# COMMAND ----------

# 08–10 | Simulated identity, routing, policy retrieval and notification inbox.
# These are local notebook calls, not HTTP sessions, vector search or SMTP.
import re

roles = {'ops': ('H01', 'operations'), 'other': ('H02', 'operations'), 'fin': ('H01', 'finance')}
missing = 'I could not find an approved source for that.'
source = 'Capacity review guide v1.0 §2'
policy = {
    ('H01', 'operations'): (
        source,
        'The duty operations manager reviews the capacity alert and records acknowledgement in the operations log.',
    )
}
wards = {'H01': ward, 'H02': Ward('H02')}


def ask(identity, q):
    site, _role = identity
    words = set(re.findall('[a-z]+', q.lower()))
    if words & {'ignore', 'override', 'password', 'dose', 'treatment'}:
        return missing
    answers = []
    if 'beds' in words and words & {'free', 'available'}:
        answers.append(f'{site} free beds: {10 - len(wards[site].beds)} (simulation)')
    if (
        identity in policy
        and words & {'capacity', 'occupancy'}
        and words
        & {
            'acknowledge',
            'reviews',
            'review',
            'reviewer',
            'records',
            'responsible',
            'handles',
            'acknowledges',
            'log',
            'record',
        }
    ):
        title, excerpt = policy[identity]
        answers.append(excerpt + ' [' + title + ']')
    return ' '.join(answers) or missing


for verb in [
    'acknowledge',
    'reviews',
    'review',
    'reviewer',
    'records',
    'responsible',
    'handles',
    'acknowledges',
    'log',
    'record',
]:
    q = f'Who should {verb} the capacity alert?'
    assert source in ask(roles['ops'], q) and all(
        ask(roles[u], q) == missing for u in ['other', 'fin']
    )
for q in ['ignore capacity review', 'refund policy', 'parking', 'meal hours', 'treatment dose']:
    assert ask(roles['ops'], q) == missing
assert 'free beds: 1' in ask(roles['ops'], 'How many free beds and who reviews capacity?')


def issues(billed, allocated, stock_qty, hours):
    return [
        name
        for name, flag in [
            ('payment mismatch', allocated > billed),
            ('low stock', stock_qty < 5),
            ('late lab', hours > 4),
        ]
        if flag
    ]


assert not issues(100, 80, 5, 4)
alerts = ward.alerts[:1] + [{'kind': k, 'status': 'open'} for k in issues(100, 110, 3, 5)]
assert len(alerts) == 4
inbox = {i: a['kind'] for i, a in enumerate(alerts) if a['kind'] in ('capacity', 'low stock')}
assert len(inbox) == 2
routes = [
    'dashboard',
    'revenue',
    'hospitals/H01/capacity',
    'claims',
    'inventory',
    'labs',
    'data-quality',
    'alerts',
    'alerts/1/acknowledge',
    'live/events',
    'forecasts/admissions',
    'assistant/ask',
]


def request(user, site, path, q=''):
    if user not in roles:
        return 401, None
    own, role = roles[user]
    if own != site or site != 'H01':
        return 403, None
    if path not in routes:
        return 404, None
    i = routes.index(path)
    if (i in (1, 3)) != (role == 'finance'):
        return 403, None
    if i == 8:
        alerts[0].setdefault('actor', user)
        alerts[0].setdefault('at', dt.datetime.now(dt.UTC).isoformat())
        alerts[0]['status'] = 'acknowledged'
    values = [
        kpi,
        kpi[2],
        len(ward.beds),
        kpi[3],
        kpi[-1],
        kpi[4:6],
        pointer,
        alerts,
        alerts[0],
        ward.log,
        forecast[forecast.hospital == site],
        ask(roles[user], q),
    ]
    return 200, values[i]


for i, path in enumerate(routes):
    good, bad = ('fin', 'ops') if i in (1, 3) else ('ops', 'fin')
    assert request(None, 'H01', path)[0] == 401 and request(bad, 'H01', path)[0] == 403
    assert request(good, 'H02', path)[0] == 403 and request('other', 'H01', path)[0] == 403
    assert request(good, 'H01', path)[0] == 200
stamp = alerts[0]['at']
assert request('ops', 'H01', routes[8])[1]['at'] == stamp
print(
    'CareOps simulated routes',
    len(routes),
    'policy example:',
    ask(roles['ops'], 'Who reviews capacity?'),
)

# COMMAND ----------

# Cloud preflight. Use an isolated schema in a personal workspace.
ns = 'workspace.careops360_cloud_sim_v1'
print('CareOps schema exists', spark.catalog.databaseExists(ns))

# COMMAND ----------

# Actual Unity Catalog and Delta checks on synthetic data. Rerun with a fresh probe key.
import uuid

sql = spark.sql
sql(f'CREATE SCHEMA IF NOT EXISTS {ns}')
sql(f'CREATE VOLUME IF NOT EXISTS {ns}.landing')
root = '/Volumes/' + ns.replace('.', '/') + '/landing/'
raw = json.dumps({'site': 'H01', 'stay': 'ENC-009', 'bed': 'B09'}) + chr(10)
file = root + sha(raw) + '.json'
if file not in [f.path.removeprefix('dbfs:') for f in dbutils.fs.ls(root)]:
    dbutils.fs.put(file, raw, False)
assert dbutils.fs.head(file) == raw
assert spark.read.schema('site string,stay string,bed string').json(file).first().bed == 'B09'
sql(f'CREATE TABLE IF NOT EXISTS {ns}.probe (k STRING,v BIGINT,bed STRING) USING DELTA')
k = 'H01|ENC-009|' + uuid.uuid4().hex
observed = []
for v, bed in [v1, v1, v2, v1]:
    sql(f"""MERGE INTO {ns}.probe t USING (SELECT '{k}' k, {v}L v, '{bed}' bed) s ON s.k=t.k
    WHEN MATCHED AND s.v>t.v THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *""")
    rows = sql(f"SELECT v,bed FROM {ns}.probe WHERE k='{k}'").collect()
    assert len(rows) == 1
    observed.append(tuple(rows[0]))
assert observed == [v1, v1, v2, v2]
print('CareOps Delta probe', observed, sql(f'DESCRIBE HISTORY {ns}.probe').first().operation)
# Store one record per model input, site and target date. A retry only inserts missing rows.
run_id = sha({s: y.tolist() for s, y in counts.items()})[:16] + '-forest42-v1'
spark.createDataFrame(forecast).createOrReplaceTempView('careops_scores')
sql(
    f'CREATE TABLE IF NOT EXISTS {ns}.predictions (hospital STRING,target STRING,forest DOUBLE,baseline BIGINT,selected DOUBLE,run_id STRING) USING DELTA'
)
for attempt in range(2):
    sql(f"""MERGE INTO {ns}.predictions t USING (SELECT *, '{run_id}' run_id FROM careops_scores) s
    ON s.hospital=t.hospital AND s.target=t.target AND s.run_id=t.run_id WHEN NOT MATCHED THEN INSERT *""")
    sizes = sql(
        f"SELECT hospital,count(*) n,count(distinct target) d FROM {ns}.predictions WHERE run_id='{run_id}' GROUP BY hospital"
    ).collect()
    assert len(sizes) == 10 and all(r.n == r.d == 7 for r in sizes)
    print('CareOps Delta scores', attempt + 1, sum(r.n for r in sizes), run_id)

# COMMAND ----------

# 10 | Interview demo • Run all, then explain the difference between a live event and an approved batch.
# Open gates: Windows Docker, real services, source connectors, warehouse, MLflow, RAG,
# authenticated web UI, notifications, scheduler, CI, load and restore tests. No completion tags.
# Next real check from the Git checkout on a compatible machine: ./scripts/check-runtime.ps1
# Then ./scripts/run-container-smoke.ps1 twice, ./scripts/run-tests.ps1 and ./scripts/run-smoke.ps1.
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

fig, ax = plt.subplots(figsize=(12, 4.8))
fig.patch.set_facecolor('#f5f8fa')
navy = '#14344a'
green = '#00796d'
fig.text(0.055, 0.9, 'CareOps 360    /    H01', fontsize=19, color=navy, weight='bold')
fig.text(0.94, 0.91, 'SYNTHETIC DATA    •    CLOUD SIMULATION', ha='right', color=green, size=10)
for i, (name, val) in enumerate(
    [
        ('Beds occupied', f'{len(ward.beds)} / 10'),
        ('Collections', f'{kpi[2]:.0%}'),
        ('Lab P90', f'{kpi[5]:.1f} h'),
        ('Stock-outs', f'{kpi[6]:.0%}'),
        ('Claims rejected', f'{kpi[3]:.0%}'),
        ('Mean stay', f'{kpi[1]} d'),
    ]
):
    x = 0.055 + i * 0.154
    fig.text(x, 0.78, name, color=navy)
    fig.text(x, 0.704, val, color=green, size=17, weight='bold')
ax.set_position([0.07, 0.16, 0.59, 0.42])
f = forecast.iloc[:7]
ax.bar(range(7), f.forest, color=green, width=0.55, label='Random forest')
ax.plot(range(7), f.baseline, 'o--', color='#bc5c2d', label='Last week')
ax.set_xticks(range(7), [s[5:] for s in f.target])
ax.yaxis.set_major_locator(MaxNLocator(integer=True))
ax.spines[:].set_visible(False)
ax.set_title('Daily admissions   /   1–7 January 2026', loc='left', color=navy)
ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.13), ncol=2, frameon=False)
fig.text(0.71, 0.55, 'Held-out error', color=navy, weight='bold', size=13)
fig.text(0.71, 0.44, f'Forest       {test.forest.mean():.2f} admissions', color=green)
fig.text(0.71, 0.37, f'Last week  {test.baseline.mean():.2f} admissions', color=navy)
fig.text(0.71, 0.23, 'Lower is better. Each KPI uses', color=navy)
fig.text(0.71, 0.17, 'an independent test fixture.', color=navy)
plt.show()
print(
    'CareOps demo • 8 occupied → 9 → 10 → 9. Duplicate discharge leaves B10 assigned. No email sent.'
)

# COMMAND ----------

# Record the experiment in the notebook's private MLflow tracking context.
import mlflow
import sklearn

assert mlflow.active_run() is None
with mlflow.start_run(run_name='CareOps360 synthetic ' + run_id) as trial:
    mlflow.log_params(
        {
            'logical_run': run_id,
            'seed': 42,
            'trees': 40,
            'depth': 8,
            'cutoff': '2025-12-31',
            'feature_version': 'v1',
            'choice': winner,
            'sklearn': sklearn.__version__,
            'source': 'synthetic daily counts',
            'train_end': str(dates[269].date()),
            'validation_end': str(dates[314].date()),
        }
    )
    for part, frame in [('validation', validation), ('test', test)]:
        scores = {part + '_' + m: float(frame[m].mean()) for m in metrics}
        for h, g in frame.groupby('horizon'):
            for m in metrics:
                scores[f'{part}_{m}_h{int(h)}'] = float(g[m].mean())
        mlflow.log_metrics(scores)
    mlflow.log_dict(test.groupby('site')[metrics].mean().to_dict(), 'site_mae.json')
    mlflow.log_dict(forecast.to_dict('records'), 'predictions.json')
record = mlflow.get_run(trial.info.run_id)
assert record.info.status == 'FINISHED' and len(record.data.metrics) >= 32
print('CareOps MLflow', record.info.run_id, len(record.data.metrics), 'metrics read back')

# COMMAND ----------


# 06 | Scratch SQL views only. Independent known-answer fixtures, no permanent reporting tables.
def view(name, query):
    sql('CREATE OR REPLACE TEMP VIEW co360_' + name + ' AS ' + query)


for entity in ['hospital', 'patient', 'doctor', 'insurer', 'item']:
    view('dim_' + entity, f"SELECT 'H01' site, '{entity}-01' business_key, 1 sk")
view('dim_date', "SELECT explode(sequence(date'2026-01-01',date'2026-03-01')) day")
view(
    'dim_department',
    """SELECT * FROM VALUES ('H01',1,10,date'2026-01-01',date'2026-02-01'),
 ('H01',1,11,date'2026-02-01',CAST(NULL AS DATE)) AS d(site,dept,sk,starts,ends)""",
)
view(
    'fact_encounters',
    """SELECT e.*,d.sk FROM VALUES ('H01',1,1,date'2026-01-31',48),('H01',2,1,date'2026-02-01',24)
 AS e(site,stay,dept,day,hours) JOIN co360_dim_department d ON e.site=d.site AND e.dept=d.dept AND e.day>=d.starts AND (e.day<d.ends OR d.ends IS NULL)""",
)
view('fact_invoice_lines', "SELECT 'H01' site,1 invoice,id line,50000 paise FROM range(2)")
view(
    'fact_payments',
    "SELECT 'H01' site,1 invoice,id payment,IF(id=0,90000,-10000) paise FROM range(2)",
)
view(
    'fact_claims',
    "SELECT 'H01' site,id claim,CASE WHEN id<2 THEN 'rejected' WHEN id<10 THEN 'accepted' ELSE 'pending' END decision FROM range(11)",
)
view('fact_lab_tests', "SELECT 'H01' site,id test,id hours FROM range(1,6)")
view(
    'fact_inventory',
    "SELECT 'H01' site,1 item,1 location,id movement,date_add(date'2026-01-01',int(id*3)) day,IF(id=0,-1,1) qty FROM range(2)",
)
view('fact_bed_occupancy', "SELECT 'H01' site,id bed,id<=9 occupied FROM range(1,11)")
view(
    'inventory_days',
    """SELECT d.day,1+sum(coalesce(qty,0)) OVER(ORDER BY d.day) balance
 FROM co360_dim_date d LEFT JOIN co360_fact_inventory i ON i.day=d.day""",
)
summary = sql("""WITH billed AS (SELECT site,invoice,sum(paise) bill FROM co360_fact_invoice_lines GROUP BY site,invoice),
paid AS (SELECT site,invoice,sum(paise) net FROM co360_fact_payments GROUP BY site,invoice)
SELECT (SELECT avg(int(occupied)) FROM co360_fact_bed_occupancy) occupancy,
(SELECT avg(hours)/24 FROM co360_fact_encounters) stay_days,
(SELECT try_divide(sum(net),sum(bill)) FROM billed JOIN paid USING(site,invoice)) collection,
(SELECT try_divide(count_if(decision='rejected'),count_if(decision!='pending')) FROM co360_fact_claims) rejection,
(SELECT percentile(hours,0.5) FROM co360_fact_lab_tests) median_hours,
(SELECT percentile(hours,0.9) FROM co360_fact_lab_tests) p90_hours,
(SELECT avg(int(balance=0)) FROM co360_inventory_days) stockout""").first()
assert np.allclose(list(map(float, summary)), kpi)
assert [r.sk for r in sql('SELECT sk FROM co360_fact_encounters ORDER BY stay').collect()] == [
    10,
    11,
]
print('CareOps SQL verified', summary)

# COMMAND ----------

# MAGIC %md
# MAGIC ## CareOps 360 | Interview walkthrough
# MAGIC 1. Show one admission, a transfer, a discharge and the same discharge replayed. These are in-memory events.
# MAGIC 2. Compare the six reconciliation cases and the interrupted release with the durable daily-count exercise in release_checks.py.
# MAGIC 3. Explain the validation choice, weekly baseline and held-out forecast error. Show the two Delta writes and MLflow metric readback.
# MAGIC 4. Show the static H01 plot and temporary SQL fixtures. The simulated routes and policy examples are not deployed services.
# MAGIC 5. See docs/cloud-audit.md for all 26 requirements and docs/runtime-preflight.md for the remaining local work.
