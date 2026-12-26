from pathlib import Path
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]


class AssessmentTests(TestCase):
    def test_only_approved_inspection_statements(self):
        sql = (ROOT / 'checks/CO-003_databricks.sql').read_text(encoding='utf-8')
        active = ' '.join(line for line in sql.splitlines() if not line.lstrip().startswith('--'))
        self.assertEqual(
            ' '.join(active.split()),
            (
                'SELECT current_catalog() AS active_catalog, '
                'current_schema() AS active_schema, 1 AS sql_ok; '
                'SHOW CATALOGS; SHOW SCHEMAS; SHOW VOLUMES; SHOW TABLES;'
            ),
        )

    def test_port_plan_matches_inventory(self):
        plan = (ROOT / 'docs/environment/port-allocation.md').read_text(encoding='utf-8')
        script = (ROOT / 'checks/CO-003_windows.ps1').read_text(encoding='utf-8')
        ports = [
            row.split('|')[2].strip()
            for row in plan.splitlines()
            if row.startswith('| ') and row.split('|')[2].strip().isdigit()
        ]
        self.assertEqual(len(set(ports)), 7)
        self.assertIn('foreach ($port in ' + ','.join(ports) + ')', script)
