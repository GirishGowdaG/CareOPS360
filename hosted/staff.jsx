import React, {useState} from 'react';
import {dutyTabs, plan, shifts, transition, waiting} from './duty.js';

const date = (day, full = false) => new Date(day + 'T00:00:00Z').toLocaleDateString('en-GB', {
  weekday: 'short', day: 'numeric', month: 'short', ...(full ? {year: 'numeric'} : {}), timeZone: 'UTC'
});
const hours = minutes => Math.floor(minutes / 60) + 'h' + (minutes % 60 ? ' ' + minutes % 60 + 'm' : '');
const range = s => s.shift === 3 ? 'Rest' : s.from + ' – ' + s.to + (s.endDay !== s.day ? ' (+1)' : '');
const openCount = n => n + (n === 1 ? ' open task' : ' open tasks');
const due = t => t.time + (t.tomorrow ? ' (+1)' : '');

function Roster({model}) {
  const {staff, roster, team, current} = model;
  return <>
    <section className="panel">
      <div className="line"><h2>Seven-day duty roster</h2><span>{staff.name} · {roster.filter(s => s.shift !== 3).length * 8} scheduled hours</span></div>
      <div className="duty-week">{roster.map(s => <div key={s.day}>
        <span>{date(s.day)}</span><b>{s.label}</b><span>{range(s)}</span>
      </div>)}</div>
      <footer>All shifts use IST. (+1) means the next calendar day.</footer>
    </section>
    <section className="panel">
      <h2>{current.label} team · {date(current.day)}</h2>
      {team.map(p => <div className="line duty-row" key={p.id}>
        <b>{p.name}{p.id === staff.id && ' (selected)'}</b><span>{p.id} · Ward coordinator {p.member ? 'B' : 'A'}</span>
      </div>)}
    </section>
  </>;
}

function Attendance({model, record, action}) {
  const {current, history} = model;
  const days = history.filter(s => s.minutes > 0);
  const status = record.phase;
  return <section className="panel">
    <div className="line"><h2>Shift attendance</h2>{action}</div>
    <div className="duty-row line">
      <b>{date(current.day)} · {status}</b>
      <span>In {status === 'Ready' ? '—' : current.from} · Out {status === 'Complete' ? current.to + ' (' + date(current.endDay) + ')' : '—'}</span>
    </div>
    <p>Clock actions use scheduled times for this simulation.</p>
    <h2>Previous seven days</h2>
    <p>{days.length} shifts · {hours(days.reduce((n, s) => n + s.minutes, 0))} worked · {days.filter(s => s.status === 'Late').length} late arrivals</p>
    <div className="scroll"><table>
      <thead><tr>{['Date', 'Shift', 'Clock in', 'Clock out', 'Hours', 'Attendance'].map(h => <th key={h}>{h}</th>)}</tr></thead>
      <tbody>{history.map(s => <tr key={s.day}>
        <td>{date(s.day)}</td><td>{s.label}</td><td>{s.arrival || '—'}</td><td>{s.to || '—'}{s.shift === 2 && ' (+1)'}</td>
        <td>{s.minutes ? hours(s.minutes) : '—'}</td><td>{s.status}</td>
      </tr>)}</tbody>
    </table></div>
    <footer>Sample attendance history · (+1) means the next calendar day.</footer>
  </section>;
}

function Checklist({tasks, record, act, compact = false, open}) {
  const [filter, select] = useState('All');
  const done = id => record.done.includes(id);
  const editable = record.phase === 'On duty';
  const visible = compact ? tasks.filter(t => !done(t.id)).slice(0, 3)
    : tasks.filter(t => filter === 'All' || done(t.id) === (filter === 'Done'));
  return <section className="panel">
    <div className="line">
      <h2>{compact ? 'Up next' : 'Daily task list'}</h2>
      {compact ? <button className="duty-link" onClick={() => open('Daily tasks')}>All tasks →</button>
        : <select aria-label="Filter tasks" value={filter} onChange={e => select(e.target.value)}>
          {['All', 'Open', 'Done'].map(f => <option key={f}>{f}</option>)}
        </select>}
    </div>
    <div className="line duty-progress">
      <progress max={tasks.length} value={record.done.length} aria-label="Tasks done"/>
      <span aria-live="polite">{record.done.length} of {tasks.length} done</span>
    </div>
    {!editable && <p>{record.phase === 'Ready' ? 'Clock in to update this list.' : 'This list is locked after handover.'}</p>}
    {visible.map(t => <label className="duty-task" key={t.id}>
      <input type="checkbox" checked={done(t.id)} disabled={!editable} onChange={() => act(t.id)}/>
      <div><b>{t.title}</b><span>{t.detail}</span></div><span>{due(t)}</span>
    </label>)}
    {!visible.length && <p>{compact ? 'All tasks complete.' : 'No tasks in this view.'}</p>}
  </section>;
}

function Patients({model, record, act}) {
  const [pending, setPending] = useState(false);
  const list = model.patients.filter(p => !pending || !record.done.includes(p.id));
  return <section className="panel">
    <div className="line"><h2>Assigned patients · {model.patients.length}</h2>
      <button aria-pressed={pending} onClick={() => setPending(!pending)}>{pending ? 'Show all' : 'Show pending'}</button></div>
    <p>Fictional cases based on the closing bed count. Each update also changes your daily task list.</p>
    {!list.length && <p>No matching cases.</p>}
    {list.map(p => {
      const task = model.tasks.find(t => t.id === p.id);
      const done = record.done.includes(p.id);
      return <div className="duty-case" key={p.id}>
        <div><b>{p.id}</b><span>Bed {p.bed}</span></div>
        <div><b>{p.action}</b><span>{done ? 'Done' : 'Due ' + due(task) + ' IST'}</span></div>
        <button aria-label={(done ? 'Undo ' : 'Complete ') + p.id} disabled={record.phase !== 'On duty'}
          onClick={() => act(p.id)}>{done ? 'Undo' : 'Mark done'}</button>
      </div>;
    })}
  </section>;
}

function Incoming({row, day, duty}) {
  if (!duty.shift) return null;
  const prior = plan(row, day, duty.shift - 1, duty.member);
  const record = duty.records[prior.key];
  if (!record || !['Handed over', 'Complete'].includes(record.phase)) return null;
  const pending = prior.tasks.filter(t => !record.done.includes(t.id));
  return <section className="panel">
    <h2>Incoming handover from {prior.staff.name}</h2>
    <p>{prior.current.label} shift / {openCount(pending.length)} at handover</p>
    {pending.map(t => <div key={t.id} className="line duty-row"><b>{t.title}</b><span>{t.detail}</span></div>)}
    <footer>This snapshot is separate from your current checklist.</footer>
  </section>;
}

function Handover({model, record, act, open, compact}) {
  const {current, next, tasks} = model;
  const pending = tasks.filter(t => !record.done.includes(t.id));
  const signed = ['Handed over', 'Complete'].includes(record.phase);
  return <section className="panel">
    <div className="line"><h2>Shift handover</h2>
      {compact && <button className="duty-link" onClick={() => open('Handover')}>Review →</button>}
    </div>
    <p><b>{next.name}</b> · {next.id}<br/><span>{shifts[(current.shift + 1) % 3]} shift · {date(current.endDay)} at {current.to} IST</span></p>
    <div className="notice">{signed ? 'Handover recorded' : 'To hand over'} · {openCount(pending.length)} · {model.patients.length} cases</div>
    {!compact && <>
      {record.phase === 'Ready' && <p>Clock in before confirming a handover.</p>}
      {pending.map(t => <div key={t.id} className="line duty-row"><b>{t.title}</b><span>{t.detail}</span></div>)}
      {!pending.length && <p>All tasks are complete. No open items to pass on.</p>}
      <p>{!signed && 'Review any open items before confirming. '}
        {current.shift === 2 ? 'The demo ends after the night shift.' :
          'The next coordinator can view confirmed items here in this session.'} No messages are sent.</p>
      {record.phase === 'On duty' && <button className="duty-primary" onClick={() => act('handover')}>Confirm handover</button>}
      {record.phase === 'Handed over' && <button onClick={() => act('reopen')}>Reopen task list</button>}
    </>}
  </section>;
}

export function StaffPortal({data, site, choose, duty, setDuty, logout, onOperations, warning, onRecord}) {
  const {shift, member, tab, records} = duty;
  const row = data.hospitals.find(r => r.site === site);
  const model = plan(row, data.day, shift, member);
  const {current, staff, team, patients, tasks, key} = model;
  const record = records[key] || waiting;
  const nextDuty = model.roster.find((s, i) => i > 0 && s.shift !== 3);
  const change = patch => setDuty(state => ({...state, ...patch}));
  const open = tab => change({tab});
  function act(action) {
    const next = transition(record, action, tasks);
    if (next === record) return;
    change({records: {...records, [key]: next}});
    onRecord({day:data.day,site,shift,member,phase:next.phase,done:next.done.length});
  }
  const action = {
    Ready: <button className="duty-primary" onClick={() => act('start')}>Clock in</button>,
    'On duty': tab !== 'Handover' && <button onClick={() => open('Handover')}>Review handover</button>,
    'Handed over': <button className="duty-primary" onClick={() => act('finish')}>Clock out</button>,
    Complete: null
  }[record.phase];
  const props = {model, record, act, open};
  return <main className="duty">
    <header>
      <div className="brand"><b>✚</b> CareOps <strong>360</strong></div>
      <button onClick={() => onOperations('Overview')}>Hospital operations</button>
      <button onClick={() => onOperations('Staff chat')}>Staff chat</button>
      <button onClick={logout}>Sign out</button>
    </header>
    {warning && <p role="alert">{warning}</p>}
    <div className="title">
      <div><small>Hospital staff · Demo</small><h1>My duty</h1>
        <span>{date(data.day, true)} · IST</span></div>
      <div className="duty-selectors">
        <label>Hospital<select value={site} onChange={e => choose(e.target.value)}>
          {data.hospitals.map(r => <option value={r.site} key={r.site}>Hospital {r.site}</option>)}
        </select></label>
        <label>Shift<select value={shift} onChange={e => change({shift: Number(e.target.value)})}>
          {shifts.slice(0, 3).map((s, i) => <option value={i} key={s}>{s}</option>)}
        </select></label>
        <label>Staff member<select value={member} onChange={e => change({member: Number(e.target.value)})}>
          {team.map(p => <option key={p.id} value={p.member}>{p.name} · {p.id}</option>)}
        </select></label>
      </div>
    </div>
    <nav aria-label="Staff views">{dutyTabs.map(t => <button key={t} aria-pressed={tab === t}
      onClick={() => open(t)}>{t}</button>)}</nav>
    <div className="duty-strip">
      <div className="duty-person"><div className="duty-icon">{staff.name[0]}</div>
        <div><b>{staff.name} · {staff.id}</b><span>Ward coordinator {member ? 'B' : 'A'}</span></div>
      </div>
      <div><b>{current.label} shift</b><span>{range(current)} IST</span></div>
      <div className="line"><b aria-live="polite">{record.phase === 'Complete' ? 'Shift complete' : record.phase}</b>{tab !== 'Attendance' && action}</div>
    </div>
    {tab === 'My duty' && <>
      <div className="duty-stats">
        {[
          ['Assigned patients', patients.length, row.occupied + ' occupied beds on site', 'Assigned patients'],
          ['Open tasks', tasks.length - record.done.length, record.done.length + ' completed', 'Daily tasks'],
          ['Attendance', record.phase === 'Ready' ? 'Pending' : record.phase === 'Complete' ? '8 hours' : 'In at ' + current.from, 'View past seven days', 'Attendance'],
          ['Next duty', date(nextDuty.day),
            nextDuty.label + ' shift', 'Duty roster']
        ].map(([label, value, desc, target]) => <button key={target} onClick={() => open(target)}>
          <span>{label} ↗</span><strong>{value}</strong><span>{desc}</span></button>)}
      </div>
      <div className="duty-columns">
        <Checklist key={key} {...props} tasks={tasks} compact/>
        <div>
          <Handover {...props} compact/>
          <section className="panel">
            <div className="line"><h2>Hospital {site}</h2>
              <button className="duty-link" onClick={() => onOperations('ML forecast')}>Forecast →</button></div>
            <div className="duty-row line"><b>Free beds</b><span>{row.free} of {row.free + row.occupied}</span></div>
            <div className="duty-row line"><b>Tests over 4 hours</b><span>{row.over_four} of {row.tests}</span></div>
          </section>
        </div>
      </div>
    </>}
    {tab === 'Duty roster' && <Roster model={model}/>}
    {tab === 'Attendance' && <Attendance {...props} action={action}/>}
    {tab === 'Assigned patients' && <Patients key={key} {...props}/>}
    {tab === 'Daily tasks' && <Checklist key={key} {...props} tasks={tasks}/>}
    {tab === 'Handover' && <>
      <Incoming row={row} day={data.day} duty={duty}/>
      <Handover {...props}/>
    </>}
    <footer>Simulation for the reporting day. Clock times are scheduled. Admin sees the latest shift status and completed count until the app restarts. Changes last until sign-out, page reload or a new daily report.
      {' '}<button className="duty-link" onClick={() => window.dispatchEvent(new Event('sync-report'))}>Refresh report</button></footer>
  </main>;
}
