"""Aggregate each checked synthetic source. Keep facility scenarios separate."""

from datetime import datetime

from pipeline.network import DAY, demand


def insights(site, day, feeds, metric):
    finance = feeds["json"]
    bills = sum(r["paise"] for r in finance if r["kind"] == "invoice")
    receipts = sum(r["paise"] for r in finance if r["kind"] == "payment")
    claims = [r for r in finance if r["kind"] == "claim"]
    hours = [
        (datetime.fromisoformat(r["changed"]) - datetime.fromisoformat(r["time"])).total_seconds()
        / 3600
        for r in feeds["csv"]
        if r["kind"] == "lab"
    ]
    stock = 2 + sum(r["qty"] for r in feeds["rest"])
    occupied = round(metric["occupancy"] * 10)
    phase = int(site[1:])
    # Stable calendar cycles for the demo equipment register. No real maintenance tickets.
    assets = []
    for i, name in enumerate(["Backup generator", "Lift", "Air handling unit"]):
        interval = [30, 45, 60][i]
        anchor = day.toordinal() - (phase * 7 + i * 11)
        remaining = interval - 1 - anchor % interval
        due = day + remaining * DAY
        assets.append({"name": name, "id": f"{site}-A{i + 1}", "due": str(due), "days": remaining})
    return {
        "occupied": occupied,
        "free": 10 - occupied,
        "discharges": metric["admissions"] - occupied,
        "billed": bills / 100,
        "paid": receipts / 100,
        "claims": len(claims),
        "rejected": sum(r["decision"] == "rejected" for r in claims),
        "tests": len(hours),
        "over_four": sum(h > 4 for h in hours),
        "units": stock,
        "used": 2 - stock,
        "assets": assets,
        "history": [
            {"day": str(day - i * DAY), "count": demand(site, day - i * DAY)}
            for i in reversed(range(14))
        ],
    }
