# CO-002A | Requirement traceability

The [26-row mapping](CO-001_requirement_mapping_v0.2.1.md) keeps each GitHub ID. The [current contract](CareOps360_CO-001_Requirements_v0.2.1.md) supersedes the route proposals at step-00-v0.2.1. These are design changes before deployment. There are no running endpoints to migrate.

| Tagged proposal under /v1 | Current path under /v1 | Requirement coverage |
|---|---|---|
| hospitals, hospital kpis and admissions | dashboard | FR-14 to FR-16 |
| hospital payments | revenue | FR-13, FR-16 |
| hospitals/{id}/beds | hospitals/{id}/capacity | FR-02, FR-06 |
| hospital claims, inventory and labs | claims, inventory and labs respectively | FR-14 to FR-17 |
| Previously implicit in publication checks | data-quality | FR-13 |
| hospital alerts and alerts/{id}/ack | alerts and alerts/{id}/acknowledge | FR-06, FR-17, FR-18 |
| Previously implicit in live display | live/events | FR-01 to FR-06 |
| hospital forecasts | forecasts/admissions | FR-19 to FR-21 |
| assistant/query | assistant/ask | FR-22 to FR-26 |

FR-24 applies to every route. Enforce hospital and role on the server even when the path omits a hospital ID. Test H01 access and H02 denial separately.
