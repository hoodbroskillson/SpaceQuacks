import {railVerdict} from './cradle-physics.js'
import {supportAt,supportedFrame} from './cradle-play.js'
import {sample,names} from './storm-courses.js'
import {look,clamp} from './kit.js'
const $=id=>document.getElementById(id)
const write=(node,text)=>{if(node.textContent!==String(text))node.textContent=text}
const mint='#64eaca',gold='#ffbf38',red='#ff8267'
export const duration=r=>r.bench?.support.reached?r.bench.hand[0]+(r.bench.support.simulated?1.8:0):r.duration
export function at(r,t){
 const rig=r.bench,s=rig?.support
 const pose=supportAt(rig,Math.min(duration(r),t))
 const f=sample(r,Math.min(t,s?.reached?rig.hand[0]:r.duration))
 const state=supportedFrame(f,pose,t)
 if(pose&&t>=duration(r))state[22]=s.held&&!rig.blocked?1:2
 return {state,pose}
}
export function lugCam(cam,hull,aspect,pose,t){
 const z=111.6+(pose?.[8]||0)
 const dz=Math.max(0,hull.position.z+29-z)
 const width=clamp(.79/aspect,1,1.75)
 const a=dz>0?Math.min(1,dz/9):0
 look(cam,aspect,[6.6+2.2*a+.25*Math.cos(t*.7),-13.7-2*a,z+dz+2.65],[0,-6.2,z+dz+.8],39*width,-.018+.004*Math.sin(t*.9))
}
function failed(s){
 if(!s.reached)return 'No approach'
 if(!s.simulated)return 'Outside capture range'
 if(s.collision)return 'Unwanted contact'
 if(s.firstPort>.75||s.firstStar>.75)return 'Late rail contact'
 if(!s.entry){
    if(s.speed>=1.8)return 'Excess pin speed'
    if(s.offset>=1.3)return 'Pin offset too large'
    if(s.split>=.42)return 'Pins too far apart vertically'
    if(s.vertical>=3.2)return 'Excess descent rate'
    return s.tilt>=.07?'Excess tilt':'Excess spin'
 }
 if(!s.paired)return 'Late or missing contact'
 if(s.dwell<.5)return 'Lost support'
 if(Math.max(s.peakPort,s.peakStar)>4)return 'Rail overload'
 if(s.swing>1.85)return 'Excess swing'
 return 'Motion limit exceeded'
}
function message(s){
 if(!s.reached)return 'The approach ended before reaching rail height.'
 if(!s.simulated)return 'The vehicle left the test range before a drop could be evaluated.'
 if(s.held)return 'Both rails stayed loaded for '+s.dwell.toFixed(2)+' s. The test requires the last 0.50 s.'
 if(s.collision)return 'A part touched outside the two permitted pin and rail contacts.'
 if(s.firstPort>.75||s.firstStar>.75)return 'One rail first took load at '+Math.max(s.firstPort,s.firstStar).toFixed(2)+' s. Both need to engage by 0.75 s.'
 if(!s.entry)return 'The booster reached the rails outside the position, angle or speed limits.'
 if(!s.paired)return 'Both pins need to engage within 0.50 s of each other.'
 if(s.dwell<.5)return 'Both rails must support the booster throughout the last 0.50 s.'
 return 'A load, rebound, travel or clearance limit was exceeded after contact.'
}
export function loadDisplay(r,pose,t){
 const rig=r.bench
 const done=t>=duration(r)-1e-9
 const on=!!rig&&(!!pose||done)
 const e=r.hud
 if(e.loaded!==on){
   const tags=on?['Rail 1','Rail 2','Support']:['Pin offset','Tilt','Drift']
   const units=on?['×','×','s']:['m','°','m/s']
   e.metrics.forEach((node,i)=>{
      write(node.parentNode.querySelector('label'),tags[i])
      write(node.parentNode.querySelector('small'),units[i])
   })
   e.loaded=on
 }
 if(!on)return false
 const s=rig.support,win=s.held&&!rig.blocked
 const reason=rig.check.status===2?'Clearance uncertain':'Arm clearance failed'
 const color=rig.blocked?red:done?win?mint:red:pose?.[13]?red:gold
 const state=rig.blocked?reason:done?win?rig.strict?'Full path clear':'Two-rail hold':failed(s):pose?.[13]?'Unwanted contact':pose?.[12]?'Both rails loaded':'Waiting for support'
 e.badge.hidden=!done
 if(done){
    e.badge.className='badge '+(win?'ok':'bad')
    write(e.badge,rig.blocked?'MISS':railVerdict(s,r.stats))
 }
 write(e.note,state);e.note.style.color=color
 const delta=done?s.dwell:pose?.[12]||0
 const vals=[pose?.[10],pose?.[11],delta]
 vals.forEach((v,i)=>{
   const node=e.metrics[i]
   write(node,v!=null?Math.max(0,v).toFixed(2):'—')
   node.parentElement.classList.toggle('unsafe',!!(done&&(i===2?delta<.5:v<=.05)))
 })
 if(e.id!=='right')return true
 write($('pedal'),s.reached?'THRUST OFF':'FLIGHT ENDED')
 write($('holdTime'),names[r.name])
 write($('heldTitle'),state)
 $('heldTitle').parentNode.style.color=color
 const warning=rig.check.status===2?'Closing clearance could not be resolved. The path fails conservatively.':'The path intersected the closing geometry at '+rig.check.witnessS.toFixed(3)+' s. Loads show the separate drop test.'
 write($('heldText'),rig.blocked?warning:done&&win&&rig.strict?'No early intersection. Both rails held for '+s.dwell.toFixed(2)+' s through the end of the test.':done&&rig.poses[0]?.[13]?'The body already touched a forbidden surface when the rail test began. The hold fails.':done?message(s):'Both rails need continuous support during the last 0.50 s.')
 const p=$('railgraph').getContext('2d')
 p.clearRect(0,0,800,320)
 const w=690,h=252,L=81,H=280
 const high=Math.max(1.25,Math.ceil(2*Math.max(...rig.poses.flatMap(p=>p.slice(10,12))))/2)
 const X=i=>L+w*i/180,Y=v=>H-h*clamp(v/high)
 const line=(x,y,a,b,c,l=2)=>{
   p.beginPath();p.moveTo(x,y);p.lineTo(a,b);p.strokeStyle=c;p.lineWidth=l;p.stroke()
 }
 p.fillStyle='#64eaca12';p.fillRect(X(130),H-h,X(180)-X(130),h)
 p.font='500 25px Mono';p.textAlign='right'
 for(let k=0;k<3;k++){
   const v=high*k/2,y=Y(v)
   p.fillStyle='#a8b5c6';p.fillText(v.toFixed(1),L-13,y+7)
   line(L,y,X(180),y,'#445260')
 }
 p.textAlign='center'
 for(let k=0;k<=3;k++){
   const x=X(60*k)
   line(x,H-h,x,H,'#34424f');p.fillText((k*.6).toFixed(1),x,313)
 }
 const qty=pose?Math.min(179,Math.round(pose[0]*100)):0
 for(let j=0;j<2&&pose;j++){
   p.beginPath()
   for(let i=0;i<=qty;i++){
      const n=Y(rig.poses[i][j+10])
      if(i===0)p.moveTo(X(i),n);else p.lineTo(X(i),n)
   }
   p.lineJoin='round';p.lineCap='round';p.strokeStyle=j?mint:gold;p.lineWidth=6;p.stroke()
 }
 if(!done)line(X(qty),H-h,X(qty),H,'#fffade',3)
 return true
}
