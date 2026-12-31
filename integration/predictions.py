"""Synthetic historical backfill plus the verified H01 release day."""

import random
from collections import Counter
from datetime import date

from pipeline.forecast import DAY, SITES, features, train, verify_scores
from pipeline.release import freeze, read


def exercise_forecast(root, active):
    cutoff = date(2026, 4, 6)
    origin = cutoff - 35 * DAY
    example = {origin - i * DAY: [(origin - i * DAY, i)] for i in range(28)}
    before = features(example, origin, 1)
    example[origin + DAY] = [(origin + DAY, 999)]
    example[origin].append((origin + DAY, 999))
    assert features(example, origin, 1) == before
    del example[origin - DAY]
    assert features(example, origin, 1) is None
    rng = random.Random(360)
    folder = root / active["digest"]
    current = read(folder / "fact_encounters")
    assert sum(r["encounter_id"] == "ENC-009" for r in current) == 1
    records = []
    days = []
    for site in SITES:
        for i in range(365):
            day = cutoff - i * DAY
            days.append((site, str(day)))
            if i == 0 and site == "H01":
                records.extend(
                    {
                        "site": site,
                        "day": row["day"],
                        "stay": row["encounter_id"],
                        "source": active["digest"],
                    }
                    for row in current
                )
                continue
            count = (
                0
                if i == 305
                else 8 + int(site[1:]) + rng.randrange(6) + (4 if day.weekday() < 5 else 0)
            )
            records.extend(
                {
                    "site": site,
                    "day": str(day),
                    "stay": f"SIM-{day}-{n}",
                    "source": "synthetic-backfill-v1",
                }
                for n in range(count)
            )
    path = folder / "history"
    freeze(path, records)
    totals = Counter((r["site"], r["day"]) for r in read(path))
    assert totals["H01", str(cutoff)] == 10
    calendar = [
        {"site": site, "day": day, "known": day, "count": totals[site, day]} for site, day in days
    ]
    freeze(folder / "daily_counts", calendar)
    source = read(folder / "daily_counts")
    scores = train(root, source, cutoff, active["digest"])
    again = train(root, source, cutoff, active["digest"])
    assert len({row["run_id"] for row in scores + again}) == 1
    assert sum(r["site"] == "H01" for r in again) == 7
    try:
        verify_scores([r for r in scores if r["site"] != "H10"], cutoff)
    except ValueError:
        pass
    else:
        raise AssertionError("missing hospital accepted")
    return scores
