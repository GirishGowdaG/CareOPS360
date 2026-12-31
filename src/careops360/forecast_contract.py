from datetime import date, timedelta
from math import isfinite
from collections.abc import Iterable


def validate_scores(rows: Iterable[tuple[str, date, float]], cutoff: date) -> None:
    expected = {(f'H{i:02}', cutoff + timedelta(days=h))
                for i in range(1, 11) for h in range(1, 8)}
    for site, day, prediction in rows:
        if (site, day) not in expected or not isfinite(prediction) or prediction < 0:
            raise ValueError('unexpected key, duplicate or invalid score')
        expected.remove((site, day))
    if expected:
        raise ValueError('missing forecast')
