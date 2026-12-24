# CareOps 360

A learning project for hospital operations and revenue reporting across ten fictional hospitals in India. The first example starts at hospital H01 with synthetic data. The four planned capabilities are live bed occupancy, daily reconciliation, seven-day admission forecasts and answers grounded in approved policy documents.

## Project history

Use the [commit timeline](https://github.com/GirishGowdaG/CareOPS360/commits/main/) to see what changed, who recorded it and when. Open a commit to inspect the changed lines. [Milestones](https://github.com/GirishGowdaG/CareOPS360/tags) identify the version saved after each completed step.

See [Working with Git](docs/git-history.md) for commands to compare versions, inspect a past snapshot and recover a file.

## Step 0 | Planning draft v0.2

The project is in planning. The examples use synthetic data. The diagrams and planning files were reconstructed from the two project briefs. They may differ in wording or layout from earlier downloads.

![Live, batch, forecasting and policy data flows](docs/CareOps360_HLD_v0.2.png)

| Start here | What you can inspect |
|---|---|
| [Changelog](CHANGELOG.md) | Dates, completed work, checks and pending decisions |
| [Step 0 guide](pdf/CareOps360_Step_0_v0.2.pdf) | Ten pages covering the design, worked examples, roadmap and environment checks |
| [CO-001 requirements](docs/CareOps360_CO-001_Requirements_v0.2.md) | 26 proposed acceptance tests, warehouse grains and KPI definitions |
| [Draw.io diagram](docs/CareOps360_HLD_v0.2.drawio) and [Mermaid](docs/CareOps360_HLD_v0.2.mmd) | Editable architecture and version-controlled diagram source |
| [Initial v0.1 design](docs/archive/CareOps360_HLD_v0.1.png) | Earlier batch design for comparison |
| [CO-003 readiness](checks/CO-003_readiness.md) | Next step, pending on the actual PC and Databricks workspace |

## Try one admission

Download [the offline H01 simulation](CareOps360_H01_demo.html) and open it in a browser. Select **Admit patient**, **Replay event**, then **Load daily file**. Expect nine of ten occupied beds and one confirmed admission. Repeat the file load and discharge the patient. Eight beds are occupied and one admission remains in the daily total. The simulation uses scripted messages and fixed illustrations. No service or trained model is running.

## Verify the planning materials

Run these checks from the repository root using Python 3 and Node.js 18 or later. They use standard libraries only.

```powershell
python -m unittest discover -s tests -v
node tests/demo.cjs
```

These checks cover diagram links, synthetic samples, requirements and simulated behaviour. The actual Kafka, Databricks, ML and retrieval acceptance tests remain pending.
