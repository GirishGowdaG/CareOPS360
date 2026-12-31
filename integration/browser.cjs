// Run only on the disposable CI runner. The test token arrives through stdin.
const { chromium } = require('playwright-core');
const { createInterface } = require('node:readline');
const assert = require('node:assert/strict');
(async () => {
  const input = createInterface({input: process.stdin})[Symbol.asyncIterator]();
  const browser = await chromium.launch({channel:'chrome',headless:true});
  try {
    const page = await browser.newPage();
    let requests = 0;
    await page.route('**/v1/live/events', route => {
      requests++;
      return requests === 1 ? route.abort() : route.continue();
    });
    await page.goto('http://127.0.0.1:3000');
    await page.getByLabel('Access token').fill((await input.next()).value);
    await page.getByRole('button',{name:'Continue'}).click();
    await page.getByRole('button',{name:'Capacity',exact:true}).click();
    const count = n => page.getByRole('heading',{name:n+' of 10 beds occupied'}).waitFor({timeout:15000});
    await count(9);
    await page.getByText(/Disconnected/).waitFor({timeout:10000});
    console.log('ready');
    for (const target of [8,9,9,8]) {
      const seq = (await input.next()).value;
      await page.locator('article').filter({has:page.getByText('seq',{exact:true})}).getByText(seq,{exact:true}).waitFor({timeout:15000});
      await count(target);
      console.log('seen');
    }
    assert.ok(requests >= 2);
    await page.getByRole('button',{name:'Sign out'}).click();
    await page.getByLabel('Access token').waitFor();
  } finally {
    await browser.close();
    process.stdin.destroy();
  }
})().catch(err => {console.error(err.name); process.exitCode=1;});
