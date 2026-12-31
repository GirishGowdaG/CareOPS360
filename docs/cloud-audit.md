# CareOps 360 • Evidence against CO-001 v0.2.1
31 December 2026 | Synthetic data only | Engineering progress, no release tag

C refers to the original cloud simulation, preserved as CareOps360_source_snapshot_20261231. Its saved results were inspected. R refers to the new release notebook above. A passing example is evidence only for that example.

| ID | Assessment | Evidence and remaining acceptance work |
|---|---|---|
| FR-01 | Simulated | C2 applies three event types in Python. Prove Kafka partitioning and distinct IDs. |
| FR-02 | Simulated | C2 replay preserves B10. Persist the event and bed transaction before acknowledging offsets. |
| FR-03 | Partial | C2 compares duplicate payloads. Conflicts need a durable review queue. |
| FR-04 | Partial | C2 logs late arrivals and guards closed stays. Test durable gap recovery and ordering. |
| FR-05 | Missing | C8 renders Matplotlib. No automatic FastAPI to Next.js update. |
| FR-06 | Partial | C2 tests 8 to 9 of 10 and replay. Externalize the 85% threshold and persist crossings. |
| FR-07 | Missing | R1 stages one synthetic daily feed. Need PostgreSQL, CSV, JSON, REST and event-log manifests. |
| FR-08 | Partial | R1 uses content-addressed Volume files and a release cursor. Separate per-source extraction checkpoints remain. |
| FR-09 | Partial | R1 Bronze Delta records source, filename, batch, ingestion time, line, digest and original JSON for one feed. Extend to all five. |
| FR-10 | Partial | R1 rejects bad dates and unknown hospitals before Silver. Add full schema and reference-table controls. |
| FR-11 | Simulated | C3 exercises six cases on tuples. Reconcile independently extracted encounter versions before the durable merge. |
| FR-12 | Partial | R1 stops after Bronze, resumes and checks replay. Add scheduled jobs, failure logs and restart tests across sessions. |
| FR-13 | Partial | R1 verifies unchanged Gold on control failure and rejects invalid rows. Add concurrency and multi-feed control totals. |
| FR-14 | Partial | C10 creates seven temporary facts and seven dimensions. Persist the warehouse and partition stock by site, item and location. |
| FR-15 | Partial | C10 joins the validity boundary to keys 10 and 11. Add change capture, overlap and repeated-load tests. |
| FR-16 | Partial | C4 and C10 agree on fixture ratios, median 3 and P90 4.6 hours. Publish date and site aggregates with zero-denominator tests. |
| FR-17 | Partial | C5 flags payment, low stock and late labs and accepts a normal example. Connect released feeds. |
| FR-18 | Simulated | C5 uses a list and in-memory acknowledgements. Test two real Mailpit deliveries and durable audit history. |
| FR-19 | Partial | C4 tests future mutation at one origin. R2 uses published synthetic counts and checks truncated inputs. Actual encounter aggregation remains. |
| FR-20 | Fully implemented and verified | C4 and C9 use one horizon-aware forest, matched weekly baseline and 32 logged metrics. R2 independently verified all 32. Model packaging remains outside this scoring test. |
| FR-21 | Fully implemented and verified | C7 retains 70 Delta rows after two writes. R2 verified the version and all stored values twice. Establish release lineage for the final encounter feed. |
| FR-22 | Missing | C5 has a hard-coded guide. Need approved version ingestion, chunk metadata and safe reindexing. |
| FR-23 | Missing | No Ollama document or query embeddings and no pgvector retrieval. |
| FR-24 | Simulated | C5 tests local roles and twelve route names. H01 is hard-coded. Test authenticated H01 and H02 allow and deny cases over HTTP. |
| FR-25 | Simulated | C5 returns a fixed citation or declines. Test grounded generation with permitted sources and adversarial requests. |
| FR-26 | Simulated | C5 combines in-memory beds and keyword matching. Connect live counts and policy retrieval independently. |

## Architecture and checks
R1 stages JSONL in a managed Volume. Bronze retains each line. The checked view assigns rejection reasons. Silver holds accepted rows. Gold exposes batches only after a release record exists. This is a single-writer exercise. A returned interruption tests a checkpoint boundary, not a process crash. Expected totals come from the generator.

R1 passed for 1,810 rows and 31,643 admissions followed by 1,840 rows and 32,507 admissions. Two invalid examples were quarantined. Re-run R1 then R2 on Free Edition. Verify two release records, 3,650 Gold rows, 64,150 admissions and seven dates per hospital per forecast snapshot. Keep this lab namespace isolated.

C8 shows H01 fixture values and a seven-day plot. The 90% occupancy, 80% collection, 20% rejection, 1.5-day stay and 5% stock-out are independent examples. The chart is static. Avoid claiming network trends or live patient results.

## Interview summary
I tested how a hospital reporting pipeline handles bad input and retries. I also compared a seven-day model with the same weekday last week. I can show real Delta writes and MLflow results. The live ward and policy assistant are simulations. No real patients or production systems were used.

## ML results and limitations
R2 passed 22,330 origin and horizon examples across train, validation and test combined. Target days are disjoint at zero-based indices 28–269, 270–314 and 315–364. Each origin uses observations known by that day. Validation selected the forest. Held-out MAE was 3.3403 versus 4.9078, a 31.9% reduction. MLflow returned 32 matching metrics. Both Delta writes yielded the same 70 scores. This new synthetic series differs from C4, which scored 3.512 versus 4.976. Do not compare the two runs as a model improvement.

## Next execution order
On a suitable personal Windows machine verify Git history and run scripts/check-runtime.ps1, scripts/run-container-smoke.ps1 twice, scripts/run-tests.ps1 and scripts/run-smoke.ps1. Then verify PostgreSQL and pgvector, Kafka and Mailpit before integrating the real feeds, authenticated app, policy model and scheduler. Test restore, latency and access control before release. Keep secrets and raw outputs out of Git.
