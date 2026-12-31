"""Report calculations use integer paise, hours and India-local dates."""

from collections import defaultdict
from datetime import date, datetime, timedelta
from statistics import median, quantiles


def ratio(a, b):
    return a / b if b else None


def periods(history):
    by_key = defaultdict(dict)
    for row in history:
        starts = by_key[row["site"], row["id"]]
        point = date.fromisoformat(row["start"])
        if starts.setdefault(point, row) != row:
            raise ValueError("conflicting dimension change")
    result = []
    for starts in by_key.values():
        times = sorted(starts)
        for i, point in enumerate(times):
            end = times[i + 1].isoformat() if i + 1 < len(times) else None
            result.append({**starts[point], "end": end, "sk": len(result) + 1})
    return result


def resolve(history, site, key, day):
    matches = [
        r["sk"]
        for r in history
        if r["site"] == site
        and r["id"] == key
        and r["start"] <= day
        and (r["end"] is None or day < r["end"])
    ]
    if len(matches) != 1:
        raise ValueError("ambiguous or missing dimension")
    return matches[0]


def balances(openings, movements, first, last):
    seen = {}
    changes = defaultdict(int)
    current = dict(openings)
    transfers = defaultdict(list)
    for m in movements:
        key = (m["site"], m["item"], m["location"])
        identity = (m["site"], m["location"], m["id"])
        if identity in seen:
            if seen[identity] != m:
                raise ValueError("conflicting movement")
            continue
        seen[identity] = m
        when = date.fromisoformat(m["day"])
        if key not in current or not first <= when <= last or type(m["qty"]) is not int:
            raise ValueError("unknown inventory or date")
        if m.get("transfer"):
            transfers[m["site"], m["item"], m["transfer"]].append((m["location"], m["qty"]))
        changes[key, when] += m["qty"]
    for legs in transfers.values():
        if len(legs) != 2 or legs[0][0] == legs[1][0] or sum(x[1] for x in legs) != 0:
            raise ValueError("unbalanced transfer")
    snapshots = []
    for offset in range((last - first).days + 1):
        day = first + timedelta(days=offset)
        for key, value in current.items():
            if type(value) is not int or value < 0:
                raise ValueError("unknown opening")
            current[key] += changes[key, day]
            if current[key] < 0:
                raise ValueError("negative stock")
            snapshots.append(
                {
                    "site": key[0],
                    "item": key[1],
                    "location": key[2],
                    "day": str(day),
                    "closing": current[key],
                }
            )
    return list(seen.values()), snapshots


def elapsed(start, end):
    a, b = map(datetime.fromisoformat, (start, end))
    if a.tzinfo is None or b.tzinfo is None or b < a:
        raise ValueError("invalid duration")
    return (b - a).total_seconds() / 3600


def kpis(beds, stays, finance, tests, stock):
    invoices = defaultdict(int)
    payments = {}
    allocated = defaultdict(int)
    claims = []
    net = 0
    unique = set()
    for row in finance:
        kind = row["kind"]
        if (kind, row["id"]) in unique or type(row.get("paise", 0)) is not int:
            raise ValueError("duplicate finance key or noninteger amount")
        unique.add((kind, row["id"]))
        if kind == "invoice":
            if row["paise"] < 0:
                raise ValueError("negative invoice")
            if row["eligible"]:
                invoices[row["invoice"]] += row["paise"]
        elif kind == "payment":
            if row["refund"] != (row["paise"] < 0):
                raise ValueError("refund sign")
            payments[row["id"]] = row
        elif kind == "claim":
            if row["decision"] not in ("pending", "approved", "rejected"):
                raise ValueError("claim status")
            if row["decision"] != "pending":
                claims.append(row["decision"])
        elif kind != "allocation":
            raise ValueError("unknown transaction")
    for row in finance:
        if row["kind"] == "allocation":
            payment = payments[row["payment"]]
            if row["paise"] * payment["paise"] < 0 or row["invoice"] not in {
                r["invoice"] for r in finance if r["kind"] == "invoice"
            }:
                raise ValueError("allocation reference or sign")
            allocated[row["payment"]] += row["paise"]
            if payment["settled"] and row["invoice"] in invoices:
                net += row["paise"]
    if any(allocated[k] != p["paise"] for k, p in payments.items() if p["settled"]):
        raise ValueError("allocation mismatch")
    hours = [elapsed(t["ordered"], t["completed"]) for t in tests if t["completed"]]
    completed = [elapsed(s["admitted"], s["changed"]) for s in stays if s["status"] == "DISCHARGED"]
    staffed = [b for b in beds if b["staffed"]]
    return {
        "occupancy": ratio(sum(b["occupied"] for b in staffed), len(staffed)),
        "stay_days": ratio(sum(completed), 24 * len(completed)),
        "collection": ratio(net, sum(invoices.values())),
        "rejection": ratio(claims.count("rejected"), len(claims)),
        "median_hours": median(hours) if hours else None,
        "p90_hours": quantiles(hours, n=10, method="inclusive")[8]
        if len(hours) > 1
        else next(iter(hours), None),
        "stock_out": ratio(sum(s["closing"] == 0 for s in stock), len(stock))
        if all(s.get("closing") is not None for s in stock)
        else None,
    }
