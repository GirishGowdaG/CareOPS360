"""Copy only approved aggregate data to the application in one transaction."""

from psycopg.types.json import Jsonb

from pipeline.release import current, read


def publish(db, root, expected, scores):
    pointer = current(root)
    if pointer != expected:
        raise ValueError("superseded source")
    digest = pointer["digest"]
    (metrics,) = read(root / digest / "metrics")
    site = metrics["site"]
    forecasts = sorted([s for s in scores if s["site"] == site], key=lambda r: r["day"])
    if (
        len(forecasts) != 7
        or len({s["day"] for s in forecasts}) != 7
        or any(s["release"] != digest for s in forecasts)
    ):
        raise ValueError("wrong forecast release")
    reports = {
        "dashboard": metrics,
        "claims": {"rejection": metrics["rejection"]},
        "revenue": {"collection": metrics["collection"]},
        "labs": {"median_hours": metrics["median_hours"], "p90_hours": metrics["p90_hours"]},
        "inventory": {"stock_out": metrics["stock_out"]},
        "data-quality": {"batch": pointer["batch"], "sources": 5, "status": "released"},
        "forecasts/admissions": forecasts,
    }
    with db.transaction():
        db.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", ("report:" + site,))
        for name, body in reports.items():
            db.execute(
                "INSERT INTO co.reports VALUES (%s,%s,%s,%s,now()) ON CONFLICT DO NOTHING",
                (site, digest, name, Jsonb(body)),
            )
            if db.execute(
                "SELECT body FROM co.reports WHERE site=%s AND release_id=%s AND section=%s",
                (site, digest, name),
            ).fetchone() != (body,):
                raise ValueError("snapshot mismatch")
        if current(root) != pointer:
            raise ValueError("release changed during import")
    return reports
