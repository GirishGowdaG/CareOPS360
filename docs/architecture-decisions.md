# Architecture decisions | CO-002A

1. A delivery and a stay have different lifetimes. Deduplicate by event_id, keep the admission after discharge and reconcile by hospital and encounter. A newer valid source version can correct a stay. Conflicting peers require review.
2. A staged file proves receipt only. Recover from immutable files, resume Bronze and transformation independently and expose Gold only after reconciliation. On failure the prior release and source position remain visible together.
3. Use all monitored days for inventory and order-to-completion percentiles for labs. This keeps quiet days and long waits visible.
4. Share one horizon-aware forest across lead times to simplify model tracking. Compare each horizon to the same weekday last week on untouched dates.
5. The [route changes](requirement-traceability.md) refine the existing FastAPI interface. No component or edge changed in the diagrams. Keep the tagged PDF as a historical snapshot.
