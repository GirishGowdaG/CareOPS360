import React, {useState, useEffect} from 'react';
import {createRoot} from 'react-dom/client';

const num = n => Math.round(n).toLocaleString('en-US');
const pct = n => Math.round(n*100)+'%';
const dateLabel = (day,opts={day:'numeric',month:'short'}) =>
  new Date(day+'T00:00:00Z').toLocaleDateString('en-GB',{...opts,timeZone:'UTC'});
const sum = values => values.reduce((a,b)=>a+b,0);

function Dashboard({data, warning}) {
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
      <span className="badge">Synthetic data</span><button onClick={()=>location.reload()}>↻ Refresh</button></header>
    {(warning||late)&&<p role="alert">{warning||'Update overdue. Showing the last verified release.'}</p>}
    <section className="title"><div><small>Daily operations</small>
      <h1>{site?'Hospital '+site:'Hospital network'}</h1>
      <span>Reporting date · {dateLabel(data.day,{day:'numeric',month:'long',year:'numeric'})} IST</span></div>
      <select aria-label="Hospital" value={site} onChange={e=>choose(e.target.value)}>
      <option value="">All 10 hospitals</option>{rows.map(r=><option key={r.site} value={r.site}>Hospital {r.site}</option>)}</select>
    </section>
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
      <div className="scroll"><table><thead><tr>{['Site','Admissions','Beds used','Collected','Claims rejected','Median lab','P90 lab','Stock-out','Next 7 days'].map(t=><th key={t}>{t}</th>)}</tr></thead>
      <tbody>{selected.map(r=><tr key={r.site}><td><button onClick={()=>choose(site?'':r.site)}>{r.site}</button></td>
      <td>{r.admissions}</td><td>{pct(r.occupancy)}</td><td>{pct(r.collection)}</td>
      <td>{pct(r.rejection)}</td><td>{r.median_hours.toFixed(1)} h</td><td>{r.p90_hours.toFixed(1)} h</td>
      <td>{pct(r.stock_out)}</td><td><b>{num(sum(r.scores.map(s=>s.forecast)))}</b></td></tr>)}</tbody></table></div>
      <footer>Daily snapshots · Forecast totals are rounded after summing. Select a site to inspect its week.</footer>
    </section>
  </main>;
}

function App(){
  const [data,setData]=useState(null);
  const [warning,note]=useState('');
  useEffect(()=>{
    async function update(){
      try{
        const res=await fetch('/v1/network',{cache:'no-store',redirect:'error',signal:AbortSignal.timeout(20000)});
        if([401,403].includes(res.status)){setData(null);note('Use the owner’s Databricks account to open this dashboard.');return;}
        if(!res.ok)throw Error();
        setData(await res.json());note('');
      } catch {setData(null);note('Unable to refresh. Reload to check your Databricks sign-in and app status.');}
    }
    update();
    const timer=setInterval(update,300000);
    return ()=>clearInterval(timer);
  },[]);
  return data?<Dashboard data={data} warning={warning}/>:<main><h1>CareOps 360</h1><p>{warning||'Checking daily reports…'}</p>{warning&&<button onClick={()=>location.reload()}>Reload</button>}</main>;
}
createRoot(document.getElementById('root')).render(<App/>);
