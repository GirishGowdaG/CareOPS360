# Step 02A | CO-004A | Python foundation v0.4.0

On 2026-12-26 UTC the local command validated one synthetic H01 admission. It converted 10:00 IST to 04:30 UTC on 6 April 2026. A second run used a different UUID and left the source unchanged. This checks the local program from input to summary. There is no persistent ingestion, deduplication across runs or cloud processing.

```text
src/careops360/
  __main__.py            CLI and required input argument
  config/settings.py     Typed configuration and synthetic-only guard
  common/logging.py      JSON diagnostics on stderr
  common/exceptions.py   Safe failure categories
  contracts/admission.py ID, version, calendar and timezone rules
  smoke.py               Read one object, validate and summarize
scripts/                 Windows setup, tests and smoke wrappers
tests/unit/              Configuration, logs, contract and CLI checks
```

Package initializers identify the modules without loading configuration. See [setup](../development/python-setup.md), [version management](../development/dependency-management.md), [configuration and data contract](../development/configuration.md), [logging](../development/logging.md) and [direct commands](../development/testing.md).

| Verification | Windows result |
|---|---|
| Baseline | 10 Python tests and Node passed |
| Environment | Python 3.13.7 isolated, pip check passed, global package names and versions unchanged |
| Clean installation | Second local environment installed from lock and passed the same 20 tests |
| Regression | Impossible days, times and invalid offsets rejected. Higher-version invalid corrections quarantined |
| Unittest and pytest | 20 tests each, including repeated success, file errors, bad input and bad configuration |
| Coverage | 140 of 140 package statements. Enabled subprocess tracing after the first report missed the CLI |
| Quality | Ruff lint and format passed. Strict mypy passed for 10 files |
| Smoke | 1 read, 1 valid, 0 rejected. CSV supplied as JSON returned exit 1 |

Windows is the verified platform. Review the container runtime options in Step 02B before installing any services.
