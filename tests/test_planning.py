"""Offline checks for the Step 0 planning inputs. No network or services required."""
import csv
import json
from pathlib import Path
import re
from unittest import TestCase
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]


class PlanningTests(TestCase):
    def test_architecture_versions(self):
        for version, expected in [('0.1', 18), ('0.2', 23)]:
            folder = ROOT / 'docs'
            if version == '0.1':
                folder = folder / 'archive'
            drawio = folder / f'CareOps360_HLD_v{version}.drawio'
            cells = ElementTree.parse(drawio).findall('.//mxCell')
            self.assertEqual(len(cells), len({c.get('id') for c in cells}))
            vertices = {c.get('id') for c in cells if c.get('vertex')}
            edges = [(c.get('source'), c.get('target')) for c in cells if c.get('edge')]
            self.assertEqual(len(edges), expected)
            self.assertTrue(all(a in vertices and b in vertices for a, b in edges))
            mermaid = drawio.with_suffix('.mmd').read_text(encoding='utf-8')
            self.assertCountEqual(edges, re.findall(r'^(?: +)(\w+) -->(?:\|[^|]+\|)? (\w+)$', mermaid, re.M))
            self.assertTrue(drawio.with_suffix('.png').read_bytes().startswith(b'\x89PNG'))

    def test_same_encounter(self):
        event = json.loads((ROOT / 'examples/H01_admission.json').read_text())
        with (ROOT / 'examples/H01_encounters.csv').open() as stream:
            row, = csv.DictReader(stream)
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

    def test_requirements_and_links(self):
        doc = ROOT / 'docs/CareOps360_CO-001_Requirements_v0.2.md'
        text = doc.read_text(encoding='utf-8')
        self.assertEqual(re.findall(r'FR-\d+', text), [f'FR-{i:02}' for i in range(1, 27)])
        for prefix in ['fact_', 'dim_']:
            self.assertEqual(len(set(re.findall(prefix + r'[a-z_]+', text))), 7)
        for path in ROOT.rglob('*.md'):
            if '.git' in path.parts:
                continue
            for link in re.findall(r'\]\(([^)]+)\)', path.read_text(encoding='utf-8')):
                if not link.startswith(('https://', '#')):
                    self.assertTrue((path.parent / link).is_file(), link)
