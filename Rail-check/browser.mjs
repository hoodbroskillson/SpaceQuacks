import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import {pathToFileURL} from 'node:url'
import {gunzipSync} from 'node:zlib'
import {createHash} from 'node:crypto'
const preview=process.argv.includes('--preview'),smoke=process.argv.includes('--look')
const base=path.resolve(process.argv.slice(2).find(s=>s.endsWith('.html'))||(preview?'.staging/rail/rail-preview.html':'Rail-check/Rails.html'))
const href=pathToFileURL(base).href
const channel=process.env.SQ_BROWSER||'chrome'
const b=await chromium.launch({channel,headless:true,args:['--enable-gpu','--enable-unsafe-swiftshader','--mute-audio']})
const ctx=await b.newContext({acceptDownloads:true,offline:true,viewport:{width:1440,height:900}})
const page=await ctx.newPage()
const remote=[],errors=[]
ctx.on('request',r=>{if(/^https?:/.test(r.url()))remote.push(r.url())})
function register(p){
 p.on('pageerror',err=>errors.push(err.message))
 p.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,300))})
}
register(page)
page.setDefaultTimeout(30000)
const find=s=>page.locator(s),elem=k=>find('#'+k),txt=k=>elem(k).innerText()
const shot=async name=>{await page.waitForTimeout(80);await page.screenshot({path:'.staging/rails-'+name+'.jpg',quality:92})}
const eq=assert.equal
const num=v=>v.toLocaleString('en-US')
const signed=v=>(v<0?'−':v>0?'+':'')+num(Math.abs(v))
const status=async()=>{eq(await elem('lab').isVisible(),true);assert.deepEqual(errors,[]);assert.deepEqual(remote,[])}
async function open(){
 await page.waitForFunction(()=>document.getElementById('loading').hidden||document.querySelector('#verified').textContent.includes('failed'))
 await status()
}
async function sizes(){
 const all=[1440,1366,1280,1101,1024,921,920,844,768,681,680,520,430,390,360,320]
 for(const width of all){
  await page.setViewportSize({width,height:width===1366?768:width<680?844:900})
  const d=await page.evaluate(()=>[document.documentElement.scrollWidth,...Array.from(document.querySelectorAll('.card,.row,.floor,.timings,.controls,.caseTop,.top,.tools')).filter(el=>el.scrollWidth>el.clientWidth+1).map(n=>n.className)])
  assert.ok(d[0]<=width+1&&d.length===1,'Layout at '+width+' '+d.join(','))
  if([1440,1366,921,390,320].includes(width))await shot('plot-'+width)
  if(width===390){
    await elem('right').scrollIntoViewIfNeeded()
    await shot('timeline-phone')
    await page.evaluate(()=>window.scrollTo(0,0))
  }
 }
 await page.setViewportSize({width:1440,height:900})
}
async function enter(id){await elem('caseId').fill(String(id));await elem('caseId').press('Enter')}
try{
 await page.goto(href)
 await open()
 await page.evaluate(()=>document.fonts.ready)
 eq(await elem('caseId').inputValue(),preview?'00142':'07423')
 const data=JSON.parse(await elem('data').textContent())
 const keys=Object.keys(data.panels)
 if(!preview){
   eq(keys.length,8);eq(await txt('verified'),'38,912 PAIRS CHECKED')
   const summary=JSON.parse(fs.readFileSync('Rail-check/summary.json'))
   const facts=structuredClone(data.panels)
   for(const q of Object.values(facts)){
     const ab=gunzipSync(Buffer.from(q.compressed,'base64'))
     eq(ab.length,100*q.counts.n)
     eq(createHash('sha256').update(ab).digest('hex'),q.sha256)
     delete q.compressed
   }
   assert.deepEqual(facts,summary)
 }
 await sizes()
 console.log('PASS 16 sizes, first flight, data verification and offline load')
 if(!preview){
   eq(await elem('five').getAttribute('aria-pressed'),'true')
   eq(await find('#quick button[aria-pressed="true"]').count(),1)
   eq(await elem('group').inputValue(),'reversal')
   eq(await find('[data-mode="4"]').getAttribute('aria-pressed'),'true')
   const times=await find('#pairView dd').allTextContents()
   for(const v of ['1.6575 s','0.445 s','51.4 cm','28.4 cm'])assert.ok(times.includes(v),v+' expected, got '+times)
   assert.match(await txt('note'),/42 cm/)
   await elem('movie').click()
   await page.waitForFunction(()=>document.getElementById('film').currentTime>.1||document.getElementById('film').error)
   const clip=await elem('film').evaluate(v=>[v.videoWidth,v.videoHeight,v.duration,v.textTracks.length,v.textTracks[0].cues.length,v.textTracks[0].cues[11].endTime])
   assert.deepEqual(clip,[1080,1350,24,1,12,24])
   eq(await elem('movieWarn').isVisible(),false)
   await elem('captions').click()
   await page.waitForFunction(()=>document.getElementById('captions').getAttribute('aria-pressed')==='true')
   await elem('film').evaluate(v=>{v.pause();v.currentTime=18.85})
   await page.waitForFunction(()=>!document.getElementById('film').seeking)
   assert.match(await elem('film').evaluate(v=>v.textTracks[0].activeCues[0].text),/1\.6575/)
   await shot('theatre-captions')
   await elem('captions').click()
   await page.keyboard.press('Escape')
   await page.waitForFunction(()=>document.activeElement.id==='movie')
   eq(await elem('theatre').isVisible(),false)
   for(const [width,height] of [[320,550],[390,844],[640,320],[1366,768]]){
     await page.setViewportSize({width,height})
     await elem('movie').click()
     await elem('film').evaluate(v=>{v.pause();v.currentTime=21.6})
     await page.waitForFunction(()=>!document.getElementById('film').seeking)
     const layout=await elem('theatre').evaluate(d=>[d.clientWidth,d.scrollWidth,d.clientHeight,d.scrollHeight])
     assert.ok(layout[0]+1>=layout[1],'Dialog width '+width+' '+layout)
     await shot('theatre-'+width)
     await elem(width===390?'compare':'dismiss').click()
     await page.waitForFunction(id=>document.activeElement.id===id,width===390?'caseId':'movie')
     eq(await elem('film').evaluate(v=>v.paused),true)
   }
   await page.setViewportSize({width:1440,height:900})
   await page.evaluate(()=>window.scrollTo(0,0))
   console.log('PASS #07423 times, playback, captions, movie focus, phone and landscape')
 }
 if(!smoke){
   let records=0
   for(const [name,g] of Object.entries(data.panels)){
     await elem('group').selectOption(name)
     const n=g.counts.n
     await enter(n);await elem('next').click();eq(await elem('caseId').inputValue(),'00001')
     await elem('prev').click();eq(+await elem('caseId').inputValue(),n)
     await enter(n+1);eq(+await elem('caseId').inputValue(),n)
     await enter(0);eq(+await elem('caseId').inputValue(),n)
     await enter(1)
     assert.deepEqual(await find('.floor dd').allTextContents(),[g.counts.common,g.counts.pair,g.counts.independent].map(signed))
     for(let i=0;i<5;i++){
       await find('[data-mode="'+i+'"]').click()
       const q=g.modes[i]
       assert.deepEqual(await find('#stats dd').allTextContents(),[num(q.baseline),num(q.pilot),signed(q.net),num(q.newContacts)])
       eq(await find('[data-mode="'+i+'"]').getAttribute('aria-pressed'),'true')
       if(q.loss){
         await elem('lost').click()
         eq(await find('.outcome').nth(0).textContent(),'Held')
         assert.notEqual(await find('.outcome').nth(1).textContent(),'Held')
       }
       eq(await elem('lost').isDisabled(),!q.loss)
       eq(await elem('saved').isDisabled(),!q.gain)
       if(q.gain){
         await elem('saved').click()
         eq(await find('.outcome').nth(1).textContent(),'Held')
         assert.notEqual(await find('.outcome').nth(0).textContent(),'Held')
       }
     }
     eq(await elem('stable').isDisabled(),!g.counts.stableGains)
     if(g.counts.stableGains){
       await elem('stable').click()
       const no=+await elem('caseId').inputValue()
       const r=gunzipSync(Buffer.from(g.compressed,'base64'))
       for(let mode=0;mode<5;mode++){
         const off=(no-1)*100+mode*10
         assert.notEqual(r[off],1);eq(r[off+50],1)
       }
     }
     await elem('changed').click()
     if(g.counts.affectedPairs)assert.match(await txt('caseHint'),/changed from standard/)
     if(name==='gust'||name==='sensor'||name==='reversal')await shot('changed-'+name)
     if(!await elem('save').isVisible())await find('#all summary').click()
     const file=page.waitForEvent('download')
     await elem('save').click()
     const csv=await file
     const payload=fs.readFileSync(await csv.path(),'utf8').trim().split(/\r?\n/)
     eq(payload.length,1+n*10)
     const a=Array.from({length:5},()=>[0,0,0,0,0,0])
     for(let j=1;j<payload.length;j+=2){
        const p=payload[j].split(','),r=payload[j+1].split(',')
        const mode=(j-1)/2%5
        const k=a[mode]
        eq(+p[1],Math.floor((j-1)/10)+1);eq(r[1],p[1])
        eq(p[2],g.modes[mode].mode);eq(p[3],g.base);eq(r[3],g.candidate)
        k[0]+=+p[5];k[1]+=+r[5];k[2]+=+(+r[5]>+p[5]);k[3]+=+(+p[5]>+r[5])
        k[4]+=+(+r[6]>+p[6]);k[5]+=+(+r[7]>+p[7])
        for(const v of [p,r]){
           eq(v.length,13)
           if(+v[5]){
            eq(v[8],'Held');assert.ok(!+v[6]&&!+v[7]&&+v[12]>=.5&&+v[10]<=.75&&+v[11]<=.75)
           }
        }
     }
     for(let i=0;i<5;i++){
       const q=g.modes[i]
       assert.deepEqual(a[i],[q.baseline,q.pilot,q.gain,q.loss,q.newContacts,q.newMissing])
     }
     records+=payload.length-1
     await find('#all summary').click()
     await page.evaluate(()=>window.scrollTo(0,0))
     await status()
     console.log('PASS data and controls',name,n)
   }
   for(const [left,right] of [['gust','flip'],['normal','reversal'],['honest','sensor']]){
     if(!(right in data.panels))continue
     await elem('group').selectOption(left)
     await enter(719);await find('[data-mode="4"]').click()
     await elem('group').selectOption(right)
     eq(await elem('caseId').inputValue(),'00719');eq(await find('[data-mode="4"]').getAttribute('aria-pressed'),'true')
   }
   if(!preview){
    eq(records,389120)
    for(const [key,id,target] of [['trim',142,'#pair-142'],['sensor',1962,''],['reversal',2017,'#reflex-2017'],['reversal',7423,'#reflex-7423']]){
        await find('#quick button[data-id="'+key+'"][data-start="'+id+'"]').click()
        eq(await find('#quick button[aria-pressed="true"]').count(),1)
        eq(+await elem('caseId').inputValue(),id)
        eq(await elem('play').getAttribute('href'),'../Storm.html'+target)
        await shot('film-'+key+'-'+id)
        const win=page.waitForEvent('popup')
        await elem('play').click()
        const popup=await win
        register(popup)
        await popup.waitForFunction(id=>document.getElementById('flightNo')?.textContent==='#'+String(id).padStart(5,'0'),id,{timeout:60000})
        await popup.close()
        await page.bringToFront()
    }
    // Recount the entire reversal panel with a separate CSV-independent byte reader.
    const rev=data.panels.reversal,raw=gunzipSync(Buffer.from(rev.compressed,'base64'))
    let stableGains=0,possibleLosses=0
    for(let n=0;n<rev.counts.n;n++){
      let gains=0,losses=0
      for(let m=0;m<5;m++){
        const base=n*100+m*10,a=raw[base]===1,b=raw[base+50]===1
        gains+=+(b&&!a);losses+=+(a&&!b)
      }
      stableGains+=+(gains===5);possibleLosses+=+(losses>0)
    }
    eq(stableGains,709);eq(possibleLosses,17);eq(stableGains-possibleLosses,rev.counts.pair)
    await page.goto(href+'#reversal-2017-4')
    eq(await elem('group').inputValue(),'reversal')
    eq(await find('.outcome').count(),2)
    assert.ok((await find('.outcome').allTextContents()).every(s=>s!=='Held'))
    await page.reload();await open()
    eq(+await elem('caseId').inputValue(),2017)
    eq(await find('[data-mode="4"]').getAttribute('aria-pressed'),'true')
    await shot('stiff')
    await page.setViewportSize({width:320,height:550})
    for(const name of Object.keys(data.panels)){
       await elem('group').selectOption(name)
       await elem('changed').click()
       const n=await page.evaluate(()=>document.documentElement.scrollWidth)
       assert.ok(n<=321,name+' at 320 measures '+n)
    }
    // Load two bad copies into separate in-memory documents. Neither may reach the lab.
    const original=fs.readFileSync(base,'utf8'),hash=rev.sha256
    assert.ok(original.includes(hash))
    for(const [first,second] of [[hash,'0'.repeat(64)],['"stableGains":709','"stableGains":710']]){
       assert.equal(original.split(first).length,2)
       const blank=await ctx.newPage()
       const local=path.resolve('.staging','rail-altered-'+channel+'.html')
       fs.writeFileSync(local,original.replace(first,second))
       await blank.goto(pathToFileURL(local).href)
       assert.ok(await blank.evaluate(()=>!!crypto.subtle))
       await blank.waitForFunction(()=>document.querySelector('#verified').textContent.includes('failed'))
       eq(await blank.locator('#lab').isVisible(),false)
       await blank.close()
    }
    console.log('PASS all 389,120 CSV rows, four links, stiff-rail failure, mobile, refresh, two bad copies rejected')
   }
 }
 await status()
 console.log('PASS offline',channel,b.version(),errors.length,remote.length)
}catch(e){
 console.error('State',await txt('verified'),await txt('loading'),errors,remote)
 await shot('failure');throw e
}finally{await b.close()}
