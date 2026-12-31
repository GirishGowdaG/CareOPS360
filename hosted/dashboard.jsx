import React, {useState, useEffect} from 'react';
import {createRoot} from 'react-dom/client';

const num = n => Math.round(n).toLocaleString('en-US');
const pct = n => Math.round(n*100)+'%';
const dateLabel = (day,opts={day:'numeric',month:'short'}) =>
  new Date(day+'T00:00:00Z').toLocaleDateString('en-GB',{...opts,timeZone:'UTC'});
const sum = values => values.reduce((a,b)=>a+b,0);

const views=['Overview','Patient flow','Labs','Finance','Inventory','Maintenance','ML forecast','Data quality','Patient chat','Staff chat'];
const money=n=>'₹'+num(n);
const weekly=r=>sum(r.scores.map(s=>s.forecast));
const peakOf=points=>points.reduce((a,b)=>a.forecast>=b.forecast?a:b);

function Chat({audience,site,preview=true}){
  const [history,save]=useState([]),[busy,wait]=useState(false),[input,edit]=useState('');
  const patient=audience==='patient';
  const samples=patient?['How do I register?','Where do I collect lab reports?','How do I get a bill?','What are visiting hours?']:
    ['How many beds are free?','When is peak demand?','Which service is due?','Who reviews capacity alerts?'];
  async function ask(text){
    if(busy||text.trim().length<2)return;
    wait(true);edit('');
    let item;
    try{
      const res=await fetch('/v1/ask',{method:'POST',redirect:'error',headers:headers(),
        body:JSON.stringify({site,audience,question:text.trim(),previous:history[0]?.text||''}),signal:AbortSignal.timeout(30000)});
      if(res.status===401){location.reload();return}
      if(!res.ok)throw Error();
      item=await res.json();
    }catch{item={answer:'Unable to load the guide. Refresh and check your sign-in.'}}
    save(prev=>[{...item,text},...prev].slice(0,6));wait(false);
  }
  return <section className="panel chat">
    <div className="line"><h2>{patient?'Patient help desk':'Staff assistant'} · {site}</h2><span className="badge">{preview?"Admin preview":"Demo guide"}</span></div>
    <p>{patient?'Ask about registration, billing, visiting, accessibility or collecting reports.':'Ask about the selected hospital’s daily results, forecasts, service schedule or demo procedures.'}</p>
    <p className="notice">Your question and last question go to the Databricks model. Keep names, IDs and medical details out of chat. No diagnosis, treatment advice or personal records.</p>
    <div className="chips">{samples.map(q=><button key={q} disabled={busy} onClick={()=>ask(q)}>{q}</button>)}</div>
    <form onSubmit={e=>{e.preventDefault();ask(input)}}>
      <input value={input} onChange={e=>edit(e.target.value)} placeholder="Type your own question or follow-up…" aria-label="Question" required minLength={2} maxLength={800}/>
      <button disabled={busy}>{busy?'Searching…':'Ask'}</button>
    </form>
    <div aria-live="polite">{history.map((h,i)=><article key={i}><b>{h.text}</b><p className="reply">{h.answer}</p>
      {h.source&&<span>{h.source} · {h.mode}</span>}</article>)}</div>
    {history.length>0&&<button disabled={busy} onClick={()=>save([])}>Clear chat</button>}
  </section>;
}

function Detail({view,selected,week}){
  const add=k=>sum(selected.map(r=>r[k]));
  const rows=selected;
  const trend=rows[0].history.map((p,i)=>({...p,count:sum(rows.map(r=>r.history[i].count))}));
  const equipment=rows.flatMap(r=>r.assets.map(a=>({...a,site:r.site}))).sort((a,b)=>a.days-b.days);
  const top=peakOf(week.map(s=>({...s,forecast:s.count})));
  const prior=sum(week.map(d=>d.prior));
  const [title,stats,heads,items,caption]={
    'Patient flow':['Admissions and bed capacity',
      [['Discharges',add('discharges')],['Occupied',add('occupied')],['Free at close',add('free')],['Full sites',rows.filter(r=>!r.free).length]],
      ['Hospital','Admissions','Discharges','Occupied','Free','Bed use','Avg. stay of discharges'],
      rows.map(r=>[r.site,r.admissions,r.discharges,r.occupied,r.free,pct(r.occupancy),(24*r.stay_days).toFixed(1)+' h']),
      'Each synthetic day starts empty with ten staffed beds per hospital. Capacity is a closing snapshot.'],
    Labs:['Laboratory turnaround',
      [['Completed tests',add('tests')],['Over 4 h',add('over_four')],['Within 4 h',pct(1-add('over_four')/add('tests'))],['Highest site P90',Math.max(...rows.map(r=>r.p90_hours)).toFixed(2)+' h']],
      ['Hospital','Tests','Median','90th percentile','Over 4 h','Within 4 h'],
      rows.map(r=>[r.site,r.tests,r.median_hours.toFixed(2)+' h',r.p90_hours.toFixed(2)+' h',r.over_four,pct(1-r.over_four/r.tests)]),
      'Four hours is an illustrative reporting threshold. Times run from order to completion.'],
    Finance:['Billing and insurance',
      [['Billed',money(add('billed'))],['Collected',money(add('paid'))],['Outstanding',money(add('billed')-add('paid'))],['Rejected claims',add('rejected')+' / '+add('claims')]],
      ['Hospital','Billed','Paid','Open balance','Collection','Claims','Rejected','Rejection'],
      rows.map(r=>[r.site,money(r.billed),money(r.paid),money(r.billed-r.paid),pct(r.collection),r.claims,r.rejected,pct(r.rejection)]),
      'INR totals use eligible invoices and settled synthetic payments. Claim counts are separate from invoice totals.'],
    Inventory:['Stock and replenishment',
      [['Opening units',2*rows.length],['Used',add('used')],['Closing units',add('units')],['Empty sites',rows.filter(r=>!r.units).length]],
      ['Hospital','Item','Location','Opening','Used','Closing','Review'],
      rows.map(r=>[r.site,'X','A',2,r.used,r.units,r.units?'Monitor':'Out of stock']),
      'One demo item and location per hospital. Confirm the physical count before ordering.'],
    Maintenance:['Preventive maintenance',
      [['Assets',equipment.length],['Due today',equipment.filter(a=>a.days===0).length],['Next 7 days',equipment.filter(a=>a.days>0&&a.days<=7).length],['Next service',dateLabel(equipment[0].due)]],
      ['Hospital','Asset ID','Equipment','Next service','Days left','Window'],
      equipment.map(a=>[a.site,a.id,a.name,dateLabel(a.due),a.days,a.days===0?'Due today':a.days<=7?'This week':'Scheduled']),
      'Simulated service cycles for planning only. This calendar does not track actual faults or completed work orders.'],
    'ML forecast':['Seven-day admissions plan',
      [['Expected',num(sum(week.map(d=>d.count)))],['Prior week',num(prior)],['Peak day',dateLabel(top.day)],['Peak estimate',num(top.count)]],
      ['Hospital',...week.map(s=>dateLabel(s.day)),'Week total'],
      rows.map(r=>[r.site,...r.scores.map(s=>s.forecast.toFixed(1)),num(weekly(r))]),
      'One shared Random Forest trains on 365 days per hospital. Missing history uses simulated counts. Estimates are compared with the same weekdays last week.'],
    'Data quality':['Release checks',
      [['Input rows',num(add('source_rows'))],['Feeds',rows.length*5],['Sites verified',rows.length],['Predictions',7*rows.length]],
      ['Hospital','Cutoff','Input rows','Forecast dates','First date','Last date'],
      rows.map(r=>[r.site,r.day,r.source_rows,r.scores.length,r.scores[0].day,r.scores[6].day]),
      'The publisher checks the release digest, daily metrics, site coverage and prediction dates before publishing.']
  }[view];
  return <>
    <div className="metrics">{stats.map(([k,v])=><article key={k}><span>{k}</span><strong>{v}</strong></article>)}</div>
    {view==='Patient flow'&&<section className="panel"><h2>14 days of synthetic admissions</h2>
      <div className="trend">{trend.map((d,i)=><div key={d.day}><b>{d.count}</b>
        <svg width="100%" height="92" viewBox="0 0 20 100" preserveAspectRatio="none"><rect x="3" width="14" height={d.count*95/Math.max(...trend.map(p=>p.count))} y={100-d.count*95/Math.max(...trend.map(p=>p.count))} rx="3" fill={i<7?'#81bcb6':'#08766d'}/></svg>
        {dateLabel(d.day)}</div>)}</div><footer>Reconstructed with the synthetic admissions generator. The last day matches the released count.</footer></section>}
    <section className="panel"><h2>{title}</h2>
      <div className="scroll"><table><thead><tr>{heads.map(t=><th key={t}>{t}</th>)}</tr></thead>
      <tbody>{items.map((row,i)=><tr key={i}>{row.map((v,j)=><td key={j}>{j===0?<b>{v}</b>:v}</td>)}</tr>)}</tbody></table></div>
      <footer>{caption}</footer>
    </section>
  </>;
}

function Dashboard({data, warning,role,logout}) {
  const admin=role==='admin';
  const [view,open]=useState('Overview');
  const chat=view.endsWith('chat');
  const [site, choose] = useState('');
  const rows = data.hospitals;
  const selected = rows.filter(r=>!site || r.site===site);
  const week = selected[0].scores.map((s,i)=>({
    day:s.day, count:sum(selected.map(r=>r.scores[i].forecast)),
    prior:sum(selected.map(r=>r.scores[i].baseline))
  }));
  const peak = Math.max(1,...week.flatMap(d=>[d.count,d.prior]));
  const total = sum(week.map(d=>d.count));
  const late = Date.now()>Date.parse(data.day+'T00:00:00+05:30')+51*3600000;
  return <main>
    <header><div className="brand"><b>✚</b> CareOps <strong>360</strong></div>
      <span>{role} / Synthetic data</span><button onClick={logout}>Sign out</button><button onClick={()=>window.dispatchEvent(new Event('sync-report'))}>↻ Refresh</button></header>
    {(warning||late)&&<p role="alert">{warning||'Update overdue. Showing the last verified release.'}</p>}
    <section className="title"><div><small>Daily operations</small>
      <h1>{site?'Hospital '+site:'Hospital network'}</h1>
      <span>Reporting date · {dateLabel(data.day,{day:'numeric',month:'long',year:'numeric'})} IST</span></div>
      <select aria-label="Hospital" value={site} onChange={e=>choose(e.target.value)}>
      {!chat&&<option value="">All 10 hospitals</option>}{rows.map(r=><option key={r.site} value={r.site}>Hospital {r.site}</option>)}</select>
    </section>
    <nav aria-label="Workspaces">{views.filter(v=>admin||!['Finance','Patient chat','Data quality'].includes(v)).map(v=><button key={v} aria-pressed={view===v}
      onClick={()=>{if(v.endsWith('chat')&&!site)choose(rows[0].site);open(v)}}>{v}</button>)}</nav>
    {chat?<Chat preview={admin} key={view+site+data.day} site={site} audience={view==='Patient chat'?'patient':'staff'}/>:
      view!=='Overview'?<Detail view={view} selected={selected} week={week}/>:<>
    <div className="metrics">{[
      ['Admissions',num(sum(selected.map(r=>r.admissions)))],
      ['Bed occupancy',pct(sum(selected.map(r=>r.occupancy))/selected.length)],
      ['Next 7 days',num(total)],['Daily forecast avg.',num(total/7)]
    ].map(([label,value])=><article key={label}><span>{label}</span><strong>{value}</strong></article>)}</div>
    <section className="panel">
      <div className="line"><h2>Admissions forecast</h2><div className="legend"><i/> Expected <i/> Previous week</div></div>
      <div className="plot">{week.map(d=><div className="day" key={d.day}>
        <b>{num(d.count)}</b>
        <div className="bars" title={'Expected '+d.count.toFixed(2)+' / Previous week '+d.prior}>
          <div><svg width="100%" height="100%" viewBox="0 0 44 120" preserveAspectRatio="none" aria-label={'Previous week '+d.prior}>
          {[d.count,d.prior].map((n,i)=><rect key={i} x={i*23} y={120-116*n/peak} width="20" height={116*n/peak} rx="3" fill={i?'#bddbd8':'#08766d'}/>)}
          </svg></div></div>
        <span>{dateLabel(d.day,{weekday:'short'})}</span><strong>{dateLabel(d.day)}</strong>
      </div>)}</div>
    </section>
    <section className="panel"><h2>Hospital performance</h2>
      <div className="scroll"><table><thead><tr>{['Site','Admissions','Beds used','Collected','Claims rejected','Median lab','P90 lab','Stock-out','Next 7 days'].filter(t=>admin||!['Collected','Claims rejected'].includes(t)).map(t=><th key={t}>{t}</th>)}</tr></thead>
      <tbody>{selected.map(r=><tr key={r.site}><td><button onClick={()=>choose(site?'':r.site)}>{r.site}</button></td>
      <td>{r.admissions}</td><td>{pct(r.occupancy)}</td>{admin&&<><td>{pct(r.collection)}</td><td>{pct(r.rejection)}</td></>}<td>{r.median_hours.toFixed(1)} h</td><td>{r.p90_hours.toFixed(1)} h</td>
      <td>{pct(r.stock_out)}</td><td><b>{num(sum(r.scores.map(s=>s.forecast)))}</b></td></tr>)}</tbody></table></div>
      <footer>Daily snapshots · Forecast totals are rounded after summing. Select a site to inspect its week.</footer>
    </section>
    </>}
  </main>;
}


let session='';
const headers=()=>({'Content-Type':'application/json','X-CareOps-Session':session});

function Patient({data,logout}){
  const [site,choose]=useState(data.hospitals[0].site);
  return <main><header><div className="brand">CareOps 360</div>Patient<button onClick={logout}>Sign out</button></header>
  <section className="title"><h1>Patient services</h1><select aria-label="Hospital" value={site} onChange={e=>choose(e.target.value)}>{data.hospitals.map(r=><option key={r.site} value={r.site}>Hospital {r.site}</option>)}</select></section>
  <div className="metrics">{[['Appointments','Reception'],['Reports','Laboratory desk'],['Payments','Billing desk'],['Wheelchair access','Reception']].map(([a,b])=><article key={a}><small>{a}</small><h3>{b}</h3></article>)}</div>
  <Chat key={site} preview={false} site={site} audience="patient"/></main>
}

function App(){
  const [role,choose]=useState('admin'),[data,show]=useState(null),[error,note]=useState(''),[busy,wait]=useState(false);
  async function logout(){
    const h=headers();session='';show(null);note('');
    try{await fetch('/v1/logout',{method:'POST',headers:h})}catch{}
  }
  async function load(){
    const current=session;
    try{
      const res=await fetch('/v1/network',{headers:headers(),cache:'no-store',redirect:'error'});
      if(!res.ok)throw Error();
      const payload=await res.json();
      if(current===session)show(payload);
    }catch{if(current===session){session='';show(null);note('Session unavailable. Sign in again.');}}
  }
  useEffect(()=>{
    const sync=()=>{if(session)load()};
    const timer=setInterval(sync,300000);
    window.addEventListener('sync-report',sync);
    return ()=>{clearInterval(timer);window.removeEventListener('sync-report',sync)};
  },[]);
  async function login(e){
    e.preventDefault();wait(true);note('');
    const password=new FormData(e.target).get('password');e.target.reset();
    try{
      const res=await fetch('/v1/login',{method:'POST',headers:headers(),body:JSON.stringify({role,password}),redirect:'error'});
      if(!res.ok){note(res.status===429?'Wait a minute and try again.':'Check the role and password.');return}
      session=(await res.json()).token;
      await load();
    }catch{note('Unable to sign in. Check your workspace connection.')}finally{wait(false)}
  }
  if(data)return role==='patient'?<Patient data={data} logout={logout}/>:<Dashboard data={data} role={role} logout={logout}/>;
  return <main className="login"><section className="panel">
    <div className="brand"><b>+</b>CareOps <strong>360</strong></div>
    <h1>Sign in</h1><p>Choose a demo account for the ten-hospital network.</p>
    <nav>{['admin','staff','patient'].map(r=><button disabled={busy} key={r} aria-pressed={role===r} onClick={()=>{choose(r);note('')}}>{r==='admin'?'Admin':r==='staff'?'Hospital staff':'Patient'}</button>)}</nav>
    <p>{{admin:'Network reports, finance and both assistants',staff:'Operations, forecasts and staff assistant',patient:'Patient services and help desk'}[role]}</p>
    <form onSubmit={login} key={role}><input type="hidden" name="username" autoComplete="username" value={role}/>
    <label htmlFor="pw">Demo password</label>
    <input id="pw" type="password" name="password" autoComplete="current-password" required maxLength={128}/>
    <button disabled={busy}>{busy?'Signing in...':'Sign in'}</button></form>
    {error&&<p role="alert">{error}</p>}
    <footer>Synthetic data only. Do not enter your Databricks password.</footer>
  </section></main>
}
createRoot(document.getElementById('root')).render(<App/>);
