import React, {useState} from 'react';
import {plan, shifts} from './duty.js';

export const adminViews = ['Network summary','Attendance','Duty shifts','Patients','Revenue & expenses','Alerts'];
// Each section opens its main report. Keep specialist tools out of the primary bar.
export const sections = {
  Summary: {'Network summary':'Network summary'},
  Workforce: {Attendance:'Shift attendance','Duty shifts':'Seven-day duty roster'},
  Capacity: {Patients:'Patient census','ML forecast':'Seven-day admissions forecast','Patient flow':'Length of stay and trends'},
  Finance: {'Revenue & expenses':'Collections and estimated costs',Finance:'Invoices and insurance claims'},
  Operations: {Alerts:'Alerts',Labs:'Laboratory delays',Inventory:'Stock levels',Maintenance:'Equipment services',
    'Data quality':'Release checks','Staff chat':'Staff assistant preview','Patient chat':'Patient assistant preview'}
};

export function AdminNav({view,open}) {
  const active = Object.keys(sections).find(name => Object.hasOwn(sections[name],view));
  const reports = sections[active];
  return <>
    <nav className="role-nav" aria-label="Administration">
      {Object.entries(sections).map(([name,group]) =>
        <button key={name} aria-pressed={name===active} onClick={()=>open(Object.keys(group)[0])}>{name}</button>)}
    </nav>
    {Object.keys(reports).length>1 && <label className="admin-report">Report
      <select value={view} onChange={e=>open(e.target.value)}>
        {Object.entries(reports).map(([id,title])=><option key={id} value={id}>{title}</option>)}
      </select>
    </label>}
  </>;
}

const count = n => Math.round(n).toLocaleString('en-IN');
const cash = n => '₹' + count(n);
const sum = (rows, key) => rows.reduce((s,r) => s + r[key], 0);
const dates = day => Array.from({length:7}, (_,i) =>
  new Date(Date.parse(day) + i*86400000).toISOString().slice(0,10));

export function hospital(row, day, reports = {}) {
  const teams = [0,1,2].flatMap(shift => [0,1].map(member => {
    const m = plan(row,day,shift,member);
    return {...m, report:reports[[row.site,shift,member].join('/')]};
  }));
  const reported = teams.filter(m => m.report);
  const labour = teams.length * 1200;
  const lab = row.tests * 80;
  const ward = row.occupied * 350;
  const supplies = row.used * 150;
  const cost = labour + lab + ward + supplies;
  const alerts = [];
  if(row.free <= 1) alerts.push(['Capacity',row.free+' beds free','Patient flow']);
  if(!row.units) alerts.push(['Inventory','No stock left for item X','Inventory']);
  if(row.over_four) alerts.push(['Laboratory',row.over_four+' tests over four hours','Labs']);
  if(row.rejected) alerts.push(['Billing',row.rejected+' rejected claims','Finance']);
  for(const a of row.assets) if(a.days <= 7) alerts.push(['Maintenance',a.name+' due '+a.due,'Maintenance']);
  return {...row, teams, labour, lab, ward, supplies, cost, net:row.paid-cost,
    checked:reported.length, finished:reported.filter(m => m.report.phase==='Complete').length,
    forecast:sum(row.scores,'forecast'), alerts};
}

function Grid({title, heads, items, caption}) {
  return <section className="panel"><div className="line"><h2>{title}</h2><span>{items.length} rows</span></div>
    {items.length ? <div className="scroll"><table>
      <thead><tr>{heads.map(h => <th key={h}>{h}</th>)}</tr></thead>
      <tbody>{items.map((cells,i) => <tr key={i}>{cells.map((v,j) => <td key={j}>{v}</td>)}</tr>)}</tbody>
    </table></div> : <p>No matching records.</p>}
    <footer>{caption}</footer>
  </section>;
}

export function Admin({data,rows,view,choose,open}) {
  const [shift,setShift] = useState(0);
  const [date,setDate] = useState(data.day);
  const [reported,filter] = useState(false);
  const sites = rows.map(row => hospital(row,data.day,data.shift_reports));
  const total = key => sum(sites,key);
  const siteLink = h => <button onClick={() => choose(sites.length===1?'':h.site)}>{h.site}</button>;
  const summary = view === 'Network summary';
  const alerts = sites.flatMap(h => h.alerts.map(([kind,reason,target]) =>
    [siteLink(h),kind,reason,<button onClick={()=>{choose(h.site);open(target)}}>Open {target}</button>]));
  const attendance = sites.flatMap(h => h.teams.filter(m=>!reported || m.report).map(m => [
    siteLink(h),m.staff.name+' · '+m.staff.id,m.current.label,
    m.report?.phase || 'No report',m.report ? m.current.from : '—',
    m.report?.phase === 'Complete' ? m.current.to+(m.current.shift===2?' (+1)':'') : '—',
    m.report ? m.report.done+' / '+m.tasks.length : '—'
  ]));
  const cards = [
    ['Patients in beds',total('occupied')+' / '+(total('occupied')+total('free')),total('admissions')+' admissions','Patients'],
    ['Reported shifts',total('checked')+' / '+sites.length*6,total('finished')+' clocked out','Attendance'],
    ['Revenue collected',cash(total('paid')),cash(total('billed'))+' billed','Finance'],
    ['Estimated expenses',cash(total('cost')),cash(total('net'))+' after costs','Revenue & expenses']
  ];
  return <div className="admin">
    {summary && <>
      {data.wards && <Grid title="PostgreSQL wards / latest Gold release"
        heads={['Site','Last event (IST)','Admitted','Transferred','Discharged','In beds','Free','On shift','Stock','Service due','Next 10 events / expected admits']}
        items={sites.map(h=>{const w=data.wards[h.site];return [siteLink(h),w.as_of,w.admissions,w.transfers,w.discharges,w.occupied,w.free,w.on_shift,w.stock,w.due,w.expected]})}
        caption="Counts cover the date of each ward's last event. These ten-bed training wards use a separate population from the daily network below. The estimate covers ten events, not ten days."/>}
      {data.planning && <Grid title="Seven-day network planning" heads={['Site','Method','Review','D+1','D+2','D+3','D+4','D+5','D+6','D+7']}
        items={sites.map(h=>{const p=data.planning[h.site];return [siteLink(h),p.method,p.status,...p.values]})}
        caption="Uses last week's count where the model lost to the weekly baseline. Original model results remain in Capacity."/>}
      <div className="duty-stats">{cards.map(([name,val,detail,target]) =>
      <button key={name} onClick={()=>open(target)}><span>{name} ↗</span><strong>{val}</strong><span>{detail}</span></button>)}</div>
      <div className="line admin-strip">
        <b>{sites.length===1?sites[0].site:'All hospitals'} · {total('free')} beds free</b>
        <button onClick={()=>open('Duty shifts')}>{sites.length*6} scheduled shifts</button>
        <button onClick={()=>open('ML forecast')}>{count(total('forecast'))} expected admissions in 7 days</button>
        <button onClick={()=>open('Alerts')}>{alerts.length} alerts →</button>
      </div>
      <Grid title="Hospital comparison" heads={['Site','In beds','Free','Shifts reported','Collected','Est. costs','After costs','Alerts']}
        items={sites.map(h=>[siteLink(h),<><meter min="0" max={h.occupied+h.free} value={h.occupied} aria-label="Occupied beds"/> {h.occupied}</>,
          h.free,h.checked+' / 6',cash(h.paid),cash(h.cost),cash(h.net),h.alerts.length])}
        caption="Select a hospital code to focus on that hospital or return to all ten. Shift reports come from the staff demo. Costs are estimates."/>
    </>}
    {view==='Attendance' && <>
      <div className="line admin-strip"><b>{total('checked')} reported · {sites.length*6-total('checked')} without a report</b>
        <button aria-pressed={reported} onClick={()=>filter(!reported)}>{reported?'Show all shifts':'Reported only'}</button></div>
      <Grid title="Staff attendance" heads={['Site','Coordinator','Shift','Status','In','Out','Tasks done']} items={attendance}
        caption="Use Refresh after a staff action. The latest demo update per shift is kept until the server restarts. No report does not imply absence. Times are scheduled IST (+1 means next day)."/>
    </>}
    {view==='Duty shifts' && <>
      <div className="line admin-strip"><b>Seven-day staffing plan</b>
        <select value={date} aria-label="Roster date" onChange={e=>setDate(e.target.value)}>{dates(data.day).map(d=><option key={d}>{d}</option>)}</select></div>
      <Grid title="Ward coverage" heads={['Site','Morning · 06–14','Evening · 14–22','Night · 22–06 (+1)']}
        items={sites.map(h=>[siteLink(h),...[0,1,2].map(s=>plan(h,date,s,0).team.map(p=>
          <div key={p.id}>{p.name} · {p.id}</div>))])} caption="Each hospital has eight fictional coordinators. Six are scheduled per day and two have a day off. Times use IST."/>
    </>}
    {view==='Patients' && <>
      <Grid title="Daily patient flow" heads={['Site','Admissions','Discharges','Occupied','Free','Next 7 days forecast']}
        items={sites.map(h=>[siteLink(h),h.admissions,h.discharges,h.occupied,h.free,count(h.forecast)])}
        caption="Each case is counted once per site using the closing census."/>
      <details className="admin-cases"><summary>View individual bed assignments by shift</summary>
      <div className="line admin-strip"><b>Assigned cases</b><select value={shift} aria-label="Assignment shift"
        onChange={e=>setShift(Number(e.target.value))}>{shifts.slice(0,3).map((s,i)=><option key={s} value={i}>{s}</option>)}</select></div>
      <Grid title="Bed assignments" heads={['Site','Case','Bed','Coordinator','Coordination task']}
        items={sites.flatMap(h=>h.teams.filter(m=>m.current.shift===shift).flatMap(m=>m.patients.map(p=>
          [siteLink(h),p.id,p.bed,m.staff.name+' · '+m.staff.id,p.action])))}
        caption="Fictional assignments from the staff dashboard. No individual medical histories are loaded."/>
      </details>
    </>}
    {view==='Revenue & expenses' && <>
      <p className="notice">Collections less estimated costs · <b>{cash(total('net'))}</b> across {sites.length} sites. Outstanding invoices · {cash(total('billed')-total('paid'))}.</p>
      <Grid title="Daily cost estimate" heads={['Site','Billed','Received','Staff','Lab','Beds','Supplies','Est. costs','After costs']}
        items={[...sites.map(h=>[siteLink(h),...['billed','paid','labour','lab','ward','supplies','cost','net'].map(k=>cash(h[k]))]),
          ['Total',...['billed','paid','labour','lab','ward','supplies','cost','net'].map(k=>cash(total(k)))]]}
        caption="Illustrative rates only. ₹1,200 per scheduled coordinator shift, ₹80 per test, ₹350 per occupied bed and ₹150 per unit used. After costs subtracts these estimates from collections. This excludes other overhead and is not accounting profit."/>
    </>}
    {view==='Alerts' && <Grid title="Items to review" heads={['Site','Area','Reason','Report']} items={alerts}
      caption="Flags one or fewer free beds, empty stock, tests over four hours, rejected claims and equipment due within seven days."/>}
  </div>;
}
