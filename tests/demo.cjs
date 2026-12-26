// Run the real handlers in an offline document. No packages or external services.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const html = fs.readFileSync(path.join(__dirname, '../CareOps360_H01_demo.html'), 'utf8');
const elements = Object.fromEntries(Array.from(html.matchAll(/id="([^"]+)"/g), m => [m[1], {}]));
const context = vm.createContext({document: {getElementById: id => elements[id]}});
vm.runInContext(html.match(/<script>([\s\S]+)<\/script>/)[1], context);
function click(id) {
  if (!elements[id].disabled) elements[id].onclick();
}
function select(id, value) {
  elements[id].value = value;
  elements[id].onchange?.();
}
function check(n, messages, unique) {
  assert.equal(elements.count.textContent, n+' occupied · '+(10-n)+' available · '+n*10+'%');
  assert.equal(Number(elements.raw.textContent), messages);
  assert.equal(Number(elements.unique.textContent), unique);
}
function compare(name, rows, gold, pattern) {
  select('sample', name);
  for (let i=0; i<2; i++) {
    click('merge');
    assert.equal(Number(elements.rows.textContent), rows);
    assert.equal(Number(elements.gold.textContent), gold);
    assert.match(elements.result.textContent, pattern);
  }
}

check(8,0,0);
assert(elements.discharge.disabled);
compare('empty',0,0,/empty/);
compare('one',1,0,/Missing live event/);
const sample = fs.readFileSync(path.join(__dirname, '../examples/H01_encounters.csv'), 'utf8');
assert.equal(elements['file-preview'].textContent, sample.trim().replaceAll('\r\n','\n'));
click('add');
check(9,1,1);
assert.match(elements.alert.textContent,/High occupancy/);
compare('one',1,1,/Matched once/);
compare('empty',0,0,/Missing CSV row/);
compare('correction',1,1,/Correction applied at v2 · 09:55/);
compare('conflict',1,0,/Quarantined/);
click('repeat');
check(9,2,1);
compare('duplicate',2,1,/Matched once/);
select('q','beds');
assert.match(elements.answer.textContent,/1 of 10/);
click('add');
click('add');
check(10,3,2);
compare('two',2,2,/ENC-010 · Matched once/);

// A discharge is keyed by encounter, independent of admission order.
select('discharge','ENC-009');
click('remove');
check(9,3,2);
assert.match(elements.beds.innerHTML,/B09<small>Free/);
assert.match(elements.beds.innerHTML,/B10<small>ENC-010/);
assert.equal(elements.discharge.value, 'ENC-010');
click('repeat');
check(9,3,2);
assert.match(elements.beds.innerHTML,/B10<small>ENC-010/);
assert.match(elements.log.textContent, /ignored/);
compare('two',2,2,/ENC-009 · Matched once/);
click('add');
check(10,4,3);
assert.match(elements.beds.innerHTML,/B09<small>ENC-011/);
context.receive({event_id:'EV-OTHER',id:'ENC-009',type:'DISCHARGE'});
context.receive({event_id:'EV-UNKNOWN',id:'ENC-999',type:'DISCHARGE'});
check(10,4,3);
compare('two',2,2,/ENC-011 · Missing CSV row/);
select('discharge','ENC-011');
click('remove');
click('repeat');
check(9,4,3);
click('remove');
click('remove');
check(8,4,3);
select('q','unknown');
assert.match(elements.answer.textContent,/could not find/);
click('reset');
check(8,0,0);
assert.match(elements.answer.textContent,/section 2/);

// Same encounter number at another hospital must never confirm the local stay.
const v1=context.readSample('one')[0];
const v2=context.readSample('correction')[0];
const mismatch=context.readSample('conflict')[0];
const other={...v1,hospital:'H02'};
const run=context.reconcile;
assert.equal(run([v1],[other]).confirmed.size,0);
assert.equal(run([v1,v1,other],[v1,v1,other]).confirmed.size,2);
assert.equal(run([v1,v2],[v1]).confirmed.get('H01/ENC-009').version,2);
assert.equal(run([v1],[v2,v1]).confirmed.get('H01/ENC-009').time,v2.time);
assert.equal(run([v1],[v1,mismatch]).confirmed.size,0);
assert.equal(run([v1,mismatch],[v1]).confirmed.size,0);
assert.equal(run([v1],[{...v1,time:'2026-04-06T04:30:00Z'}]).confirmed.size,1);
for (const invalid of [{bed:'B99'}, {version:2.5}, {time:'not a timestamp'}, {status:'UNKNOWN'}]) {
  const rejected = run([v1,other],[{...v2,...invalid},other]);
  assert.equal(rejected.confirmed.has('H01/ENC-009'),false);
  assert.equal(rejected.confirmed.has('H02/ENC-009'),true);
  assert.match(rejected.findings[0],/Quarantined. Invalid admission data/);
}
// An old delivery cannot reopen a stay, even with the bed still free.
click('add');
click('add');
select('discharge','ENC-009');
click('remove');
click('repeat');
check(9,2,2);
context.receive({event_id:'EV-H01-009-01',type:'ADMIT',id:'ENC-009'});
assert.match(elements.log.textContent,/Replay ignored/);
check(9,3,2);
context.receive({event_id:'EV-NEW',type:'ADMIT',id:'ENC-009'});
assert.match(elements.log.textContent,/Duplicate stay/);
context.receive({event_id:'EV-H01-009-02',type:'DISCHARGE',id:'ENC-010'});
assert.match(elements.log.textContent,/Conflicting event ID/);
check(9,3,2);
assert.match(elements.beds.innerHTML,/B09<small>Free/);
assert.match(elements.beds.innerHTML,/B10<small>ENC-010/);
compare('two',2,2,/Matched once/);
click('add');
assert.match(elements.beds.innerHTML,/B09<small>ENC-011/);
for (const date of ['2026-02-28','2028-02-29','2000-02-29']) {
  assert(context.validAdmission({...v1,time:date+'T10:00:00+05:30'}));
}
assert(context.validTimestamp('2026-04-06T04:30:00Z'));
for (const time of [
  ...['2026-02-29','2026-02-30','2026-04-31','2026-13-01','1900-02-29','0000-01-01',
      '2026-00-01','2026-01-00'].map(date => date+'T10:00:00+05:30'),
  ...['25:00:00+05:30','24:00:00Z','10:60:00Z','10:00:60Z','10:00:00',
      '10:00:00+24:00','10:00:00-04:60','10:00:00.123Z'].map(t => '2026-04-06T'+t)
]) {
  assert.equal(context.validAdmission({...v1,time}),false,time);
  const result = run([v1],[v1,{...v2,time}]);
  assert.equal(result.confirmed.size,0,time);
  assert.match(result.findings[0],/Quarantined/);
}
console.log('H01 tests passed for discharge order, replay, bed reuse and all six reconciliation cases.');
