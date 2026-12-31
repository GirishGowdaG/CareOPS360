"""Immutable local Delta tables. A conditional single-row update publishes all outputs."""

import hashlib
import json
from base64 import b64decode
from collections import defaultdict
from datetime import date, datetime
from zoneinfo import ZoneInfo

from careops360.batch import Snapshot, reconcile
from careops360.ward import decode
from pipeline.extract import encode, parse, verify
from pipeline.warehouse import balances, elapsed, kpis, periods, resolve


def read(path):
    from deltalake import DeltaTable

    # A short-lived replay worker must finish all reads before interpreter teardown.
    dataset = DeltaTable(str(path)).to_pyarrow_dataset()
    return dataset.to_table(use_threads=False).to_pylist()


def freeze(path, rows):
    import pyarrow as pa
    from deltalake import DeltaTable, write_deltalake

    if not rows:
        raise ValueError("empty table")
    if not DeltaTable.is_deltatable(str(path)):
        table = pa.Table.from_pylist(rows)
        for index, field in enumerate(table.schema):
            if pa.types.is_null(field.type):
                dtype = pa.float64() if path.name == "metrics" else pa.string()
                table = table.set_column(index, field.name, pa.nulls(len(rows), type=dtype))
        try:
            write_deltalake(str(path), table)
        except Exception as exc:
            raise RuntimeError(f"Delta write {path.name}: {type(exc).__name__}") from exc
    if sorted(map(encode, read(path))) != sorted(map(encode, rows)):
        raise ValueError("immutable table differs")


def current(root):
    from deltalake import DeltaTable

    control = root / "control"
    if not DeltaTable.is_deltatable(str(control)):
        freeze(control, [{"batch": 0, "prior": -1, "digest": "", "bounds": "{}"}])
    (pointer,) = read(control)
    return pointer


def promote(root, batch, prior, digest, bounds):
    from deltalake import DeltaTable

    desired = {"batch": batch, "prior": prior, "digest": digest, "bounds": encode(bounds).decode()}
    table = DeltaTable(str(root / "control"))
    table.update(new_values=desired, predicate=f"batch = {int(prior)}")
    if current(root) != desired:
        raise ValueError("lost publication race")
    return desired


def validate(bronze, site="H01"):
    groups = defaultdict(list)
    rejects = []
    for ref in bronze:
        r = parse(ref["raw"])
        try:
            source = ref["source"]
            if source == "events":
                if r["outcome"] not in ("applied", "duplicate"):
                    raise ValueError("unreviewed delivery")
                event = decode(b64decode(r["raw"], validate=True))
                if event.hospital_id != site:
                    raise ValueError("cross-site event")
                groups["events"].append(event)
                continue
            if r["site"] != site:
                raise ValueError("unexpected hospital in site feed")
            if source == "csv":
                if r["kind"] == "stay":
                    stamp = datetime.fromisoformat(r["time"])
                    row = Snapshot(
                        hospital_id=r["site"],
                        encounter_id=r["id"],
                        version=int(r["version"]),
                        status=r["status"],
                        bed=r["bed"] or None,
                        admitted=stamp,
                        changed=datetime.fromisoformat(r["changed"]),
                    )
                    if not row.valid():
                        raise ValueError("stay chronology")
                    groups["stays"].append(row)
                elif r["kind"] == "lab":
                    elapsed(r["time"], r["changed"])
                    groups["labs"].append(
                        {
                            "site": r["site"],
                            "id": r["id"],
                            "ordered": r["time"],
                            "completed": r["changed"],
                        }
                    )
                else:
                    raise ValueError("record type")
            else:
                if source in ("rest", "json"):
                    date.fromisoformat(r["day"])
                groups[source].append(r)
        except (ValueError, KeyError, TypeError) as exc:
            rejects.append({**ref, "reason": str(exc).splitlines()[0][:100]})
    return groups, rejects


def build(groups, day, settings, site="H01"):
    beds = {f"B{i:02}" for i in range(1, 11)}
    outcome = reconcile(groups["events"], groups["stays"], beds)
    if outcome.held:
        raise ValueError("held encounters")
    history = periods(settings["departments"])
    patients = {r["patient"]: r for r in groups["postgres"]}
    stays = []
    occupied = set()
    for stay in outcome.confirmed:
        patient = settings["assignments"][stay.encounter_id]
        if patients[patient]["deleted"]:
            raise ValueError("deleted patient")
        start = stay.admitted.astimezone(IST).date().isoformat()
        stays.append(
            {
                **stay.model_dump(mode="json"),
                "patient": patient,
                "day": start,
                "department_sk": resolve(history, stay.hospital_id, "D01", start),
                "doctor": "DR1",
            }
        )
        if stay.bed:
            if stay.bed in occupied:
                raise ValueError("two stays share a bed")
            occupied.add(stay.bed)
    census = [
        {"site": site, "day": str(day), "bed": bed, "staffed": True, "occupied": bed in occupied}
        for bed in sorted(beds)
    ]
    opening = {(site, r["item"], r["location"]): r["qty"] for r in settings["openings"]}
    moves, stock = balances(opening, groups["rest"], day, day)
    finance = groups["json"]
    labs = groups["labs"]
    if any(r["day"] != str(day) for r in finance) or any(
        datetime.fromisoformat(t["ordered"]).astimezone(IST).date() != day for t in labs
    ):
        raise ValueError("out of reporting window")
    measures = kpis(census, stays, finance, labs, stock)
    tables = {
        "fact_encounters": stays,
        "fact_bed_occupancy": census,
        "fact_lab_tests": labs,
        "fact_inventory": moves,
        "daily_stock": stock,
        "dim_patient": [r for r in patients.values() if not r["deleted"]],
        "dim_department": history,
        "dim_hospital": [{"site": site, "name": f"Synthetic Hospital {site[1:]}"}],
        "dim_doctor": [{"site": site, "id": "DR1"}],
        "dim_insurer": [{"site": site, "id": "INS1"}],
        "dim_item": [{"site": site, "id": item} for item in sorted({r["item"] for r in stock})],
        "dim_date": [{"day": str(day), "weekday": day.weekday()}],
        "metrics": [{"site": site, "day": str(day), **measures}],
    }
    for kind, table in [
        ("invoice", "fact_invoice_lines"),
        ("payment", "fact_payments"),
        ("claim", "fact_claims"),
        ("allocation", "allocations"),
    ]:
        tables[table] = [r for r in finance if r["kind"] == kind]
    return tables


IST = ZoneInfo("Asia/Kolkata")


def release(root, manifest, settings, expected, interrupt=""):
    pointer = current(root)
    entries = parse(manifest.read_bytes())
    batch = entries[0]["batch_id"]
    day = date.fromisoformat(entries[0]["business_date_ist"])
    digest = hashlib.sha256(manifest.read_bytes() + encode(settings)).hexdigest()
    raw = verify(manifest)
    if pointer["batch"] == batch and pointer["digest"] == digest:
        return pointer
    prior = pointer["batch"]
    if batch != prior + 1 or any(
        e["lower_exclusive"]
        != json.loads(pointer["bounds"]).get(
            e["source_id"], -1 if e["source_id"] == "events" else 0
        )
        for e in entries
    ):
        raise ValueError("unexpected predecessor")
    folder = root / digest
    freeze(folder / "bronze", raw)
    if interrupt == "bronze":
        raise InterruptedError("after bronze")
    groups, bad = validate(read(folder / "bronze"))
    if bad:
        freeze(folder / "quarantine", bad)
        raise ValueError("quarantine blocks release")
    tables = build(groups, day, settings)
    freeze(folder / "silver", tables["fact_encounters"])
    if prior:
        previous = {
            (s["hospital_id"], s["encounter_id"]): s
            for s in read(root / pointer["digest"] / "silver")
        }
        for s in tables["fact_encounters"]:
            old = previous.pop((s["hospital_id"], s["encounter_id"]), None)
            if old and (
                old["version"] > s["version"] or (old["version"] == s["version"] and old != s)
            ):
                raise ValueError("target conflict")
        if previous:
            raise ValueError("incomplete replacement snapshot")
    observed = {
        "stays": len(tables["fact_encounters"]),
        "occupied": sum(b["occupied"] for b in tables["fact_bed_occupancy"]),
        "paise": sum(r["paise"] for r in tables["fact_invoice_lines"]),
        "rows": {e["source_id"]: e["row_count"] for e in entries},
    }
    if observed != expected:
        raise ValueError("control mismatch")
    for name, records in tables.items():
        freeze(folder / name, records)
    if interrupt == "before":
        raise InterruptedError("before publish")
    result = promote(
        root, batch, prior, digest, {e["source_id"]: e["upper_inclusive"] for e in entries}
    )
    if interrupt == "after":
        raise InterruptedError("after publish")
    return result
