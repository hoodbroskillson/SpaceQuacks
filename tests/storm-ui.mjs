// End-to-end checks on the single-file build, network disabled and no server.
import {chromium} from 'playwright-core'
import path from 'node:path'
import {pathToFileURL} from 'node:url'
import fs from 'node:fs'
import assert from 'node:assert/strict'
const b=await chromium.launch({channel:process.env.SQ_BROWSER||'chrome',headless:true,args:['--enable-gpu','--no-first-run','--disable-background-timer-throttling','--disable-renderer-backgrounding','--enable-unsafe-swiftshader']})
const page=await b.newPage({offline:true,acceptDownloads:true,viewport:{width:1472,height:922}})
const errors=[],remote=[],actions=[],browser=b.version()
page.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,400))})
page.on('pageerror',e=>errors.push(e.message))
page.on('request',r=>{if(/^https?:/.test(r.url()))remote.push(r.url())})
page.setDefaultTimeout(12000)
const L=id=>page.locator('#'+id)
const read=id=>L(id).innerText()
const click=id=>L(id).click()
const tab=key=>page.click('nav [data-go='+key+']')
const set=(id,value)=>L(id).selectOption(String(value))
const seek=t=>L('time').evaluate((el,t)=>{el.value=t;el.dispatchEvent(new Event('input'))},t)
const eq=assert.equal
const waitReady=()=>page.waitForFunction(()=>document.querySelector('#loading').hidden,undefined,{timeout:60000})
const shot=async name=>{await page.waitForTimeout(240);await page.screenshot({path:'.staging/checked-'+name+'.jpg',quality:94})}
function pass(label){assert.deepEqual(errors,[]);assert.deepEqual(remote,[]);actions.push(label);console.log('PASS',label)}
async function download(id){
 const promise=page.waitForEvent('download')
 await click(id);const dl=await promise
 const file=await dl.path()
 return fs.readFileSync(file,'utf8')
}
const evidence='Evidence/Storm/'
const metadata=JSON.parse(fs.readFileSync('.staging/stories.json','utf8'))
const href=pathToFileURL(path.resolve(process.argv.slice(2).find(x=>x.endsWith('.html'))||'Storm.html')).href
async function afterTrain(){
 await page.waitForFunction(()=>!document.querySelector('#begin').hidden,undefined,{timeout:150000})
 eq(await read('stageTitle'),'Flight test complete')
 return JSON.parse(await download('exportPilot'))
}
async function responsive(){
 const clipped=[]
 const sizes=[[1536,864],[1366,768],[1280,720],[1050,740],[1024,768],[912,1368],[820,1060],[768,1024],[736,414],[667,375],[844,390],[430,932],[390,844],[375,812],[360,740],[320,568]]
 for(const [width,height] of sizes){
   await page.setViewportSize({width,height});await page.waitForTimeout(120)
   const wrong=await page.evaluate(()=>{
     const nodes=[...document.querySelectorAll('header,nav,#toolbar,#left,#right,#sense,#loads,#decision,#playbar,.worlds,#instrument,.values,.utility,.legend,#scope,#stage')]
     return nodes.filter(n=>n.offsetHeight&&((n.scrollWidth-n.clientWidth)>3||n.scrollHeight>n.clientHeight+4)).map(n=>[n.id||n.className||n.tagName,n.clientWidth,n.scrollWidth,n.clientHeight,n.scrollHeight])
   })
   if(wrong.length)console.log('layout',width,height,JSON.stringify(wrong))
   if(wrong.length)clipped.push([width,height])
   if(width===390||width===1366)await shot(width)
 }
 assert.deepEqual(clipped,[])
}
try{
 await page.goto(href);await waitReady()
 if(process.argv.includes('--screens')){await seek(21);await responsive();pass('Layouts');await b.close();process.exit(0)}
 const contact=JSON.parse(fs.readFileSync('.staging/late-film.json'))
 const story=contact.story
 eq(await read('flightNo'),'#'+String(story.id).padStart(5,'0'))
 eq(await L('physics').inputValue(),'5')
 eq(await L('toggle').getAttribute('aria-label'),'Pause')
 const term=contact.trials[story.right].stats.branch*.02
 await click('toggle');await seek(term+.12);eq(await read('verdict'),'Comparing directions')
 await seek(term+.48);eq(await read('verdict'),'Preview rejected')
 await seek(21)
 eq(await read('left .badge'),'MISS');eq(await read('right .badge'),'HELD')
 eq(await read('right .metric:last-child b'),contact.trials[story.right].support.dwell.toFixed(2))
 assert.ok(await L('loads').isVisible())
 await shot('rails')
 const raw=(await download('export')).trim().split(/\r?\n/).map(x=>x.split(','))
 const header=raw.shift()
 assert.ok(raw.every(row=>row.length===header.length))
 const col=k=>{const i=header.indexOf(k);assert.ok(i>=0);return i}
 for(const side of ['left','right']){
    const item=contact.trials[story[side]],rows=raw.filter(row=>row[col('lane')]===side)
    const group=key=>rows.filter(row=>row[col('phase')]===key)
    eq(group('rail').length,180);eq(group('result').length,1);eq(group('handoff').length,1)
    assert.ok(Math.abs(+group('handoff')[0][col('t')]-item.hand[0])<1e-8)
    assert.ok(group('approach').every(row=>+row[col('t')]<item.hand[0]))
    eq(+group('result')[0][col('final_held')],item.support.held)
    eq(+group('result')[0][col('sweep_status')],0)
    eq(+group('result')[0][col('selected_hold')],item.support.held)
    assert.ok(+group('result')[0][col('sweep_lowerBound')]>.01)
    for(const [i,row] of group('rail').entries())for(const [k,b] of [['loadPort',10],['loadStar',11],['dwell',12]]){
       assert.ok(Math.abs(+row[col('rail_'+k)]-item.poses[i][b])<1e-6)
    }
 }
 await set('cameraMode','lug');await seek(term+3.15);await shot('lug')
 await set('cameraMode','track')
 for(let i=0;i<5;i++){
    await set('physics',i);await seek(21)
    eq(await read('left .badge'),'MISS');eq(await read('right .badge'),'HELD')
    await click('normal');await seek(21)
    eq(await read('left .badge'),'HELD');eq(await read('right .badge'),'HELD')
    await seek(term+.46);eq(await read('verdict'),'Wind check passed')
    await click('reverse');await seek(21)
 }
 pass('Two-pilot controls in all five settings, rail clock, load display and full phase-aware CSV')
 await set('physics',-1);await set('case',0)
 eq(await read('flightNo'),'#07758')
 eq(await L('toggle').getAttribute('aria-label'),'Pause')
 await click('toggle');await seek(0);eq(await read('verdict'),'Approaching the tower')
 await seek(11.60);eq(await read('verdict'),'Comparing directions')
 await seek(21);eq(await read('verdict'),'Preview rejected')
 eq(await read('left .badge'),'MISS');eq(await read('right .badge'),'CAUGHT')
 eq(await read('left .metric:first-child b'),'4.71');eq(await read('right .metric:first-child b'),'0.90')
 await shot('flight')
 const flights=(await download('export')).trim().split(/\r?\n/)
 eq(flights.length,1+metadata.deck[0].expected.inv.F[2]*50+metadata.deck[0].expected.inv.Watch[2]*50+2)
 eq(flights[0].split(',').length,67)
 assert.ok(flights.slice(1).every(x=>x.split(',').slice(8).every(y=>Number.isFinite(+y))))
 pass('Normal startup, exact timed labels, 59-channel traces and selected comparison')
 await click('normal');await seek(21);eq(await read('verdict'),'Wind check passed')
 await click('reverse');await seek(21);eq(await read('verdict'),'Preview rejected')
 for(const v of [2,5,10,20,30,50]){await set('lag',v);await seek(21)}
 eq(await read('verdict'),'Preview blocked')
 await set('lag',0);await seek(21)
 for(const cam of ['orbit','base','pins','wide','chase','burn','track']){await set('cameraMode',cam);await seek(10)}
 for(let i=0;i<5;i++){await click('inside');await seek(12.5)}
 eq(await read('inside span'),'PILOT CAM')
 await click('tracers');eq(await L('tracers').getAttribute('aria-pressed'),'false');await click('tracers')
 await click('audio');eq(await L('audio').getAttribute('aria-label'),'Mute sound');await click('audio')
 await set('rate','.25');await click('approach');await page.waitForTimeout(340);await click('toggle')
 assert.ok(+(await L('time').inputValue())<12.2)
 await click('rewind');await click('toggle');assert.ok(+(await L('time').inputValue())<2)
 pass('Changing sensor, delays, sound, cameras, playback speed, seek, rewind and pause')
 await page.emulateMedia({reducedMotion:'reduce'})
 eq(await L('case option').count(),22)
 for(const [i,d] of metadata.deck.entries()){
   await set('case',i)
   eq(await read('missionName'),d.title)
   for(const [side,id] of [['left',d.left],['right',d.right]]){
      const code=d.expected[d.flipped?'inv':'ok'][id]
      eq(await read(side+' .badge'),code[0]?'CAUGHT':'MISS')
   }
   if(d.id===5701){eq(await read('verdict'),'Reversal slipped through');await shot('exception')}
 }
 for(const k of ['A','F','Legacy','E','D','C','Watch','RigLocal','RigForecast','RigCheck','Bypass','Earlier','Level','LateTrim','Mixed','Standard','Snapshot','Tracking','Pulse','Careful','Reflex']){await set('right select',k);eq(await L('right select').inputValue(),k)}
 await click('new');eq(await read('missionName'),'Practice flight')
 pass('All 18 original paired replays, 21 pilot changes, one fresh practice flight and reduced motion')
 await tab('map')
 for(const l of [0,1])for(const p of [0,1,2]){
   await page.click('[data-level="'+l+'"]');await page.click('[data-phase="'+p+'"]')
   eq(await L('cells button').count(),42)
   const selected=metadata.timing.cells.filter(c=>c.phase===p&&c.level===l)
   for(const row of selected){
     const btn=page.locator('.cell[data-lead="'+row.usable+'"][data-error="'+row.error+'"]')
     assert.ok((await btn.getAttribute('title')).includes(Math.abs(100*row.net).toFixed(2)))
   }
 }
 const csv=(await download('mapcsv')).trim().split(/\r?\n/);eq(csv.length,253)
 await page.click('[data-lead="0"][data-error="500"]');await click('flyCell')
 eq(await read('missionName'),'Timing test');assert.ok(await L('backMap').isVisible())
 eq(await L('flightControls').isVisible(),false);await seek(21)
 eq(await read('verdict'),'0 ms of warning')
 await click('backMap');assert.ok(await L('map').isVisible())
 pass('252 timing cells and CSV, switching to a controlled flight and back')
 await tab('scores')
 assert.ok((await read('scoreDetail')).includes('475'))
 const study=JSON.parse(fs.readFileSync(evidence+'Cradle/result.json'))
 for(const [n,pop] of ['hard','ordinary'].entries())for(const [j,pol] of ['normal','reversed'].entries()){
    await page.click('[data-railpop="'+n+'"]');await page.click('[data-railpol="'+j+'"]')
    const row=study.populations[pop][pol]
    assert.ok((await read('railBars')).includes(row.pilots.RigCheck.held.toLocaleString('en-US')))
    for(const [match,v] of Object.entries(row.pairs)){
      await set('contrast',match)
      assert.ok((await read('contrastResult')).includes(Math.abs(v.net*100).toFixed(2)))
    }
 }
 eq((await download('rigCSV')).trim().split(/\r?\n/).length,33)
 await click('realStory');eq(await L('physics').inputValue(),'0')
 eq(await read('flightNo'),'#03967')
 eq(await read('left .badge'),'MISS');eq(await read('right .badge'),'HELD')
 await click('normal')
 eq(await read('left .badge'),'HELD');eq(await read('right .badge'),'HELD')
 await tab('scores')
 await L('contactPanel details').first().locator('summary').click()
 await click('filmStory');eq(await read('flightNo'),'#01962')
 await tab('scores')
 await L('sweepPanel summary').click()
 const approach=JSON.parse(fs.readFileSync(evidence+'Cradle/Approach/result.json'))
 for(const [i,key] of ['ordinary','hard'].entries())for(const [j,sensor] of ['reversed','normal'].entries()){
    await page.click('[data-railpop="'+(1-i)+'"]');await page.click('[data-railpol="'+(1-j)+'"]')
    const body=await L('approachTable tbody tr').all()
    eq(body.length,7)
    for(const [ix,v] of Object.values(approach.panels[key]).entries()){
       const labels=(await body[ix].locator('td,th').allTextContents()).slice(1)
       assert.deepEqual(labels,['held','heldAndClear','excludedHolds','overlap','unresolved'].map(k=>v[sensor][k].toLocaleString('en-US')))
    }
 }
 await click('sweepStory');eq(await read('flightNo'),'#00058')
 eq(await L('physics').inputValue(),'5')
 eq(await read('left .badge'),'MISS');eq(await read('right .badge'),'HELD')
 eq(await read('left .laneNote'),'ARM CLEARANCE FAILED')
 const swept=(await download('export')).trim().split(/\r?\n/).map(row=>row.split(','))
 const witness=swept.find(r=>r[swept[0].indexOf('phase')]==='result'&&r[6]==='left')
 for(const [k,value] of Object.entries({sweep_status:1,final_held:1,full_path_hold:0,selected_hold:0,sweep_obstacle:7})){
    eq(+witness[swept[0].indexOf(k)],value)
 }
 await set('physics',0);eq(await read('left .badge'),'HELD')
 await set('physics',5);eq(await read('left .badge'),'MISS')
 await tab('scores')
 await L('clockPanel summary').click()
 assert.ok((await read('clockPanel')).includes('123,682'))
 pass('Contact data, 32 paired contrasts, measured latency, full-path veto and film replay')
 await page.click('[data-pop="1"]');assert.ok((await read('scoreDetail')).includes('0.00'))
 await page.click('[data-pop="0"]');await click('spoiled');eq(await read('flightNo'),'#07225')
 await tab('scores');await click('exception');eq(await read('flightNo'),'#05701')
 await tab('scores');await click('flow');eq(await read('flightNo'),'#00017')
 await tab('scores');await click('story');eq(await read('flightNo'),'#07758')
 await tab('scores')
 eq((await download('statscsv')).trim().split(/\r?\n/).length,55)
 await L('scores details').last().locator('summary').click()
 await click('verifyRecords')
 await page.waitForFunction(()=>!!document.getElementById('integrityNote').dataset.status,undefined,{timeout:60000})
 eq(await L('integrityNote').getAttribute('data-status'),'pass')
 assert.ok((await read('integrityNote')).includes('20,480 starts verified'))
 pass('All decoded flight records match native SHA-256 in the offline browser')
 const json=JSON.parse(await download('evidenceSave'))
 assert.deepEqual(json.contactStudy,study);assert.deepEqual(json.report,metadata.report);assert.deepEqual(json.monitor,metadata.monitor)
 assert.deepEqual(json.approach,JSON.parse(fs.readFileSync(evidence+'Cradle/Approach/result.json')))
 assert.deepEqual(json.clock,JSON.parse(fs.readFileSync(evidence+'clock.json')))
 pass('Evidence, subgroups, counterexamples, comparison table, JSON download')
 eq((await download('trimCSV')).trim().split(/\r?\n/).length,36)
 await L('trimTests summary').click()
 assert.ok((await read('trimTests')).includes('7,935'))
 await click('viewLog')
 eq(await read('earlyTotal'),'7,927');eq(await read('lateTotal'),'5,840')
 await shot('book')
 const logCsv=(await download('bookCSV')).trim().split(/\r?\n/).map(s=>s.split(','))
 eq(logCsv.length,16385);eq(logCsv[0].length,14)
 const counts=[0,0,0,0],bucket=['Both missed','Late only','Early only','Both held']
 for(let i=1;i<=8192;i++){
    const pair=logCsv.slice(2*i-1,2*i+1)
    assert.deepEqual(pair.map(r=>r[1]),['LateTrim','Level'])
    assert.ok(pair.every(r=>+r[0]===i&&r.length===14&&r.slice(2).every(x=>x!==''&&Number.isFinite(+x))))
    const code=+pair[0][2]+2*pair[1][2]
    counts[code]++
 }
 assert.deepEqual(counts,[213,52,2139,5788])
 // Pin separation, speed and angle have maxima, but support has a minimum.
 eq(await L('pairNo').inputValue(),'00142')
 const warningFlags=()=>L('miniBars tbody').evaluate(t=>Array.from(t.rows).slice(0,4).map(r=>
    Array.from(r.querySelectorAll('td')).map(td=>td.classList.contains('red'))))
 assert.deepEqual(await warningFlags(),[[true,false],[false,false],[false,false],[true,false]])
 await L('pairNo').fill('8192');await L('pairNo').press('Enter')
 eq(await L('pairNo').inputValue(),'08192')
 await L('skygrid').press('ArrowRight');eq(await L('pairNo').inputValue(),'00001')
 await L('skygrid').press('End');eq(await L('skygrid').getAttribute('aria-valuenow'),'8192')
 for(const code of [1,0,3,2]){
   await page.click('[data-result="'+code+'"]')
   const first=await L('pairNo').inputValue()
   eq(await read('pairResult'),bucket[code])
   await click('nextPair');assert.notEqual(await L('pairNo').inputValue(),first)
   await click('prevPair');eq(await L('pairNo').inputValue(),first)
   await click('randomPair');assert.notEqual(await L('pairNo').inputValue(),first)
   eq(await read('pairResult'),bucket[code])
   const flight=await L('pairNo').inputValue()
   if(code===0)await L('skygrid').press('Enter');else await click('playPair')
   eq(await read('flightNo'),'#'+flight)
   eq(await L('left select').isDisabled(),true);eq(await L('right select').isDisabled(),true)
   eq(await L('physics').isVisible(),false)
   eq(await read('left .badge')==='HELD',!!(code&1))
   eq(await read('right .badge')==='HELD',!!(code&2))
   await click('backBook');eq(await L('pairNo').inputValue(),flight)
 }
 for(const [width,height] of [[1366,768],[844,390],[390,844],[320,568]]){
   await page.setViewportSize({width,height});await page.waitForTimeout(160)
   assert.ok(await L('book').evaluate(el=>el.scrollWidth<=el.clientWidth+1))
   assert.ok(await L('miniBars').evaluate(el=>el.scrollWidth<=el.clientWidth+1))
   await shot('book-'+width)
 }
 await page.setViewportSize({width:1472,height:922})
 await L('skygrid').click()
 await L('pairNo').fill('0');await L('pairNo').press('Enter');assert.ok(+(await L('pairNo').inputValue())>0)
 pass('8,192 flight pairs exported, keyboard, filters, mobile sizing, replayed all four outcomes')
 const observeStudy=JSON.parse(fs.readFileSync(evidence+'Cradle/Gust/result.json'))
 const armMap=JSON.parse(fs.readFileSync(evidence+'Cradle/Gust/bank.json'))
 assert.deepEqual(json.gust,observeStudy)
 await click('filmPair');eq(await read('flightNo'),'#00142')
 eq(await read('left .badge'),'MISS');eq(await read('right .badge'),'HELD')
 await click('backBook')
 await click('stressPair')
 eq(await L('bookStudy option').count(),17)
 assert.deepEqual((await warningFlags())[3],[false,false])
 await shot('wind-log')
 const normalIndex=await L('pairNo').inputValue()
 await click('calmWind');eq(await L('pairNo').inputValue(),normalIndex)
 await click('flippedWind');eq(await L('pairNo').inputValue(),normalIndex)
 let lastId
 for(const [variant,[right,left]] of armMap.comparisons.entries()){
    await set('bookStudy',variant)
    for(const side of ['normal','reversal']){
       await click(side==='normal'?'calmWind':'flippedWind')
       const here=await L('pairNo').inputValue()
       if(lastId)eq(here,lastId)
       lastId=here
       const panel=observeStudy.groups[side]
       eq(await read('lateTotal'),panel.pilots[left].held.toLocaleString('en-US'))
       eq(await read('earlyTotal'),panel.pilots[right].held.toLocaleString('en-US'))
       const bits=Buffer.from(armMap.masks[side],'base64')[+here-1]
       const held=k=>!!(bits&(1<<armMap.arms.indexOf(k)))
       if(variant===0&&side==='reversal'){
          const data=(await download('bookCSV')).trim().split(/\r?\n/).map(x=>x.split(','))
          eq(data.length,8193)
          for(const name of [left,right])eq(data.filter(r=>r[1]===name&&+r[2]).length,panel.pilots[name].held)
       }
       await click('playPair')
       eq(await L('right select').inputValue(),right)
       eq(await L('left select').inputValue(),left)
       eq(await read('left .badge')==='HELD',held(left));eq(await read('right .badge')==='HELD',held(right))
       eq(await read('flightNo'),'#'+here)
       eq(await read('missionName'),side==='normal'?'Normal wind':'Wind reversal')
       if(variant===5&&side==='reversal'){
          await seek(9.55);await shot('memory')
          const telem=(await download('export')).trim().split(/\r?\n/)
          assert.ok(telem.length>200)
       }
       await click('backBook')
    }
 }
 await L('pairNo').fill('4096');await L('pairNo').press('Enter');eq(await L('pairNo').inputValue(),'04096')
 await L('skygrid').press('ArrowRight');eq(await L('pairNo').inputValue(),'00001')
 for(const [width,height] of [[1366,768],[390,844],[320,568]]){
   await page.setViewportSize({width,height});await page.waitForTimeout(160)
   assert.ok(await L('book').evaluate(el=>el.scrollWidth<=el.clientWidth+1))
   assert.ok(await L('miniBars').evaluate(el=>el.scrollWidth<=el.clientWidth+1))
   await shot('wind-log-'+width)
 }
 await page.setViewportSize({width:1472,height:922});await tab('scores')
 eq((await download('gustCSV')).trim().split(/\r?\n/).length,61)
 await click('viewGust');eq(await L('bookStudy').inputValue(),'0')
 await click('filmPair');eq(await read('flightNo'),'#00142')
 await tab('scores');await click('viewLog');eq(await L('bookStudy').inputValue(),'-1')
 pass('All 20 wind comparisons, playback, paired weather toggles, selected film, data export and mobile log')
 const decisionStudy=JSON.parse(fs.readFileSync(evidence+'Cradle/Reflex/result.json'))
 const decisionLog=JSON.parse(fs.readFileSync(evidence+'Cradle/Reflex/bank.json'))
 assert.deepEqual(json.reflex,decisionStudy)
 assert.ok(json.reflexRepeat)
 {
    await tab('scores')
    const repl=JSON.parse(fs.readFileSync(evidence+'Cradle/Reflex/Replication/result.json'))
    assert.deepEqual(json.reflexRepeat,repl)
    const p=(v)=>(v>0?'+':'')+(100*v).toFixed(2).replace('-','−')
    const exercise=async (i)=>{
        await L('mixSlider').fill(String(i))
        const m=repl.mixtures[i]
        eq(await read('mixShare'),i+'%')
        eq(await read('mixGain'),p(m.net))
        eq(await read('mixInterval'),p(m.low)+' to '+p(m.high))
        for(const [id,k] of [['mixContact','contactUpper'],['mixMissing','missingUpper']]){
           const bound=parseFloat(await read(id))
           assert.ok(100*m[k]<=bound && bound-100*m[k]<.001)
        }
        eq(await read('mixUse'),m.passes?'Clears all three limits':'Doesn’t clear all three limits')
    }
    for(let x=0;x<=100;x++)await exercise(x)
    if(repl.first!==null){
       await click('mixCross')
       eq(await L('mixSlider').inputValue(),String(repl.first))
       await L('mixSlider').press('ArrowLeft')
       eq(await L('mixSlider').inputValue(),String(Math.max(0,repl.first-1)))
    }
    await exercise(10)
    await L('mixture').evaluate(el=>el.scrollIntoView({block:'center'}))
    await shot('weather-share')
    const exportRows=(await download('mixSave')).trim().split(/\r?\n/)
    eq(exportRows.length,102)
    const cols=Object.keys(repl.mixtures[0])
    eq(exportRows[0],cols.join(','))
    for(const [index,q] of repl.mixtures.entries())eq(exportRows[index+1],cols.map(col=>q[col]).join(','))
    await click('mixTable summary')
    for(const width of [390,320,844,1366]){
        await page.setViewportSize({width,height:844})
        await page.waitForTimeout(90)
        assert.ok(await L('mixture').evaluate(el=>el.scrollWidth<=el.clientWidth+1))
        for(const i of [0,100,10]){
           await exercise(i)
           const track=await L('mixSlider').boundingBox(),dot=await L('mixDot circle').boundingBox()
           const dist=track.x+7.5+(track.width-15)*i/100-dot.x-dot.width/2
           assert.ok(Math.abs(dist)<1.5,'Unexpected slider alignment '+dist)
        }
        if(width===390){await L('mixPlot').evaluate(el=>el.scrollIntoView({block:'center'}));await shot('weather-phone')}
    }
    await page.setViewportSize({width:1472,height:922})
    await click('viewLog')
    pass('Larger repeat, both winds, 101 mixtures, thresholds, keyboard and CSV')
 }
 await click('reflexPair')
 eq(await L('bookStudy').inputValue(),'10')
 const example=await L('pairNo').inputValue()
 await shot('gate-log')
 await L('pairNo').fill('8192');await L('pairNo').press('Enter')
 eq(await L('pairNo').inputValue(),'08192')
 await L('pairNo').fill(example);await L('pairNo').press('Enter')
 for(const [j,[right,left]] of decisionLog.comparisons.entries()){
   await set('bookStudy',10+j)
   for(const wind of ['normal','reversal']){
      await click(wind==='normal'?'calmWind':'flippedWind')
      const id=+(await L('pairNo').inputValue())
      eq(id,+example)
      const panel=decisionStudy.groups[wind]
      const bits=Buffer.from(decisionLog.masks[wind],'base64')[id-1]
      const held=k=>!!(bits&(1<<decisionLog.arms.indexOf(k)))
      eq(await read('lateTotal'),panel.pilots[left].held.toLocaleString('en-US'))
      eq(await read('earlyTotal'),panel.pilots[right].held.toLocaleString('en-US'))
      if(j===0){
         const data=(await download('bookCSV')).trim().split(/\r?\n/).map(x=>x.split(','))
         eq(data.length,16385)
         for(const name of [left,right])eq(data.filter(r=>r[1]===name&&+r[2]).length,panel.pilots[name].held)
      }
      await click('playPair')
      eq(await L('right select').inputValue(),right)
      eq(await L('left select').inputValue(),left)
      eq(await read('missionName'),wind==='normal'?'Reflex · normal':'Reflex · reversal')
      await seek(21)
      eq(await read('left .badge')==='HELD',held(left))
      eq(await read('right .badge')==='HELD',held(right))
      if(j===0&&wind==='reversal'){
          const telem=(await download('export')).trim().split(/\r?\n/).map(x=>x.split(','))
          const marker=telem[0].indexOf('tick'),pos=telem[0].indexOf('t')
          assert.ok(marker>0&&pos>0)
          const tick=telem.find(r=>r[marker]==='0')
          const trigger=+tick[pos]-.02
          assert.ok(trigger>2)
          await seek(trigger+.08);eq(await read('verdict'),'Sensing change')
          await seek(trigger+.16);eq(await read('verdict'),'Reflex active')
          await shot('gate-use')
      }
      await click('backBook')
   }
 }
 for(const [width,height] of [[1366,768],[844,390],[390,844],[320,568]]){
    await page.setViewportSize({width,height});await page.waitForTimeout(120)
    assert.ok(await L('book').evaluate(el=>el.scrollWidth<=el.clientWidth+1))
    assert.ok(await L('miniBars').evaluate(el=>el.scrollWidth<=el.clientWidth+1))
 }
 await page.setViewportSize({width:1472,height:922});await tab('scores')
 eq((await download('reflexCSV')).trim().split(/\r?\n/).length,37)
 await click('viewReflex');eq(await L('bookStudy').inputValue(),'10')
 await click('sixFilm');eq(await read('flightNo'),'#02017')
 await seek(21);eq(await read('left .badge'),'MISS');eq(await read('right .badge'),'HELD')
 await click('backBook');await click('calmWind');eq(await L('pairNo').inputValue(),'02017')
 await click('playPair');await seek(21);eq(await read('left .badge'),'HELD');eq(await read('right .badge'),'HELD')
 await click('backBook')
 await click('filmPair');eq(await read('flightNo'),'#00142')
 pass('All 12 Reflex comparisons, measured switch, weather, data and replay verdicts')


 await tab('academy')
 for(const i of [21,22]){await set('run',i);eq(await L('learnGraph circle').count(),18)}
 for(const i of [17,18,19,20]){await set('run',i);eq(await L('learnGraph circle').count(),14)}
 for(let i=0;i<15;i++){await set('run',i);eq(await L('learnGraph circle').count(),10)}
 for(const i of [15,16]){await set('run',i);eq(await L('learnGraph circle').count(),12)}
 await click('begin');await click('stop');eq(await read('stageTitle'),'Training stopped')
 eq(await L('objective').inputValue(),'trim')
 await click('begin');const trimPilot=await afterTrain()
 eq(trimPilot.seed,8192);eq(trimPilot.format,'SpaceQuacks.trim.1')
 eq(trimPilot.cfg.length,40);eq(trimPilot.history[0].weights.length,14);eq(trimPilot.history.length,8)
 assert.ok(trimPilot.cfg.slice(26).some(v=>v!==0))
 eq(await L('trialList option').count(),24)
 await shot('trim-training')
 for(let i=0;i<24;i++){
   await set('trialList',i);await click('useNew')
   eq(await L('physics').inputValue(),'5');eq(await L('left select').inputValue(),'RigLocal')
   eq(await read('left .badge'),trimPilot.local.verdicts[i]);eq(+(await read('left .badge')==='HELD'),trimPilot.local.catches[i])
   eq(await read('right .badge'),trimPilot.trained.verdicts[i]);eq(+(await read('right .badge')==='HELD'),trimPilot.trained.catches[i])
   await tab('academy')
 }
 await click('begin');assert.deepEqual(await afterTrain(),trimPilot)
 pass('Offline trim training repeated, all 24 practice pairs and full-path results reproduced')
 await set('objective','rail')
 await click('begin');const contactPilot=await afterTrain()
 eq(contactPilot.seed,1962);eq(contactPilot.local.wins,5);eq(contactPilot.trained.wins,6)
 eq(contactPilot.objective,'rail');eq(contactPilot.cfg[1],1);eq(contactPilot.history[0].weights.length,12)
 eq(await L('trialList option').count(),24);eq(await L('trialList').inputValue(),'2')
 await shot('rail-training')
 for(let i=0;i<24;i++){
   await set('trialList',i);await click('useNew')
   eq(await L('physics').inputValue(),'0');eq(await L('left select').inputValue(),'Earlier')
   eq(await read('left .badge'),contactPilot.local.verdicts[i]);eq(+(await read('left .badge')==='HELD'),contactPilot.local.catches[i])
   eq(await read('right .badge'),contactPilot.trained.verdicts[i]);eq(+(await read('right .badge')==='HELD'),contactPilot.trained.catches[i])
   await tab('academy')
 }
 await click('begin');assert.deepEqual(await afterTrain(),contactPilot)
 pass('Offline contact training repeated, every one of 24 unseen test-pair replays matched')
 await set('objective','arrival')
 await click('begin');const saved=await afterTrain()
 eq(saved.seed,7758);eq(saved.local.wins,21);eq(saved.trained.wins,23);eq(saved.history.length,8)
 assert.ok(saved.cfg.slice(16).some(v=>v!==0))
 await click('begin');assert.deepEqual(await afterTrain(),saved)
 await click('useNew');eq(await L('right select').inputValue(),'Lab')
 await page.reload();await waitReady()
 assert.ok(await L('right select option[value="Lab"]').count())
 await tab('academy')
 const file=payload=>L('pilotFile').setInputFiles({name:'pilot.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(payload))})
 await file(trimPilot);await page.waitForFunction(()=>document.getElementById('stageTitle').innerText==='Pilot loaded')
 eq(await L('objective').inputValue(),'trim')
 assert.deepEqual(JSON.parse(await download('exportPilot')).cfg,trimPilot.cfg)
 await click('useNew');eq(await L('physics').inputValue(),'5');eq(await L('right select').inputValue(),'Lab')
 await tab('academy')
 await file({...trimPilot,cfg:[...trimPilot.cfg.slice(0,39),30]})
 await page.waitForFunction(()=>document.getElementById('stageNote').innerText.includes('valid SpaceQuacks'))
 await file({...trimPilot,format:'SpaceQuacks.rail.1'})
 await page.waitForFunction(()=>document.getElementById('stageNote').innerText.includes('valid SpaceQuacks'))
 await file({...saved,cfg:[...saved.cfg.slice(0,25),9999]})
 await page.waitForFunction(()=>document.getElementById('stageNote').innerText.includes('valid SpaceQuacks'))
 await file(contactPilot);await page.waitForFunction(()=>document.getElementById('stageTitle').innerText==='Pilot loaded')
 await click('useNew');eq(await L('physics').inputValue(),'0');eq(await L('right select').inputValue(),'Lab')
 await tab('academy')
 await file({...saved,format:'SpaceQuacks.rail.1'})
 await page.waitForFunction(()=>document.getElementById('stageNote').innerText.includes('valid SpaceQuacks'))
 await file(saved);await page.waitForFunction(()=>document.getElementById('stageTitle').innerText==='Pilot loaded')
 await click('useNew');eq(await L('right select').inputValue(),'Lab')
 pass('Real worker training twice, deterministic results, stop, pilot persistence, import, rejection and export')
 await click('home');await seek(21)
 await responsive()
 pass('16 viewports, offline resources and layout')
 await page.goto(href+'#pair-142');await page.waitForFunction(()=>document.getElementById('flightNo').textContent==='#00142')
 await seek(21);eq(await read('left .badge'),'MISS')
 eq(await read('right .badge'),'HELD')
 await page.reload();await waitReady();eq(await read('flightNo'),'#00142')
 await page.goto(href+'#reflex-2017');await page.waitForFunction(()=>document.getElementById('flightNo').textContent==='#02017')
 await seek(21);eq(await read('left .badge'),'MISS');eq(await read('right .badge'),'HELD')
 await page.reload();await waitReady();eq(await read('flightNo'),'#02017')
 eq(await L('right select').inputValue(),'Reflex')
 assert.deepEqual(errors,[]);assert.deepEqual(remote,[])
 pass('Both film flight links, controls, initial page and refresh')
 const status={browser,offline:true,remoteRequests:remote.length,errors,actions,training:saved,contactPilot,trimPilot}
 if(href===pathToFileURL(path.resolve("Storm.html")).href)fs.writeFileSync(evidence+'browser-check.json',JSON.stringify(status,null,2)+'\n')
} catch(e){
 console.error('State',await page.title(),await read('verdict'),errors)
 await shot('failure');throw e
} finally {await b.close()}
