'use client';
import {useState, useEffect} from 'react';

const pages={Overview:'dashboard',Capacity:'capacity',Revenue:'revenue',Claims:'claims',Inventory:'inventory',Labs:'labs','Data quality':'data-quality',Alerts:'alerts',Forecast:'forecasts/admissions',Policy:'assistant/ask'};
const errorText=status=>({401:'Sign in again.',403:'Your role cannot open this view.',404:'No published records yet.'}[status] || 'Service unavailable. Check the local API and database.');
function Fields({value}){
  if(value==null)return <span>Unavailable</span>;
  if(typeof value!=='object')return <strong>{String(value)}</strong>;
  if(!Object.keys(value).length)return <p>No records</p>;
  return <div className="fields">{Object.entries(value).map(([k,v])=><article key={k}><small>{k.replaceAll('_',' ')}</small><Fields value={v}/></article>)}</div>
}
export default function Home(){
  const [session,login]=useState(null);
  const [view,select]=useState('Overview');
  const [data,set]=useState(null);
  const [status,note]=useState('');
  const [action,request]=useState(null);
  const [history,remember]=useState([]);
  const [clock,tick]=useState(0);
  useEffect(()=>{
    if(!session || view!=='Capacity')return;
    const timer=setInterval(()=>tick(Date.now()),15000);
    return ()=>clearInterval(timer);
  },[session,view]);
  const [retry,refresh]=useState(0);
  useEffect(()=>{
    if(!session)return;
    const abort=new AbortController(),signal=abort.signal;
    const headers={'X-CSRF-Token':session.csrf,'Content-Type':'application/json'};
    let timer;
    async function call(path,body){
      const res=await fetch('/v1/'+path,{signal,headers,method:body?'POST':'GET',body:body?JSON.stringify(body):undefined,cache:'no-store'});
      if(res.status===401){login(null);set(null);remember([]);request(null);note('Session expired. Sign in again.');return}
      if(!res.ok)throw Error(errorText(res.status));
      return res.json()
    }
    async function live(cursor){
      while(!signal.aborted){
        try{
          const res=await fetch('/v1/live/events',{headers:{...headers,'Last-Event-ID':String(cursor)},signal});
          if(!res.ok)throw Error(errorText(res.status));
          const reader=res.body.pipeThrough(new TextDecoderStream()).getReader();
          let buffer='';
          note('Connected');
          while(!signal.aborted){
            const {value,done}=await reader.read();
            if(done)break;
            buffer+=value;
            const messages=buffer.split('\n\n');buffer=messages.pop();
            for(const message of messages){
              if(!message.startsWith('id: '))continue;
              const [id,row]=message.split('\n');
              const payload=JSON.parse(row.slice(6));
              if(payload.site===session.site && +id.slice(4)>cursor){
                cursor=+id.slice(4);
                set({...payload,seq:cursor});
              }
            }
          }
        }catch{if(signal.aborted)return}
        if(signal.aborted)return;
        note('Disconnected · last reading may be stale. Retrying…');
        await new Promise(resolve=>{timer=setTimeout(resolve,2500)});
      }
    }
    async function load(){
      set(null);note('Loading…');
      if(view==='Policy'&&!action){note(session.role==='policy_reader'?'Ask about appointments, reports, billing or wheelchair access.':'Ask about available beds, capacity alerts, transfers or handover.');return}
      if(view==='Alerts'&&action?.id)await call('alerts/'+action.id+'/acknowledge',{});
      const result=await call(view==='Capacity'?'hospitals/'+session.site+'/capacity':pages[view],view==='Policy'?action:undefined);
      if(signal.aborted||!result)return;
      if(view==='Policy')remember(rows=>[{...result,question:action.question},...rows].slice(0,6));
      set(result);note('');
      if(view==='Capacity')await live(result.seq);
    }
    load().catch(e=>{if(!signal.aborted)note(e.message)});
    return ()=>{abort.abort();clearTimeout(timer)};
  },[session,view,action,retry]);
  async function enter(e){
    e.preventDefault();
    const form=new FormData(e.currentTarget);
    try {
      const res=await fetch('/v1/session',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(Object.fromEntries(form))});
      if(!res.ok)throw Error('Sign in failed.');
      const profile=await res.json();
      select(({operations:'Capacity',finance:'Revenue',policy_reader:'Policy'})[profile.role]||'Overview');
      note('');login(profile);
    }catch{note('Sign in failed. Check your local account.')}
  }
  async function leave(){
    try{await fetch('/v1/session',{method:'DELETE',headers:{'X-CSRF-Token':session.csrf}})}
    finally{login(null);remember([]);set(null);request(null);note('')}
  }
  return <main><header><b>CareOps 360</b><span>Synthetic data | India</span>{session&&<button onClick={leave}>Sign out</button>}</header>
  {!session?<section><small>Hospital operations</small><h1>Open your workspace</h1><p>Use your local staff-H01 or patient-H01 account. Hospital codes run from H01 to H10.</p>
    <p role="status">{status}</p>
    <form onSubmit={enter}>
      <input aria-label="Username" name="username" autoComplete="username" placeholder="Username" required/>
      <input aria-label="Password" name="password" type="password" autoComplete="current-password" placeholder="Password" required minLength={12}/><button>Continue</button>
    </form></section>:<>
    <p>Hospital {session.site} / {session.role==='policy_reader'?'Patient services':session.role}</p><nav>{Object.keys(pages).filter(k=>({operations:['Capacity','Alerts','Overview','Inventory','Labs','Forecast','Policy'],policy_reader:['Policy'],finance:['Claims','Revenue'],analyst:['Overview','Labs','Inventory','Data quality','Forecast']}[session.role]||[]).includes(k)).map(k=><button key={k} aria-pressed={k===view} onClick={()=>{set(null);request(null);select(k);refresh(n=>n+1)}}>{k}</button>)}</nav>
    <section><small>{view==='Capacity'?'Live census':view==='Policy'?'Approved sources':view==='Alerts'?'Operations':'Published reports'}</small><h1>{view}</h1>
    {view==='Policy'&&<p>Local assistant / {session.site}. Ask one question at a time. Keep personal details out of chat. Each answer uses the current question only.</p>}
    {view==='Policy'&&<form onSubmit={e=>{e.preventDefault();request({question:new FormData(e.currentTarget).get('question')});e.currentTarget.reset()}}><input name="question" aria-label="Question" minLength={3} maxLength={500} placeholder={session.role==='policy_reader'?'Where can I collect my reports?':'Who reviews a capacity alert?'} required/><button>Ask</button></form>}
    <p role="status">{status}</p>
    {view==='Capacity'&&data&&<p>Last reading {new Date(data.as_of).toLocaleString('en-IN',{timeZone:'Asia/Kolkata'})} IST {(data.stale||clock-new Date(data.as_of).getTime()>300000)?'(stale)':''}</p>}
    {data&&view==='Capacity'&&<><h2 data-sequence={data.seq}>{data.occupied} of {data.staffed} beds occupied</h2><progress max={data.staffed} value={data.occupied}/><p>{data.free} beds free</p></>}
    {view==='Policy'&&history.map((item,i)=><article key={i}>
      <small>You</small><strong>{item.question}</strong>
      {item.capacity&&<p>{item.capacity.free} free / {item.capacity.occupied} occupied / {item.capacity.staffed} staffed beds at {item.capacity.site} as of {new Date(item.capacity.as_of).toLocaleString('en-IN',{timeZone:'Asia/Kolkata'})} IST {item.capacity.stale?'(stale)':''}</p>}
      {item.policy&&<p>{item.policy}</p>}
    </article>)}
    {data&&view!=='Policy'&&view!=='Capacity'&&(view==='Alerts'&&data.length?data.map(row=><article key={row.id}><Fields value={row}/>{!row.acknowledged&&<button onClick={()=>request({id:row.id})}>Acknowledge {row.id}</button>}</article>):<Fields value={data}/>)}
    </section></>}</main>
}
