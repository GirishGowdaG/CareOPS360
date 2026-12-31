"""Read-only checks for the active CareOps synthetic lakehouse."""

import json
from datetime import date, timedelta

from deployment.client import client, load
from deployment.dashboard import sql
from deployment.network_dashboard import definition
from pipeline.lake import pack, sample
from pipeline.network import SITES


def verify(w, c, day):
    ns = "workspace." + c["schema"]
    start = day - timedelta(days=364)

    def query(text):
        return sql(w, c, text)

    # The selected range deliberately excludes later releases during replay.
    window = f"cutoff BETWEEN DATE '{start}' AND DATE '{day}'"
    for table, expected in (
        ("bronze_daily", 365),
        ("silver_daily", 3650),
        ("gold_releases", 365),
        ("gold_daily", 3650),
    ):
        result = query(f"SELECT count(*), count(distinct cutoff) FROM {ns}.{table} WHERE {window}")
        print(table, result, flush=True)
        if result != [[str(expected), "365"]]:
            raise ValueError(table)
    rows = query(f"""SELECT site,count(distinct cutoff),sum(admissions) FROM {ns}.gold_daily
        WHERE {window} GROUP BY site ORDER BY site""")
    if [r[0] for r in rows] != list(SITES) or any(int(r[1]) != 365 for r in rows):
        raise ValueError("Gold history")
    print("Admission totals", sum(int(r[2]) for r in rows), flush=True)
    examples = json.loads(pack(day, sample(day))[0][2])
    names = sorted(k for k in examples if k.startswith(("dim_", "fact_")))
    for prefix in ("dim_", "fact_"):
        counts = query(
            " UNION ALL ".join(
                f"SELECT '{name}',count(*) FROM {ns}.{name}"
                for name in names
                if name.startswith(prefix)
            )
        )
        print(prefix, counts, flush=True)
        if len(counts) != 7 or any(int(r[1]) <= 0 for r in counts):
            raise ValueError(prefix)
    scores = query(f"""SELECT site,count(*),count(distinct horizon),count(distinct target)
        FROM {ns}.network_daily WHERE cutoff=DATE '{day}' AND horizon BETWEEN 1 AND 7
        AND target=date_add(cutoff,horizon) AND forecast>=0 AND NOT isnan(forecast)
        GROUP BY site ORDER BY site""")
    if [r[0] for r in scores] != list(SITES) or any(r[1:] != ["7"] * 3 for r in scores):
        raise ValueError("Incomplete forecasts")
    print(
        "Monitoring",
        query(f"""SELECT status,count(*),round(avg(mae),3),round(avg(baseline_mae),3)
        FROM {ns}.forecast_monitor WHERE cutoff=DATE '{day}' GROUP BY status"""),
        flush=True,
    )
    doc = definition(ns)
    result = query("".join(doc["datasets"][0]["queryLines"]))
    if [r[0] for r in result] != list(SITES) or any(None in r for r in result):
        raise ValueError("Incomplete dashboard")
    print(
        "Dashboard",
        result[0][1],
        len(result),
        sum(int(r[-2]) for r in result),
        round(sum(float(r[-1]) for r in result)),
        flush=True,
    )
    return result


if __name__ == "__main__":
    verify(
        client(), load("workspace.bin"), date.fromisoformat(load("network-checkpoint.bin")["day"])
    )
