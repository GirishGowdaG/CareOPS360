# CO-001 requirement mapping

[Current requirements](CareOps360_CO-001_Requirements_v0.2.1.md) · [Archived GitHub draft](archive/CareOps360_CO-001_Requirements_v0.2.md)

The left column uses the 26 IDs at Git commit `dbd8c03` (tag `step-00-v0.2`). Version 0.2.1 keeps those IDs stable. The review describes an earlier, independently numbered plan. Its original ID list is unavailable, so mapping those original numbers remains pending.

| Git v0.2 | v0.2.1 | Requirement | Change |
|---|---|---|---|
| FR-01 | FR-01 | Publish encounter events | Retained |
| FR-02 | FR-02 | Store events and release the correct bed | Revised |
| FR-03 | FR-03 | Deduplicate messages | Retained |
| FR-04 | FR-04 | Handle late events | Retained |
| FR-05 | FR-05 | Refresh live availability | Retained |
| FR-06 | FR-06 | Alert on capacity | Retained |
| FR-07 | FR-07 | Extract five input types | Retained |
| FR-08 | FR-08 | Separate extraction and publication progress | Revised |
| FR-09 | FR-09 | Retain source provenance | Retained |
| FR-10 | FR-10 | Validate and quarantine | Retained |
| FR-11 | FR-11 | Reconcile six independent input cases | Revised |
| FR-12 | FR-12 | Retry finite jobs | Retained |
| FR-13 | FR-13 | Publish only after validation | Revised |
| FR-14 | FR-14 | Record inventory movements and derive daily balances | Revised |
| FR-15 | FR-15 | Track historical dimension changes | Retained |
| FR-16 | FR-16 | Measure order-to-completion percentiles and stock-out days | Revised |
| FR-17 | FR-17 | Detect operational exceptions | Retained |
| FR-18 | FR-18 | Track acknowledgements | Retained |
| FR-19 | FR-19 | Prevent forecasting leakage | Retained |
| FR-20 | FR-20 | Use a shared model with a horizon feature | Revised |
| FR-21 | FR-21 | Store seven dated estimates | Retained |
| FR-22 | FR-22 | Index authorised versions | Retained |
| FR-23 | FR-23 | Use consistent embeddings | Retained |
| FR-24 | FR-24 | Authorise twelve proposed routes and retrieval | Revised |
| FR-25 | FR-25 | Cite evidence or abstain | Retained |
| FR-26 | FR-26 | Route numeric questions to data services | Retained |

## Decisions

- Lab turnaround uses median and P90 from order to completion. The numerical example assumes continuous interpolation.
- Inventory is a movement ledger. The rate uses distinct eligible item-location days and a daily closing balance. Confirm the closing-time convention before implementation.
- Use one shared forecast model with lead time as a feature. Track error separately for each horizon.
- The first five API routes in section 8 retain their original paths. The last seven are proposals covering the gaps identified by the review. The original twelve paths need comparison if that source becomes available.
- A durable manifest permits resuming extraction. Only successful publication commits the source cursor. If a release fails, recover the staged range before advancing publication.
