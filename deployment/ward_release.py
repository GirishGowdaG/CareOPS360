"""Only deploy reconciled aggregate data from tested Gold models."""

from deployment.bootstrap import connect
from deployment.client import client, load
from deployment.dashboard import sql
from deployment.live_export import export
from deployment.transform import build
from deployment.ward_job import ingest
from services.network import SITES, TOPIC


def reports(w, c):
    ns = "workspace." + c["schema"]
    rows = sql(
        w,
        c,
        f"""SELECT site,last_pos,cast(from_utc_timestamp(last_event,'Asia/Kolkata') as string),
    admissions,transfers,discharges,occupied,free,on_shift,stock,due,expected
    FROM {ns}.gold_ward JOIN {ns}.ward_predictions USING(site,last_pos) ORDER BY site""",
    )
    if [r[0] for r in rows] != list(SITES):
        raise ValueError("Missing ward score")
    stop = load("live-cursor.bin")
    with connect("desktop_writer") as db:
        control = db.execute(
            """WITH events AS (
            SELECT pos,convert_from(raw,'UTF8')::jsonb AS x FROM co.deliveries
            WHERE topic=%s AND part=0 AND pos<%s AND outcome='applied'),
            grouped AS (SELECT x->>'hospital_id' AS site,pos,
             ((x->>'occurred_at')::timestamptz AT TIME ZONE 'Asia/Kolkata')::date AS day,
             x->>'event_type' AS kind,c.occupied AS beds FROM events JOIN co.changes c ON c.site=x->>'hospital_id' AND c.event_id=x->>'event_id')
            SELECT DISTINCT ON(site) site,max(pos),count(*) FILTER(WHERE kind='ADMIT'),
              count(*) FILTER(WHERE kind='TRANSFER'),count(*) FILTER(WHERE kind='DISCHARGE'),
              (array_agg(beds ORDER BY pos DESC))[1]
            FROM grouped GROUP BY site,day ORDER BY site,max(pos) DESC""",
            (TOPIC, stop),
        ).fetchall()
    if control != [(r[0], int(r[1]), *map(int, r[3:7])) for r in rows]:
        raise ValueError("Gold differs from PostgreSQL")
    keys = [
        "as_of",
        "admissions",
        "transfers",
        "discharges",
        "occupied",
        "free",
        "on_shift",
        "stock",
        "due",
        "expected",
    ]
    wards = {r[0]: dict(zip(keys, r[2:], strict=True)) for r in rows}
    plan = sql(
        w,
        c,
        f"""SELECT site,method,status,horizon,round(planning_estimate,1),cutoff
        FROM {ns}.gold_outlook ORDER BY site,horizon""",
    )
    day = load("network-checkpoint.bin")["day"]
    if [(r[0], int(r[3])) for r in plan] != [(s, h) for s in SITES for h in range(1, 8)] or any(
        r[5] != day for r in plan
    ):
        raise ValueError("Network forecast cutoff mismatch")
    planning = {
        r[0]: {"method": r[1], "status": r[2], "values": [v[4] for v in plan if v[0] == r[0]]}
        for r in plan
    }
    print("Matched ten PostgreSQL sites, ward forecasts and 70 planning estimates", flush=True)
    return {"wards": wards, "planning": planning}


def refresh():
    from deployment.daily import stack

    stack()
    export()
    w = client()
    c = load("workspace.bin")
    ingest(w, c)
    build(w, c)
    ingest(w, c, forecast=True)
    return reports(w, c)


if __name__ == "__main__":
    from pathlib import Path

    from deployment.online import publish

    publish(Path("hosted/app.js"), refresh())
