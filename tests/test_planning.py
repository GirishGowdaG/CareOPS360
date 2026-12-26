"""Offline checks for the Step 0 planning inputs. No network or services required."""

import csv
import json
import os
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]


EXCLUDED_DIRS = {
    '.git',
    '.venv',
    '.venv-clean',
    '.mypy_cache',
    '.ruff_cache',
    'htmlcov',
    'venv',
    'node_modules',
    '__pycache__',
    '.pytest_cache',
    'dist',
    'build',
    '.next',
}


def broken_links(root):
    """Skip dependency trees before descending into them, including nested projects."""
    for directory, folders, files in os.walk(root):
        folders[:] = [name for name in folders if name not in EXCLUDED_DIRS]
        for name in files:
            if not name.endswith('.md'):
                continue
            path = Path(directory) / name
            for link in re.findall(r'\]\(([^)]+)\)', path.read_text(encoding='utf-8')):
                target = urlsplit(link)
                if target.scheme in {'http', 'https', 'mailto'} or target.netloc or not target.path:
                    continue
                if not (path.parent / unquote(target.path)).is_file():
                    yield f'Broken link in {path.relative_to(root)}: {link}'


class PlanningTests(TestCase):
    def test_architecture_versions(self):
        for version, expected in [('0.1', 18), ('0.2', 23), ('0.2.1', 23)]:
            folder = ROOT / 'docs'
            if version != '0.2.1':
                folder = folder / 'archive'
            drawio = folder / f'CareOps360_HLD_v{version}.drawio'
            cells = ElementTree.parse(drawio).findall('.//mxCell')
            self.assertEqual(len(cells), len({c.get('id') for c in cells}))
            vertices = {c.get('id') for c in cells if c.get('vertex')}
            edges = [(c.get('source'), c.get('target')) for c in cells if c.get('edge')]
            self.assertEqual(len(edges), expected)
            self.assertTrue(all(a in vertices and b in vertices for a, b in edges))
            mermaid = drawio.with_suffix('.mmd').read_text(encoding='utf-8')
            self.assertCountEqual(
                edges, re.findall(r'^(?: +)(\w+) -->(?:\|[^|]+\|)? (\w+)$', mermaid, re.MULTILINE)
            )
            self.assertTrue(drawio.with_suffix('.png').read_bytes().startswith(b'\x89PNG'))

    def test_same_encounter(self):
        event = json.loads((ROOT / 'examples/H01_admission.json').read_text())
        with (ROOT / 'examples/H01_encounters.csv').open() as stream:
            (row,) = csv.DictReader(stream)
        for key in ['hospital_id', 'encounter_id', 'bed_id', 'source_version']:
            self.assertEqual(str(event[key]), row[key])
        self.assertEqual(event['occurred_at'], row['admitted_at'])

    def test_example_chart(self):
        with (ROOT / 'examples/H01_forecast_example.csv').open() as stream:
            data = list(csv.DictReader(stream))
        self.assertEqual(len(data), 14)
        self.assertEqual(len({row['date'] for row in data}), 14)
        values = [int(row['admissions']) for row in data]
        demo = (ROOT / 'CareOps360_H01_demo.html').read_text(encoding='utf-8')
        self.assertIn(json.dumps(values, separators=(',', ':')), demo)

    def test_requirements(self):
        doc = ROOT / 'docs/CareOps360_CO-001_Requirements_v0.2.1.md'
        text = doc.read_text(encoding='utf-8')
        self.assertEqual(re.findall(r'FR-\d+', text), [f'FR-{i:02}' for i in range(1, 27)])
        for prefix in ['fact_', 'dim_']:
            self.assertEqual(len(set(re.findall(prefix + r'[a-z_]+', text))), 7)

    def test_version_mapping_and_api_coverage(self):
        docs = ROOT / 'docs'
        old = (docs / 'archive/CareOps360_CO-001_Requirements_v0.2.md').read_text(encoding='utf-8')
        current = (docs / 'CareOps360_CO-001_Requirements_v0.2.1.md').read_text(encoding='utf-8')
        mapping = (docs / 'CO-001_requirement_mapping_v0.2.1.md').read_text(encoding='utf-8')
        pairs = re.findall(r'^\| (FR-\d+) \| (FR-\d+) \|', mapping, re.MULTILINE)
        self.assertEqual(
            pairs, list(zip(re.findall(r'FR-\d+', old), re.findall(r'FR-\d+', current)))
        )
        self.assertEqual(len(pairs), 26)
        route_pattern = r'^\| ((?:GET|POST) /v1/[^ ]+) \|'
        routes = re.findall(route_pattern, current, re.MULTILINE)
        self.assertEqual(len(routes), 12)
        self.assertEqual(len(set(routes)), 12)
        self.assertCountEqual(
            routes,
            [
                'GET /v1/' + path
                for path in (
                    'dashboard',
                    'revenue',
                    'hospitals/{id}/capacity',
                    'claims',
                    'inventory',
                    'labs',
                    'data-quality',
                    'alerts',
                    'live/events',
                    'forecasts/admissions',
                )
            ]
            + ['POST /v1/alerts/{id}/acknowledge', 'POST /v1/assistant/ask'],
        )

    def test_corrected_business_definitions(self):
        doc = ROOT / 'docs/CareOps360_CO-001_Requirements_v0.2.1.md'
        text = doc.read_text(encoding='utf-8').lower()
        for phrase in (
            'median and p90 of order-to-completion time',
            'one signed item-location movement',
            'daily inventory snapshots',
            'zero-stock item-location days / eligible item-location days',
            'one shared scikit-learn random forest',
            'horizon as a feature',
            'extraction checkpoint',
            'publication checkpoint',
        ):
            self.assertIn(phrase, text)

    def test_project_links(self):
        self.assertEqual(list(broken_links(ROOT)), [])

    def test_dependency_trees_and_fragments(self):
        with TemporaryDirectory() as workdir:
            root = Path(workdir)
            for folder in EXCLUDED_DIRS:
                dependency = root / 'frontend' / folder / 'example'
                dependency.mkdir(parents=True)
                (dependency / 'vendor.md').write_text('[broken](missing.md)', encoding='utf-8')
            (root / 'our guide.md').touch()
            doc = root / 'README.md'
            links = (
                '[local](our%20guide.md#section) [self](#section) '
                '[site](https://example.org) [other](http://example.org) '
                '[email](mailto:test@example.org)'
            )
            doc.write_text(links, encoding='utf-8')
            self.assertEqual(list(broken_links(root)), [])
            doc.write_text(links + ' [bad](missing.md#title)', encoding='utf-8')
            self.assertEqual(
                list(broken_links(root)), ['Broken link in README.md: missing.md#title']
            )
