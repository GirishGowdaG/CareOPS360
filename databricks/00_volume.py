# Databricks notebook source
import hashlib
import json
import uuid

if "spark" not in globals() or "dbutils" not in globals():
    from databricks.sdk.runtime import dbutils, spark

sql = spark.sql
print('Context', sql('SELECT current_catalog(),current_schema()').first())
ns = 'workspace.careops_dev_' + uuid.uuid4().hex[:10]
assert not spark.catalog.databaseExists(ns)
sql(f'CREATE SCHEMA {ns}')
sql(f'CREATE VOLUME {ns}.landing')
root = '/Volumes/' + ns.replace('.', '/') + '/landing/'
line = json.dumps({'site': 'H01', 'encounter': 'ENC-009', 'bed': 'B09'}) + '\n'
digest = hashlib.sha256(line.encode()).hexdigest()
dbutils.fs.put(root + 'probe.json', line, False)
dbutils.fs.put(root + 'probe.sha256', digest, False)
assert hashlib.sha256(dbutils.fs.head(root + 'probe.json').encode()).hexdigest() == dbutils.fs.head(
    root + 'probe.sha256'
)
assert (
    spark.read.schema('site string,encounter string,bed string')
    .json(root + 'probe.json')
    .first()
    .bed
    == 'B09'
)
sql(f'CREATE TABLE {ns}.probe (stay STRING,v INT,bed STRING) USING DELTA')
checks = []
for version, bed in [(1, 'B09'), (1, 'B09'), (2, 'B10'), (1, 'B09')]:
    sql(f"""MERGE INTO {ns}.probe t USING (SELECT 'H01|ENC-009' stay,{version} v,'{bed}' bed) s ON s.stay=t.stay
    WHEN MATCHED AND s.v>t.v THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *""")
    rows = sql(f'SELECT v,bed FROM {ns}.probe').collect()
    assert len(rows) == 1
    checks.append(tuple(rows[0]))
assert checks == [(1, 'B09'), (1, 'B09'), (2, 'B10'), (2, 'B10')]
assert sql(f'DESCRIBE HISTORY {ns}.probe').first().operation == 'MERGE'
print('VERIFIED', ns, checks)
