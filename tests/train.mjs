import {chromium} from 'playwright-core';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--enable-gpu','--no-first-run','--disable-background-timer-throttling','--disable-renderer-backgrounding','--enable-unsafe-swiftshader']});
const errors=[];
let start=Date.now();
try{
 const url=process.argv[2];
 const page=await browser.newPage({viewport:{width:1360,height:880},offline:!url,acceptDownloads:true});
 page.on('console',m=>{if(m.type()==='error')console.log(m.text().slice(0,350))});
 page.on('pageerror',m=>{errors.push(String(m));console.error(m)});
 const L=s=>page.locator('#'+s);
 const image=async name=>page.screenshot({path:'.staging/coach-'+name+'.jpg',quality:93});
 const click=s=>L(s).click({timeout:6000});
 const boot=async()=>{
    await L('boot').waitFor({state:'hidden',timeout:27000});
    await page.locator('nav button[data-tab=lab]').click();
    await click('openCoach');
 };
 const result=async()=>{
    await click('flyPilot');
    await page.waitForFunction(()=>document.getElementById('idName').textContent==='My pilot',null,{timeout:10000});
    await L('seek').evaluate(el=>{el.value=1050;el.dispatchEvent(new Event('input'))});
    await L('arrived').waitFor({state:'visible'});
    return [await L('verdict').textContent(),await L('outcome').textContent(),await L('readTime').textContent()]
 };
 await page.goto(url||pathToFileURL(path.resolve('SpaceQuacks.html')).toString());await boot();
 await click('startCoach');
 let last=0;
 for(let i=0;i<300;i++){
    await page.waitForTimeout(1200);
    let status=await L('coachStatus').textContent();
    if(await L('coachWarning').isVisible())throw Error(await L('coachWarning').textContent());
    if(status==='Complete')break;
    if(i>0&&status==='Stopped')throw Error('Unexpected worker termination');
    if(i%6===0)console.log(status,await L('coachCaption').textContent(),((Date.now()-start)/1000).toFixed(2)+' s');
    if(i===4)await image('running');
 }
 assert.equal(await L('coachStatus').textContent(),'Complete');
 assert.equal(await L('seedCoach').inputValue(),'2026');
 assert.match(await L('coachCaption').textContent(),/Seed 2026/);
 console.log('Held-out',await L('classStats').textContent());await image('result');
 let saving=page.waitForEvent('download');await click('savePilot');let file=await saving;
 const dest=path.resolve('.staging','trained-browser.json');await file.saveAs(dest);
 const data=JSON.parse(readFileSync(dest));
 assert.equal(data.history.length,24);assert.equal(data.weights.length,26);assert.equal(data.test.cases,128);
 console.log('Final pilot',data.best.generation,'flights',data.flights,'first training catch',data.first);
 let before=await result();console.log('Before reload',before);
 await page.reload();await boot();await L('pilotFile').setInputFiles(dest);
 await L('flyPilot').waitFor({state:'visible'});await page.setViewportSize({width:390,height:844});await image('mobile');
 let after=await result();assert.deepEqual(before,after);console.log('Reload matched',after);
 await page.locator('nav button[data-tab=lab]').click();
 await page.evaluate(()=>{document.getElementById('startCoach').click();document.getElementById('stopCoach').click()});
 assert.equal(await L('coachStatus').textContent(),'Stopped');
 assert.equal(await L('flyPilot').isVisible(),true);
 assert.match(await L('classStats').textContent(),/128 of 128/);
 await click('startCoach');await page.waitForTimeout(2100);await click('stopCoach');
 await page.waitForTimeout(1000);assert.equal(await L('coachStatus').textContent(),'Stopped');
 if(errors.length)throw Error(errors.join('\n'));
 console.log('Time',((Date.now()-start)/1000).toFixed(2)+' s')
} finally{await browser.close()}
