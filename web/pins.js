// Separation of the two fitting centers at y = +/- 6.06.
import {names} from './storm-courses.js'
const $=id=>document.getElementById(id)
const set=(el,t)=>{if(el.textContent!==t)el.textContent=t}
export function split(f){
 const a=Math.hypot(f[7],f[8])
 return -12.12*f[8]*(a>1e-10?Math.sin(a)/a:1)
}
let group
export function stylePins(active){
 group=active
 set(document.querySelector('#sense h2'),active?'Pin heights':'Wind check')
 const keys=document.querySelectorAll('#scope .legend span')
 set(keys[0],active?names[active.left]:'Sensor')
 set(keys[1],active?names[active.right]:'Body')
 $('radar').setAttribute('aria-label',active?'Height difference between pins on both boosters':'Direction of reported and sensed changes in wind')
 $('radar').title=active?'Compare vertical gaps as the pilots approach. Entry requires a gap below 42 cm at handoff.':
    'Average vectors during the first 400 ms. The decision uses the entire window.'
}
export function pinDisplay(f,g,a,b,t){
 const ctx=$('radar').getContext('2d')
 const get=(r,v)=>r.bench?.hand&&t>=r.bench.hand[0]?split(r.bench.hand):split(v)
 const x=get(a,f),y=get(b,g)
 const mint='#64eaca',red='#ff8267'
 const cm=v=>(100*Math.abs(v)).toFixed(1)+' cm'
 set($('compareTime'),'42 cm limit')
 set($('reportDir'),cm(x));set($('bodyDir'),cm(y))
 set($('pedal'),'FOOT '+Math.round(100*g[14])+'%')
 const change=group.weather==='reversal'
 const lesson=group.weather?(change?'The steady push flips at the 5 m trigger. Both pilots sense their own motion.':'Both pilots see the same incoming wind. Neither uses a forecast.'):
    'Early trim is already countering steady wind. Late trim starts its extra correction at 5 m.'
 set($('verdict'),t<b.trigger?(group.weather?'Local control':'Correcting early'):change?'Wind reversed':'Final alignment')
 set($('explain'),t<b.trigger||change?lesson:'The limit applies when the lower pin is 4 cm from its rail. Both pilots use local feedback.')
 if(b.reflex&&t>=b.trigger){
    const active=t>=b.reflex.at&&b.reflex.ready
    set($('verdict'),!active?'Sensing change':b.reflex.allowed?'Reflex active':'Keeping early trim')
    set($('explain'),!active?'Six measured steps take 120 ms. The pilot has no wind forecast.':b.reflex.allowed?'The change passed both limits. The duck used the extra correction.':'The change fell outside the learned range. The duck kept its original response.')
 }
 document.querySelector('#decision .headline').style.color=mint
 ctx.clearRect(0,0,400,400)
 const scale=Math.min(118,135/Math.max(.01,Math.abs(x),Math.abs(y)))
 function line(x1,y1,x2,y2,c,w=1.8){
   ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.lineWidth=w;ctx.strokeStyle=c;ctx.stroke()
 }
 ctx.save()
 for(const [i,v] of [x,y].entries()){
   const color=i?mint:red,mid=101+i*198
   for(let j=-2;j<=2;j++)line(24,mid+35*j,376,mid+35*j,'#2a3541')
   const lo=mid+v*scale/2,hi=mid-v*scale/2,dy=.42*scale/2
   ctx.fillStyle='#64eaca14';ctx.fillRect(23,mid-dy,354,2*dy)
   ctx.setLineDash([7,8])
   for(const sign of [-1,1])line(24,mid+sign*dy,376,mid+sign*dy,'#57857c')
   ctx.setLineDash([])
   line(44,lo,356,hi,color,8)
   for(const [x,y] of [[44,lo],[356,hi]]){
      ctx.beginPath();ctx.arc(x,y,15,0,2*Math.PI)
      ctx.fillStyle='#131820';ctx.fill();ctx.lineWidth=6;ctx.strokeStyle=color;ctx.stroke()
   }
   ctx.fillStyle=color;ctx.font='600 23px Mono';ctx.textAlign='center'
   ctx.fillText(group.weather?names[i?b.name:a.name].toUpperCase():(i?'EARLY':'LATE'),200,mid-44)
 }
 ctx.restore()
}
