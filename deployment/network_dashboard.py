"""Publish the latest complete network day to the existing private dashboard."""

import json

from databricks.sdk.service.dashboards import Dashboard

from deployment.client import HOME, client, store
from deployment.dashboard import config, sql
from pipeline.network import SITES


def table_widget(name, title, fields, y):
    columns = [
        {
            "fieldName": key,
            "title": label,
            "type": "string",
            "displayAs": "string",
            "booleanValues": ["false", "true"],
            "visible": True,
            "order": i,
        }
        for i, (key, label) in enumerate(fields)
    ]
    query = {
        "datasetName": "daily",
        "fields": [{"name": key, "expression": f"\x60{key}\x60"} for key, _ in fields],
        "disaggregated": True,
    }
    return {
        "position": {"x": 0, "y": y, "width": 6, "height": 8},
        "widget": {
            "name": name,
            "queries": [{"name": "main_query", "query": query}],
            "spec": {
                "version": 1,
                "widgetType": "table",
                "encodings": {"columns": columns},
                "frame": {"title": title, "showTitle": True},
                "invisibleColumns": [],
                "itemsPerPage": 25,
                "condensed": True,
                "allowHTMLByDefault": False,
                "paginationSize": "default",
                "withRowNumber": False,
            },
        },
    }


def definition(ns, ward=False):
    measures = [
        ("admissions", "Admissions", 1),
        ("occupancy", "Beds %", 100),
        ("collection", "Collected %", 100),
        ("rejection", "Rejected %", 100),
        ("median_hours", "Lab median h", 1),
        ("p90_hours", "Lab P90 h", 1),
        ("stock_out", "Stock-out %", 100),
    ]
    cols = [
        f"CAST(round(get_json_object(body,'$.{key}')::double*{factor},2) AS STRING) AS {key}"
        for key, _, factor in measures
    ]
    days = [(f"d{i}", f"Day +{i}") for i in range(1, 8)]
    cols += [f"CAST(max(IF(horizon={i},forecast,NULL)) AS STRING) AS d{i}" for i in range(1, 8)]
    monitor = [
        ("n", "Matched forecasts"),
        ("mae", "Model MAE"),
        ("baseline_mae", "Weekly MAE"),
        ("drift_pct", "Demand change %"),
        ("status", "Review"),
    ]
    cols.extend(f"CAST(max(m.{key}) AS STRING) AS {key}" for key, _ in monitor)
    query = f"""WITH latest AS (SELECT max(cutoff) AS dt FROM {ns}.network_daily)
        SELECT p.site, cast(p.cutoff AS STRING) AS as_of, {", ".join(cols)},
        round(10*get_json_object(body,'$.occupancy')::double) AS beds_used,
        100*get_json_object(body,'$.collection')::double AS collection_pct,
        IF(max(m.status) LIKE 'Review%',1,0) AS needs_review,
        get_json_object(body,'$.admissions')::int AS actual,
        sum(forecast) AS week_total
        FROM {ns}.network_daily p JOIN latest ON p.cutoff=dt
        JOIN {ns}.forecast_monitor m ON p.site=m.site AND p.cutoff=m.cutoff
        GROUP BY p.site,p.cutoff,body ORDER BY p.site"""
    layout = []
    for i, (expression, title) in enumerate(
        [
            ("COUNT(\x60site\x60)", "Hospitals"),
            ("SUM(\x60actual\x60)", "Daily admissions"),
            ("ROUND(SUM(\x60week_total\x60),0)", "Next 7 days · admissions"),
            ("SUM(`beds_used`)", "Occupied beds"),
            ("ROUND(AVG(`collection_pct`),1)", "Mean collection %"),
            ("SUM(`needs_review`)", "Sites flagged by monitoring"),
        ]
    ):
        widget = {
            "name": f"kpi{i}",
            "queries": [
                {
                    "name": "main_query",
                    "query": {
                        "datasetName": "daily",
                        "fields": [{"name": "value", "expression": expression}],
                        "disaggregated": False,
                    },
                }
            ],
            "spec": {
                "version": 2,
                "widgetType": "counter",
                "frame": {"title": title, "showTitle": True},
                "encodings": {"value": {"fieldName": "value", "displayName": title}},
            },
        }
        layout.append(
            {
                "widget": widget,
                "position": {"x": (i % 3) * 2, "y": (i // 3) * 3, "width": 2, "height": 3},
            }
        )
    base = [("site", "Hospital"), ("as_of", "As of (IST)")]
    layout.extend(
        [
            table_widget(
                "forecast", "Expected admissions · days after the reporting date", base + days, 6
            ),
            table_widget(
                "operations",
                "Daily hospital performance",
                base + [(k, t) for k, t, _ in measures],
                14,
            ),
            table_widget(
                "monitor",
                "Forecast accuracy and demand change",
                base + monitor,
                22,
            ),
        ]
    )
    extra = []
    if ward:
        fields = [
            ("site", "Site"),
            ("recorded", "Last event IST"),
            ("admissions", "Admitted"),
            ("transfers", "Transfers"),
            ("discharges", "Discharged"),
            ("occupied", "In beds"),
            ("free", "Free"),
            ("on_shift", "On shift"),
            ("stock", "Stock"),
            ("due", "Service due"),
        ]
        widget = table_widget("wards", "PostgreSQL training wards / last event day", fields, 30)
        widget["widget"]["queries"][0]["query"]["datasetName"] = "wards"
        layout.append(widget)
        columns = ", ".join(f"cast({k} as string) as {k}" for k, _ in fields[2:])
        extra = [
            {
                "name": "wards",
                "displayName": "Ward Gold",
                "queryLines": [
                    f"SELECT site,cast(from_utc_timestamp(last_event,'Asia/Kolkata') as string) recorded,{columns} FROM {ns}.gold_ward ORDER BY site"
                ],
            }
        ]
    return {
        "datasets": [
            {
                "name": "daily",
                "displayName": "Daily network",
                "queryLines": query.splitlines(keepends=True),
            }
        ]
        + extra,
        "pages": [
            {
                "name": "network",
                "displayName": "Synthetic hospital network",
                "layout": layout,
                "pageType": "PAGE_TYPE_CANVAS",
            }
        ],
    }


def main():
    w = client()
    cfg = config(w)
    doc = definition("workspace." + cfg["schema"], ward=True)
    if len(sql(w, cfg, doc["datasets"][1]["queryLines"][0])) != 10:
        raise ValueError("Incomplete ward dashboard")
    rows = sql(w, cfg, "".join(doc["datasets"][0]["queryLines"]))
    if [r[0] for r in rows] != list(SITES) or any(None in r for r in rows):
        raise ValueError("dashboard dataset incomplete")
    print(
        "Verified dashboard",
        rows[0][1],
        len(rows),
        sum(int(r[-2]) for r in rows),
        round(sum(float(r[-1]) for r in rows)),
        flush=True,
    )
    key = cfg["dashboard"]
    old = w.lakeview.get(key)
    if not (HOME / "before-monitor.bin").exists():
        store("before-monitor.bin", old.as_dict())
    draft = Dashboard(
        display_name="CareOps360 - Daily operations and forecasts",
        serialized_dashboard=json.dumps(doc),
        warehouse_id=cfg["warehouse"],
        etag=old.etag,
    )
    w.lakeview.update(dashboard_id=key, dashboard=draft)
    w.lakeview.publish(dashboard_id=key, warehouse_id=cfg["warehouse"], embed_credentials=False)
    saved = w.lakeview.get(key)
    assert len(json.loads(saved.serialized_dashboard)["pages"][0]["layout"]) == 10
    print("Published", saved.display_name)


if __name__ == "__main__":
    main()
