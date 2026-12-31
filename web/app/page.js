'use client';
import {useState, useEffect} from 'react';

const pages={Overview:'dashboard',Capacity:'capacity',Revenue:'revenue',Claims:'claims',Inventory:'inventory',Labs:'labs','Data quality':'data-quality',Alerts:'alerts',Forecast:'forecasts/admissions',Policy:'assistant/ask'};
const errorText=status=>({401:'Sign in with a valid token.',403:'Your role cannot open this view.',404:'No published records yet.'}[status] || 'Service unavailable. Check the local API and database.');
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
  const [retry,refresh]=useState(0);
  useEffect(()=>{
    if(!session)return;
    const abort=new AbortController(),signal=abort.signal;
    const headers={Authorization:'Bearer '+session.token,'Content-Type':'application/json'};
    let timer;
    async function call(path,body){
      const res=await fetch('/v1/'+path,{signal,headers,method:body?'POST':'GET',body:body?JSON.stringify(body):undefined,cache:'no-store'});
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
      if(view==='Policy'&&!action){note('Ask about capacity review or available beds.');return}
      if(view==='Alerts'&&action?.id)await call('alerts/'+action.id+'/acknowledge',{});
      const result=await call(view==='Capacity'?'hospitals/'+session.site+'/capacity':pages[view],view==='Policy'?action:undefined);
      if(signal.aborted)return;
      set(result);note('');
      if(view==='Capacity')await live(result.seq);
    }
    load().catch(e=>{if(!signal.aborted)note(e.message)});
    return ()=>{abort.abort();clearTimeout(timer)};
  },[session,view,action,retry]);
  return <main><header><b>✚ CareOps 360</b><span>Synthetic data · India</span>{session&&<button onClick={()=>{login(null);set(null);request(null);note('')}}>Sign out</button>}</header>
  {!session?<section><small>Hospital operations</small><h1>Open your workspace</h1><p>Use a local access token. Access depends on your assigned hospital and role.</p>
    <form onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget);login({site:f.get('site'),token:f.get('token')})}}>
      <select aria-label="Hospital" name="site">{Array.from({length:10},(_,i)=><option key={i}>H{String(i+1).padStart(2,'0')}</option>)}</select>
      <input aria-label="Access token" name="token" type="password" autoComplete="off" placeholder="Local access token" required minLength={24}/><button>Continue</button>
    </form></section>:<>
    <nav>{Object.keys(pages).map(k=><button key={k} aria-pressed={k===view} onClick={()=>{set(null);request(null);select(k);refresh(n=>n+1)}}>{k}</button>)}</nav>
    <section><small>{view==='Capacity'?'Live census':view==='Policy'?'Approved sources':view==='Alerts'?'Operations':'Published reports'}</small><h1>{view}</h1>
    {view==='Policy'&&<form onSubmit={e=>{e.preventDefault();request({question:new FormData(e.currentTarget).get('question')})}}><input name="question" aria-label="Question" minLength={3} maxLength={500} placeholder="Who reviews a capacity alert?" required/><button>Ask</button></form>}
    <p role="status">{status}</p>
    {data&&view==='Capacity'&&<><h2 data-sequence={data.seq}>{data.occupied} of {data.staffed} beds occupied</h2><progress max={data.staffed} value={data.occupied}/></>}
    {data&&(view==='Alerts'&&data.length?data.map(row=><article key={row.id}><Fields value={row}/>{!row.acknowledged&&<button onClick={()=>request({id:row.id})}>Acknowledge {row.id}</button>}</article>):<Fields value={data}/>)}
    </section></>}</main>
}
