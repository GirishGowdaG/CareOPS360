"""Offline evidence completeness check. No network or project writes."""

import csv
import datetime
import re
import sys
from pathlib import Path


def check(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    expected = {f'FR-{i:02}' for i in range(1, 27)}
    if len(rows) != 26 or {r.get('ID') for r in rows} != expected:
        raise ValueError('Require FR-01 through FR-26 exactly once.')
    pending = []
    for r in rows:
        reasons = []
        if r.get('Status') != 'PASS':
            reasons.append(r.get('Status') or 'unset')
        for field in [
            'Command',
            'Observed',
            'Evidence',
            'Environment',
            'Reviewer',
            'Expected',
            'NegativeTest',
        ]:
            if (r.get(field) or '').strip().lower() in {
                '',
                'n/a',
                'none',
                'todo',
                'pending',
                'tbd',
                '-',
            }:
                reasons.append(field)
        if not re.fullmatch('[0-9a-fA-F]{40}|[0-9a-fA-F]{64}', r.get('Commit') or ''):
            reasons.append('full tested commit')
        try:
            datetime.date.fromisoformat(r.get('Date', ''))
        except (TypeError, ValueError):
            reasons.append('ISO date')
        if reasons:
            pending.append((r['ID'], reasons))
    return pending


if __name__ == '__main__':
    report = check(Path(sys.argv[1] if len(sys.argv) > 1 else 'acceptance.csv'))
    for key, issues in report:
        print(key, ', '.join(issues))
    print(
        f'{26 - len(report)}/26 records complete. This checks fields only. Inspect actual evidence manually.'
    )
    sys.exit(1 if report else 0)
