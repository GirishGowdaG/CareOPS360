# Configuration and the admission contract

Settings load when the smoke command starts. Explicit constructor arguments override process variables, which override the optional working-directory .env and then defaults. The scripts set the working directory to the repository root. [Safe examples](../../.env.example) show all defaults. Do not store private values in that tracked file.

| Variable | Default | Rule |
|---|---|---|
| APP_NAME | careops360 | Lowercase application label used in logs |
| APP_ENV | development | development, local or test |
| LOG_LEVEL | INFO | DEBUG, INFO, WARNING, ERROR or CRITICAL |
| DEFAULT_HOSPITAL_ID | H01 | H01 through H10. Input still requires an explicit site |
| REPORTING_TIMEZONE | Asia/Kolkata | Valid zoneinfo name for the reporting calendar |
| SYNTHETIC_DATA_ONLY | true | Disabling this fails configuration |

A data contract defines acceptable fields, types and relationships before processing. The initial contract follows the [fixture](../../examples/H01_admission.json). EV-H01-009-01 identifies one message. ENC-009 identifies the stay. The hospital and three-digit encounter segment must agree. The final two digits distinguish events. Bed codes use B plus two digits. Only ADMIT and a strictly positive integer source version are accepted. Missing, null, extra and wrongly typed fields fail. This exercise assumes synthetic inputs. The flag cannot detect real-world data, so use approved examples only.

Use four-digit calendar years 0001–9999, whole seconds and Z or a signed HH:MM offset below 24 hours. Reject invalid dates, leap seconds and missing offsets. February 30 must never roll into March. The demo quarantines the affected key before choosing any correction. Python stores the instant in UTC, then converts it to the configured zone before taking the date. At 18:30 UTC on February 29, 2028, India is already at midnight on March 1.
