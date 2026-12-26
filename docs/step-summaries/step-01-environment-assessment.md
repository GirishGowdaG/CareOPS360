# Step 01 | CO-003 | Environment assessment

The PC can run the offline checks. Free Edition answered the metadata queries once the query used Unity Catalog. We have enough evidence to plan setup. We still need to measure live software together and prove cloud writes in a later authorised phase.

## Validation results | 2026-12-25 to 2026-12-26 UTC

| Test | Command | Environment | Expected | Actual | Status | Remaining action |
|---|---|---|---|---|---|---|
| Planning and assessment | `python -m unittest discover -s tests -v` | Windows Python | Links, examples, diagrams, requirements, ports and SQL allowlist pass | 10 passed | Pass | Repeat on change |
| H01 | `node tests/demo.cjs` | Windows Node | Correct discharge and deduplication | Replay, bed reuse and six comparisons passed | Pass | Service tests later |
| Script syntax | `[System.Management.Automation.Language.Parser]::ParseFile` | PowerShell 7 | Zero parser errors | Zero errors | Pass | Recheck on change |
| Inventory | `./checks/CO-003_windows.ps1` | Target Windows | Sanitised discovery | Hardware, tools and seven port flags | Pass | Repeat before binding |
| Cloud | [SELECT and four SHOW statements](../../checks/CO-003_databricks.sql) | Free Edition | One context row and four lists | [Five results](../environment/databricks-feasibility.md) after catalog correction | Pass | Verify writes later |
| Scope | `git diff --cached --check` and staged review | Git | Only intended files | No whitespace errors or private outputs | Pass | Verify remote |

[Assessment and next tests](../environment/environment-assessment.md) · [Repeat the checks](../environment/manual-verification-guide.md)
