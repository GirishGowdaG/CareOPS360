# CareOps 360 online dashboard

Open **careops360-network** under Compute → Apps in the same Databricks workspace. Use the application URL and sign in with the workspace owner's account. The address and account email stay out of this public repository. The first visit can show a Databricks consent screen.

## What the app shows

The [React client](../hosted/dashboard.jsx) opens on the whole network. Choose H01 through H10 to see daily admissions, bed occupancy, lab turnaround, collections, claim rejection, stock-outs and the next seven days of admissions against the previous week. Forecast totals use unrounded daily inputs before display rounding. All hospitals have ten beds in this synthetic exercise.

The [FastAPI server](../hosted/server.py) serves the compiled UI and one read-only endpoint at `/v1/network`. Databricks handles login. The API checks the email supplied by the [Databricks Apps proxy](https://docs.databricks.com/aws/en/dev-tools/databricks-apps/http-headers) against the owner saved during deployment. Never expose this server directly on a public port. Its identity check depends on the trusted proxy. There is no separate password or registration page.

The hosted application contains aggregate synthetic reports only. The original Next.js application, local Kafka stream, alerts and policy assistant remain on the private network. The hosted app has no connection to the PC's database.

## Daily delivery

The existing Windows task runs at 01:00 IST. After the [network worker](desktop-deployment.md) completes, the [publisher](../deployment/online.py) checks the checkpoint, reconciles all ten hospitals against the synthetic inputs and validates the 70 dated predictions. It packages only the permitted fields, an owner setting and the app files in the user's workspace. A snapshot deployment replaces the online view after a successful build. The browser checks for new data every five minutes. The report date shows the last verified day. The app warns when a new release is overdue.

Online publication has its own checkpoint. A failed deployment leaves the network reports intact. Starting the Windows task again retries a missed publication. A matching date, digest and app build skip another deployment. The system publishes the latest completed day after catch-up.

Keep the PC awake, signed in and connected at the scheduled time. [Free Edition limits](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations) include compute quotas and a maximum of 24 hours per app start, update or redeployment. Expect possible downtime. When a new release is ready the publisher starts stopped app compute. For an already published day, use **Start** in Databricks Apps to resume the app manually.

## Reproduce on a configured private PC

First complete the [network deployment](desktop-deployment.md). Use the same private Python environment, with the repository root and src on PYTHONPATH. Node.js 24 and npm are needed only to build the frontend. Run setup once for a new workspace. Skip it on an existing installation.

~~~powershell
npm --prefix hosted ci --ignore-scripts
npm --prefix hosted run build
python -m deployment.online --setup
python -m deployment.online hosted/build/app.js
~~~

After verifying the deployment, upgrade the original network-v1 task once. The installer keeps the old worker for rollback and copies the compiled UI into the private worker directory. A Git push alone does not change this directory.

~~~powershell
.\scripts\upgrade-online.ps1 -Bundle hosted/build/app.js -Install
Start-ScheduledTask -TaskName CareOps360-H01-Local
Get-ScheduledTaskInfo -TaskName CareOps360-H01-Local
~~~

Review daily.log in the private CareOps360 profile directory and the deployment status in Databricks. To roll back only online publishing, restore the network-v1 task action with the --network argument alone. The separate AI/BI dashboard continues reading Delta.
