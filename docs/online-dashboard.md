# CareOps 360 online dashboard

Open **careops360-network** under Compute → Apps in the same Databricks workspace. Use the application URL and sign in with the workspace owner's account. The address and account email stay out of this public repository. The first visit can show a Databricks consent screen.

## What the app shows

The [React client](../hosted/dashboard.jsx) opens on the whole network. Choose H01 through H10 to see daily admissions, bed occupancy, lab turnaround, collections, claim rejection, stock-outs and the next seven days of admissions against the previous week. Forecast totals use stored daily estimates before display rounding. All hospitals have ten beds in this synthetic exercise.

The [FastAPI server](../hosted/server.py) serves the compiled UI and three routes. GET `/v1/access` returns the caller scope, GET `/v1/network` serves owner reports and POST `/v1/ask` answers guide questions. Databricks handles login. The API checks the email supplied by the [Databricks Apps proxy](https://docs.databricks.com/aws/en/dev-tools/databricks-apps/http-headers) against the owner and optional private chat assignments saved during deployment. Never expose this server directly on a public port. Its identity check depends on the trusted proxy. There is no separate password or registration page.

The hosted application contains synthetic aggregates and demo guides. The original Next.js application, local Kafka stream, alerts and policy assistant remain on the private network. The hosted app has no connection to the PC's database.

## Ten views

| View | What to check |
|---|---|
| Overview | Admissions and occupancy across the network, the seven-day comparison and a site selector |
| Patient flow | Admissions, discharges, closing beds and a 14-day history reconstructed by the synthetic generator |
| Labs | Median and P90 turnaround with an illustrative four-hour threshold |
| Finance | Invoices, payments, balances and claim rejection |
| Inventory | Item X at location A, opening balance, use and closing stock |
| Maintenance | Simulated generator, lift and air handling service dates for each site. No work orders or fault reports are connected |
| ML forecast | All 70 admission forecasts and peak day. The shared Random Forest uses a year of synthetic counts |
| Data quality | Verified source counts, cutoff and forecast window |
| Patient chat | Registration, access, billing, visiting, paperwork, insurance and feedback |
| Staff chat | Daily facts, admissions forecasts, equipment calendar and procedures for the selected site |

## Chat boundaries

The owner can preview both chats. Each chat defaults to H01 if no site is selected. Choose a different hospital from the selector. A change of site, audience or reporting day starts a fresh thread. Questions are separate lookups. The six most recent exchanges stay in browser memory until cleared or reloaded.

The [retriever](../hosted/assistant.py) ranks matching keywords within one audience and site. Only the staff index includes daily report excerpts. The [guide](../hosted/guide.json) contains fictional training material. Never use this demo for real medical decisions, records, identifying details or emergencies.

The app sends a canonical topic, matching vocabulary and the retrieved synthetic passage to the Databricks Llama 3.3 endpoint. The model selects supporting text. A generated answer must match the source passage or a complete forecast sentence. Otherwise the app displays the cited source directly, labeled Source excerpt. Model access and quotas can differ between the app and a developer account. Unmatched questions get a refusal. This design does not require an external API key or a patient database.

### Access for demo accounts

By default only the owner has access. The chat selector is an owner preview, not a way to assign privileges. A chat-only test identity needs both app access in Databricks and a matching entry in the private worker configuration. The online publisher reads the optional protected chat-access.bin mapping through deployment.client.load. Each lowercase account email maps to a role (patient or staff) and exactly one site (H01 through H10). No additional accounts are supplied by this project. The publisher checks the mapping and includes its digest in the build identity. Publish again after configuration changes and revoke platform access immediately when retiring an account.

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

After verifying the deployment, upgrade the network-v1 or network-online-v1 task to network-online-v2 once. The installer keeps the old worker for rollback and copies the compiled UI into the private worker directory. A Git push alone does not change this directory.

~~~powershell
.\scripts\upgrade-online.ps1 -Bundle hosted/build/app.js -Install
Start-ScheduledTask -TaskName CareOps360-H01-Local
Get-ScheduledTaskInfo -TaskName CareOps360-H01-Local
~~~

Review daily.log in the private CareOps360 profile directory and the deployment status in Databricks. To roll back only online publishing, restore the network-v1 task action with the --network argument alone. The separate AI/BI dashboard continues reading Delta.
