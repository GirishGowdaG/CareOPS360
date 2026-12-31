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
    page.on('request', req => { if(req.url().endsWith('/v1/live/events')) requests++; });
    await page.route('**/v1/live/events', route => route.abort(), {times:1});
    await page.goto('http://127.0.0.1:3000');
    await page.getByLabel('Username').fill('operator');
    await page.getByLabel('Password').fill((await input.next()).value);
    await page.getByRole('button',{name:'Continue'}).click();

    const count = n => page.getByRole('heading',{name:n+' of 10 beds occupied'}).waitFor({timeout:15000});
    await count(9);
    await page.getByText(/Disconnected/).waitFor({timeout:10000});
    console.log('ready');
    for (const target of [8,9,9,8,...Array.from({length:100},(_,i)=>i%2?8:9)]) {
      const seq = (await input.next()).value;
      try {
        await page.locator('h2[data-sequence="'+seq+'"]').waitFor({timeout:15000});
      } catch(err) {
        const actual = await page.locator('h2').getAttribute('data-sequence',{timeout:1000});
        const connected = await page.getByText('Connected',{exact:true}).isVisible();
        console.error('BrowserError: wanted '+seq+' received '+actual+' requests '+requests+' connected '+connected);
        throw err;
      }
      await count(target);
      console.log('seen');
    }
    assert.ok(requests >= 2);
    await page.getByRole('button',{name:'Sign out'}).click();
    await page.getByLabel('Password').waitFor();
  } finally {
    await browser.close();
    process.stdin.destroy();
  }
})().catch(err => {console.error(err.name); process.exitCode=1;});
