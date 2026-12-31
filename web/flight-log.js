import {names} from './storm-courses.js'
import {readGust,windCodes,readFlight,metricKeys} from './level-bank.js'
const $=id=>document.getElementById(id)
const icon=id=>'<svg aria-hidden="true"><use href="#'+id+'"/></svg>'
const num=n=>n.toLocaleString('en-US')
const rate=(v,n)=>(100*v/n).toFixed(2)+'%'
const fmt=n=>n.toFixed(2)
const pct=x=>(100*x).toFixed(2)
const colors=['#596379','#ff7b65','#ffbf38','#44cfb3']
const tag=id=>String(id).padStart(5,'0')
function reason(s){
 if(!s.reached)return 'No approach'
 if(s.sweepStatus===1)return 'Path blocked'
 if(s.sweepStatus===2)return 'Path uncertain'
 if(s.contact)return 'Contact'
 if(s.held)return 'Held'
 if(s.split>=.42)return 'Uneven pins'
 if(s.tilt>=.07)return 'Tilt'
 if(s.pinSpeed>=1.8)return 'Pin speed'
 if(s.pinOffset>=1.3)return 'Offset'
 if(s.dwell<.5)return 'Lost support'
 return 'Missed'
}
export function logView(info,onOpen){
 const all=$('book'),{bank,levelStudy,gustBank,gustStudy,reflexBank,reflexStudy}=info
 let view,choice=-1,weather='reversal'
 const data=()=>info.books[0].data
 const other=gustBank.comparisons.length
 const present=()=>{
   if(!all.hidden)view.resize()
 }
 function sixReadings(id=2017){
    choice=other
    weather='reversal'
    view=build(id)
    present()
 }
 function showFilm(id){
    choice=-1
    view=build(id)
    present()
 }
 const tests=[['Level','LateTrim'],...gustBank.comparisons,...reflexBank.comparisons]
 function build(selected){
 const extra=choice>=0,reflex=choice>=other
 const ref=reflex?reflexBank:gustBank
 const more=()=>info.books[reflex?2:1].data
 const [right,left]=tests[choice+1]
 const labels=[names[left],names[right]]
 const short=extra?labels:['Late','Early']
 const titles=['Both missed',short[0]+' only',short[1]+' only','Both held']
 const codes=extra?windCodes(ref,weather,left,right):Uint8Array.from(atob(bank.outcomes),c=>c.charCodeAt(0))
 const totals=extra?[0,0,0,0]:bank.sums
 if(extra)for(const k of codes)totals[k]++
 const total=codes.length
 let subset=-1,drawn=false
 const record=id=>extra?readGust(more(),id,ref.arms,weather,left,right):readFlight(data(),id)
 const n=totals.reduce((s,x)=>s+x,0)
 const late=totals[3]+totals[1],early=totals[3]+totals[2]
 const study=extra?(reflex?reflexStudy:gustStudy).groups[weather]:levelStudy.groups.hard
 const gain=study.pairs[right+'-'+left]
 if(n!==total||total!==(extra?ref.count:8192)||gain.gain!==totals[2]||gain.loss!==totals[1]||
     study.pilots[left].held!==late||study.pilots[right].held!==early)throw Error('Inconsistent flight log')
 if(!selected||selected>n)selected=Math.max(1,codes.indexOf(2)+1)
 const descriptions={
   LateTrim:'Late trim adds its learned wind correction at 5 m.',
   Level:'Early trim adds its learned wind correction below 91 m.',
   Pulse:'Pulse learned a stronger response after the first 120 ms.',
   Careful:'Careful paid a higher penalty for interference during training.',
   Reflex:'Reflex uses the first 120 ms to choose between Early trim and '+names[reflexBank.source]+'.',
   Standard:'Standard trained without a sudden reversal.',
   Mixed:'Mixed trained with a wind reversal on half the approaches.',
   Snapshot:'Snapshot keeps the change measured in the first 120 ms.',
   Tracking:'Tracking continues to update its wind estimate.',
   KeepUpdating:'Updates on lets Snapshot keep updating with its original weights.',
   StopUpdating:'Updates off freezes Tracking’s estimate after the first 120 ms.'
 }
 const intro=extra?descriptions[left]+' '+descriptions[right]+' Switch the wind to try the same starts both ways.':
   'Both ducks estimate wind from their motion. Early trim can start correcting at 91 m. Late trim gets the same training budget and starts its extra correction at 5 m.'
 const windNote=extra?(weather==='reversal'?'The steady push changes direction at 5 m. The tower wake depends on each path.':'No extra wind change at 5 m. The same '+num(n)+' starts are available with the steady push reversed.'):'The gust clock starts at each duck’s 5 m crossing.'
 const stat=(id,name,value,color)=>`<div class="logTotal" style="--ink:${color}"><span>${name}</span><strong id="${id}">${num(value)}</strong><em>${rate(value,n)}</em></div>`
 all.innerHTML=`<div class="wrap bookWrap">
    <div class="headrow"><div><div class="eyebrow">Flight log &nbsp; / &nbsp; Hard weather</div><h1>${num(n)} shots at the tower.</h1></div>
    <button id="bookCSV" class="ghost">${icon('db')}Save flight log</button></div>
    <div class="bookTabs">
      <select id="bookStudy" aria-label="Pilot comparison">${tests.map(([a,b],i)=>`<option value="${i-1}" ${i-1===choice?'selected':''}>${names[b]} vs ${names[a]}</option>`).join('')}</select>
      <button id="filmPair" class="ghost">${icon('play')}Film #00142</button>
      ${reflex?'<button id="sixFilm" class="ghost">'+icon('play')+'Film #02017</button>':'<button id="reflexPair" class="ghost">'+icon('wind')+'Test Reflex</button>'}
      ${extra?`<div class="bookSwitch"><button id="calmWind" aria-pressed="${weather==='normal'}">Normal</button><button id="flippedWind" aria-pressed="${weather==='reversal'}">Wind reversal</button></div>`:`<button id="stressPair" class="ghost">${icon('switch')}Wind reversal test</button>`}
    </div>
    <p class="intro">${intro}</p>
    <div class="logLayout">
     <div class="logMap panel">
      <div class="totals">${stat('lateTotal',labels[0],late,'#d2d8df')}${stat('earlyTotal',labels[1],early,'#64eaca')}</div>
      <div class="mosaic" id="mosaic"><canvas width="1536" height="768" id="skygrid" role="slider" tabindex="0" aria-label="Select a paired flight with the arrow keys. Enter replays." aria-valuemin="1" aria-valuemax="${n}"></canvas><i id="crosshair"></i></div>
      <div class="bookKey">${[3,2,1,0].map(i=>`<button data-result="${i}" aria-pressed="false" style="--dot:${colors[i]}" ${!totals[i]?'disabled':''}><i></i>${titles[i]} <b>${num(totals[i])}</b></button>`).join('')}</div>
      <p class="tiny mapHelp">Each cell is one paired flight. Select a color to find matching results.</p>
     </div>
     <aside class="logRead panel">
       <div class="bookPicker"><button id="prevPair" aria-label="Previous matching flight">${icon('next')}</button><label>#<input aria-label="Flight number" inputmode="numeric" id="pairNo" maxlength="5"></label><button id="nextPair" aria-label="Next matching flight">${icon('next')}</button></div>
       <div class="logResult" role="status" id="pairResult"></div>
       <div id="miniBars"></div>
       <p class="tiny" id="bookNote"></p>
       <div class="buttons"><button id="playPair" class="gold">${icon('play')}Fly this pair</button><button id="randomPair" title="Random matching pair" aria-label="Random matching pair" class="ghost">${icon('switch')}</button></div>
     </aside>
    </div>
    <div class="bookFindings">
      <article><div class="eyebrow">Matched outcomes</div><h3>${num(gain.gain)} gained &nbsp; / &nbsp; ${num(gain.loss)} lost</h3><p>${names[right]} changed the hold rate by ${pct(gain.net)} percentage points. The simultaneous 95% interval runs from ${pct(gain.low)} to ${pct(gain.high)} points.</p></article>
      <article><div class="eyebrow">What counts</div><h3>Full path + both rails</h3><p>Clear the moving arms, pass the entry checks, then stay supported through the last half second. Each pair uses the same starting conditions and relative gust history. ${windNote}</p></article>
      <article><div class="eyebrow">Original records</div><h3>Every miss included</h3><p>${reflex?'An independent development panel chose the Reflex rule. The 8,192 test starts here are new.':extra?'The four new pilots each trained for 72 generations. Updates on and Updates off reuse the same learned weights.':'Both pilots learned 14 extra weights over 60 generations.'} The flight log reruns their frozen decisions locally. Training, weather checks and the other pilots are in Evidence.</p></article>
    </div>
 </div>`
 const grid=$('skygrid'),ctx=grid.getContext('2d'),cursor=$('crosshair')
 function draw(){
   const width=all.clientWidth||window.innerWidth
   const cols=width<600?64:128,rows=n/cols
   const sy=(width<600?6:12)*(8192/n)
   grid.width=cols*12;grid.height=sy*rows
   for(let i=0;i<n;i++){
      const code=codes[i]
      ctx.fillStyle=subset<0||subset===code?colors[code]:'#28313d'
      ctx.fillRect(i%cols*12+1,Math.floor(i/cols)*sy+1,10,sy-2)
   }
   drawn=true
   for(const btn of all.querySelectorAll('[data-result]'))btn.setAttribute('aria-pressed',+btn.dataset.result===subset)
 }
 function select(id){
    if(!drawn)draw()
    selected=id
    const f=record(id),code=codes[id-1],cols=grid.width/12
    const s=f.scores
    $('pairNo').value=tag(id)
    grid.setAttribute('aria-valuenow',String(id))
    grid.setAttribute('aria-valuetext','Flight '+id+'. '+titles[code])
    cursor.style.left=((id-1)%cols+.5)/cols*100+'%'
    cursor.style.top=(Math.floor((id-1)/cols)+.5)/(n/cols)*100+'%'
    $('pairResult').textContent=titles[code]
    $('pairResult').style.color=code===0?'#bac2d1':colors[code]
    const unit=(v,k)=>!v.reached?'—':k==='tilt'?fmt(v[k]*180/Math.PI)+'°':fmt(v[k])
    const a=s[left],b=s[right]
    const rows=[['Pin split','split',.42,'m'],['Pin speed','pinSpeed',1.8,'m/s'],['Tilt','tilt',.07,''],['Support','dwell',.5,'s']]
    const display=(v,k,limit)=>`<td class="${v.reached&&(k==='dwell'?v[k]<limit:v[k]>=limit)?'red':''}">${unit(v,k)}</td>`
    $('miniBars').innerHTML=`<table aria-label="Selected approach measurements"><thead><tr><th></th><th>${short[0]}</th><th>${short[1]}</th></tr></thead>
    <tbody>${rows.map(([label,key,limit,unit])=>`<tr><th>${label} <small>${unit}</small></th>${display(a,key,limit)}${display(b,key,limit)}</tr>`).join('')}
    <tr class="tagRow"><th>Result</th><td>${reason(a)}</td><td>${reason(b)}</td></tr></tbody></table>`
    $('bookNote').textContent=reflex&&right==='Reflex'?(!f.decision.ready?'Flight ended before the measurement.':f.decision.allowed?'After 120 ms, Reflex chose '+names[reflexBank.source]+'’s extra response.':'After 120 ms, Reflex stayed on Early trim. No extra response.'):'The pins must be less than 42 cm apart vertically when the lower pin is 4 cm above its rail. Support is the final stretch with both rails loaded.'
 }
 function nearest(start,step=1){
    for(let j=0;j<n;j++){
       const id=1+((start-1+step*j)%n+n)%n
       if(subset===-1||codes[id-1]===subset)return id
    }
    return selected
 }
 function exact(id){
   if(!Number.isInteger(id)||id<1||id>n)id=selected
   if(subset>=0&&codes[id-1]!==subset){subset=-1;draw()}
   select(id)
 }
 function picked(e){
   const r=grid.getBoundingClientRect()
   const cols=grid.width/12,rows=n/cols
   const x=Math.min(cols-1,Math.max(0,Math.floor((e.clientX-r.left)*cols/r.width)))
   const y=Math.min(rows-1,Math.max(0,Math.floor((e.clientY-r.top)*rows/r.height)))
   return y*cols+x+1
 }
 function play(){onOpen(record(selected))}
 grid.onclick=e=>select(nearest(picked(e)))
 grid.ondblclick=play
 grid.onkeydown=e=>{
   const move={ArrowLeft:-1,ArrowRight:1,ArrowUp:-grid.width/12,ArrowDown:grid.width/12,Home:1-selected,End:n-selected}
   if(e.key==='Enter'){e.preventDefault();play();return}
   if(!(e.key in move))return
   e.preventDefault()
   const by=move[e.key]
   select(nearest(selected+by,Math.sign(by)||1))
 }
 $('pairNo').onfocus=e=>e.target.select()
 $('pairNo').onchange=e=>exact(Number(e.target.value))
 $('pairNo').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();exact(Number(e.target.value));e.target.blur()}}
 $('prevPair').onclick=()=>select(nearest(selected-1,-1))
 $('nextPair').onclick=()=>select(nearest(selected+1))
 $('randomPair').onclick=()=>{
    const options=[]
    for(let i=0;i<n;i++)if(i+1!==selected&&(subset<0||codes[i]===subset))options.push(i+1)
    if(options.length)select(options[Math.floor(Math.random()*options.length)])
 }
 $('playPair').onclick=play
 for(const btn of all.querySelectorAll('[data-result]'))btn.onclick=()=>{
    subset=subset===+btn.dataset.result?-1:+btn.dataset.result
    draw();select(nearest(selected))
 }
 $('bookCSV').onclick=()=>{
    const rows=[['flight','pilot',...metricKeys].join(',')]
    for(let i=1;i<=n;i++){
       const {scores}=record(i)
       for(const k in scores)rows.push([i,k,...Object.values(scores[k])].join(','))
    }
    const url=URL.createObjectURL(new Blob([rows.join('\r\n')],{type:'text/csv'}))
    const a=document.createElement('a');a.download=extra?`SpaceQuacks-${weather}-${left}-${right}.csv`:'SpaceQuacks-8192-pairs.csv';a.href=url;a.click()
    setTimeout(()=>URL.revokeObjectURL(url),1e4)
 }
 function resize(){if(!all.hidden){draw();select(selected)}}
 function swap(next,state=weather){
    const keep=choice>=0&&next>=0&&(choice>=other)===(next>=other)
    choice=next;weather=state
    view=build(keep?selected:next<0?142:undefined)
    present()
 }
 $('bookStudy').onchange=e=>swap(+e.target.value)
 $('filmPair').onclick=()=>{showFilm(142);view.play()}
 if(!reflex)$('reflexPair').onclick=()=>swap(other,'reversal')
 else $('sixFilm').onclick=()=>{sixReadings();view.play()}
 if(extra){
    $('calmWind').onclick=()=>swap(choice,'normal')
    $('flippedWind').onclick=()=>swap(choice,'reversal')
 }else $('stressPair').onclick=()=>swap(0,'reversal')
 return {resize,select:exact,record,play}
 }
 view=build(142)
 window.addEventListener('resize',present)
 return {resize:present,select:id=>{if(id==='wind'||id==='reflex'){choice=id==='reflex'?other:0;weather='reversal';view=build();present()}else showFilm(id)},record:id=>view.record(id),show:(id,isReflex=false)=>{if(isReflex)sixReadings(id);else showFilm(id);view.play()}}
}
