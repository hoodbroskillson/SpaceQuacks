import {validPilot} from './storm-courses.js'
import {num} from './storm-pages.js'
const $=id=>document.getElementById(id)
const icon=id=>'<svg aria-hidden="true"><use href="#'+id+'"/></svg>'
const text=(id,v)=>$(id).textContent=v
const label={Pulse:'Pulse',Careful:'Careful',Standard:'Standard',Mixed:'Mixed',Snapshot:'Snapshot',Tracking:'Tracking',Level:'Early trim',LateTrim:'Late trim',local:'Local',preview:'Forecast',retune:'Retuned local',transport:'Transport',ideal:'Oracle',joint:'Joint',Local:'Rail local',Crosscheck:'Rail check',Forecast:'Rail forecast'}
const pct=v=>(v*100).toFixed(2)+'%'
const title=trial=>label[trial.tag]+' · '+trial.seed
function graph(trial){
 const history=trial.history
 const selected=trial.selected
 const values=history.map(v=>v.catches/v.attempts)
 const val=trial.validation
 const min=Math.floor((Math.min(...values,...val)-.025)*10)*.1
 const X=gen=>54+638*(1+gen)/history.length
 const Y=x=>24+182*(1-x)/(1-min)
 const grid=Array.from({length:5},(_,i)=>1-i*(1-min)/4)
 const line=(data,key)=>data.map((v,i)=>(i?' L':'M')+X(key?key[i]:i)+' '+Y(v)).join('')
 const out=`<svg role="img" viewBox="0 0 718 243" aria-label="Training population and checkpoint catch rates">
 <defs><linearGradient id="gl" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#ffbf38" stop-opacity=".25"/><stop offset="1" stop-color="#ffbf38" stop-opacity="0"/></linearGradient></defs>
 ${grid.map((v,i)=>`<path d="M54 ${Y(v)}H692" stroke="#36414d"/><text y="${Y(v)+4}" x="42" text-anchor="end">${(v*100).toFixed(1)}%</text>`).join('')}
 ${(history.length===72?[0,12,24,36,48,60,72]:history.length===60?[0,10,20,30,40,50,60]:[0,8,16,24,32,40,48,...(history.length===52?[52]:[])]).map(n=>`<text x="${X(n-1)}" y="232" text-anchor="middle">${n}</text>`).join('')}
 <path d="${line(values)} L692 206 H${X(0)} Z" fill="url(#gl)"/>
 <path d="${line(values)}" stroke="#ffbf38" fill="none" stroke-width="2.5" stroke-linejoin="round"/>
 <path d="${line(val,trial.checkpoints)}" stroke="#64eaca" fill="none" stroke-width="2.5"/>
 ${trial.checkpoints.map((id,k)=>`<circle fill="#64eaca" stroke="#151b23" stroke-width="2" r="5" cx="${X(id)}" cy="${Y(val[k])}"><title>After ${id+1} generations · ${pct(val[k])}</title></circle>`).join('')}
 <circle r="9" fill="none" stroke="#fff" stroke-width="1.8" cx="${X(selected)}" cy="${Y(val[trial.checkpoints.indexOf(selected)])}"/>
 </svg>`
 $('learnGraph').innerHTML=out
 $('selection').innerHTML=`<div><small>Before</small><b>${pct(val[0])}</b></div><div><small>Selected</small><b class="mint">${pct(val[trial.checkpoints.indexOf(selected)])}</b></div><div><small>Generation</small><b>${selected+1} <em>/ ${history.length}</em></b></div>`
}
export function school(info,assets,source,save,fly,existing){
 const runs=[...info.training,...info.rigTraining.map(v=>({...v,rig:true,
    history:v.history.map(row=>({attempts:row.n,catches:row.held})),
    validation:v.selectionHits.map(n=>n/v.selectionN),checkpoints:v.loss.map((_,i)=>i*6-1),selected:v.selectedGeneration-1})),
    ...[...info.levelTraining,...info.gustTraining,...info.reflexTraining].map(v=>({...v,rig:true,flights:v.rewardEpisodes,
    history:v.history.map(row=>({attempts:row.flights,catches:row.held})),
    validation:v.selectionHits.map(n=>n/(v.selectionEpisodes/v.selectionHits.length)),checkpoints:v.selectionHits.map((_,i)=>i*6-1),selected:v.chosenStep-1}))]
 const initial=runs.findIndex(v=>v.tag==='Level')
 const format=cfg=>cfg.length===40?'SpaceQuacks.trim.1':cfg[1]===1?'SpaceQuacks.rail.1':'SpaceQuacks.practice.1'
 const episodes=runs.reduce((n,v)=>n+v.flights,0)
 let worker=null,link='',saved=existing?{cfg:existing}:null
 $('academy').innerHTML=`<div class="wrap">
 <div class="headrow"><div><div class="eyebrow">Training   /   ${num(episodes)} reward episodes</div><h1>Train a Microduck pilot.</h1></div></div>
 <p class="intro">The duck already knows how to work the stick and pedal. Choose a goal. Each generation of eight pilots shares four new courses. The best three pass on their weights.</p>
 <div class="trainLayout"><section class="panel" id="trainer">
 <div class="charttitle"><h2>Train my pilot</h2><select id="objective" aria-label="Training objective"><option value="trim">Early trim</option><option value="rail">Two rails</option><option value="arrival">Wind preview</option></select></div>
 <div class="trainrow"><img alt="" id="schoolMark"><div><h3 id="stageTitle">Ready for takeoff</h3><p id="stageNote" role="status">8 generations · 256 training flights</p></div></div>
 <div class="trainmeter" role="progressbar" aria-label="Training progress" aria-valuemin="0" aria-valuemax="304" aria-valuenow="0" id="meter"><div></div></div>
 <div id="siblings">${Array.from({length:8},(_,i)=>`<span>${i+1}</span>`).join('')}</div>
 <div id="testResult"><p>Start with Rail local. Learn when to correct for wind and test the full path on 24 unseen practice flights.</p></div>
 <select id="trialList" hidden aria-label="Practice test flight to replay"></select>
 <div class="seedrow"><label for="trainSeed">Training seed</label><input type="number" min="1" max="999999" id="trainSeed" value="8192" aria-label="Training seed"><button class="icon" id="newSeed" aria-label="Randomize training seed">${icon('switch')}</button></div>
 <div class="buttons"><button id="begin" class="gold">${icon('play')}Start training</button><button id="stop" class="ghost" hidden>Stop</button><button id="useNew" class="ghost" ${existing?'':'hidden'}>Fly my pilot</button></div>
 <div class="pilotTools"><button id="importPilot" class="link">Load pilot file</button><input hidden id="pilotFile" type="file" accept=".json,application/json"><button id="exportPilot" class="link" ${existing?'':'hidden'}>Save pilot file ${icon('db')}</button></div>
 </section>
 <section class="panel graph">
 <div class="charttitle"><h2>Recorded training</h2>
 <select id="run" aria-label="Training run">${runs.map((v,i)=>`<option value="${i}" ${i===initial?'selected':''}>${title(v)}</option>`).join('')}</select></div>
 <div id="selection"></div>
 <div id="learnGraph"></div>
 <div class="tags"><span class="key yellow"><i></i>Population</span><span class="key mint"><i></i>Validation</span><span class="key"><i class="hollow"></i>Selected</span><small>Generation</small></div>
 <p id="runNotes" class="tiny">Each gold point covers 1,536 scored flights in fresh weather. Green points use the same 960 validation courses. The lowest loss selects the checkpoint, accounting for misses and how closely the duck arrives.</p>
 </section></div>
 <details class="more"><summary>How these pilots learn</summary><p>The first arrival experiment ran 12 searches with 24 candidates per generation. Each batch shared 64 courses. Nine checkpoints per run were compared on a separate panel, then held-out weather tested the fixed choices. Forecast seed 3001 was picked for the main experiment before final testing.</p>
 <p>The three rail searches use 16 candidates on 40 training approaches per generation. The earlier steering clock is fixed. Rail local trains twelve local weights. Rail forecast and Rail check inherit these and search over ten forecast weights.</p><p>Early trim and Late trim each tune 14 weights for steady wind. Both use full-path scoring and 60 generations. Early trim can act before the 5 m crossing. The short practice version also starts from Rail local and learns 14 new weights.</p><p>Four further searches each ran for 72 generations. Standard trained on hard weather. Mixed also encountered a reversal on half the approaches. Snapshot and Tracking used the same mixture to learn responses to a measured change in wind. All four used the same validation set.</p><p>Pulse and Careful each refit Snapshot’s ten weights for 96 generations. The extra decision called Reflex chooses between a learned response and Early trim after six measured steps. A separate set of flights chose its thresholds.</p><p>The small trainer runs the same cockpit and game in an offline worker. Two rails tunes twelve local weights using the earlier clock, pin speeds, contact forces and hold duration. Wind preview tunes ten forecast weights for the original arrival score. Four pairs of opposite mutations compete each generation. Practice flights use their own generator. Neither your training nor your score alters the archived result.</p>
 <p>A completed pilot replaces the last practice pilot in this browser when storage is available. The seed reproduces a run here. Restarting the same seed repeats its weather and evaluation.</p></details></div>`
 $('schoolMark').src=document.querySelector('.brand img').src
 const originalNote=$('runNotes').textContent
 const render=()=>{
    const row=runs[+$('run').value];graph(row)
    text('runNotes',row.seed===981000?'Gold shows 960 approaches per generation. Green shows 1,024 validation flights. Careful adds a penalty for interfering with the tower and rails. Selection uses the full loss.':row.rig?'Gold shows holds over 640 contact tests per generation. Green shows the same 512 validation approaches at each checkpoint. Selection uses total loss, including unwanted contact and entry errors.':originalNote)
 }
 $('run').onchange=render;render()
 function meter(n){
    $('meter').firstElementChild.style.width=(100*n/304)+'%'
    $('meter').setAttribute('aria-valuenow',n)
 }
 function busy(on){
    $('begin').hidden=on;$('stop').hidden=!on
    $('objective').disabled=on;$('trainSeed').disabled=on;$('trialList').hidden=on||!saved?.trained;$('newSeed').disabled=on;$('importPilot').disabled=on
    $('useNew').hidden=on||!saved;$('exportPilot').hidden=on||!saved
 }
 function cleanup(){
    worker?.terminate();worker=null
    if(link)URL.revokeObjectURL(link);link=''
    busy(false)
 }
 function failed(reason){
    cleanup();text('stageTitle','Training interrupted')
    text('stageNote',reason)
 }
 function completed(data){
    saved=data;cleanup();save(data.cfg);meter(304)
    const rail=data.objective!=='arrival'
    const list=$('trialList')
    list.replaceChildren()
    const tags=data.trained.catches.map((result,i)=>{
       const same=rail&&data.local.verdicts[i]===data.trained.verdicts[i]?data.trained.verdicts[i]:''
       const tag=same==='ABORT'?'Both aborted':same==='STRIKE'?'Both struck':result>data.local.catches[i]?'Rescued':result<data.local.catches[i]?'Spoiled':result?(rail?'Both held':'Both caught'):'Both missed'
       list.add(new Option('Test '+(i+1)+' · '+tag,String(i)))
       return tag
    })
    const pick=tags.indexOf('Rescued')
    list.value=String(pick>=0?pick:Math.max(0,tags.indexOf('Spoiled')))
    text('stageTitle','Flight test complete')
    text('stageNote','304 flights · Seed '+data.seed)
    $('testResult').innerHTML=`<div class="duo"><span>${data.objective==='trim'?'Rail local':rail?'Early local':'Local'} <strong>${data.local.wins}/24</strong></span><span>My pilot <strong class="mint">${data.trained.wins}/24</strong></span></div><p>${data.rescue} rescued · ${data.spoil} spoiled on the same 24 practice courses.</p>`
    $('begin').innerHTML=icon('replay')+'Train again';$('useNew').textContent='Fly my pilot'
 }
 function start(){
    if(worker)return
    if(!$('trainSeed').value||!$('trainSeed').reportValidity())return
    const seed=+$('trainSeed').value,trim=$('objective').value==='trim',rig=$('objective').value!=='arrival'
    if(!Number.isInteger(seed)||seed<1||seed>999999)return
    busy(true);meter(0)
    for(const n of $('siblings').children)n.className=''
    text('stageTitle','Starting the cockpit')
    text('stageNote',rig?'Preparing the rail test…':'Loading the offline physics engine…')
    $('testResult').innerHTML='<p>Eight pilots are competing on matched weather.</p>'
    try{
      link=URL.createObjectURL(new Blob([source],{type:'text/javascript'}))
      const job=worker=new Worker(link)
      job.onmessage=({data})=>{
        if(worker!==job)return
        if(data.error)return failed(data.error)
        if(data.done)return completed(data.done)
        const v=data.progress;meter(v.n)
        text('stageTitle',v.gen===8?'Testing on new flights':'Generation '+v.gen+' of 8')
        text('stageNote',v.n+' of 256 training flights')
        $('siblings').children[v.gen-1].className='finished'
        $('testResult').innerHTML=`<p>Generation ${v.gen} ${rig?'held':'caught'} <b>${v.catches} of 32</b>. Best average loss ${v.best.toFixed(3)}. ${v.gen===8?'Testing on new courses…':'The best three pilots pass on their weights.'}</p>`
      }
      job.onerror=e=>{if(worker===job)failed(e.message||'The worker was blocked by the browser.')}
      job.postMessage({...assets,model:info.model,genes:info.genes,start:trim?info.rigPilots.RigLocal:rig?info.rigPilots.Earlier:info.pilots.C,seed,rig,trim})
    }catch(e){failed(String(e))}
 }
 $('newSeed').onclick=()=>{$('trainSeed').value=1+crypto.getRandomValues(new Uint32Array(1))[0]%999999}
 $('begin').onclick=start
 $('stop').onclick=()=>{cleanup();text('stageTitle','Training stopped');text('stageNote','No new pilot saved.');text('testResult','Start again when you’re ready.')}
 $('useNew').onclick=()=>fly(saved?.firstTest,Number($('trialList').value||0))
 $('objective').onchange=()=>{
   const trim=$('objective').value==='trim',rig=$('objective').value==='rail'
   if(['8192','1962','7758'].includes($('trainSeed').value))$('trainSeed').value=trim?'8192':rig?'1962':'7758'
   text('stageTitle',trim?'Train for early trim':rig?'Train for contact':'Train for wind')
   text('stageNote','8 generations · 256 training flights')
   text('testResult',trim?'Learn 14 wind corrections and test the full path against Rail local on 24 unseen practice flights.':rig?'Train for clean entry and sustained support. The test uses Early local and 24 unseen flights.':'Train the forecast weights for arrival. The test uses Local and 24 unseen flights.')
   meter(0)
   for(const n of $('siblings').children)n.className=''
   $('trialList').hidden=true
   if(saved)$('useNew').textContent='Fly saved pilot'
 }
 $('importPilot').onclick=()=>$('pilotFile').click()
 $('pilotFile').onchange=async e=>{
    const file=e.target.files[0]
    e.target.value=''
    if(!file||worker)return
    try{
       if(file.size>100000)throw Error('File too large')
       const data=JSON.parse(await file.text())
       if(worker)return
       if(!validPilot(data?.cfg,info)||data.format!==format(data.cfg))throw Error('Invalid pilot file')
       saved={cfg:data.cfg}
       $('objective').value=data.cfg.length===40?'trim':data.cfg[1]===1?'rail':'arrival'
       save(data.cfg);busy(false);meter(0)
       for(const n of $('siblings').children)n.className=''
       text('stageTitle','Pilot loaded');text('stageNote','The weights match this version of the simulator.')
       text('testResult',data.cfg.length===40?'Loaded an early trim pilot. Compare it with Rail local.':data.cfg[1]===1?'Loaded a two-rail pilot. Compare it with Early local.':'Loaded a wind pilot. Compare it with Local.')
    }catch{if(!worker)text('stageNote','Choose a valid SpaceQuacks practice pilot file.')}
 }
 $('exportPilot').onclick=()=>{
    if(!saved)return
    const url=URL.createObjectURL(new Blob([JSON.stringify({format:format(saved.cfg),...saved},null,2)],{type:'application/json'}))
    const a=document.createElement('a');a.download='My-Microduck.json';a.href=url;a.click()
    setTimeout(()=>URL.revokeObjectURL(url),10000)
 }
 return {resize:render}
}
