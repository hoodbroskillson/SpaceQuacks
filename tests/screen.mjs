import {chromium} from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
const b=await chromium.launch({channel:'chrome',headless:true,args:['--enable-gpu','--no-first-run','--disable-background-timer-throttling','--disable-renderer-backgrounding','--enable-unsafe-swiftshader']});
const errors=[];
const offline=process.argv[2]!=='server';
try{
 const page=await b.newPage({viewport:{width:1440,height:920},offline});
 page.on('console',m=>{if(['error','warning'].includes(m.type()))console.log(m.text().slice(0,400))});
 page.on('pageerror',m=>{console.log(m);errors.push(String(m))});
 const wait=t=>page.waitForTimeout(t);
 const img=async name=>{await wait(350);await page.screenshot({path:'.staging/ui-'+name+'.jpg',quality:93})};
 const click=async s=>page.locator('#'+s).click({timeout:3200});
 const seek=async t=>{await page.locator('#seek').evaluate((el,v)=>{el.value=Number(v)*50;el.dispatchEvent(new Event('input'))},t)};
 await page.goto(offline?pathToFileURL(path.resolve('SpaceQuacks.html')).toString():'http://127.0.0.1:8457/');
 try {await page.waitForFunction(()=>document.querySelector('#boot').hidden,null,{timeout:22000})}
 catch(e){console.log(await page.locator('#boot').innerText());throw e}
 console.log('Ready',await page.locator('#tagGen').innerText());
 await seek(8.16);await img('flight');
 await page.getByText('Training',{exact:true}).click();await wait(720);await img('lab');
 await page.getByText('Results',{exact:true}).click();await img('results');
 await click('compare');await wait(300);await seek(4.74);await img('pair');
 await click('settings');await img('settings');
 await click('dismiss');
 await page.getByText('Results',{exact:true}).click();await click('failure');await wait(400);await seek(21);await img('miss');
 console.log('Stress',await page.locator('#verdict').textContent());
 await click('settings');await page.selectOption('#eventChoice','0');await page.fill('#seed','42');await page.click('#options .primary');
 await wait(400);await seek(4);await click('flip');await wait(470);await seek(5.35);await img('flipped');
 console.log('Remap',await page.locator('#direction').textContent());
 await seek(9);await page.setViewportSize({width:390,height:844});await img('phone');
 await page.setViewportSize({width:1280,height:720});await img('laptop');
 await click('settings');await page.selectOption('#pilotChoice','me');await page.click('#options .primary');
 await wait(300);await page.keyboard.down('ArrowUp');await wait(620);await page.keyboard.up('ArrowUp');await img('stick');
 console.log('Manual',await page.locator('#power').textContent());
 await click('again');await wait(200);
 if(errors.length)throw Error(errors.join('\n'));
}finally{await b.close()}
