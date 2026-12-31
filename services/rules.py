"""Evaluate final daily controls, one observation per business date and entity."""

from datetime import date


def observe(db, site, kind, entity, day, reading, boundary):
    """Use absolute settlement difference in paise, elapsed seconds or closing units."""
    if kind not in ("payment mismatch", "late lab", "low stock") or not entity:
        raise ValueError("invalid daily control")
    if type(day) is not date or any(type(x) is not int or x < 0 for x in (reading, boundary)):
        raise ValueError("invalid observation")
    exceptional = reading < boundary if kind == "low stock" else reading > boundary
    key = (site, kind, entity)
    with db.transaction():
        db.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", ("careops:" + site,))
        prior = db.execute(
            """SELECT observed_on,reading,boundary,active_id FROM co.rule_state
        WHERE site=%s AND kind=%s AND entity=%s FOR UPDATE""",
            key,
        ).fetchone()
        if prior and day <= prior[0]:
            if (day, reading, boundary) != prior[:3]:
                raise ValueError("stale or conflicting observation")
            return prior[3]
        current = prior[3] if prior else None
        if exceptional and current is None:
            current = db.execute(
                """INSERT INTO co.alerts(site,kind,incident) VALUES(%s,%s,%s)
              RETURNING id""",
                (site, kind, day.isoformat() + ":" + entity),
            ).fetchone()[0]
        elif not exceptional and current is not None:
            db.execute("UPDATE co.alerts SET resolved=clock_timestamp() WHERE id=%s", (current,))
            current = None
        db.execute(
            """INSERT INTO co.rule_state VALUES(%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT(site,kind,entity) DO UPDATE SET observed_on=excluded.observed_on,
        reading=excluded.reading,boundary=excluded.boundary,active_id=excluded.active_id""",
            (*key, day, reading, boundary, current),
        )
        return current
