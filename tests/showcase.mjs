// Test the actual local MP4 playback, synchronized descriptions and launch links.
import {chromium} from 'playwright-core'
import fs from 'node:fs'
import path from 'node:path'
import {pathToFileURL,fileURLToPath} from 'node:url'
import assert from 'node:assert/strict'
const root=path.resolve(process.argv[2]||'.')
const at=f=>pathToFileURL(path.join(root,f)).href
const browser=await chromium.launch({channel:process.env.SQ_BROWSER||'chrome',headless:true,args:['--enable-gpu','--mute-audio','--enable-unsafe-swiftshader']})
const page=await browser.newPage({offline:true,viewport:{width:1440,height:900}})
const errors=[],remote=[]
page.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,250))})
page.on('request',r=>{if(/^https?:/.test(r.url()))remote.push(r.url())})
page.on('pageerror',e=>errors.push(e.message))
page.setDefaultTimeout(30000)
const $=s=>page.locator(s)
const shot=name=>page.screenshot({path:'.staging/screen-'+name+'.jpg',quality:94})
const sizes=[[1440,900],[1366,768],[1280,720],[1024,768],[912,1368],[844,390],[768,1024],[430,932],[390,844],[360,740],[320,568]]
const stats={offline:true,browser:browser.version(),films:[],sizes,links:0}
async function checkPage(label){
 const files=await page.locator('a[href]').evaluateAll(links=>links.map(a=>a.href).filter(s=>s.startsWith('file:')))
 for(const file of files){assert.ok(fs.statSync(fileURLToPath(file)).isFile(),file);stats.links++}
 for(const [width,height] of sizes){
   await page.setViewportSize({width,height})
   await page.evaluate(()=>document.fonts.ready)
   const [w,y,n]=await page.evaluate(()=>[document.documentElement.scrollWidth,document.documentElement.scrollHeight,
     [...document.querySelectorAll('button, h1, .nav, .strap, .actions')].filter(n=>n.clientWidth&&n.scrollWidth>n.clientWidth+2).map(n=>n.className)])
   assert.ok(w<=width+1,label+' at '+width+' has width '+w)
   assert.deepEqual(n,[])
   if(width===1440||width===390||width===1280)await shot(label+'-'+width)
   if(width>=1000&&['early','wind','six'].includes(label))assert.ok(y<=height+80,label+' too tall at '+width+' '+y)
 }
 await page.setViewportSize({width:1440,height:900})
 assert.deepEqual(errors,[]);assert.deepEqual(remote,[])
}
async function movie(label,cues){
 const target=label==='early'?'Early-Trim':label==='six'?'Six-Readings':'Wind-Check'
 const expected=label==='early'?'#pair-142':label==='six'?'#reflex-2017':''
 await $('#'+label).click()
 assert.equal(await $('#replay').getAttribute('href'),'Storm.html'+expected)
 assert.equal(await $('#videoFile').getAttribute('href'),'Watch/'+target+'-X.mp4')
 assert.equal(await $('#captions').getAttribute('href'),'Watch/'+target+'.srt')
 await page.waitForFunction(()=>document.getElementById('movie').readyState>=1)
 await checkPage(label)
 await $('#movie').evaluate(v=>{v.textTracks[0].mode='hidden';v.muted=true})
 await page.waitForFunction(n=>document.getElementById('movie').textTracks[0].cues?.length===n,cues)
 const m=await $('#movie').evaluate(v=>({width:v.videoWidth,height:v.videoHeight,duration:v.duration,
    first:v.textTracks[0].cues[0].startTime,last:Array.from(v.textTracks[0].cues).at(-1).endTime,cues:v.textTracks[0].cues.length}))
 assert.equal(m.width,1080);assert.equal(m.height,1350);assert.ok(Math.abs(m.duration-24)<.03)
 assert.equal(m.first,0);assert.equal(m.last,24);assert.equal(m.cues,cues)
 await $('#play').click()
 await page.waitForFunction(()=>document.getElementById('movie').currentTime>.2)
 const spot=label==='early'?15.6:17.2
 await $('#movie').evaluate((v,s)=>{v.pause();v.currentTime=s;v.textTracks[0].mode='showing'},spot)
 await page.waitForFunction(()=>{const v=document.getElementById('movie');return !v.seeking&&v.readyState>=2&&v.textTracks[0].activeCues?.length===1})
 await page.waitForTimeout(180)
 await shot(label+'-play')
 const text=await $('#movie').evaluate(v=>v.textTracks[0].activeCues[0].text)
 assert.ok(text.includes(label==='early'?'17.0 cm':'deadline'),text)
 await $('#movie').evaluate(v=>{v.textTracks[0].mode='disabled';v.currentTime=23.7;return v.play()})
 await page.waitForFunction(()=>document.getElementById('movie').ended)
 await $('#play').waitFor({state:'visible'})
 console.log('PASS',label,'captions',cues,'dimensions and playback')
 stats.films.push({label,...m})
}
try{
 await page.goto(at('Play.html'))
 await movie('early',11);await movie('wind',12);await movie('six',12)
 await $('#replay').click()
 await page.waitForFunction(()=>document.getElementById('loading')?.hidden&&document.getElementById('flightNo')?.textContent==='#02017',null,{timeout:90000})
 assert.equal(await $('#left select').inputValue(),'Level')
 assert.equal(await $('#right select').inputValue(),'Reflex')
 await page.goto(at('Play.html')+'#six')
 assert.equal(await $('#six').getAttribute('aria-pressed'),'true')
 await $('#early').click()
 await page.waitForFunction(()=>document.getElementById('movie').currentTime===0)
 await $('#replay').click()
 await page.waitForFunction(()=>document.getElementById('loading')?.hidden&&document.getElementById('flightNo')?.textContent==='#00142',null,{timeout:90000})
 assert.equal(await $('#left select').inputValue(),'LateTrim')
 assert.equal(await $('#right select').inputValue(),'Level')
 await page.goto(at('Play.html')+'#wind')
 assert.equal(await $('#wind').getAttribute('aria-pressed'),'true')
 await $('.train').click()
 await page.waitForFunction(()=>document.getElementById('loading')?.hidden&&document.getElementById('academy')?.hidden===false,null,{timeout:90000})
 await page.goto(at('Evidence/Storm/REPORT.html'))
 await checkPage('study')
 assert.ok(await $('article table').count()>=6)
 assert.ok((await $('article').innerText()).includes('2,139'))
 await page.goto(at('Notices/README.html'));await checkPage('credits')
 assert.equal(await $('h1').count(),1)
 assert.deepEqual(errors,[]);assert.deepEqual(remote,[])
 console.log('PASS film launch, training, results and credits.',stats.links,'local links. No remote requests.')
 if(root===process.cwd())fs.writeFileSync('Evidence/Storm/showcase-check.json',JSON.stringify(stats,null,2)+'\n')
}catch(e){
 await shot('failure')
 console.error(errors,remote,await page.evaluate(()=>Array.from(document.querySelector('video')?.textTracks||[]).map(t=>({mode:t.mode,n:t.cues?.length}))))
 throw e
}finally{await browser.close()}
