import {chromium} from 'playwright-core';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {mkdirSync} from 'node:fs';
import assert from 'node:assert/strict';
mkdirSync('.staging',{recursive:true});
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--enable-gpu','--no-first-run','--enable-unsafe-swiftshader']});
const errors=[];
try{
 const url=process.argv[2];
 const page=await browser.newPage({viewport:{width:1440,height:890},offline:!url});
 page.on('console',m=>{if(m.type()==='error'){console.error(m.text().slice(0,600));errors.push(m.text().slice(0,300))}});
 page.on('pageerror',m=>{errors.push(String(m));console.error(m)});
 const L=s=>page.locator('#'+s);
 const image=async name=>page.screenshot({path:'.staging/sky-'+name+'.jpg',quality:96});
 const click=s=>L(s).click({timeout:6400});
 const jump=async (id,n)=>{await L(id).evaluate((el,n)=>{el.value=n;el.dispatchEvent(new Event('input'))},n);await page.waitForTimeout(380)};
 const enter=async()=>{
    await page.locator('nav button[data-tab=lab]').click();
    await click('openCloud');
    await page.waitForFunction(()=>document.getElementById('cloudDone').textContent!=='0',null,{timeout:17000})
 };
 await page.goto(url||pathToFileURL(path.resolve('SpaceQuacks.html')).toString());
 await L('boot').waitFor({state:'hidden',timeout:27000});
 await enter();
 await jump('cloudSeek',367);
 await image('cloud');
 let who=await L('cloudWho').textContent();assert.match(who,/06523/);
 await click('cloudNext');assert.match(await L('cloudWho').textContent(),/06524/);
 await click('cloudPrev');await click('cloudRef');
 const box=await L('cloudInk').boundingBox();
 let x=box.x+box.width/2,y=box.y+box.height/2;
 await page.mouse.move(x,y);await page.mouse.down();await page.mouse.move(x+117,y+28,{steps:7});await page.mouse.up();
 await page.mouse.wheel(0,-135);await page.mouse.click(x,y);await page.waitForTimeout(180);
 assert.notEqual(await L('cloudWho').textContent(),who);
 console.log('Picked',await L('cloudWho').textContent(),await L('cloudWhat').textContent());
 await click('cloudRef');await click('cloudReset');
 await jump('cloudSeek',1050);
 assert.equal(await L('cloudDone').textContent(),'10,000');
 await image('complete');
 await click('cloudFly');
 await L('cloud').waitFor({state:'hidden'});
 await page.waitForFunction(()=>document.getElementById('course').textContent==='First flight',null,{timeout:5400});
 assert.match(await L('idName').textContent(),/Duck/);
 await page.setViewportSize({width:390,height:844});
 await enter();await jump('cloudSeek',461);await image('mobile');
 await click('cloudPlus');await click('cloudMinus');
 await page.setViewportSize({width:844,height:390});await page.waitForTimeout(550);await image('phonewide');
 await page.setViewportSize({width:1366,height:768});
 await click('cloudLeader');
 await page.waitForFunction(()=>document.getElementById('course').textContent.includes('Champion'),null,{timeout:7000});
 await jump('seek',1050);await L('arrived').waitFor({state:'visible',timeout:6500});
 assert.equal(await L('readTime').textContent(),'T+ 15.38');
 assert.match(await L('verdict').textContent(),/Booster caught/);
 console.log(await L('readTime').textContent(),await L('verdict').textContent(),await L('outcome').textContent());
 await image('champion');assert.deepEqual(errors,[])
}finally{await browser.close()}
