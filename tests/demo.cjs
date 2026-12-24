// Exercise the offline example against a small in-memory document.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const html = fs.readFileSync(path.join(__dirname, '../CareOps360_H01_demo.html'), 'utf8');
const elements = Object.fromEntries(Array.from(html.matchAll(/id="([^"]+)"/g), m => [m[1], {}]));
const document = {getElementById: id => elements[id]};
vm.runInNewContext(html.match(/<script>([\s\S]+)<\/script>/)[1], {document});
function click(id) {
  if (!elements[id].disabled) elements[id].onclick();
}
function check(n, ...expected) {
  assert.equal(elements.count.textContent, n+' occupied · '+(10-n)+' available · '+n*10+'%');
  assert.deepEqual(['raw','unique','rows','gold'].map(k=>Number(elements[k].textContent)), expected);
}
check(8,0,0,0,0);
click('add');click('repeat');check(9,2,1,0,0);
assert.match(elements.alert.textContent,/High occupancy/);
click('merge');click('merge');check(9,2,1,1,1);
elements.q.value='beds';elements.q.onchange();
assert.match(elements.answer.textContent,/1 of 10/);
click('add');click('add');click('merge');check(10,3,2,2,2);
click('remove');click('repeat');check(9,3,2,2,2);
click('remove');click('remove');check(8,3,2,2,2);
elements.q.value='unknown';elements.q.onchange();
assert.match(elements.answer.textContent,/could not find/);
click('reset');check(8,0,0,0,0);
assert.match(elements.answer.textContent,/section 2/);
console.log('H01 demo checks passed.');
