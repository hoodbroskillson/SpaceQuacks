import {T,engine,room,look,clamp} from './kit.js'
import {cabin} from './duck.js'
import {range} from './range.js'
import {streamlines} from './streamlines.js'
import {cradle,poseLabels,variants,labels as supportLabels} from './cradle-physics.js'
import {duration,at,lugCam,loadDisplay} from './cradle-hud.js'
import {makeStormPort,fieldNames} from './storm-port.js'
import {names,packets,validPilot,practice,sample,vectors,peak,mapCourse} from './storm-courses.js'
import {sounds,toggleAudio} from './sound.js'
import {mapView,resultsView} from './storm-pages.js'
import {school} from './storm-academy.js'
import {logView} from './flight-log.js'
import {compareScore,reflexReading} from './level-bank.js'
import {lookup} from './bank-codec.js'
import {stylePins,pinDisplay} from './pins.js'
let flightLog

const $=id=>document.getElementById(id)
const query=(id,sel)=>$(id).querySelector(sel)
const icon=name=>'<svg aria-hidden="true"><use href="#'+name+'"/></svg>'
const setIcon=(id,name)=>query(id,'use').setAttribute('href','#'+name)
const clk=t=>Math.max(0,t).toFixed(2).padStart(5,'0')
const session={tab:'deck',pos:0,running:false,rate:1,active:-1}
let bench,physical=5,heroId,sim,graphics,world,cockpit,wind,info,xml,assets,teaching,raw,view='track',trails=true,head=0,sideCam=0
let d,flipped=false,delay=0,left='',right='',a,b,t=0,last=0,stop=0,serial=1,packet,initial=false
let trigger=0,peakAt=-1,needsPaint=true,layout=[],lastText=0,tabWasPlaying=false,custom=null,toast
const cabinView=[['pilot','Pilot cam'],['grip','Beak cam'],['boots','Pedal cam'],['wide','Cabin'],['front','Head-on']]
const gold='#ffbf38',red='#ff8267',mint='#64eaca'
const pref=window.matchMedia('(prefers-reduced-motion: reduce)')
function say(text){
 $('notice').textContent=text;$('notice').hidden=false
 clearTimeout(toast);toast=setTimeout(()=>$('notice').hidden=true,3100)
}
function fail(error){
 console.error(error)
 $('loading').hidden=false
 $('loading').querySelector('p').textContent='The simulation could not start. '+String(error.message||error)+' Open the local file in a WebGL 2 browser with hardware acceleration.'
}
const write=(el,v)=>{if(el.textContent!==String(v))el.textContent=v}
async function unzip(base64){
 let source
 if(Uint8Array.fromBase64)source=Uint8Array.fromBase64(base64)
 else{
    const raw=atob(base64)
    source=new Uint8Array(raw.length)
    for(let i=0;i<raw.length;i++)source[i]=raw.charCodeAt(i)
 }
 return new Uint8Array(await new Response(new Blob([source]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer())
}
function loadPolicy(){
 try{
   const data=JSON.parse(localStorage.getItem('sq.windpilot.v1'))
   if(validPilot(data,info))custom=data
 }catch{}
}
function lane(id,title,accent){
 const lane=$(id)
 lane.style.setProperty('--accent',accent)
 const keys=d.book?[title]:d.fixed?['A','Packet']:['Level','LateTrim','Reflex','Careful','Pulse','Standard','Mixed','Snapshot','Tracking','LevelCheck','RigLocal','RigForecast','RigCheck','Bypass','Earlier','BeforeOnly','AfterOnly','Legacy','A','C','D','E','F','Watch',...(custom?['Lab']:[])]
 const opts=keys.map(k=>'<option value="'+k+'"'+(k===title?' selected':'')+'>'+names[k]+(k==='E'?' · future wind':'')+'</option>').join('')
 lane.innerHTML='<div class="laneTop"><label class="pilot"><i></i><span>'+names[title]+'</span>'+icon('down')+'<select aria-label="'+(id==='left'?'Left':'Right')+' pilot">'+opts+'</select></label><span class="badge" hidden></span></div>'+
 '<div class="stats"><div class="laneNote"></div><div class="values">'+[['Pin offset','m'],['Tilt','°'],['Drift','m/s']].map(([tag,unit])=>'<div class="metric"><label>'+tag+'</label><b></b><small>'+unit+'</small></div>').join('')+'</div></div>'
 if(d.book){query(id,'select').disabled=true;query(id,'.pilot svg').style.display='none';query(id,'select').style.cursor='default'}
 query(id,'select').onchange=e=>{
   if(id==='left')left=e.target.value;else right=e.target.value
   simulate(false)
 }
 return {id,title,badge:query(id,'.badge'),note:query(id,'.laneNote'),metrics:[...lane.querySelectorAll('.metric b')]}
}
function fly(name){
 const enhanced=info.levelPilots[name]
 const myTrim=name==='Lab'&&custom.length===40
 const cfg=enhanced?enhanced.policy:name==='Lab'?custom.slice(0,26):name==='Packet'?[4,0,0,0,...info.pilots.C.slice(4)]:info.pilots[name]||info.rigPilots[name]
 const q=['D','E'].includes(name)?packets(d,info.model,flipped,delay,name):packet
 const r=sim.fly({...d,genes:info.genes,packet:q},cfg,+(!!enhanced||name in info.rigPilots||name==='Lab'&&cfg[1]===1),myTrim?[...custom.slice(26),0]:enhanced?.trim)
 r.packet=q
 if(d.expected?.ok[name]&&!delay){
   const exp=d.expected[flipped?'inv':'ok'][name]
   let err=0
   r.stats.forEach((x,i)=>err=Math.max(err,Math.abs(x-exp[i])))
   if(!(err<1e-8))throw Error('Native replay mismatch for '+d.name+' '+d.id+' '+name)
 }
 if(!d.fixed&&physical>=0){
    r.bench=bench.fly(r,physical===5?0:physical)
    r.bench.check=sim.inspect(r,r.bench.hand)
    r.bench.strict=physical===5
    r.bench.blocked=r.bench.strict&&[1,2].includes(r.bench.check.status)
    if(d===info.hero&&!delay&&(physical===5||physical===0)&&info.verifiedContact[flipped?'inv':'ok']?.[name]){
       if(r.bench.check.status!==0)throw Error('Film approach mismatch')
       for(const [k,v] of Object.entries(info.verifiedContact[flipped?'inv':'ok'][name])){
          if(!(Math.abs(v-r.bench.support[k])<1e-6))throw Error('Contact verification failed at '+k)
       }
    }
 }
 r.name=name
 if(name==='Reflex')r.reflex=reflexReading(r,cfg)
 if(d.book)compareScore(d,r)
 return r
}
function simulate(restart=true){
 packet=d.book?d.packet:packets(d,info.model,flipped,delay)
 stylePins(d.book?d:null)
 a=fly(left);b=fly(right)
 a.hud=lane('left',left,gold);b.hud=lane('right',right,mint)
 stop=Math.max(duration(a),duration(b));trigger=b.trigger
 $('physics').value=String(physical)
 write($('physLabel'),$('physics').selectedOptions[0].textContent)
 $('physics').parentElement.hidden=!!(d.fixed||d.book)
 const windPeak=peak(d.wind);peakAt=windPeak<0?-1:trigger+windPeak
 const start=Math.max(0,trigger-(d.book?5.25:initial?1.3:2.55))
 t=restart?(pref.matches?stop:start):Math.min(t,stop)
 if(d.fixed&&restart)t=Math.max(0,trigger-.4)
 $('case').value=String(session.active)
 $('missionName').textContent=d.title
 $('flightNo').textContent=d.fixed?'#00001':'#'+String(d.id).padStart(5,'0')
 $('lag').value=String(delay)
 $('lagLabel').textContent='+'.concat((delay*20).toLocaleString('en-US'),' ms')
 $('normal').classList.toggle('on',!flipped)
 $('reverse').classList.toggle('on',flipped)
 $('normal').setAttribute('aria-pressed',!flipped);$('reverse').setAttribute('aria-pressed',flipped)
 $('flightControls').hidden=!!(d.fixed||d.book);$('backMap').hidden=!d.fixed
 $('backBook').hidden=!d.book
 $('birdLabel').textContent=names[right]
 $('time').max=Math.ceil(stop*1000)/1000
 $('markGate').style.left=100*trigger/stop+'%'
 $('markWind').hidden=peakAt<=0||peakAt>stop
 $('markWind').style.left=100*peakAt/stop+'%'
 session.pos=t;initial=true
 if(restart)setPlaying(!pref.matches)
 else setPlaying(session.running&&t<stop)
 needsPaint=true
 paint()
}
function select(item,index){
 d=item;session.active=index;flipped=d.flipped;delay=0;left=d.left;right=d.right
 if(index<0){
   let op=$('case').querySelector('option[value="-1"]')
   if(!op)op=new Option('Practice','-1'),$('case').add(op)
   op.textContent=d.title+' · '+String(d.id).padStart(5,'0')
 }else $('case').querySelector('option[value="-1"]')?.remove()
 simulate(true)
}
function setPlaying(v){
 session.running=v
 if(!v&&b)sounds(b.rows[0],false)
 const symbol=v?'pause':t>=stop?'replay':'play'
 setIcon('toggle',symbol)
 $('toggle').setAttribute('aria-label',symbol[0].toUpperCase()+symbol.slice(1))
 needsPaint=true
}
function seek(value,playing=false){
 t=value>=stop-.00101?stop:clamp(value,0,stop);session.pos=t
 setPlaying(playing&&t<stop)
 paint()
}
function toggle(){if(t>=stop)seek(0,true);else setPlaying(!session.running)}
function tab(key){
 if(!['deck','scores','academy','map','book'].includes(key))return
 if(key===session.tab)return
 if(session.tab==='deck'){tabWasPlaying=session.running;setPlaying(false)}
 for(const el of document.querySelectorAll('.view'))el.hidden=el.id!==key
 for(const el of document.querySelectorAll('nav button')){
  el.classList.toggle('selected',key===el.dataset.go);el.setAttribute('aria-current',el.classList.contains('selected')?'page':'false')
 }
 session.tab=key;$('notice').hidden=true
 if(key==='deck'){resize();setPlaying(tabWasPlaying&&t<stop);paint()}
 if(key==='academy')teaching.resize()
 if(key==='book')flightLog.resize()
 location.hash=key
}
function resize(){
 if(!graphics||session.tab!=='deck')return
 const stage=$('stage').getBoundingClientRect()
 const ratio=Math.min(window.devicePixelRatio,1.6,2200/stage.width)
 if(!(stage.width&&stage.height))return
 graphics.setPixelRatio(ratio)
 graphics.setSize(Math.round(stage.width),Math.round(stage.height),false)
 layout=['left','right','cockpit'].map(id=>{
    const q=$(id).getBoundingClientRect()
    return [Math.round(q.left-stage.left),Math.round(stage.bottom-q.bottom),Math.round(q.width),Math.round(q.height)]
 })
 needsPaint=true
}
function draw(i,f,style,rig=null){
 const [x,y,w,h]=layout[i],aspect=w/h,camera=i===2?cockpit:world
 graphics.setViewport(x,y,w,h);graphics.setScissor(x,y,w,h)
 if(i!==2&&style==='lug'){
   world.set(f,aspect,(cam,hull)=>lugCam(cam,hull,aspect,rig,t),t,0,rig)
 }else if(i!==2&&style==='track'){
    world.set(f,aspect,(cam,hull,fr,time)=>{
      const {x,y,z}=hull.position
      const A=.41+.1*Math.sin(t*.45),dist=142+Math.min(23,Math.max(0,f[3])*.12)
      const fit=clamp(.58/aspect,1,1.4)
      look(cam,aspect,[x+dist*Math.sin(A),y-dist*Math.cos(A),z+5+4*Math.sin(t*.63)],[x-9.2,y,z-6],43*fit,.002*Math.sin(t*5))
    },t,0,rig)
 }else camera.set(f,aspect,style,t,.38*Math.sin(t*.38)+.34,rig)
 if(i!==2)wind(f,t,trails?.62:0)
 graphics.render(camera.scene,camera.cam)
}
function verdict(name,r,f){
 if(f[22]!==0){
   if(f[22]===1)return 'Catch confirmed'
   if(f[22]===5)return 'Tower strike'
   if(f[22]>=6)return 'Aborted'
   const errors=[[r.stats[3]/1.3,'Pins outside catch zone'],[r.stats[4]/1.8,'Excess drift'],[Math.abs(r.stats[5])/3.2,'Hard landing'],[r.stats[6]/4.0107,'Tilt limit exceeded'],[r.stats[14]/.13,'Spin limit exceeded']]
   return errors.sort((a,b)=>b[0]-a[0])[0][1]
 }
 if(t<r.trigger&&['Level','BeforeOnly','LevelCheck'].includes(name)&&f[3]<91)return 'Correcting early'
 if(t<r.trigger)return 'Approaching tower'
 if(name==='Reflex')return t<r.reflex.at?'Sensing change':!r.reflex.ready?'Local trim':r.reflex.allowed?'Reflex active':'Kept early trim'
 if(['Snapshot','Tracking','KeepUpdating','StopUpdating','Careful','Pulse'].includes(name)){
   if(t<r.trigger)return 'Local trim'
   if(t<r.trigger+.12)return 'Sensing change'
   return ['Snapshot','StopUpdating','Careful','Pulse'].includes(name)?'Estimate held':'Estimate updating'
 }
 if(['Level','Standard','Mixed','BeforeOnly','AfterOnly','LateTrim'].includes(name))return 'Local trim'
 if(name==='A'||name==='RigLocal'||name==='Earlier'||name==='Lab'&&custom[1]===1)return 'Local control'
 if(name==='Legacy')return 'Generation 58'
 if(name==='E')return 'Ideal reference wind'
 if(['Watch','RigCheck','LevelCheck'].includes(name)&&t<r.trigger+.4)return 'Checking sensor'
 if(name==='Bypass'&&t<r.trigger+.4)return 'Waiting 400 ms'
 if(name==='Packet'&&!f[51])return 'Awaiting warning'
 return f[51]?'Using preview':f[50]?'Waiting for data':'Local control'
}
function overlay(r,f){
 const e=r.hud,done=f[22]!==0,ok=f[22]===1
 const clipped=r.bench?.blocked&&t>=r.bench.check.witnessS
 e.badge.hidden=!done
 if(done){
  e.badge.className='badge '+(ok?'ok':'bad')
  write(e.badge,ok?'CAUGHT':f[22]===5?'STRIKE':f[22]>5?'ABORT':'MISS')
 }
 write(e.note,clipped?'Arm clearance failed':verdict(e.title,r,f))
 if(clipped)e.note.style.color=red
 else if(done)e.note.style.color=ok?mint:red
 else e.note.style.color=''
 const values=[Math.hypot(f[23],f[24]),Math.hypot(f[7],f[8])*180/Math.PI,Math.hypot(f[4],f[5])]
 for(let i=0;i<3;i++){
    const v=values[i]
    write(e.metrics[i],v.toFixed(i===1?1:v<10?2:1))
    e.metrics[i].parentElement.classList.toggle('unsafe',done&&v>=[1.3,.07*180/Math.PI,1.8][i])
 }
}
function compass(sensor,body,active,n){
 const ctx=$('radar').getContext('2d')
 ctx.clearRect(0,0,400,400)
 ctx.save();ctx.translate(200,200)
 const line=(a,b,c,d,col,width=1.8)=>{ctx.strokeStyle=col;ctx.lineWidth=width;ctx.beginPath();ctx.moveTo(a,b);ctx.lineTo(c,d);ctx.stroke()}
 const circle=(radius,col,lw=1.8)=>{
    ctx.strokeStyle=col;ctx.lineWidth=lw;ctx.beginPath();ctx.arc(0,0,radius,0,Math.PI*2);ctx.stroke()
 }
 circle(179,'#3f4a55');circle(121,'#27333f');circle(60,'#27333f')
 for(let i=0;i<60;i++){
    const v=i*Math.PI/30,x=Math.cos(v),y=Math.sin(v)
    const l=i%5?163:153
    line(x*175,y*175,x*l,y*l,i%5?'#596572':'#8491a0',i%5?1.5:2.2)
 }
 line(-156,0,156,0,'#414e5d');line(0,-156,0,156,'#414e5d')
 if(active){
   const scale=130/Math.max(Math.hypot(...sensor),Math.hypot(...body),.0001)
   for(const [v,color] of [[sensor,red],[body,mint]]){
    if(Math.hypot(...v)<1e-7)continue
    const a=Math.atan2(-v[1],v[0]),len=clamp(Math.hypot(...v)*scale,33,148)
    ctx.save();ctx.rotate(a)
    line(0,0,len,0,color,7)
    ctx.fillStyle=color;ctx.beginPath();ctx.moveTo(len+12,0);ctx.lineTo(len-19,-15);ctx.lineTo(len-19,15);ctx.fill()
    ctx.restore()
   }
 }
 ctx.strokeStyle=n<20?gold:mint;ctx.lineWidth=5;ctx.beginPath();ctx.arc(0,0,184,-Math.PI*.5,(n/10-.5)*Math.PI);ctx.stroke()
 ctx.fillStyle='#f3f5f7';ctx.beginPath();ctx.arc(0,0,8,0,Math.PI*2);ctx.fill();ctx.restore()
}

function sense(f){
 const time=Math.min(t,b.duration)-trigger
 const n=clamp(Math.floor(time*50+1e-7),0,20)
 const {sensor,body,count,cos}=vectors(b,b.packet,n)
 const ready=n===20
 const seen=count>0&&!d.fixed
 const angle=v=>!seen||Math.hypot(...v)<1e-7?'—':(Math.round(Math.atan2(v[1],v[0])*180/Math.PI+360)%360)+'°'
 const update=(title,text,c=gold)=>{
   write($('verdict'),title);write($('explain'),text);query('decision','.headline').style.color=c
 }
 compass(sensor,body,seen,n)
 write($('compareTime'),d.fixed?'Fixed event':time<0?'T − '+(-time).toFixed(1)+' s':(n*20)+' / 400 ms')
 write($('reportDir'),angle(sensor));write($('bodyDir'),angle(body))
 write($('pedal'),'FOOT '+Math.round(100*f[14])+'%')
 if(d.fixed){
    const v=d.v
    update(v.usable+' ms of warning','The predicted gust arrives '+(v.error===0?'on time':Math.abs(v.error)+' ms '+(v.error>0?'late':'early'))+'. This flight is one example from the timing test.')
 }else if(time<0){
    update('Approaching the tower',d.subtitle||'Fresh practice weather. Both ducks get the same starting conditions.')
 }else if(f[22]&&!ready){
    update('Flight ended early','This pilot finished before the check could complete.',red)
 }else if(right==='E'){
    update('Future wind supplied','The oracle sees the future reference gust. Use it only for comparison.')
 }else if(b.reflex){
    const test=b.reflex
    if(t<test.at||!test.ready)update('Measuring motion','Reflex uses the first six measurements. There is no forecast.')
    else update(test.allowed?'Reflex active':'Keeping early trim',test.allowed?'The measured change passed both limits. The duck added '+names[info.reflexBank.source]+'’s response.':'The extra action stayed off. This duck kept Early trim throughout.',test.allowed?mint:gold)
 }else if(['LateTrim','Level','BeforeOnly','AfterOnly','Standard','Mixed','Snapshot','Tracking','Pulse','Careful','A','RigLocal','Earlier','Legacy'].includes(right)||right==='Lab'&&custom[1]===1){
    update('Flying without preview',right!=='Legacy'?'This duck estimates the wind from its own motion.':'The original pilot corrects the controls without a wind forecast.')
 }else if(['Watch','F','RigCheck','LevelCheck','Bypass'].includes(right)&&b.stats[37]!==1){
    update('Preview blocked','The first sensor reading failed the freshness or sensor check. The duck stays local.',mint)
 }else if(right==='Bypass'){
    update('Direction check off',ready?'The pilot trusts eligible forecasts even if the sensor and body disagree.':'Same trained weights and delay as Rail check. The final consistency vote is ignored.')
 }else if(!ready&&['Watch','RigCheck','LevelCheck'].includes(right)){
    update('Comparing directions',count+' matched readings so far. The duck flies on local feedback for 400 ms.')
 }else if(['Watch','RigCheck','LevelCheck'].includes(right)){
    if(b.stats[21]&&flipped)update('Reversal slipped through','Agreement scored '+cos.toFixed(3)+' out of 1. It cleared the 0.500 threshold even with the sensor reversed.',red)
    else if(b.stats[21])update('Wind check passed','The sensor agreed with the duck’s motion. Fresh forecasts can now steer.',mint)
    else update('Preview rejected',count<14?'Only '+count+' of 14 required readings. The duck stays on local feedback.':cos<.5?'Direction score '+cos.toFixed(2)+' was below +0.50. The duck stayed on local feedback.':'The signals were too weak or too different in strength. The duck stayed local.',mint)
 }else if(ready&&count>=14&&cos<.5&&b.stats[22]){
    update('Conflicting readings','The forecast and motion disagree. This pilot has no direction check.',red)
 }else if(!f[51]){
    update('No fresh reading','The pilot is steering from its own motion until a usable reading arrives.')
 }else{
    update('Preview in use',right==='F'?'Pilot F checks sensor age and status. It takes the direction on trust.':'Fresh upstream readings are helping steer the approach.',mint)
 }
}
function paint(){
 if(!b||!layout.length||session.tab!=='deck')return
 needsPaint=false;session.pos=t
 const u=at(a,t),v=at(b,t),f=u.state,g=v.state
 draw(0,f,view,u.pose);draw(1,g,view,v.pose);draw(2,g,cabinView[sideCam][0])
 if(!loadDisplay(a,u.pose,t))overlay(a,f)
 const contact=loadDisplay(b,v.pose,t)
 $('sense').hidden=contact;$('loads').hidden=!contact
 if(!contact){overlay(b,g);if(d.book)pinDisplay(f,g,a,b,t);else sense(g)}
 $('time').value=t
 $('progress').style.width=100*t/stop+'%'
 write(query('clock','b'),clk(t))
 write(query('clock','span'),' / '+clk(stop)+' s')
 sounds(g,session.running,Math.max(0,t-duration(b)))
}
function loop(now){
 const dt=last?Math.min(.12,(now-last)*.001):0
 last=now
 if(session.tab==='deck'){
   if(session.running){
      t=Math.min(stop,t+dt*session.rate)
      if(t>=stop)setPlaying(false)
      needsPaint=true
   }
   if(needsPaint)paint()
 }
 requestAnimationFrame(loop)
}
function setSensor(value){
 if(flipped===value)return
 flipped=value;simulate()
}
function changeCamera(el){
 view=el.value;write($('viewLabel'),el.selectedOptions[0].textContent);needsPaint=true
}
function toExample(index,mode=physical){
 physical=mode;tab('deck');select(info.deck[index],index)
}
function switchPilot(cfg){
 custom=cfg.slice()
 try{localStorage.setItem('sq.windpilot.v1',JSON.stringify(custom))}catch{say('Pilot available until this tab closes.')}
 if(!d.fixed){
   if([left,right].includes('Lab'))simulate(false)
   else {a.hud=lane('left',left,gold);b.hud=lane('right',right,mint);needsPaint=true}
 }
}
function exportFlight(){
 const rig=!!a.bench
 const after=rig?[...Object.keys(a.bench.check).map(k=>'sweep_'+k),'full_path_hold','selected_hold']:[]
 const extra=rig?['setting','phase','elapsedS',...poseLabels.map(v=>'rail_'+v),...supportLabels.map(v=>'final_'+v)]:[]
 const rows=[['course','id','sensor','extraDelayMs','warningMs','errorMs','lane','pilot',...fieldNames,...extra,...after].join(',')]
 for(const [lane,flight] of [['left',a],['right',b]]){
    const labels=[d.name,d.id,d.fixed?'fixed':flipped?'reversed':'normal',delay*20,d.v?.usable??'',d.v?.error??'',lane,flight.name]
    if(!rig){
       for(const row of flight.rows)rows.push([...labels,...row].join(','))
       continue
    }
    const {support,poses,hand,check,blocked}=flight.bench
    const setting=physical===5?'Full path':variants[physical]
    const blank=n=>Array(n).fill('')
    const until=hand?.[0]??Infinity
    for(const row of flight.rows){
       if(row[0]>=until)break
       rows.push([...labels,...row,setting,'approach',row[0],...blank(poseLabels.length+supportLabels.length+after.length)].join(','))
    }
    if(hand)rows.push([...labels,...hand,...blank(fieldNames.length-hand.length),setting,'handoff',hand[0],...blank(poseLabels.length+supportLabels.length+after.length)].join(','))
    for(const row of poses){
       rows.push([...labels,...blank(fieldNames.length),setting,'rail',hand[0]+row[0],...row,...blank(supportLabels.length+after.length)].join(','))
    }
    rows.push([...labels,...blank(fieldNames.length),setting,'result',duration(flight),...blank(poseLabels.length),...supportLabels.map(k=>support[k]),...Object.values(check),+(support.held&&check.status===0),+(support.held&&!blocked)].join(','))
 }
 const url=URL.createObjectURL(new Blob([rows.join('\r\n')],{type:'text/csv'}))
 const anchor=document.createElement('a');anchor.download='Flight-'+d.name+'-'+d.id+'.csv';anchor.href=url;anchor.click()
 setTimeout(()=>URL.revokeObjectURL(url),10000)
}
function setupControls(){
 $('export').onclick=exportFlight
 for(const btn of document.querySelectorAll('nav button'))btn.onclick=()=>tab(btn.dataset.go)
 $('home').onclick=()=>toExample(heroId,5)
 $('physics').onchange=e=>{physical=+e.target.value;simulate(true)}
 $('backMap').onclick=()=>tab('map')
 $('backBook').onclick=()=>tab('book')
 $('time').oninput=e=>seek(+e.target.value)
 $('approach').onclick=()=>seek(trigger-.6,true)
 $('toggle').onclick=toggle
 $('rewind').onclick=()=>seek(0,true)
 $('rate').onchange=e=>{
    session.rate=+e.target.value
    $('rateLabel').textContent=e.target.selectedOptions[0].textContent
 }
 $('normal').onclick=()=>setSensor(false)
 $('reverse').onclick=()=>setSensor(true)
 $('lag').onchange=e=>{delay=+e.target.value;simulate()}
 for(const [i,item] of info.deck.entries())$('case').add(new Option(item.title+' · #'+String(item.id).padStart(5,'0'),String(i)))
 $('case').onchange=e=>{if(+e.target.value>=0)toExample(+e.target.value)}
 $('new').onclick=()=>select(practice(10000+crypto.getRandomValues(new Uint32Array(1))[0]%90000),-1)
 $('inside').onclick=()=>{
    sideCam=(sideCam+1)%cabinView.length
    write(query('inside','span'),cabinView[sideCam][1]);needsPaint=true
 }
 $('cameraMode').onchange=e=>changeCamera(e.target)
 $('tracers').onclick=()=>{trails=!trails;$('tracers').setAttribute('aria-pressed',trails);needsPaint=true}
 $('audio').onclick=()=>{
   const on=toggleAudio()
   setIcon('audio',on?'vol':'mute')
   $('audio').setAttribute('aria-label',on?'Mute sound':'Enable sound')
   needsPaint=true
 }
 if(!document.fullscreenEnabled)$('full').hidden=true
 $('full').onclick=async()=>{
   try{await (document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen())}
   catch{say('Full screen is unavailable in this window.')}
 }
 document.addEventListener('fullscreenchange',()=>{
    setIcon('full',document.fullscreenElement?'close':'expand')
    $('full').setAttribute('aria-label',document.fullscreenElement?'Exit full screen':'Full screen')
 })
 document.addEventListener('visibilitychange',()=>{
    if(document.hidden&&session.running)setPlaying(false)
    last=0
 })
 window.addEventListener('hashchange',route)
 window.addEventListener('keydown',e=>{
    if(e.altKey||e.ctrlKey||e.metaKey||e.repeat||e.target.matches('input,select,textarea'))return
    const key=e.key.toLowerCase()
    if(key==='m')$('audio').click()
    if(key==='f')$('full').click()
    if(session.tab!=='deck')return
    if(key===' '&&!e.target.matches('button')){e.preventDefault();toggle()}
    if(key==='k')toggle()
    if(key==='r')$('rewind').click()
    if(key==='a')$('approach').click()
    if(key==='n')$('new').click()
    if(key==='arrowright'||key==='arrowleft'){
       e.preventDefault();seek(t+(key==='arrowright'?1:-1)*(e.shiftKey?.02:.2))
    }
 })
 new ResizeObserver(resize).observe($('stage'))
 window.addEventListener('resize',resize)
}
function route(){
 const key=location.hash.slice(1)
 const target=/^(?:pair|reflex)-(\d{1,5})$/.exec(key)
 if(target&&+target[1]>=1&&+target[1]<=8192){
   flightLog.show(+target[1],key.startsWith('reflex-'))
   return
 }
 tab(key||'deck')
}
async function start(){
 const decoder=new TextDecoder()
 const [stories,binary,core,worker]=await Promise.all(['stories','engine','core','worker'].map(k=>unzip(window.STORM[k])))
 info=JSON.parse(decoder.decode(stories));xml=window.STORM.xml
 info.books=await Promise.all([
   ['flight',info.bank,'Early trim'],['gust',info.gustBank,'Changing wind'],['reflex',info.reflexBank,'Reflex']
 ].map(async ([key,meta,label])=>{
     const rows=await unzip(window.STORM.books[key])
     return {data:lookup(rows,meta.count,meta.stride),meta,label}
 }))
 assets={binary,core,xml,railXML:info.cradle};delete window.STORM
 info.rigPilots.Earlier=[1,1,0,0,...info.pilots.A.slice(4,16),...Array(10).fill(0)]
 heroId=info.deck.push(info.hero)-1
 loadPolicy()
 sim=await makeStormPort(binary,core,xml)
 bench=cradle(sim.physics,info.cradle)
 graphics=engine($('viewport'))
 await document.fonts.ready
 world=range(graphics,false,true);cockpit=cabin(room(graphics));wind=streamlines(world.scene)
 graphics.setScissorTest(true)
 setupControls()
 mapView(info,v=>{tab('deck');select(mapCourse(info.grid[v.phase*2+v.level],v),-1)})
 flightLog=logView(info,item=>{physical=5;tab('deck');select(item,-1)})
 resultsView(info,(index,mode=-1)=>toExample(index,mode),id=>{tab('book');if(id)flightLog.select(id)})
 teaching=school(info,assets,worker,switchPilot,(first,id)=>{
    tab('deck')
    const rig=custom[1]===1
    physical=custom.length===40?5:rig?0:-1
    const local=custom.length===40?'RigLocal':rig?'Earlier':'A'
    if(Number.isSafeInteger(first)){
       const row=practice(first+id)
       Object.assign(row,{title:'Practice test '+(id+1),left:local,right:'Lab'})
       select(row,-1)
    }else if(d.fixed||d.book)select({...info.deck[heroId],left:local,right:'Lab'},heroId)
    else{left=local;right='Lab';simulate()}
 },custom)
 resize()
 select(info.deck[heroId],heroId)
 if(location.hash)route()
 $('loading').hidden=true
 requestAnimationFrame(loop)
}
start().catch(fail)
