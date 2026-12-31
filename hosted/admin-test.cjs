const assert = require('node:assert/strict');
const React = require('react');
const {renderToStaticMarkup} = require('react-dom/server');
const {buildSync} = require('esbuild');
const source = require('node:fs').readFileSync(require('node:path').join(__dirname,'dashboard.jsx'),'utf8');
const {outputFiles} = buildSync({
  stdin:{contents:source.split('createRoot(document')[0]+"\nexport {Dashboard}; export * from './admin.jsx'",
    loader:'jsx',resolveDir:__dirname},
  platform:'node',format:'cjs',bundle:true,packages:'external',write:false
});
const mod = {exports:{}};
new Function('module','require',outputFiles[0].text)(mod,require);
const {Admin,adminViews,hospital} = mod.exports;
const hospitals = Array.from({length:10},(_,i)=>({
  site:'H'+String(i+1).padStart(2,'0'),occupied:6+i%5,free:4-i%5,admissions:20,
  discharges:14-i%5,used:2,tests:16,paid:15000,billed:20000,units:0,over_four:2,rejected:1,
  scores:Array(7).fill({forecast:20}),assets:[{name:'Lift',days:2,due:'2027-01-02'}]
}));
const data=process.env.SYNTHETIC_RELEASE ? JSON.parse(process.env.SYNTHETIC_RELEASE) :
  {day:'2026-12-31',hospitals};
data.shift_reports={'H01/2/1':{phase:'Complete',done:2}};
const headings=['Hospital comparison','Staff attendance','Ward coverage','Daily patient flow','Daily cost estimate','Items to review'];
let renders=0;
assert.equal(adminViews.length,6);
for(const rows of [data.hospitals,...data.hospitals.map(h=>[h])]){
  for(const [i,view] of adminViews.entries()){
    const html=renderToStaticMarkup(React.createElement(Admin,{data,rows,view}));
    assert.ok(html.includes(headings[i]) && !/NaN|undefined|Invalid Date/.test(html),view);
    if(view==='Attendance')assert.equal(html.includes('Complete'),rows.some(h=>h.site==='H01'));
    renders++;
  }
}
for(const row of data.hospitals){
  const h=hospital(row,data.day,data.shift_reports);
  assert.equal(h.teams.length,6);
  assert.equal(h.checked,h.site==='H01'?1:0);
  assert.equal(h.cost,7200+row.tests*80+row.occupied*350+row.used*150);
  assert.equal(h.net,row.paid-h.cost);
  assert.equal(h.teams.reduce((s,m)=>s+m.patients.length,0),row.occupied*3);
}
const home = role => renderToStaticMarkup(React.createElement(mod.exports.Dashboard,{data,role}));
const landing=home('admin');
assert.ok(landing.includes('Hospital comparison'));
assert.ok(!/Patient chat|Staff chat|assistant preview|Workspaces|>Overview</.test(landing));
const {sections,AdminNav}=mod.exports;
assert.deepEqual(Object.keys(sections),['Summary','Workforce','Capacity','Finance','Operations']);
const reports=Object.values(sections).flatMap(group=>Object.keys(group));
assert.equal(new Set(reports).size,15);
for(const view of reports){
  const html=renderToStaticMarkup(React.createElement(AdminNav,{view}));
  assert.equal((html.match(/<button/g)||[]).length,5);
  assert.equal((html.match(/aria-pressed="true"/g)||[]).length,1);
  if(view!=='Network summary')assert.ok(html.replaceAll('&amp;','&').includes('value="'+view+'" selected=""'));
}
assert.ok(home('staff').includes('My duty'));
assert.ok(!home('staff').includes('Revenue &amp; expenses'));
assert.equal(renders,66);
console.log('Passed 66 admin views, staffing, patient and expense checks');
