const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
(async()=>{
  let buffer='';
  for await(const part of process.stdin)buffer+=part;
  const {users,release}=JSON.parse(buffer);
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try{
    for(const [role,views] of Object.entries({operations:['Overview','Inventory','Labs','Forecast'],analyst:['Data quality'],finance:['Revenue','Claims']})){
      const page=await browser.newPage();
      page.setDefaultTimeout(8000);
      await page.goto('http://127.0.0.1:3000');
      await page.getByLabel('Username').fill(role);
      await page.getByLabel('Password').fill(users[role]);
      await page.getByRole('button',{name:'Continue'}).click();
      for(const view of views){
        await page.getByRole('button',{name:view,exact:true}).click();
        await page.getByText(release,{exact:true}).first().waitFor();
        if(view==='Forecast'){
          assert.equal(await page.locator('small').filter({hasText:/^forecast$/}).count()===7,true);
          await page.getByText('2026-04-13',{exact:true}).first().waitFor();
        }
        if(view==='Labs')await page.getByText('4.6',{exact:true}).waitFor();
        if(view==='Revenue')await page.getByText('0.8',{exact:true}).waitFor();
      }
      if(role==='operations'){
        assert.equal(await page.getByRole('button',{name:'Claims',exact:true}).count(),0);
        const denied=await page.request.get('http://127.0.0.1:3000/v1/claims');
        assert.equal(denied.status(),403);
      }
      await page.getByRole('button',{name:'Sign out'}).click();
      await page.getByLabel('Username').waitFor();
      await page.close();
    }
    console.log('::notice::Chrome verified all seven published report views and role denial');
  } finally {await browser.close();}
})().catch(err=>{console.error('ReportError: '+err.name);process.exitCode=1});
