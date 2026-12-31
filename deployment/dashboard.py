"""Private Lakeview dashboard, backed by committed H01 snapshots."""

import json
import re
import time

from databricks.sdk.service.dashboards import Dashboard

from deployment.client import HOME, client, load, store


def config(w):
    if (HOME / "workspace.bin").exists():
        return load("workspace.bin")
    (job,) = [x for x in w.jobs.list() if x.settings.name.startswith("CareOps360 H01 ")]
    (task,) = w.jobs.get(job.job_id).settings.tasks
    schema = task.notebook_task.base_parameters["schema"]
    if not re.fullmatch(r"careops_run_[a-f0-9]{12}", schema):
        raise ValueError("Unexpected workspace namespace")
    (warehouse,) = [q for q in w.warehouses.list() if q.enable_serverless_compute]
    cfg = {"schema": schema, "warehouse": warehouse.id}
    store("workspace.bin", cfg)
    return cfg


def sql(w, cfg, text):
    service = w.statement_execution
    result = service.execute_statement(
        warehouse_id=cfg["warehouse"], statement=text, wait_timeout="30s"
    )
    for _ in range(100):
        if result.status.state.value == "SUCCEEDED":
            return result.result.data_array if result.result else None
        if result.status.state.value not in ("PENDING", "RUNNING"):
            raise RuntimeError(
                "SQL failed "
                + str(result.status.error.error_code)
                + result.status.error.message.replace(cfg["schema"], "[schema]")[:190]
            )
        time.sleep(3)
        result = service.get_statement(result.statement_id)
    raise TimeoutError("SQL time limit")


def definition(ns):
    fields = [
        ("occupancy", "Bed occupancy (%)", 100),
        ("collection", "Collections (%)", 100),
        ("rejection", "Claim rejection (%)", 100),
        ("median_hours", "Median lab hours", 1),
        ("p90_hours", "P90 lab hours", 1),
        ("stock_out", "Stock-out days (%)", 100),
    ]
    cols = [
        f"round(get_json_object(body,'$.{key}')::double*{factor},2) AS {key}"
        for key, title, factor in fields
    ]
    query = (
        "SELECT business_day, "
        + ", ".join(cols)
        + f" FROM {ns}.daily_metrics WHERE site='H01' ORDER BY business_day DESC LIMIT 1"
    )
    layout = []
    for i, (key, title, _) in enumerate(fields):
        name = "latest_" + key
        widget = {
            "name": name,
            "queries": [
                {
                    "name": "main_query",
                    "query": {
                        "datasetName": "metrics",
                        "fields": [{"name": key, "expression": f"MAX(`{key}`)"}],
                        "disaggregated": False,
                    },
                }
            ],
            "spec": {
                "version": 2,
                "widgetType": "counter",
                "frame": {"title": title, "showTitle": True},
                "encodings": {"value": {"fieldName": key, "displayName": title}},
            },
        }
        layout.append(
            {
                "widget": widget,
                "position": {"x": i % 3 * 2, "y": i // 3 * 3, "width": 2, "height": 3},
            }
        )
    return {
        "datasets": [
            {"name": "metrics", "displayName": "H01 daily measures", "queryLines": [query]}
        ],
        "pages": [
            {
                "name": "operations",
                "displayName": "Hospital H01 · Latest daily release",
                "layout": layout,
                "pageType": "PAGE_TYPE_CANVAS",
            }
        ],
    }


def main():
    w = client()
    cfg = config(w)
    ns = "workspace." + cfg["schema"]
    sql(
        w,
        cfg,
        f"CREATE TABLE IF NOT EXISTS {ns}.daily_metrics(site STRING,business_day DATE,body STRING,digest STRING,received TIMESTAMP) USING DELTA",
    )
    sql(
        w,
        cfg,
        f"""MERGE INTO {ns}.daily_metrics d USING
    (SELECT 'H01' AS site, DATE '2026-04-06' AS business_day,body,sha2(body,256) AS digest FROM {ns}.published WHERE entity='metrics') s
    ON d.site=s.site AND d.business_day=s.business_day WHEN NOT MATCHED THEN INSERT (site,business_day,body,digest,received) VALUES(s.site,s.business_day,s.body,s.digest,current_timestamp())""",
    )
    doc = definition(ns)
    rows = sql(w, cfg, doc["datasets"][0]["queryLines"][0])
    print("Dataset verified", rows[-1])
    draft = Dashboard(
        display_name="CareOps360 - H01 daily operations",
        serialized_dashboard=json.dumps(doc),
        warehouse_id=cfg["warehouse"],
    )
    if "dashboard" not in cfg:
        created = w.lakeview.create(dashboard=draft)
        cfg["dashboard"] = created.dashboard_id
        store("workspace.bin", cfg)
    else:
        w.lakeview.update(dashboard_id=cfg["dashboard"], dashboard=draft)
    w.lakeview.publish(
        dashboard_id=cfg["dashboard"], warehouse_id=cfg["warehouse"], embed_credentials=False
    )
    saved = w.lakeview.get(cfg["dashboard"])
    assert len(json.loads(saved.serialized_dashboard)["pages"][0]["layout"]) == 6
    print("Dashboard", w.config.host + "/dashboardsv3/" + cfg["dashboard"] + "/published")


if __name__ == "__main__":
    main()
