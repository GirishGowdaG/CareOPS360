# CareOps 360 change history

Dates use UTC and show when the work was recorded in Git. Earlier designs are reconstructions from the planning briefs. Original creation dates are unknown.

## 2026-12-24 | Step 00 (CO-001) | Planning draft v0.2

**Git tag** - `step-00-v0.2`

- Reconstructed [the Step 0 guide](pdf/CareOps360_Step_0_v0.2.pdf), [26 requirements](docs/CareOps360_CO-001_Requirements_v0.2.md) and the [v0.2 architecture](docs/CareOps360_HLD_v0.2.png) from the expanded brief. These files supersede the initial batch design.
- Added a live Kafka path, a daily reconciliation design, a seven-day forecast plan and an authorised policy assistant to the proposed architecture.
- Included the H01 simulation and synthetic examples. Added Windows and Databricks inspection commands for the next step.
- Verified the diagrams against the Mermaid edges, the sample inputs, the requirement IDs and the offline demo. Reviewed all ten rendered PDF pages. No production or cloud workload was tested.
- Next up is CO-003. Actual capacity, permissions and free workspace feasibility are still open.

## 2026-12-24 | Initial design v0.1

**Git tag** - `design-v0.1`

- Captured local incremental ingestion, the Databricks lakehouse, quarantine, quality checks and reporting in [an editable diagram](docs/archive/CareOps360_HLD_v0.1.drawio).
- Added [the preview](docs/archive/CareOps360_HLD_v0.1.png) and [Mermaid source](docs/archive/CareOps360_HLD_v0.1.mmd) so future designs can be compared with this proposal.
- Checked the diagram structure and preview. This design was never deployed as part of this project.
