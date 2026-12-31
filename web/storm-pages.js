import {names} from './storm-courses.js'

export const num=n=>n.toLocaleString('en-US')
const signed=(n,d=0)=>(n>0?'+':'')+n.toFixed(d).replace('-','−')
const pct=n=>(100*n).toFixed(2)+'%'
const pp=n=>signed(100*n,2)
const $=id=>document.getElementById(id)
const icon=id=>'<svg aria-hidden="true"><use href="#'+id+'"/></svg>'
const decisions={benefit:'More catches',harm:'Fewer catches',equivalent:'Within ±0.5 pp',unresolved:'Unresolved'}
const levels=['Moderate','Severe'],phases=['Early','Middle','Late']
const badge=v=>'<span class="pill '+v.decision+'">'+decisions[v.decision]+'</span>'
const bars=n=>Math.sign(n)>0?'mint':n<0?'red':''
const group=(name,prefix,labels,active)=>`<div class="filter"><small>${name}</small><div class="seg" role="group" aria-label="${name}">${labels.map((tag,i)=>`<button class="${i===active?'on':''}" aria-pressed="${active===i}" data-${prefix}="${i}">${tag}</button>`).join('')}</div></div>`
const download=(name,content,type)=>{
 const url=URL.createObjectURL(new Blob([content],{type}))
 const link=document.createElement('a');link.href=url;link.download=name;link.click()
 setTimeout(()=>URL.revokeObjectURL(url),1e4)
}
const csv=(name,rows)=>{
 const keys=Object.keys(rows[0])
 const text=[keys.join(','),...rows.map(r=>keys.map(k=>r[k]).join(','))].join('\r\n')
 download(name,text,'text/csv')
}
const title=(over,text,extra='')=>`<div class="headrow"><div><div class="eyebrow">${over}</div><h1>${text}</h1></div>${extra}</div>`
const segment=(node,key,on)=>{
 for(const btn of node.querySelectorAll('[data-'+key+']'))btn.onclick=()=>{
    for(const b of btn.parentNode.children){
      b.classList.toggle('on',btn===b);b.setAttribute('aria-pressed',btn===b)
    }
    on(+btn.dataset[key])
 }
}
const sorted=x=>Array.from(new Set(x)).sort((a,b)=>a-b)
export function mapView(info,fly){
 const page=$('map'),cells=info.timing.cells
 const errors=sorted(cells.map(c=>c.error)),leads=sorted(cells.map(c=>c.usable)).reverse()
 let phase=0,level=1,lead=500,error=0
 page.innerHTML=`<div class="wrap">
 ${title('Timing experiment   /   252 settings','How early is early enough?','<button class="ghost" id="mapcsv">'+icon('db')+'Save CSV</button>')}
 <p class="intro">Choose when the duck hears about the gust and how wrong the prediction is. Each square compares 4,096 approaches against local control using the arrival score.</p>
 <div class="toolbar">${group('Gust arrival','phase',phases,phase)}${group('Strength','level',levels,level)}<span id="mapInfo"></span></div>
 <div class="maplayout"><section class="panel matrix">
  <div class="charttitle"><h2>Change in catch rate</h2><small>Percentage points</small></div>
  <div class="plot"><div class="axisTop">Predicted arrival error (ms)</div><div class="axisSide">Usable warning (ms)</div><div id="cells"></div></div>
  <div class="tags">${Object.entries(decisions).map(([id,label])=>`<span class="key ${id}"><i></i>${label}</span>`).join('')}</div>
 </section><aside id="tileDetail" class="panel"></aside></div>
 <details class="more"><summary>How to read the timing test</summary>
 <p>Positive warning means the earliest control effect precedes the gust. Negative warning means it has already arrived. One control tick takes 20 ms, so a requested 250 ms becomes 240 usable ms. Negative arrival error predicts the gust too soon. Positive predicts it too late.</p>
 <p>The number is the observed difference in percentage points. Color shows the decision from simultaneous 95% intervals across the grid. An interval fully beyond ±0.5 points is a change, one wholly inside is equivalent, and an overlap with a boundary is unresolved. A gray cell can still have a large estimated effect.</p>
 <p>This experiment delivers one synthetic warning about a single pulse. It isolates timing by fixing the shape and direction. It uses separate courses from the sensor trial. Each phase varies by up to 120 ms. The same 4,096 starting cases are reused across the 252 settings.</p>
 </details></div>`
 $('mapcsv').onclick=()=>csv('SpaceQuacks-timing.csv',cells)
 function detail(v){
   const gain=v.rescue-v.spoil
   $('tileDetail').innerHTML=`<div class="row">${badge(v)}<small>Selected cell</small></div>
      <div class="number ${bars(gain)}">${pp(v.net)}<small>pp</small></div>
      <p class="range">95% interval &nbsp; ${pp(v.low)} to ${pp(v.high)}</p>
      <div class="readouts"><p>Usable warning<b>${v.usable} ms</b></p><p>Arrival error<b>${signed(v.error)} ms</b></p></div>
      <div class="readouts"><p>Local catches<b>${num(v.base)}</b></p><p>With warning<b>${num(v.arm)}</b></p></div>
      <div class="duo"><span><strong class="mint">${num(v.rescue)}</strong> rescued</span><span><strong class="red">${num(v.spoil)}</strong> spoiled</span></div>
      <button id="flyCell" class="gold">${icon('plane')}Fly this setting</button>
      <p class="tiny">Replays the first pair at this setting. The rates above include all ${num(v.n)} pairs.</p>`
   $('flyCell').onclick=()=>fly(v)
 }
 function render(){
   const pick=cells.filter(c=>c.phase===phase&&c.level===level)
   const find=(l,e)=>pick.find(c=>c.error===e&&c.usable===l)
   $('mapInfo').textContent='Onset '+(pick[0].onset/1000).toFixed(1)+' s  ·  Peak '+info.timing.levels[level].join('–')
   $('cells').innerHTML='<span></span>'+errors.map(n=>'<small>'+signed(n)+'</small>').join('')+leads.map(l=>`<small>${l}</small>`+errors.map(e=>{
    const v=find(l,e),n=100*v.net
    const alpha=(.15+.78*Math.min(1,Math.sqrt(Math.abs(n)/(v.decision==='harm'?12:65)))).toFixed(2)
    return `<button class="cell ${v.decision}" style="--fill:${alpha}" data-lead="${l}" data-error="${e}" aria-pressed="${l===lead&&e===error}" title="${l} ms warning, ${signed(e)} ms error · ${pp(v.net)} pp · ${decisions[v.decision]}" aria-label="${l} milliseconds warning, ${signed(e)} milliseconds error, ${pp(v.net)} percentage points, ${decisions[v.decision]}">${Math.abs(n)<.05?'0.0':signed(n,1)}</button>`
   }).join('')).join('')
   for(const cell of $('cells').querySelectorAll('button'))cell.onclick=()=>{
      lead=+cell.dataset.lead;error=+cell.dataset.error
      for(const b of $('cells').querySelectorAll('button'))b.setAttribute('aria-pressed',b===cell)
      detail(find(lead,error))
   }
   detail(find(lead,error))
 }
 segment(page,'phase',n=>{phase=n;render()})
 segment(page,'level',n=>{level=n;render()})
 render()
}
const armNames={...names,B:'Same clock',Shift:'Late forecast',Shuffle:'Shuffled forecast',DFast:'Fast transport',TunedLocal:'Retuned local',Eplus:'Tuned oracle',Dplus:'Tuned transport',Joint:'Joint training',Linear:'Linear correction'}
const trial=(caption,table)=>`<div class="tableWrap"><table><caption>${caption}</caption>${table}</table></div>`
const head=tags=>'<thead><tr>'+tags.map(s=>'<th scope="col">'+s+'</th>').join('')+'</tr></thead>'
const body=rows=>'<tbody>'+rows.map(line=>'<tr><th scope="row">'+line[0]+'</th>'+line.slice(1).map(s=>'<td>'+s+'</td>').join('')+'</tr>').join('')+'</tbody>'
const count=(data,id)=>num(data.arms[id].catch)
const rate=(data,id)=>pct(data.arms[id].catch/data.arms[id].n)
function contactView(info,open){
 const board=$('contactPanel')
 const study=info.contactStudy,control=info.controlStudy
 let key='hard',sensor='normal',compare='RigCheck-Watch'
 const choices=study.populations.hard.normal.pairs
 const label=k=>k.split('-').map(s=>names[s]).join(' vs ')
 board.innerHTML=`<div class="scorehead"><h2>Two-rail test</h2><button class="ghost" id="rigCSV">${icon('db')}Rail data</button></div>
 <div class="toolbar">${group('Weather','railpop',['Hard','Ordinary'],0)}${group('Sensor','railpol',['Normal','Reversed'],0)}
 <span>2,048 approaches per pilot</span></div>
 <div class="scorebody"><div class="panel" id="railBars"></div><aside id="railCompare" class="panel">
 <label class="charttitle"><h2>Net holds</h2><select id="contrast" aria-label="Change comparison">${Object.keys(choices).map(k=>`<option value="${k}" ${k===compare?'selected':''}>${label(k)}</option>`).join('')}</select></label>
 <div id="contrastResult"></div>
 </aside></div>
 <details class="more"><summary>How the film example was picked</summary><p>Flight #01962 is a selected illustration from the hard rail test. Both pilots held the rocket with honest signals in all five settings. Under reversal, Rail forecast missed the deadline and Rail check held in all five. These pilots trained different forecast weights. Five physics settings repeat one course.</p><p>On the nominal setting, the slower pin took 1.42 seconds to load on Rail forecast and 0.30 on Rail check. The two checks below isolate timing and the final sensor decision.</p><button class="ghost" id="filmStory">${icon('play')}Replay #01962</button></details>
 <details class="more" id="sweepPanel"><summary>Before contact · closing arms</summary>
 <p>Full path adds a clearance check to the nominal rail test. From 5 m down to 4 cm of lower pin clearance, the arms swing in. We test the hull and both pins against the moving beams, the rails and the tower, including the motion between 20 ms frames. An overlap or unresolved interval fails the flight. The existing rail test above starts at 4 cm.</p>
 <div id="approachTable"></div>
 <p>Changing the displayed closing motion exposed an assumption in early replays. The old arms could pass through the hull before handoff. Full path uses the corrected hinge motion. The geometry test supplies no forces to the pilot. It is a follow-up on these same flights.</p>
 <p>On flight #00058, both pilots pass Two rails. Only Rail local clears the closing arms. Try switching between Two rails and Full path.</p>
 <button class="ghost" id="sweepStory">${icon('play')}Replay #00058</button></details>
 <details class="more"><summary>Contact limits and all five settings</summary>
 <p>At 4 cm clearance, the booster coasts under gravity for 1.80 seconds. The rails are already closed. Each needs to carry over 5% of the booster’s weight by 0.75 s. The two contacts can be at most 0.50 s apart. Both rails must stay loaded throughout the final 0.50 s.</p>
 <p>Both pins also face speed, position and angle limits on entry. Any force outside the allowed pin and rail pairs fails the test, including contact already present when the drop starts. Rebound, travel and peak loads have limits too. This is a simplified game with invented masses and springs.</p>
 <div id="contactTable"></div><div id="overlapNote"></div><p>Each row repeats the same approaches. Half and quarter shorten the timestep from 2.5 ms. The other settings reduce friction or double the spring stiffness. The nominal result always uses the original settings.</p>
 <p>Rail pilots have new weights trained against this test and plan for 1.70 seconds instead of 3.50. Rail check and Rail local share their local steering weights. A comparison with the older Cross-check changes the clock, objective and training budget.</p></details>
 <div class="feature"><div><div class="eyebrow">Same duck   /   New test</div><h2>What did the check change?</h2>
 <div id="voteFinding"></div><button class="gold" id="realStory">${icon('play')}Replay #03967</button></div>
 <div id="voteTable"></div></div>
 <p class="tiny">The two versions share the same weights and 400 ms wait. Check off skips the final consistency test. Both still require eligible, fresh data. This separate test uses 8,192 hard weather histories. Flipping the sensor reuses the same histories.</p>
 <details class="more"><summary>Changing the clock and the weights separately</summary><div id="factorTable"></div><p>All four use only local feedback. These are new hard approaches with identical starts and synthetic wind. This separates the clock setting from the choice of trained weights for the two tested pilots.</p></details>`
 const c=control.panels
 $('voteTable').innerHTML=trial('Holds on a separate set of 8,192 hard approaches',head(['Wind signal','Check off','Rail check','Gained','Lost'])+body(['normal','reversed'].map((k,i)=>{
     const z=c[k].pilots,p=c[k].pairs['RigCheck-Bypass']
     return [i?'Reversed':'Normal',num(z.Bypass.held),num(z.RigCheck.held),num(p.gain),num(p.loss)]
 })))
 const n=c.normal.pilots
 $('factorTable').innerHTML=trial('Same local weights at both clock settings',head(['Weights','3.50 s','1.70 s','Change'])+body([['Arrival','A','Earlier'],['Rail','Late','RigLocal']].map(([label,b,a])=>[label,num(n[b].held),num(n[a].held),pp((n[a].held-n[b].held)/n[a].n)+' pp'])))
 const sentence=key=>{
    const v=c[key].pairs['RigCheck-Bypass'],gain=v.gain-v.loss
    return (key==='normal'?'Normal':'Reversed')+' readings gave Rail check '+(gain===0?'the same number of holds':Math.abs(gain)+(gain>0?' more':' fewer')+' holds')+' (95% interval '+pp(v.low)+' to '+pp(v.high)+' pp).'
 }
 $('voteFinding').innerHTML='<p>'+sentence('reversed')+' '+sentence('normal')+'</p>'
 $('realStory').onclick=()=>open(info.deck.findIndex(d=>d.name==='vote'&&d.id===3967),0)
 $('filmStory').onclick=()=>open(info.deck.indexOf(info.hero),5)
 $('sweepStory').onclick=()=>open(info.deck.findIndex(d=>d.name==='sweep'),5)
 $('rigCSV').onclick=()=>csv('SpaceQuacks-two-rails.csv',Object.entries(study.populations).flatMap(([panel,all])=>Object.entries(all).flatMap(([sensor,data])=>Object.entries(data.pairs).map(([comparison,v])=>({panel,sensor,comparison,...v})))))
 function draw(){
    const panel=study.populations[key][sensor],p=panel.pilots,v=panel.pairs[compare]
    const order=['A','C','F','Watch','RigLocal','RigForecast','RigCheck']
    const pilot=compare.split('-')[0]
    $('railBars').innerHTML=`<div class="charttitle"><h2>Successful holds</h2><small>Nominal rails</small></div>
      <div class="barlist">${order.map(tag=>`<div class="barrow ${tag===pilot?'selected':''}"><strong>${names[tag]}</strong><div><span style="width:${pct(p[tag].held/p[tag].n)}"></span></div><b>${pct(p[tag].held/p[tag].n)}</b><small>${num(p[tag].held)}</small></div>`).join('')}</div>
      <p class="tiny">A hold requires clean entry and sustained load on both rails. Every attempt counts.</p>`
    $('contrastResult').innerHTML=`<div class="number ${bars(v.net)}">${pp(v.net)}<small>pp</small></div><p class="range">95% interval &nbsp; ${pp(v.low)} to ${pp(v.high)}</p>
       <div class="duo"><span><strong class="mint">${num(v.gain)}</strong> gained</span><span><strong class="red">${num(v.loss)}</strong> lost</span></div>
       <p class="tiny"><b class="${v.passesExtraLimits?'mint':'red'}">${v.addedContacts} new unwanted contacts.</b> ${!v.passesExtraLimits?'The upper bound for extra contact or missed arrival exceeds the 0.5 point limit.':v.advantage?'The gain cleared the half-point threshold and both extra-risk limits.':v.high<-.005?'Holds decreased by more than half a point.':'The data do not establish a gain above half a point.'}</p>`
    $('approachTable').innerHTML=trial('Closing arms · '+key+' weather · '+sensor+' sensor',head(['Pilot','Two rails','Full path','Holds removed','Overlaps¹','Unresolved'])+body(order.map(id=>{
       const v=info.approach.panels[key][id][sensor]
       return [names[id],num(v.held),num(v.heldAndClear),num(v.excludedHolds),num(v.overlap),num(v.unresolved)]
    })))+'<p>¹ All approaches with an intersection, including those that would already have failed.</p>'
    const detail=info.clearance[key][sensor][pilot]
    $('overlapNote').innerHTML='<p>'+names[pilot]+' began the free drop with '+num(detail.activeAtStart)+' unwanted contacts already active. Another '+num(detail.activeLaterOnly)+' happened later. Samples begin at rail handoff. They cannot tell us the first instant of a collision during approach.</p>'
    $('contactTable').innerHTML=trial('Holds in '+key+' weather · '+sensor+' sensor',head(['Pilot','Nominal','Half','Quarter','Slippery','Stiff','Contacts¹','No arrival¹'])+body(order.map(id=>{
      const z=p[id]
      return [names[id],num(z.held),...study.modes.slice(1).map(k=>num(z.sensitivity[k].held)),num(z.collision),num(z.noArrival)]
    })))+'<p>¹ Unwanted contacts and failure to reach handoff use nominal settings.</p>'
 }
 segment(board,'railpop',i=>{key=i?'ordinary':'hard';draw()})
 segment(board,'railpol',i=>{sensor=i?'reversed':'normal';draw()})
 $('contrast').onchange=e=>{compare=e.target.value;draw()}
 draw()
}
async function verifyRecords(info){
 const btn=$('verifyRecords'),desc=$('integrityNote')
 btn.disabled=true
 try{
    if(!window.crypto?.subtle)throw Error('Use a secure local browser with SHA-256 support.')
    let count=0,bytes=0
    for(const {data,meta,label} of info.books){
       const payload=new Uint8Array(meta.count*meta.stride)
       for(let i=0;i<meta.count;i++){
           payload.set(data.row(i+1),i*meta.stride)
           if((i+1)%512===0){
               desc.textContent=label+' · checking '+num(i+1)+' of '+num(meta.count)
               await new Promise(r=>setTimeout(r,0))
           }
       }
       const hash=new Uint8Array(await crypto.subtle.digest('SHA-256',payload))
       const want=Array.from(hash,v=>v.toString(16).padStart(2,'0')).join('')
       if(want!==meta.scenarios)throw Error('Stored values differ from the native archive for '+label)
       count+=meta.count;bytes+=payload.length
    }
    desc.textContent=num(count)+' starts verified · '+num(bytes)+' bytes match the native archives.'
    desc.dataset.status='pass'
 }catch(err){
    desc.textContent='Verification failed. '+err.message
    desc.dataset.status='fail'
 }finally{btn.disabled=false}
}
// The probability here describes the user's chosen mix. It never enters the controller.
function mixtureView(info){
 const r=info.reflexRepeat
 if(!r)return
 const a=r.groups.normal,b=r.groups.reversal,pair='Reflex-Level'
 const fields=r.mixtures,middle=r.first
 const lower=Math.floor(100*Math.min(...fields.map(q=>q.low)))-1
 const upper=Math.ceil(100*Math.max(...fields.map(q=>q.high)))+1
 const y=v=>190-168*(100*v-lower)/(upper-lower)
 const x=i=>42+5.52*i
 const point=(i,k)=>x(i)+','+y(fields[i][k])
 const tick=y(.005)
 const axis=[0,5,10,15,20].filter(t=>t<=upper)
 const line=(text,row)=>[text,num(row.pilots.Level.held),num(row.pilots.Reflex.held),num(row.used),num(row.pairs[pair].gain),num(row.pairs[pair].loss),pp(row.pairs[pair].net),num(row.pairs[pair].addedContacts),num(row.pairs[pair].addedMissing)]
 $('mixture').innerHTML=`<div class="scorehead"><h2>How often does the wind flip?</h2><button id="mixSave" class="ghost">${icon('db')}All mixes</button></div>
 <p>We kept the pilots and thresholds fixed and tried ${num(r.tests)} new starts in both winds. This time the two-part test <b>${r.bothCriteria?'passed':'did not pass'}</b>. This follow-up stands on its own. Count changes below compare Reflex with Early trim.</p>
 <div class="mixbox">
  <div class="mixplot">
   <small>Extra holds per 100 approaches</small>
   <svg id="mixPlot" viewBox="0 0 620 222" role="img" aria-label="Difference in holds per hundred between Reflex and Early trim. The shaded area shows the uncertainty interval. The horizontal dashed line marks half a point.">
   ${axis.map(t=>`<path d="M42 ${y(t/100)}H594" stroke="#3b4553"/><text x="29" y="${y(t/100)+5}" text-anchor="end">${t}</text>`).join('')}
   ${[0,25,50,75,100].map(i=>`<text x="${x(i)}" y="214" text-anchor="middle">${i}%</text>`).join('')}
   <path d="M42 ${tick}H594" stroke="#ffbf38" stroke-width="2" stroke-dasharray="5 6"/>
   <polygon points="${[point(0,'low'),point(100,'low'),point(100,'high'),point(0,'high')].join(' ')}" fill="#64eaca" opacity=".21"/>
   <polyline points="${point(0,'net')} ${point(100,'net')}" fill="none" stroke="#64eaca" stroke-width="3"/>
   <g id="mixDot"><path d="M0 20V190" stroke="#dce4ed" stroke-dasharray="2 3" stroke-width="2"/><circle r="8" fill="var(--gold)" stroke="#171c22" stroke-width="3"/></g>
   </svg>
   <label for="mixSlider">Wind reversal at 5 m <b id="mixShare"></b></label>
   <input id="mixSlider" type="range" min="0" max="100" step="1" value="10" aria-describedby="mixExplain">
  </div>
  <div class="mixread" aria-live="polite">
   <small>Net gain per 100</small><strong id="mixGain"></strong>
   <span id="mixInterval"></span>
   <p id="mixRisk">Upper bounds on new failures<br>Arm contact &nbsp;<b id="mixContact"></b><br>Missed handoff &nbsp;<b id="mixMissing"></b></p>
   <p id="mixUse"></p>
   <button id="mixCross" class="ghost">Go to ${middle}%</button>
  </div>
 </div>
 <p id="mixExplain">Choose how often the wind reverses at 5 m. All other approaches use normal hard wind. The line shows the estimated change. The shaded band combines the two intervals. Its lower edge must beat the dashed line at +0.50, and both upper risk limits must stay within 0.50%. ${middle===null?'No mix meets every condition.':'The first whole percent to clear all three limits is '+middle+'%.'} The share is hypothetical. The duck never sees it.</p>
 <details class="more" id="mixTable"><summary>Separate test results and checks</summary>
 ${trial('Holds in the repeat test · '+num(r.tests)+' starts per row',head(['Wind','Early trim','Reflex','Uses','Gained','Lost','Net pp','New contacts','New misses at handoff'])+
    body([line('Normal',a),line('Reversal',b)]))}
 <p>All three pilots flew from reset in both conditions. Pulse supplied the unrestricted control. The 24 one-sided bounds use the same error allowance as the first test. The 101 mixes use only those bounds. We kept the first results separate.</p>
 </details>`
 const range=$('mixSlider')
 const update=()=>{
    const i=Number(range.value),q=fields[i]
    $('mixShare').textContent=i+'%'
    $('mixGain').textContent=pp(q.net)
    $('mixInterval').textContent=pp(q.low)+' to '+pp(q.high)
    const upperPct=v=>(Math.ceil(100000*v)/1000).toFixed(3)+'%'
    $('mixContact').textContent=upperPct(q.contactUpper)
    $('mixMissing').textContent=upperPct(q.missingUpper)
    $('mixUse').textContent=q.passes?'Clears all three limits':'Doesn’t clear all three limits'
    $('mixUse').className=q.passes?'mint':''
    $('mixDot').setAttribute('transform','translate('+x(i)+' 0)')
    $('mixDot').querySelector('circle').setAttribute('cy',y(q.net))
    range.style.setProperty('--point',i+'%')
    range.setAttribute('aria-valuetext',i+' percent reversals')
 }
 $('mixCross').hidden=middle===null
 $('mixCross').onclick=()=>{range.value=middle;update();range.focus()}
 $('mixSave').onclick=()=>csv('SpaceQuacks-Weather-Mix.csv',fields)
 range.oninput=update
 update()
}

function reflexView(info,showBook){
 const {groups,choice}=info.reflexStudy
 const wind=groups.reversal
 const gain=wind.pairs['Reflex-Level']
 const norm=groups.normal.pairs['Reflex-Level']
 const lab={normal:'Normal hard',reversal:'At 5 m',late:'Later reversal',turned:'Sideways',ordinary:'Ordinary',fluid:'2D fluid'}
 const data=Object.entries(groups)
 const hits=wind.pilots.Reflex
 const tested=wind.pilots.Level
 const list=data.flatMap(([key,g])=>Object.entries(g.pairs).map(([pair,q])=>({key,pair,...q})))
 const alt=wind.pairs['Reflex-'+choice.source]
 $('reflexPanel').innerHTML=`<div class="scorehead"><h2>Six readings to decide</h2><button class="ghost" id="reflexCSV">${icon('db')}Reflex data</button></div>
 <p>Reflex stays on Early trim for the first 120 ms after crossing 5 m. It estimates the change from its own motion. If the change is strong enough and the sideways component is small enough, it adds ${choice.source}’s learned response.</p>
 <p>On ${num(gain.n)} fresh wind reversals, Reflex used the extra response ${num(wind.admissions)} times. It held <b class="mint">${num(hits.held)}</b> versus <b>${num(tested.held)}</b> for Early trim. It gained ${num(gain.gain)}, lost ${num(gain.loss)} and added ${num(gain.addedContacts)} interferences.</p>
 <p>In normal hard weather it gained ${num(norm.gain)} and lost ${num(norm.loss)}. The lower bound was <b class="${norm.noninferior?'mint':'red'}">${signed(norm.low*100,3)} points</b>. We required a result above −0.500 points. The two-part test ${norm.noninferior&&gain.passes?'passed':'did not pass'}.</p>
 <button class="gold" id="viewReflex">${icon('play')}Try the decision</button>
 <details id="reflexChecks" class="more"><summary>Thresholds, side effects and controls</summary>
 <p>We chose the rule on 4,096 separate starts in two winds. The estimated change must be at least ${choice.weak.toFixed(3)} in magnitude and no more than ${choice.cap.toFixed(3)} across the rails, in game metres per second squared. All test starts were held back.</p>
 <p>Against Early trim, the reversal gain was ${pp(gain.net)} points with a simultaneous 95% interval of ${pp(gain.low)} to ${pp(gain.high)} points. The upper limits were ${(100*gain.contactUpper).toFixed(3)}% for new interferences and ${(100*gain.missingUpper).toFixed(3)}% for new missing handoffs. The reversal gain and interference tests together ${gain.passes?'passed':'did not pass'}. The normal-wind test ${norm.noninferior?'passed':'did not pass'}.</p>
 <p>We required a gain above half a percentage point after a reversal and allowed at most half a point of loss in normal wind. Each upper risk limit had to be no higher than 0.5%. The intervals cover 36 paired comparisons.</p>
 ${trial('Full-path holds after six observations',head(['Weather','Starts','Early trim','Mixed','Snapshot','Pulse','Careful','Reflex'])+body(data.map(([key,q])=>[lab[key],num(q.pilots.Level.n),...info.reflexBank.arms.map(k=>num(q.pilots[k].held))])))}
 ${trial('Reflex compared with Early trim',head(['Weather','Action used','Gained','Lost','Net pp','Low','High','New contacts','New aborts'])+body(data.map(([key,q])=>{
    const p=q.pairs['Reflex-Level']
    return [lab[key],num(q.admissions),num(p.gain),num(p.loss),pp(p.net),pp(p.low),pp(p.high),num(p.addedContacts),num(p.addedMissing)]
 })))}
 <p>Pulse and Careful both retrained Snapshot. Careful paid an extra cost for interference and sideways motion. To isolate the decision, compare Reflex with ${choice.source} on the same flight. They use the same response weights. On the reversal test the decision changed the hold rate by ${pp(alt.net)} points.</p>
 </details>`
 $('viewReflex').onclick=()=>showBook('reflex')
 $('reflexCSV').onclick=()=>csv('SpaceQuacks-Reflex.csv',list)
}
function gustView(info,showBook){
 const {groups,settings}=info.gustStudy
 const primary=groups.reversal.pairs['Mixed-Standard']
 const label={normal:'Normal',reversal:'At 5 m',late:'Late reversal',turned:'Sideways',ordinary:'Ordinary',fluid:'2D fluid'}
 const sel=['Level','Standard','Mixed','Snapshot','Tracking']
 const data=Object.entries(groups)
 const compare=v=>`${pp(v.net)} pp with a simultaneous 95% interval of ${pp(v.low)} to ${pp(v.high)} pp`
 const list=data.flatMap(([key,row])=>Object.entries(row.pairs).map(([pair,values])=>({key,pair,...values})))
 $('gustPanel').innerHTML=`<div class="scorehead"><h2>What if the wind really turns?</h2><button class="ghost" id="gustCSV">${icon('db')}Wind data</button></div>
 <p>In Wind Check, the sensor lied. Here the incoming push changes direction as the rocket crosses 5 m. Neither local pilot gets a warning. Standard trained in regular hard weather. Mixed saw the change on half its training flights. Both started from Early trim and retuned the same 12 weights.</p>
 <p>In ${num(primary.n)} new reversal tests, Mixed held <b class="mint">${num(groups.reversal.pilots.Mixed.held)}</b> and Standard held <b>${num(groups.reversal.pilots.Standard.held)}</b>. Mixed gained ${num(primary.gain)} and lost ${num(primary.loss)}. That is ${compare(primary)}. The ${num(primary.addedContacts)} new interferences exceeded our limit. Mixed failed that part of the test.</p>
 <button class="gold" id="viewGust">${icon('play')}Change the wind</button>
 <details class="more" id="gustDetail"><summary>Six weather tests, observer memory and limits</summary>
 <p>All four new pilots used 72 generations. The same 512 validation flights picked a checkpoint for each. We then ran the selected pilots on new weather. Normal and At 5 m are the same 4,096 starts. The late reversal waits another 0.2 to 1.2 seconds. Sideways turns the steady component by 90°. The 2D test uses separate fluid histories.</p>
 ${trial('Full-path holds by weather',head(['Weather','Starts',...sel.map(k=>names[k])])+body(data.map(([key,row])=>[label[key],num(row.pilots.Level.n),...sel.map(name=>num(row.pilots[name].held))])))}
 <p>Snapshot and Tracking each learned ten extra weights. Both use the first 120 ms of measured motion to estimate the change in wind. Snapshot holds that estimate. Tracking keeps updating. Updates on and Updates off in the flight log swap the memory rule while keeping one pilot’s weights.</p>
 ${trial('Changing the training mix. Mixed compared with Standard.',head(['Weather','Gained','Lost','Net pp','Low','High','New contacts','New aborts'])+body(data.map(([key,row])=>{
 const p=row.pairs['Mixed-Standard'];return [label[key],num(p.gain),num(p.loss),pp(p.net),pp(p.low),pp(p.high),num(p.addedContacts),num(p.addedMissing)]
 })))}
 <p>Each contrast is one fixed pair of pilots. The simultaneous intervals cover 60 comparisons. A pass requires the whole gain interval above 0.5 points plus upper bounds at or below 0.5 points for new interference and missing handoffs. Mixed against Standard in the reversal test ${primary.passes?'passed':'did not pass'}. The normal-weather check compares Mixed with the original Early trim and allows up to 0.5 points of loss. It ${groups.normal.pairs['Mixed-Level'].noninferior?'passed':'did not pass'}.</p>
 ${trial('First 256 reversal tests in five settings',head(['Pilot','Nominal','Half step','Quarter step','Low friction','Stiff'])+body(sel.map(name=>[names[name],...Object.values(settings.reversal[name])])))}
 </details>`
 $('gustCSV').onclick=()=>csv('SpaceQuacks-wind-changes.csv',list)
 $('viewGust').onclick=()=>showBook('wind')
}
function levelView(info,showBook){
 const study=info.levelStudy,panels=study.groups,base=panels.hard.pilots,diff=panels.hard.pairs['Level-LateTrim']
 const fixed=info.anchor.arms
 const label={hard:'Hard',ordinary:'Ordinary',steady:'Steady',reversal:'Wind flips',fluid:'2D fluid'}
 const a=base.Level,b=base.LateTrim
 const keys=['RigLocal','LateTrim','Level','BeforeOnly','AfterOnly','RigCheck','LevelCheck']
 $('earlyPanel').innerHTML=`<div class="scorehead"><h2>When to start correcting</h2><button id="trimCSV" class="ghost">${icon('db')}Trim data</button></div>
 <section class="feature"><div>
 <div class="eyebrow">Full path &nbsp; / &nbsp; 8,192 hard courses</div>
 <div class="number mint">${pp(diff.net)}<small>pp</small></div>
 <p class="range">95% interval &nbsp; ${pp(diff.low)} to ${pp(diff.high)}</p>
 <p>Early trim held ${num(a.held)}. Late trim held ${num(b.held)}. Both used only local feedback. The early pilot gained <b class="mint">${num(diff.gain)}</b> and lost <b class="red">${num(diff.loss)}</b>.</p>
 <button id="viewLog" class="gold">${icon('play')}Pick a flight</button>
 </div>
 ${trial('Full path · including every failed approach',head(['Pilot','Held','Rate','Pin split¹','Over 42 cm²','Interference³'])+body(keys.map(key=>{
    const v=base[key]
    return [names[key],num(v.held),pct(v.held/v.n),(100*v.medianSplit).toFixed(1)+' cm',num(v.highSplit),num(v.contacts)]
 })))}
 </section>
 <p class="tiny">¹ Median when the drop begins. &nbsp; ² At least 42 cm. &nbsp; ³ Approach interference or unwanted contact during the drop. The companion checks for a new contact or a failed approach use paired trials.</p>
 <details class="more" id="trimTests"><summary>Training controls, gust clock and weather changes</summary>
 <p>Both pilots start with Rail local and evolve 14 new weights on the same courses, noise draws and loss function. Early trim can add a correction below 91 m. Late trim spends all 14 weights after the 5 m trigger. The two schedules use different basis functions. Before only and After only disable part of Early trim without retraining. Trim + check adds the existing Rail check forecast weights and admission rule.</p>
 <p>The synthetic gust starts relative to each pilot reaching 5 m. Locking both gust clocks to Rail local changed ${num(fixed.Level.changed)} early results. Early trim still held ${num(fixed.Level.absolute)} versus ${num(fixed.LateTrim.absolute)} for Late trim. The local wake still depends on the booster path.</p>
 ${trial('Successful holds in each weather test',head(['Weather','Courses','Rail local','Late trim','Early trim','Trim + check'])+body(Object.entries(panels).map(([key,row])=>[label[key],num(row.pilots.Level.n),...['RigLocal','LateTrim','Level','LevelCheck'].map(t=>num(row.pilots[t].held))])))}
 <p>Steady removes the changing wind. Wind flips adds an unreported disturbance that reverses the steady push in the incoming field. Both reuse the first 1,024 hard starts. The 2D fluid simulation uses new periodic wind fields. These tests have different meanings and are reported separately.</p>
 ${trial('First 512 hard courses · sensitivity to contact settings',head(['Pilot','Nominal','Half','Quarter','Slippery','Stiff'])+body(keys.map(k=>[names[k],...['nominal','half','quarter','lowFriction','stiff'].map(m=>study.settings[k][m])])))}
 <p>The 35 matched comparisons share simultaneous 95% bounds. The primary comparison ${diff.passes?'passed':'did not pass'} the half-point gain and extra-risk limits, with ${num(diff.addedContacts)} new interference events and ${num(diff.addedMissing)} new missing approaches. These are results in the game.</p></details>`
 $('viewLog').onclick=()=>showBook(142)
 $('trimCSV').onclick=()=>csv('SpaceQuacks-early-trim.csv',Object.entries(panels).flatMap(([panel,p])=>Object.entries(p.pairs).map(([pair,values])=>({panel,pair,...values}))))
}
export function resultsView(info,open,showBook){
 const page=$('scores'),{monitor,report,gate}=info
 const comparison=monitor.inverted.contrasts['Watch-F']
 const retried=['A','C','F','Watch'].map(key=>[names[key],count(monitor.normal,key),rate(monitor.normal,key),count(monitor.inverted,key),rate(monitor.inverted,key),num(monitor.inverted.arms[key].enabled)])
 const original=report.hard.contrasts['F-A']
 const dataset=info.g1.predictions
 const overview=dataset.filter(v=>v.arm==='local').map(v=>{
   const all=dataset.filter(w=>w.lead_ms===v.lead_ms)
   return [v.lead_ms+' ms',...all.map(w=>Number(w.mean_record_RMSE).toFixed(4)),all.at(-1).whole_records_covered+' / '+v.test_records]
 })
 const tot=Object.values(info.proof.modules).reduce((a,b)=>a+b.proofs,0)
 page.innerHTML=`<div class="wrap">
 ${title('Paired simulations   /   Held-out weather','Every catch counts.','<button class="ghost" id="statscsv">'+icon('db')+'Save comparisons</button>')}
 <p class="intro">Two ducks fly the same course. A rescue turns a miss into a catch. A spoil turns a catch into a miss. The difference is the gain.</p>
 <section id="earlyPanel"></section>
 <section id="gustPanel"></section>
 <section id="reflexPanel"></section>
 <section id="mixture"></section>
 <section id="contactPanel"></section>
 <div class="scorehead"><h2>Original arrival test</h2>${group('Weather','pop',['Hard','Ordinary'],0)}</div>
 <div class="scorebody">
  <div class="panel" id="mainBars"></div>
  <aside id="scoreDetail" class="panel"></aside>
 </div>
 <details class="more"><summary>All 15 pilots and controls</summary><div id="tableAll"></div><p>The oracle sees future reference wind, before any near-tower variation. The shuffled control sees a different history. Both are diagnostics. Every pilot keeps the same adaptive steering system. The original weather mix gives ordinary and hard courses equal weight. Pilot F gained ${pp(report.balanced['F-A'].net)} points overall.</p></details>
 <section class="feature"><div>
 <div class="eyebrow">Separate fault test   /   8,192 courses</div><h2>What if the sensor lies?</h2>
 <p>Pilot F checks the age and status of the sensor. Cross-check also waits 400 ms to compare the report with the duck’s motion. When the sensor was reversed, Cross-check caught <b class="mint">${num(comparison.arm-comparison.base)} more</b> than F. With normal readings it caught ${num(monitor.normal.arms.F.catch-monitor.normal.arms.Watch.catch)} fewer.</p>
 <button class="gold" id="story">${icon('play')}Replay #07758</button> <button class="link" id="exception">See the exception ${icon('next')}</button></div>
 ${trial('Catches on the same hard flights under both sensor settings',head(['Pilot','Normal','Rate','Reversed','Rate','Used¹'])+body(retried))}
 </section>
 <p class="tiny">¹ Approaches with preview enabled under reversed readings. A single bad reading history still passed the cross-check. Cross-check and Local had identical catch verdicts on this reversed panel. A new kind of fault can still fool either pilot.</p>
 <div class="scorehead"><h2>Where the result changes</h2></div>
 <div class="evidenceGrid">
   <article class="panel"><small>Forecast admission</small><h3>1 of 3 groups passed</h3><p>The test used 8,192 calibration flights and a separate 24,576 for the admission rule. Only fresh dual sensors qualified. Forecast error met the calibrated radius on ${num(report.hard.coverage[1].covered)} of ${num(report.hard.coverage[1].n)} accepted hard flights.</p></article>
   <article class="panel"><small>Two fittings</small><h3>${signed(original.fitRescued-original.fitSpoiled)} catches</h3><p>Rechecking the approach at two opposing fittings reduced F’s hard-course gain from ${num(original.rescue-original.spoil)} to ${num(original.fitRescued-original.fitSpoiled)}. This older score only checks speed and geometry at arrival. Rail loads are tested separately above.</p></article>
   <article class="panel"><small>2D Navier–Stokes</small><h3>${count(info.fluid,'F')} / 1,024 catches</h3><p>F struggled in a separate fluid simulation. Local caught ${count(info.fluid,'A')}, Forecast ${count(info.fluid,'C')} and Transport ${count(info.fluid,'D')}. This periodic 2D field tests a change of weather model. It does not reproduce tower airflow.</p><button class="link" id="flow">Fly a fluid case ${icon('next')}</button></article>
   <article class="panel"><small>Numerical sensitivity</small><h3>${pp(info.resolution.deltaDifference)} pp</h3><p>Change in the measured F versus Local gain between the standard and refined vehicle calculations on 1,024 paired flights. Individual catches can flip even when the difference in rates changes little.</p></article>
 </div>
 <details class="more" id="clockPanel"><summary>Can the forecast arrive in time?</summary>
 <p>On the first ${num(info.clock.n)} hard courses, we timed one message per tick to a local worker. The forecast missed ${num(info.clock.C.misses.length)} of ${num(info.clock.C.valid)} available deadlines. The processing window is 20 ms. Times below measure the round trip in milliseconds on one computer, including delivery. They exclude sensing, averaging, startup, physics and rendering.</p>
 ${trial('Arrivals when late packets are dropped',head(['Pilot','Median ms','99th ms','Max ms','On time¹','Measured','Stress'])+body(['C','F','D'].map(key=>{
    const bank=info.clock[key==='D'?'D':'C'],r=bank.summary[key],t=bank.roundTripMicroseconds
    return [names[key],...[t.p50,t.p99,t.max].map(n=>(n/1000).toFixed(4)),r.idealClock.arrivals,r.charged.arrivals,r.stress.arrivals]
 })))}
 <p>¹ All eligible packets on time. Stress also drops every fifth tick including the first. Without that first packet, F stays with Local, which made ${num(info.clock.local)} catches. F and Forecast share one worker measurement.</p></details>
 <details class="more"><summary>Wind tunnel check · 69 G1 pairs</summary>
 <p>Recomputing 69 wind turbine records and their numerical counterparts matched the archived load scores to the stated rounding. A separate retrospective check forecasts 100 ms tower load averages. 37 whole runs fit each model, 14 set its error band, and 18 test it. Error is the mean of per-run two-axis RMSE in N·m. Smaller is better.</p>
 ${trial('WT1 tower load, G1 test bed',head(['Lead','Local','Travel','Forecast','Forecast band'])+body(overview))}
 <p>These are wind turbine measurements. They do not certify rocket flight. The forecast band counts complete test records contained within a calibration radius over the retained windows. Operating cases are heterogeneous and physically related.</p>
 </details>
 <details class="more" id="verifyBox"><summary>Verification · ${tot} Lean theorems</summary>
 <p>The independent replay reproduced ${num(info.verification.arrival.flights)} flight evaluations in ${Object.keys(info.verification.arrival.stages).length} stages. A separate contact replay reproduced all three rail searches and ${num(Object.values(info.verification.contact.replay).reduce((n,z)=>n+z.settings,0))} flight and setting combinations.</p>
 <p>The WebAssembly tests ran ${num(info.verification.browserFlights.approaches)} approaches from the flight log. The scored outcomes agreed with the native simulation. We compared 12 recorded measurements per approach. The largest absolute difference was ${info.verification.browserFlights.maxMetricError.toExponential(2)} in game units.</p>
 <p>The training records cover ${num(info.verification.populations.rewardEvaluations)} candidate evaluations across ${info.verification.populations.searches} searches. Separate checks reconstructed every starting value and steering change in the log. For Reflex we also changed ${num(info.verification.reflexClock.modifiedFutures)} future wind histories. All earlier states matched.</p>
 <p>Lean replayed the proofs and rejected ${info.proof.negativeTests.length} altered examples. It checked finite archive comparisons, integer tail tests and conditional arguments about when the pilot can use a forecast. The archived inputs, implementation and representativeness of the synthetic weather require separate checks. The proofs do not certify the physical safety of a booster.</p>
 <p>The original hard arrival panel had ${report.hard.arms.F.abort} aborts under F and ${report.hard.arms.F.strike} measured tower strikes. Zero observed strikes does not establish zero risk. Reported confidence intervals compare paired outcomes within their declared families.</p>
 <button class="ghost" id="verifyRecords">Check replay files</button>
 <p role="status" class="tiny" id="integrityNote">Rebuild every stored start and check the SHA-256 digests against the native archive. This checks file integrity. It does not rerun training.</p>
 <button class="ghost" id="evidenceSave">${icon('db')}Save audit summary</button></details>
 <p class="tiny closing">SpaceQuacks · Offline simulation · No flight hardware connected</p></div>`
 levelView(info,showBook)
 gustView(info,showBook)
 reflexView(info,showBook)
 mixtureView(info)
 contactView(info,open)
 $('statscsv').textContent='Arrival data'
 $('statscsv').onclick=()=>csv('SpaceQuacks-comparisons.csv',['hard','ordinary','balanced'].flatMap(part=>Object.entries(part==='balanced'?report[part]:report[part].contrasts).map(([key,v])=>({part,comparison:key,...v}))))
 $('verifyRecords').onclick=()=>verifyRecords(info)
 $('evidenceSave').onclick=()=>download('SpaceQuacks-summary.json',JSON.stringify({report,monitor,gate,contactStudy:info.contactStudy,controlStudy:info.controlStudy,clearance:info.clearance,approach:info.approach,clock:info.clock,level:info.levelStudy,gust:info.gustStudy,reflex:info.reflexStudy,reflexRepeat:info.reflexRepeat,anchor:info.anchor,verification:info.verification,fluid:info.fluid,proof:info.proof,g1:info.g1},null,2),'application/json')
 $('story').onclick=()=>open(0);$('exception').onclick=()=>open(info.deck.findIndex(row=>row.id===5701));$('flow').onclick=()=>open(info.deck.findIndex(row=>row.name==='fluid'))
 function render(key){
    const data=report[key],diff=data.contrasts['F-A']
    const order=['Legacy','A','F','D','C','E']
    $('mainBars').innerHTML=`<div class="charttitle"><h2>Catch rate</h2><small>${num(diff.n)} per pilot</small></div>
    <div class="barlist">${order.map(n=>`<div class="barrow ${n==='F'?'selected':''}"><strong>${names[n]}</strong><div><span style="width:${rate(data,n)}"></span></div><b>${rate(data,n)}</b><small>${count(data,n)}</small></div>`).join('')}</div>
    <p class="tiny">Forecast uses all fresh packets. Pilot F can decline. The oracle has future information.</p>`
    $('scoreDetail').innerHTML=`<div class="row"><h2>Pilot F vs Local</h2>${badge(diff)}</div>
    <div class="number ${bars(diff.net)}">${pp(diff.net)}<small>pp</small></div>
    <p class="range">95% interval &nbsp; ${pp(diff.low)} to ${pp(diff.high)}</p>
    <div class="duo"><span><strong class="mint">${num(diff.rescue)}</strong> rescued</span><span><strong class="red">${num(diff.spoil)}</strong> spoiled</span></div>
    ${key==='hard'?'<div class="buttons"><button class="ghost" id="rescued">Fly rescue</button><button class="ghost" id="spoiled">Fly spoil</button></div>':'<p class="tiny">Local already caught every ordinary flight. There was no room to improve.</p>'}`
    if(key==='hard'){
        $('rescued').onclick=()=>open(1)
        $('spoiled').onclick=()=>open(2)
    }
    $('tableAll').innerHTML=trial('Measured outcomes · '+key+' weather',head(['Pilot','Catches','Rate','Aborts','Strikes','Two fittings'])+body(Object.entries(data.arms).map(([id,m])=>[armNames[id],num(m.catch),rate(data,id),num(m.abort),num(m.strike),num(m.fitOK)])))
 }
 segment(page,'pop',i=>render(i?'ordinary':'hard'))
 render('hard')
}
