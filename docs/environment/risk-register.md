# Preliminary risks | CO-003

Likelihood and impact are planning estimates. H, M and L mean high, medium and low. All risks remain open unless indicated.

| ID | Risk | Likelihood | Impact | Mitigation | Verification | Status |
|---|---|---|---|---|---|---|
| R01 | RAM pressure | H | H | Separate streaming and AI | Measure peak RAM and paging | Limited headroom |
| R02 | Disk depletion | L | H | Bound retention and dataset size | Track free GiB per run | Monitor |
| R03 | Docker or WSL unavailable | H | H | Decide native or virtualised setup later | Verify runtime and engine | WSL absent |
| R04 | Port collision | L | M | Loopback alternatives | Recheck before binding | Clear at snapshot |
| R05 | Compute quota | M | H | Finite serial jobs | Inspect usage and failure flags | Open |
| R06 | Restricted uploads | M | H | Small manifest and chunks | Later compare size and checksum | Open |
| R07 | Authentication limits | M | H | Verify supported client login | Later read-only client query | Open |
| R08 | Cloud cannot reach PC | H | H | Local outbound transfer only | Later round trip synthetic file | Open |
| R09 | Kafka restart loses progress | M | H | Persist before offset commit | Restart consumer and compare | Deferred |
| R10 | Duplicate admissions | M | H | Event IDs and stay keys | Replay and count stays | Offline pass only |
| R11 | Schema drift | M | H | Version contracts and quarantine | Change fixture type | Deferred |
| R12 | Failed publication | M | H | Durable manifest and release gate | Fail after Bronze and retry | Deferred |
| R13 | Forecast leakage | M | H | Chronological holdout | Perturb future and compare prior features | Deferred |
| R14 | Unsupported answers | M | H | Require citations and abstention | Ask unsupported policy questions | Deferred |
| R15 | Sensitive data exposure | L | H | Synthetic fixtures, role filters and staged review | Check H02 denial and Git diff | Monitor |
| R16 | Unexpected spend | L | H | Free Edition only, stop at upgrade prompts | Review plan before each run | Monitor |
| R17 | Incompatible dependencies | M | M | Isolate and pin verified versions | Clean install and smoke test later | Deferred |
