import {chromium} from 'playwright-core'
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'
const b=await chromium.launch({channel:'chrome',headless:true,args:['--enable-gpu','--no-first-run','--disable-background-timer-throttling','--disable-renderer-backgrounding','--enable-unsafe-swiftshader']})
try{
 const p=await b.newPage({offline:true,reducedMotion:'reduce',viewport:{width:1450,height:920}})
 p.on('pageerror',e=>console.error(e.message))
 p.on('console',m=>{if(m.type()==='error'||m.type()==='warning')console.log(m.type(),m.text().slice(0,220))})
 await p.goto(pathToFileURL(resolve('Storm.html')).href)
 await p.waitForFunction(()=>document.querySelector('#loading').hidden||document.querySelector('#loading p').innerText.includes('could not'),undefined,{timeout:30000})
 console.log(await p.locator('#loading p').textContent(),await p.locator('#clock').textContent())
 if(!await p.locator('#loading').isHidden())throw Error('Failed startup')
 async function image(name){
  await p.waitForTimeout(240)
  await p.screenshot({path:'.staging/'+name+'.jpg',quality:94})
 }
 async function tab(tag){await p.click('nav [data-go='+tag+']')}
 await image('storm-end')
 const seek=t=>p.locator('#time').evaluate((el,t)=>{el.value=t;el.dispatchEvent(new Event('input'))},t)
 await seek(12.14);await image('storm-first')
 await tab('book');await image('storm-book')
 await p.click('#playPair');await image('storm-pins')
 await p.setViewportSize({width:390,height:844});await image('storm-pins-phone')
 await tab('book');await image('storm-book-phone')
 await p.setViewportSize({width:1450,height:920});await tab('deck')
 if(!process.argv.includes('brief')){
  await tab('map');await image('storm-grid')
  await tab('scores');await image('storm-data')
  await tab('academy');await image('storm-train')
  await p.click('#begin')
  await p.waitForFunction(()=>!document.querySelector('#begin').hidden,undefined,{timeout:120000})
  console.log(await p.locator('#stageNote').textContent(),await p.locator('#testResult').textContent())
  await image('storm-trained')
  await tab('deck')
  for(const [width,height,key] of [[1366,768,'small'],[1024,768,'mid'],[390,844,'phone'],[360,740,'tiny'],[820,1054,'ipad'],[844,390,'horiz']]){
    await p.setViewportSize({width,height});await seek(21);await image('storm-'+key)
    if(width===390)for(const tag of ['map','academy','scores','deck']){await tab(tag);await image('storm-mobile-'+tag)}
  }
 }
}finally{await b.close()}
