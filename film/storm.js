import {T,engine,room,look,pi,tau,clamp,mix,smooth} from '../web/kit.js'
import {cabin} from '../web/duck.js'
import {range} from '../web/range.js'
import {streamlines} from '../web/streamlines.js'
import {supportAt,supportedFrame} from '../web/cradle-play.js'
import {trimCut} from './trim.js'
import {reflexCut} from './reflex.js'
import {forecast} from '../web/storm-port.js'
import {fresh,output,sample} from './shared.js'
import {optics} from './optics.js'
import {typeset,snow,warm,bad,ice,ink} from './type.js'

await fresh()
const {width:W,hi,slug}=window.cfg
const H=Math.round(W*1.25),w=1080,h=1350
output.width=W;output.height=H
const ctx=output.getContext('2d',{alpha:false})
ctx.setTransform(W/w,0,0,H/h,0,0)
ctx.imageSmoothingQuality='high'
const R=engine(document.createElement('canvas'),false)
R.setSize(W,H,false)
const data=await fetch('./scenes.json').then(x=>x.json())
const stories=await fetch('./stories.json').then(x=>x.json())
const matched=false,late=slug==='late',trim=slug==='trim',reflex=slug==='reflex'
const contact=slug==='contact'||late||trim||reflex?await fetch('./'+slug+'-film.json').then(x=>x.json()):null
const s=contact?contact.story:stories.deck[0]
const volts=trim||reflex?null:forecast(s.probes,s.ages,s.health,s.available,stories.model)
const pilot=cabin(room(R)),earth=range(R,hi,!!contact)
const streaks=streamlines(earth.scene,hi)
const post=optics(R,W,H,hi)
const {rect,line,circ,gradient,title,letter,mono}=typeset(ctx,w,h)
const blind=contact?contact.trials[s.left]:data.monitor_inv_F,watch=contact?contact.trials[s.right]:data.monitor_inv_Watch
const side=late&&blind.support.firstStar>blind.support.firstPort&&blind.support.firstPort>=0||late&&blind.support.firstStar<0?1:-1
const sideIndex=side===1?9:8
const timeLabel=rec=>[rec.support.firstPort,rec.support.firstStar].some(n=>n<0)?'NO LOAD': Math.max(rec.support.firstPort,rec.support.firstStar).toFixed(2)+' s'
const lost=at=>at>=blind.hand[0]+.75-1e-7
const t0=watch.stats.branch*.02, endA=blind.stats.seconds,endB=watch.stats.seconds
const mint='#64f8ce',paper='#fffdf3',red='#ff7455',navy='#07101a',gold='#ffbf33'
const plate=await new Promise(resolve=>{const x=new Image();x.onload=()=>resolve(x);x.src='../web/mark.svg'})
window.renderer=R
let clock=0
function panel(inside,rec,t,cam,options={},box=[0,0,w,h]){
 const fixed=inside?null:supportAt(rec,t)
 const f=supportedFrame(sample(rec,t),fixed,t)
 const [l,y,W,H]=box,aspect=W/H
 const shot=inside?pilot:earth
 shot.set(f,aspect,typeof cam==='function'?'pilot':cam,t,options.orbit||0,fixed)
 if(typeof cam==='function')cam(shot.cam,shot.hull,f,t,aspect)
 if(!inside)streaks(f,t,options.wind??.52)
 post(shot,{focus:inside?284:140,dof:inside?.012:.0032,contact:inside?.72:.53,bloom:inside?.71:.69,exposure:inside?1.17:1.04,at:clock,...options})
 ctx.drawImage(R.domElement,l,y,W,H)
 return f
}
function overline(text,accent=gold){
 gradient(305,0,.77)
 ctx.drawImage(plate,50,44,70,60)
 mono('MICRODUCK',133,87,31,paper,'left',1.4)
 mono(text,1022,85,27,accent,'right',1.3)
}
function headline(a,b,color=gold,sz=156){
 gradient(690,1350,.99)
 title(a,51,1098,sz*.77,paper)
 title(b,48,1244,sz,color)
}
function smallBox(left,top,str,color=gold,sz=29){
 ctx.save();ctx.font='600 '+sz+'px Plex';const width=ctx.measureText(str).width+53;ctx.restore()
 rect(left,top,width,sz+27,color)
 mono(str,left+23,top+sz+6,sz,navy,'left',.35)
}
function hud(x,y,w1,h1,color){
 for(const dx of [-1,1])for(const dy of [-1,1]){
    const X=x+dx*w1/2,Y=y+dy*h1/2
    line(X,Y,X-dx*28,Y,color,4);line(X,Y,X,Y-dy*28,color,4)
 }
}
function widePad(angle,dist=132,aim=0,roll=0,fo=43){
 return (cam,hull,f,t,a)=>{
    const {x,y,z}=hull.position
    look(cam,a,[x+dist*Math.sin(angle),y-dist*Math.cos(angle),z+aim],[x-8.8,y,z-8.9],fo,roll+.002*Math.sin(t*8))
 }
}
function arrow(x,y,dx,dy,v,color){
 const ang=Math.atan2(dy,dx),l=Math.max(0,v-8)
 const p=x+l*Math.cos(ang),q=y+l*Math.sin(ang)
 line(x,y,p,q,color,8)
 ctx.save();ctx.translate(p,q);ctx.rotate(ang)
 ctx.fillStyle=color;ctx.beginPath();ctx.moveTo(13,0);ctx.lineTo(-14,13);ctx.lineTo(-14,-13);ctx.fill();ctx.restore()
}
function vectors(n){
 let ax=0,ay=0,bx=0,by=0,c=0
 for(let j=0;j<n;j++){
   if(!s.available[j]||s.ages[j]>12)continue
   let f=watch.frames[watch.stats.branch+j+1]
   ax-=volts[j*18+4];ay-=volts[j*18+5]
   bx+=f[44]-f[48];by+=f[45]-f[49];c++
 }
 return [ax/c,ay/c,bx/c,by/c]
}
function dial(n,cx,cy,rad){
 const [a,b,c,d]=vectors(n),dark='#050f1a'
 circ(cx,cy,rad+8,dark,0,.86)
 circ(cx,cy,rad,'#6a7886',2)
 circ(cx,cy,rad*.52,'#475560',1.6)
 for(let j=0;j<48;j++){
   let dx=Math.cos(j*tau/48),dy=Math.sin(j*tau/48),m=j%4?5:13
   line(cx+dx*rad,cy+dy*rad,cx+dx*(rad-m),cy+dy*(rad-m),'#899aa9',2)
 }
 line(cx-rad,cy,cx+rad,cy,'#67717c',1.6);line(cx,cy-rad,cx,cy+rad,'#67717c',1.6)
 arrow(cx,cy,a,-b,rad*.8,red);arrow(cx,cy,c,-d,rad*.78,mint)
 circ(cx,cy,6,paper)
}
function split(t){
 const u=clamp((t-14.2)/5.8),sim0=late?mix(t0-.23,Math.max(blind.hand[0],watch.hand[0])+2.57,u):t0-.23+u*(contact?5.64:4.13)
 const deadline=late&&t>=17.55&&t<18.54
 for(let i=0;i<2;i++){
   const rec=i?watch:blind,l=i*542,y=0,H=1350
   // Align these shots at the same elapsed contact time on each trial.
   const sim=!late?sim0:t<16.48?mix(t0-.23,rec.hand[0]-.32,(t-14.2)/2.28):rec.hand[0]+(t<17.55?t-16.8:deadline?.75:Math.min(1.8,.75+(t-18.54)*1.55))
   const f=panel(false,rec,sim,(cam,hull,f,at,a)=>{
      if(contact&&t>=(late?16.48:17.72)){
        const r=supportAt(rec,sim)
        const u=late?(t-16.48)/3.52:(t-17.72)/2.28
        const z=111.6+(r?.[sideIndex]||0)
        if(late&&t>=16.80&&t<18.54){
           const target=new T.Vector3(0,6.54*side,29).applyQuaternion(hull.quaternion).add(hull.position)
           const s=target.x
           look(cam,a,[s+5.7,side*10.58,z+1.02],[s,side*6.39,z+.58],34,.002)
           return
        }
        look(cam,a,[7.35-u*1.7,side*(15.5-u),z+3.5],[0,6.2*side,z+.78],45,-.028+.035*u)
        return
      }
      const j=clamp((t-14.2)/3.4),dist=158-j*14
      const {x,y,z}=hull.position
      let center=-7.6
      look(cam,a,[Math.sin(.39)*dist+center, -Math.cos(.39)*dist,z+7-j*3],[center,0,z+1.3],37,.001*Math.sin(t*8))
   },{focus:late&&t>=16.8&&t<18.54?7.06:contact&&t>=(late?16.48:17.72)?10:148,wind:.62,dof:contact&&t>=(late?16.48:17.72)?.0012:.0032},[l,y,538,H])
   const rig=supportAt(rec,sim)
   const done=contact?(rig&&(i?sim>=rec.hand[0]+1.8:late?lost(sim):rig[13])):sim>=rec.stats.seconds, color=i?mint:red
   gradient(413,0,.97,l,538);gradient(874,1350,.98,l,538)
   const x=l+269
   mono(matched?(i?'CHECK ON':'CHECK OFF'):i?'CROSS-CHECK':late?'FORECAST':'ORIGINAL',x,182,30,color,'center',2.8)
   if(contact&&rig){
      const label=done?(i?'HELD':late?'TOO LATE':'MISSED'):late&&rig[12]>.005?'LOADED':'CONTACT'
      title(label,x,1135,105,done?color:paper,'center',464)
      if(late&&done&&!deadline)mono('2ND RAIL   '+timeLabel(rec),x,1018,30,color,'center',.65)
      if(deadline){
          const load=rig[side<0?10:11],ok=load>.05
          const a=ok?mint:red
          mono(ok?'IN CONTACT':'NO SUPPORT',x,1011,32,a,'center',1.45)
          line(x-161,877,x+161,877,a,4)
          for(const dx of [-161,161])line(x+dx,869,x+dx,885,a,4)
      }
      for(let j=0;j<2;j++){
        const y=1200+j*50,level=Math.max(0,rig[10+j])
        mono('L'+(j+1),x-213,y,24,paper)
        rect(x-155,y-18,238,16,'#364653')
        rect(x-155,y-18,238*clamp(level/1.2),16,level>.05?mint:red)
        mono(level.toFixed(2)+'×',x+210,y,26,level>.05?paper:red,'right')
      }
   }else if(!done){
      const v=Math.hypot(f[23],f[24])
      title(v.toFixed(2)+' m',x,1197,104,paper,'center')
      mono('PIN OFFSET',x,1248,25,paper,'center',1.9)
   }else{
      title(i?'CAUGHT':'MISSED',x,1180,116,color,'center',465)
      mono(rec.stats.miss.toFixed(2)+' m OFFSET',x,1247,29,paper,'center',.9)
   }
 }
 rect(537,0,6,1350,'#0a0f14')
 gradient(145,0,.6)
 mono(deadline?'0.75 s    /    CONTACT DEADLINE':matched?'SAME DUCK   /   SAME WIND   /   ONE CHECK':'SAME FLIGHT   /   REVERSED SENSOR',540,88,31,deadline?gold:paper,'center',2)
 const q=late?u:clamp((sim0-t0)/(contact?4.30:3.36))
 rect(51,1295,978,4,'#59626c');rect(51,1295,978*q,4,mint)
}

let promo
function billboard(t,clean=false){
 promo??=cabin(room(R),true)
 const u=clamp(t/1.15),at=9.25+t*1.4
 const f=sample(watch,at)
 promo.set(f,.8,'pilot',at)
 look(promo.cam,.8,[278-15*u,-203+8*u,275+18*u],[32,0,206],43-u*2.4,-.056+.065*u)
 promo.cam.setViewOffset(1080,1350,248+23*u,-129+32*u,1080,1350)
 panel(false,watch,at,(cam,hull,frame,tm)=>{
   const {x,y,z}=hull.position,d=126-9*u,a=.52-.23*u
   look(cam,.8,[x+d*Math.sin(a),y-d*Math.cos(a),z+15-u*9],[x-27,y,z-9],50,-.022)
 },{heroLayer:promo,dof:0,contact:0,bloom:.69,exposure:1.09})
 if(!clean){overline('FLIGHT SIM');headline('I LIED TO A','ROBOT DUCK.',gold,166)}
}
function intro(t,poster=false){
 const u=clamp(t/2),at=3.55+t*.93
 panel(true,watch,at,(cam,_,f,tt,a)=>{
    const angle=mix(-.8,-.37,u)
    const d=mix(323,269,u)
    look(cam,a,[23+d*Math.cos(angle),d*Math.sin(angle),251+34*u],[30,0,204],42-u*3,-.036+.05*u)
 },{focus:287,dof:.014,contact:.84})
 overline('FLIGHT SIM',gold)
 headline('I LIED TO A','ROBOT DUCK.',gold,166)
}
function flight(t){
 if(t<1.05){billboard(t);return}
 if(t<2.04){intro(t);return}
 if(t<4.12){
    let u=(t-2.04)/2.08,sim=6.15+u*3.05
    panel(false,watch,sim,widePad(mix(.82,.36,u),145-u*29,19-42*u,-.04+.047*u,51),{focus:131})
    overline('TOWER CATCH')
    headline(late?'I TRAINED IT TO':'IT HAD TO LAND',late?'CATCH A ROCKET.':'THIS ROCKET.',gold,155)
 }else if(t<6.40){
    let u=(t-4.12)/2.28
    panel(true,blind,t0-.5+1.38*u,(cam,_,f,tt,a)=>{
       look(cam,a,[167+u*48,-258+u*22,244+26*u],[46,0,189],39+.5*u,-.012)
    },{focus:260})
    overline('TEST '+String(s.id).padStart(5,'0'),red)
    headline('I REVERSED','ITS WIND SENSOR.',red,136)
    if(t>4.58)smallBox(56,860,late?'BOTH HELD WITH GOOD DATA':'WIND SIGNAL  ×  −1',late?mint:red,31)
 }else if(t<10){
    const u=(t-6.4)/3.6,at=late?mix(t0,blind.hand[0]+1.65,u):t0+(t-6.4)*(contact?1.14:1.055),done=late?lost(at):contact?supportAt(blind,at)?.[13]:at>=endA
    const f=panel(false,blind,at,(cam,hull,f,tt,a)=>{
       const {x,y,z}=hull.position
       if(contact&&t>=(late?8.25:8.88)){
           const r=supportAt(blind,at),tz=111.6+(r?.[sideIndex]||0)
           look(cam,a,[6.1-(t-8.88)*2.5,side*13,tz+3.2],[0,side*6.23,tz+.66],39,-.036)
           return
       }
       const j=smooth(0,.91,u),ang=.49-j*.23
       const d=135-39*j
       look(cam,a,[d*Math.sin(ang)-7,-d*Math.cos(ang),z+2+8*j],[-8,0,z-1+8*j],42+.022*Math.sin(t*2),-.02+.025*j)
    },{wind:.73,focus:contact&&t>=(late?8.25:8.88)?8.1:111})
    overline('TRUSTING THE SENSOR',red)
    gradient(820,1350)
    if(done){
       rect(0,0,1080,1350,red,.16*Math.exp(-7*Math.max(0,at-(contact?blind.hand[0]+(late?.75:.18):endA))))
       title(late?'MISSED THE CATCH':'MISSED',50,1152,151,red)
       mono(late?'2ND RAIL   '+timeLabel(blind)+'   /   LIMIT 0.75 s':contact?'PIN SPEED  '+blind.support.speed.toFixed(2)+' m/s   /   LIMIT 1.80':blind.stats.miss.toFixed(2)+' m   /   LIMIT 1.30 m',56,1242,contact?33:43,paper)
    }else if(late&&at>=blind.hand[0]){
       mono('WAITING FOR RAIL '+(side===1?'2':'1'),54,1106,32,paper)
       title((at-blind.hand[0]).toFixed(2)+' s',50,1240,142,gold)
    }else{
       const tilt=Math.hypot(f[7],f[8])*180/pi
       mono('BOOSTER TILT',54,1106,30,paper)
       title(tilt.toFixed(1)+'°',50,1240,142,tilt>4.01?red:paper)
       rect(410,1199,605,12,'#6e747c')
       rect(410,1199,605*clamp(tilt/16),12,tilt>4.01?red:gold)
       rect(410+151,1182,5,46,paper)
    }
 }else if(t<12){
    const u=(t-10)/2
    panel(true,watch,t0+u*.4,(cam,h,f,t,a)=>{
        look(cam,a,[260+27*u,-72-6*u,285-10*u],[35,0,230],34-2*u,.015*Math.sin(u*2))
    },{focus:195,dof:.009,exposure:1.0})
    overline(late&&!matched?'SECOND PILOT':'SECOND ATTEMPT')
    headline(matched?'I TURNED ON':late?'THIS ONE HAS':'SO I TAUGHT IT',matched?'ONE CHECK.':late?'A WIND CHECK.':'TO CHECK.',mint,late?153:174)
 }else if(t<14.2){
    const u=clamp((t-12)/1.5),at=t0+.4*u
    panel(true,watch,at,(cam,_,f,t,a)=>{
       look(cam,a,[277-36*u,-235,241],[33,0,162],49,-.02+.02*u)
    },{focus:313,dof:.009})
    overline('CROSS-CHECK',mint)
    gradient(485,1350,1.06)
    const n=Math.max(1,Math.floor(20*u+1e-5))
    dial(n,795,907,177)
    mono('SENSOR',58,829,34,red);mono('MEASURED MOTION',58,891,34,mint)
    title((n*20).toString().padStart(3,'0')+' ms',52,1049,150,paper)
    line(56,1111,1024,1111,'#5c6c79',2)
    title(n<20?'CHECKING THE WIND':'SENSOR REJECTED',52,1232,113,n<20?paper:mint)
 }else if(t<20){
    split(t)
 }else if(t<22.88&&contact){
    const u=(t-20)/2.88,at=watch.hand[0]+Math.min(1.80,u*2.35),rig=supportAt(watch,at)
    panel(false,watch,at,(cam,hull,f,tm,a)=>{
      const p=rig[sideIndex]+111.6
      look(cam,a,[6.1-3.5*u,side*(13-1.35*u),p+3.1-u],[.3,side*6.32,p+.32],34,.02-.027*u)
    },{wind:0,dof:.005,focus:8.6})
    overline('CONTACT REPLAY',mint)
    gradient(650,1350,.99)
    const dwell=at-watch.hand[0] >=1.79 ? watch.support.dwell : rig[12]
    smallBox(58,854,'BOTH RAILS   '+dwell.toFixed(2)+' s',dwell>0?mint:gold,31)
    title(late?'IT HELD IN':'IT HELD IN ALL',51,1088,143,paper)
    title(late?'5 / 5 SETTINGS.':'5 TEST SETTINGS.',51,1243,149,mint)
 }else if(t<22.88){
    const u=(t-20)/2.88
    panel(false,watch,endB+u*1.3,'pins',{focus:49,dof:.013})
    rect(0,0,w,h,'#05101d',.75)
    overline('HELD-OUT TEST',mint)
    title('8,192 FLIGHTS',52,368,139,paper)
    mono('WITH THE SENSOR REVERSED',56,446,38,gold)
    line(55,526,1025,526,'#96afbb',2,.5)
    title('618',48,823,287,red)
    title('0',837,823,287,mint,'center')
    arrow(507,724,1,0,146,paper)
    mono('ORIGINAL',58,900,34,paper)
    mono('CROSS-CHECK',843,900,34,paper,'center')
    line(55,995,1025,995,'#96afbb',2,.5)
    title('EXTRA MISSES',52,1147,104,paper)
    mono('VS. LOCAL CONTROL',56,1210,34,paper)
    mono('CATCHES    6,884  →  7,502',57,1280,31,mint)
 }else{
    panel(true,watch,endB,'pilot',{focus:284})
    overline('SIMULATION')
    headline("MY DUCK ISN'T",'EVEN HERE YET.',gold,143)
 }
}
function poster(){
 panel(false,blind,t0+2.66,widePad(.26,127,-11,0,47),{focus:124,wind:.66})
 overline('WIND TEST',gold)
 headline('I LIED TO A','ROBOT DUCK.',gold,163)
}
const drawTrim=trim||reflex?(reflex?reflexCut:trimCut)({T,look,ctx,panel,overline,headline,smallBox,hud,billboard,widePad,blind,watch,
    story:s,contact,mint,paper,red,navy,gold,rect,line,circ,gradient,title,mono}):null
window.duration=24
window.snapshot=input=>{
 const t=Number(input)||0
 clock=t
 ctx.save()
 rect(0,0,w,h,navy)
 if(trim||reflex)drawTrim(input)
 else if(input==='cover')billboard(.56)
 else if(input==='clean')billboard(.56,true)
 else if(input==='pad')poster()
 else flight(t)
 ctx.restore()
 return output.toDataURL('image/jpeg',hi?.982:.952).split(',')[1]
}
window.ready=true
