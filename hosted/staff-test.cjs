const assert = require('node:assert/strict');
const React = require('react');
const {renderToStaticMarkup} = require('react-dom/server');
const {buildSync} = require('esbuild');
const {outputFiles} = buildSync({
  stdin:{contents:"export * from './staff.jsx'; export * from './duty.js';",resolveDir:__dirname},
  platform:'node',format:'cjs',bundle:true,packages:'external',write:false
});
const staffModule = {exports:{}};
new Function('module','require',outputFiles[0].text)(staffModule,require);
const {StaffPortal,plan,dutyTabs,newDuty,waiting,transition} = staffModule.exports;
const hospitals = Array.from({length:10},(_,i) => ({
  site:'H'+String(i+1).padStart(2,'0'), admissions:16+i, occupied:6+i%5, free:4-i%5,
  over_four:i, tests:20, units:i%2
}));
const data = {day:'2026-12-31',hospitals};
const headings = ['Up next','Seven-day duty roster','Previous seven days','Assigned patients ·','Daily task list','Shift handover'];
const keys = new Set();
let views = 0;
assert.equal(dutyTabs.length,headings.length);
for(const row of hospitals){
  for(let shift=0;shift<3;shift++){
    const beds = new Set();
    for(let member=0;member<2;member++){
      const m = plan(row,data.day,shift,member);
      assert.ok(!keys.has(m.key));
      keys.add(m.key);
      assert.equal(m.current.endDay,shift===2?'2027-01-01':data.day);
      assert.equal(m.current.to,['14:00','22:00','06:00'][shift]);
      assert.equal(m.next.id,plan(row,m.current.endDay,(shift+1)%3,member).staff.id);
      assert.equal(m.roster.length,7);
      assert.equal(m.history.length,7);
      assert.equal(m.roster[0].shift,shift);
      for(const day of [...m.history,...m.roster]){
        if(day.shift!==3) assert.equal(plan(row,day.day,day.shift,member).staff.id,m.staff.id);
      }
      for(const p of m.patients){
        assert.ok(!beds.has(p.bed) && /^B(0[1-9]|10)$/.test(p.bed));
        beds.add(p.bed);
        assert.equal(m.tasks.filter(t=>t.id===p.id).length,1);
      }
      assert.equal(m.tasks.at(-1).tomorrow,shift===2);
      const apply = (record,action) => transition(record,action,m.tasks);
      const id = m.patients[0].id;
      assert.equal(apply(waiting,id),waiting);
      const active = apply(waiting,'start');
      assert.equal(active.phase,'On duty');
      assert.equal(apply(active,'finish'),active);
      assert.equal(apply(active,'unknown'),active);
      const checked = apply(active,id);
      assert.deepEqual(checked.done,[id]);
      assert.deepEqual(apply(checked,id),active);
      const signed = apply(checked,'handover');
      assert.equal(signed.phase,'Handed over');
      assert.equal(apply(signed,id),signed);
      assert.deepEqual(apply(signed,'reopen'),checked);
      const closed = apply(signed,'finish');
      assert.equal(closed.phase,'Complete');
      assert.equal(apply(closed,'reopen'),closed);
      if(shift<2){
        const nextDuty = {...newDuty(),shift:shift+1,member,tab:'Handover',records:{[m.key]:closed}};
        const incoming = duty => renderToStaticMarkup(React.createElement(StaffPortal,{data,site:row.site,duty}));
        const html = incoming(nextDuty);
        assert.ok(html.includes('Incoming handover from '+m.staff.name));
        assert.ok(!html.includes('Incoming handover from '+m.next.name));
        assert.ok(!incoming({...nextDuty,member:1-member}).includes('Incoming handover from'));
      }
      for(const [i,tab] of dutyTabs.entries()){
        const duty = {...newDuty(),shift,member,tab,records:{[m.key]:checked}};
        const html = renderToStaticMarkup(React.createElement(StaffPortal,{data,site:row.site,duty}));
        const nav = html.split('aria-label="Staff views"')[1].split('</nav>')[0];
        assert.equal((nav.match(/<button/g)||[]).length,5);
        assert.equal((nav.match(/aria-pressed="true"/g)||[]).length,1);
        if(tab==='My duty')assert.ok(!/Tests over 4 hours|Free beds/.test(html));
        assert.ok(html.includes(headings[i]) && html.includes(m.staff.id) && html.includes('On duty'),tab);
        assert.ok(!/NaN|undefined|Invalid Date|Finance|Patient chat|Data quality/.test(html));
        if(tab==='Assigned patients') assert.ok(html.includes('Undo '+id));
        if(tab==='Daily tasks') assert.ok(html.includes('checked=""'));
        if(tab==='Handover') assert.ok(!html.includes(id+' · Bed'));
        views++;
      }
    }
    assert.equal(beds.size,row.occupied);
  }
}
assert.equal(plan(hospitals[0],'2028-02-29',2,1).current.endDay,'2028-03-01');
assert.ok(!keys.has(plan(hospitals[0],'2027-01-01',0,0).key));
assert.equal(keys.size,60);
assert.deepEqual(newDuty().records,{});
console.log('Passed',views,'staff views and',keys.size,'shift workflows across ten hospitals');
