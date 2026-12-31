# Data model and lineage

[Mermaid ER diagram](erd.mmd) shows the logical relationships. Hospital and release are part of the reporting scope. The H01 example has one hospital and a single business day per release. Do not combine records from other hospitals using local IDs alone.

| Source | Key and data | Consumer and checks |
|---|---|---|
| PostgreSQL | Increasing integer position, hospital, patient key, deleted flag | Current patient dimension. A deleted patient cannot receive a new stay |
| Kafka log | Topic, partition and offset identify a delivery. Hospital and event ID identify a business message | Original bytes retained. Duplicate copies have no second effect. Conflicts and gaps require review |
| Clinical CSV | Hospital, encounter and positive version, bed, status, admission and change instants | Reconcile against a complete event chain. Require the same state at matching versions |
| Laboratory CSV | Hospital and test ID, ordered and completed timestamps | Reject negative elapsed time. Aggregate underlying durations |
| Finance JSON | Hospital, transaction type, ID, business date, signed integer paise | Allocate settled payments and refunds by invoice. Reject inconsistent sums. Pending claims stay outside decided counts |
| Pharmacy REST | Hospital, movement ID and location, item, signed units and day | Check pagination and total. Deduplicate each leg, balance paired transfers and carry closing units forward |
| Approved guide | Hospital, role, document, revision, section, chunk, model | Verify digest, owner, effective dates, approval and embedding identity before use |

## State and time

ADMIT opens an unused stay at version 1. TRANSFER moves the same stay to a free staffed bed. DISCHARGE removes the assignment and closes the stay. The next version must be contiguous. A closed stay cannot reopen. Admission time remains the original start. Source instants carry offsets. Daily grouping uses Asia/Kolkata. A department version includes its start and excludes its end.

## Report grains

One release contains facts for encounters, invoice lines, payments, claims, laboratory tests, inventory movements and staffed bed observations. The dimensions are patient, doctor, hospital, department, item, insurer and date. Payment allocations and closing stock are separate. The H01 fixture supplies a fixed attending doctor and insurer. Department changes are effective-dated. Opening units come from the fixture configuration.

The raw folder retains the exact source files. Bronze holds canonical record JSON plus source, relative path, digest, batch, ordinal and staging timestamp. The event envelope retains the original Kafka payload in base64. Silver stores confirmed stays. Published reports use only the active release. Unknown denominators return unavailable. Currency calculations use integer paise. Percentages in API responses are fractions.

## Boundaries

The cloud adapter stores multiple entity types as JSON bodies in a shared Gold table per batch. The Linux adapter writes separate Delta tables. The schemas support the controlled examples. Multi-hospital late backfills, automated gap repair and complete change-data capture for every entity need additional work.
