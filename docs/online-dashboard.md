# CareOps 360 online dashboard

Open **careops360-network** under Compute → Apps in the same Databricks workspace. Use the application URL and sign in with the workspace owner's account. The address and account email stay out of this public repository. The first visit can show a Databricks consent screen.

## Three shared demo accounts

After Databricks sign-in select a role and enter its separate demo password. On the provisioning Windows PC, open [Show-demo-logins.cmd](../scripts/Show-demo-logins.cmd) to view one password at a time. Never share your Databricks credentials. These accounts are for a supervised demonstration under the existing workspace identity. They do not grant external workspace access or provide individual audit trails.

| Login | Hospital access | Chat |
|---|---|---|
| Admin | All ten together or individually, including finance and data quality | Both assistants |
| Hospital staff | My duty and operational reports for all ten, excluding finance and data quality | Staff assistant without financial reports |
| Patient | Select one of ten fictional care files, no internal reports | Patient guide only |

The Windows publisher keeps credentials in a user-protected file and sends only salted password verifiers to the private workspace. The FastAPI server checks the Databricks identity, limits login attempts and validates a 30-minute role session on each request. Sessions live in memory and expire on restart. Reloading clears the browser token. Sign out before switching roles.

## Admin dashboard

Sign in as **Admin** to see the ten hospitals together. Choose H01 through H10 to narrow the reports. Select **All 10 hospitals** to compare sites again. The existing operations reports, forecasts, finance, data checks and both assistants remain available.

Choose a section, then use **Report** to switch between related details. The hospital filter stays in place.

| Section | What to check |
|---|---|
| Summary | Compare all sites on one screen. Select a card to explore beds, staffing, collections or estimated costs. |
| Workforce | Review attendance, handovers and completed tasks or switch to the seven-day duty roster. |
| Capacity | Compare admissions, discharges, free beds, forecasts and length of stay. Expand the bed assignments only when needed. |
| Finance | Compare collections with estimated costs or review invoices and insurance claims. |
| Operations | Review alerts first. The report menu also includes lab delays, stock, maintenance, release checks and assistant previews. Choose a hospital to use an assistant. |

To demonstrate attendance, sign in as staff, clock in and complete a task. Sign out, sign in as admin and select **Workforce**. If already signed in elsewhere, use Refresh or wait for the five-minute refresh. No report means the simulation has no update for that slot. It does not mean the coordinator was absent.

Only the staff demo can post a shift summary. The app keeps one status and completed task count per hospital, shift and coordinator in server memory until restart or redeployment. The most recent update wins across shared logins. Scheduled IST times illustrate attendance. The dashboard does not track real time sheets or payroll.

There is no expense ledger in this release. The [admin view](../hosted/admin.jsx) estimates daily expenses using INR 1,200 per scheduled shift per person, 80 per laboratory test, 350 per occupied bed and 150 per stock unit used. The remaining amount is collections less these four estimates. Other overhead is excluded. Do not use these figures as audited profit.

## Hospital staff portal

Sign in as **Hospital staff**. In **My duty**, select H01 through H10, then choose a shift and one of its two fictional ward coordinators. The reporting date sets the day for the whole exercise. Times use IST.

| View | What to try |
|---|---|
| My duty | Clock in and review your next duty, open work, free beds and lab delays. |
| Duty roster | Check the next seven days, rest days, total scheduled hours and your shift partner. |
| Attendance | Compare seven past days of sample hours and late arrivals with the selected shift. Clock actions use scheduled times. |
| Assigned patients | Review case codes and beds. Mark a case task done or undo it. The daily list updates too. |
| Daily tasks | Filter open and completed items. Tasks include a briefing, case paperwork, stock or lab review and the ward summary. |
| Handover | Review outstanding work, confirm handover and clock out. You can reopen the checklist before clocking out. |

To see an incoming handover, confirm a morning handover and switch to the evening shift at the same site, keeping coordinator A or B selected. The **Handover** view shows the previous coordinator's open items separately from the new list. The same applies from evening to night. No messages are sent. The exercise ends after the night shift.

**Hospital operations** opens reports and seven-day forecasts. **Staff chat** opens the existing assistant. Select **My duty** to return. The shared staff login has no access to finance or the patient portal.

The [schedule and assignment model](../hosted/duty.js) rotates four teams through pairs of morning, evening, night and rest days. Shifts start at 06:00, 14:00 and 22:00. A (+1) indicates the next calendar day. The simulation splits each hospital's closing census across two coordinators on each shift. These illustrative cases are independent of the patient portal. No employee records, individual patients or actual time sheets are loaded.

Detailed checklists are kept in browser memory for the current login, separately by reporting day, hospital, shift and coordinator. Switching views and same-day refreshes preserve progress. Signing out, reloading the page or receiving a new reporting day clears it. Run `npm --prefix hosted test` to check 66 admin views, 360 staff views and 60 shift workflows alongside the patient tests.

## Patient portal

Select Patient and a hospital to open **My care**. The four overview cards link to the next visit, file progress, available documents and bill balance. Treatment history lists completed visits. Expand a report or prescription to see its date, reference and status. Help desk opens the existing administrative chatbot.

Every file is a fictional browser-generated example based on the hospital code and reporting day. The four-week scenario resets on a new episode. No real treatment, prescriptions, bookings or charges are stored. The patient API returns the release date and hospital codes only. There is no patient identity matching. Never load real records into this shared account.

Run `npm --prefix hosted test` after installing frontend dependencies to check all eight patient tabs for ten sites plus billing and date consistency.

## What the app shows

For Admin, the [React client](../hosted/dashboard.jsx) opens on the whole network. Choose H01 through H10 to see daily admissions, bed occupancy, lab turnaround, collections, claim rejection, stock-outs and the next seven days of admissions against the previous week. Forecast totals use stored daily estimates before display rounding. All hospitals have ten beds in this synthetic exercise.

The [FastAPI server](../hosted/server.py) checks the email supplied by the [Databricks Apps proxy](https://docs.databricks.com/aws/en/dev-tools/databricks-apps/http-headers). Never expose this server directly on a public port. Its identity check depends on the trusted proxy.

The hosted application contains synthetic aggregates and demo guides. The original Next.js application, local Kafka stream, alerts and policy assistant remain on the private network. The hosted app has no connection to the PC's database.

## Ten operations and chat views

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

Type a question in your own words or use a suggestion. The [assistant](../hosted/assistant.py) sends the current question and previous question to the Databricks model with role-filtered synthetic evidence. The model selects up to three relevant passages. The server displays those passages and citations. Forecast day numbers also have a direct date lookup. If inference fails, keyword matching uses the same permitted sources.

The last six exchanges stay in browser memory while the chat is open. Switching site or view clears them. The [guide](../hosted/guide.json) is fictional. Do not enter personal details or use the app for medical decisions, real records, emergencies or booking actions.

## Daily delivery

The existing Windows task runs at 01:00 IST. After the [network worker](desktop-deployment.md) completes, the [publisher](../deployment/online.py) checks the checkpoint, reconciles all ten hospitals against the synthetic inputs and validates the 70 dated predictions. It packages only the permitted fields, an owner setting and the app files in the user's workspace. A snapshot deployment replaces the online view after a successful build. The browser checks for new data every five minutes. The report date shows the last verified day. The app warns when a new release is overdue.

Online publication has its own checkpoint. A failed deployment leaves the network reports intact. Starting the Windows task again retries a missed publication. A matching date, digest and app build skip another deployment. The system publishes the latest completed day after catch-up.

Keep the PC awake, signed in and connected at the scheduled time. [Free Edition limits](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations) include compute quotas and a maximum of 24 hours per app start, update or redeployment. Expect possible downtime. When a new release is ready the publisher starts stopped app compute. For an already published day, use **Start** in Databricks Apps to resume the app manually.

## Reproduce on a configured private PC

First complete the [network deployment](desktop-deployment.md). Use the same private Python environment, with the repository root and src on PYTHONPATH. Node.js 24 and npm are needed only to build the frontend. Run setup once for a new workspace. Skip it on an existing installation.

~~~powershell
npm --prefix hosted ci --ignore-scripts
npm --prefix hosted run build
python -m deployment.demo_accounts
python -m deployment.online --setup
python -m deployment.online hosted/build/app.js
~~~

After verifying the deployment, upgrade the previous network task to network-online-v7 once. The installer keeps the old worker for rollback and copies the compiled UI into the private worker directory. A Git push alone does not change this directory.

~~~powershell
.\scripts\upgrade-online.ps1 -Bundle hosted/build/app.js -Install
Start-ScheduledTask -TaskName CareOps360-H01-Local
Get-ScheduledTaskInfo -TaskName CareOps360-H01-Local
~~~

Review daily.log in the private CareOps360 profile directory and the deployment status in Databricks. To roll back only online publishing, restore the network-v1 task action with the --network argument alone. The separate AI/BI dashboard continues reading Delta.
