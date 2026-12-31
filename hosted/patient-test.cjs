const assert = require('node:assert/strict');
const React = require('react');
const {renderToStaticMarkup} = require('react-dom/server');
const {buildSync} = require('esbuild');
const fs = require('node:fs');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname,'dashboard.jsx'),'utf8');
const {outputFiles} = buildSync({
  stdin:{contents:source.split('createRoot(document')[0]+'\nexport {Patient, demoFile, patientTabs}',loader:'jsx',resolveDir:__dirname},
  platform:'node',format:'cjs',bundle:true,packages:'external',write:false
});
const testModule={exports:{}};
new Function('module','require',outputFiles[0].text)(testModule,require);
const {Patient,demoFile,patientTabs}=testModule.exports;
const hospitals=Array.from({length:10},(_,i)=>({site:'H'+String(i+1).padStart(2,'0')}));
const data={day:'2026-12-31',hospitals};
const headings=['Next appointment','Visit file','Treatment history','Upcoming','Reports &amp; documents','Prescription history','Insurance credit','Patient help desk'];
assert.equal(patientTabs.length,8);
for(const {site} of hospitals){
  for(const day of [data.day,'2027-01-01','2028-02-29']){
    const f=demoFile(site,day);
    assert.ok(f.visit<=day && f.appointment>day);
    assert.equal(f.gross,f.charges.reduce((a,c)=>a+c[1],0));
    assert.equal(f.gross-f.covered-f.paid,f.balance);
    assert.ok(f.balance>0);
    assert.equal(f.visits.at(-1)[0],f.visit);
    assert.ok(f.docs.every(d=>d[2]<=day));
  }
  for(const [i,initialTab] of patientTabs.entries()){
    const html=renderToStaticMarkup(React.createElement(Patient,{data,initialTab,initialSite:site}));
    const nav = html.split('aria-label="Patient services"')[1].split('</nav>')[0];
    assert.equal((nav.match(/<button/g)||[]).length,5);
    assert.equal((nav.match(/aria-pressed="true"/g)||[]).length,1);
    if(initialTab==='Overview')assert.ok(!/Bill overview|Prescription history|Visit file/.test(html));
    assert.ok(html.includes(headings[i]),initialTab);
    assert.ok(html.includes('DEMO-'+site+'-'));
    assert.ok(!/NaN|undefined|Staff assistant|Network reports/.test(html));
  }
}
console.log('Passed 80 patient views and 30 site/date checks');
