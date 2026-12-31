// Six completed 20 ms updates, filmed on one held-out start.
// Views align on their respective handoffs during the contact comparison.
import {mix,smooth,clamp} from '../web/kit.js'
import {supportAt} from '../web/cradle-play.js'
import {split} from '../web/pins.js'
export function reflexCut(api){
 const {T,look,ctx,panel,overline,headline,smallBox,hud,billboard,widePad,blind,watch,
    story,contact,mint,paper,red,navy,gold,rect,line,circ,gradient,title,mono}=api
 const normal=contact.honest.Reflex
 const {winds,scores}=contact.details
 const {trigger,signal,input,thresholds}=winds.reversal
 const fork=trigger/50,decision=fork+.12
 const pair=[blind,watch],colors=[red,mint]
 const id='FLIGHT '+String(story.id).padStart(5,'0')
 const codes=Uint8Array.from(atob(contact.codes),s=>s.charCodeAt(0))
 if(story.id!==2017||codes.length!==8192||codes[story.id-1]!==2||!normal.support.held||
    !watch.support.held||blind.support.held||!signal[3]||winds.normal.signal[3]||
    blind.support.firstPort<=.75||watch.support.firstPort>=.75)throw Error('Wrong Reflex flight')
 for(const [i,c] of scores.reversal.entries())if(codes.filter(v=>v===i).length!==c)throw Error('Scores changed')
 const count=x=>x.toLocaleString('en-US')
 const mag=x=>Math.hypot(x[0],x[1])
 let x=0,y=0
 for(const [i,[a,b]] of input.entries()){
    x+=(a-x)/(i+1);y+=(b-y)/(i+1)
    const f=watch.frames[trigger+i+1]
    if(f[44]-f[48]!==a||f[45]-f[49]!==b)throw Error('Bad motion')
 }
 if(Math.abs(x-signal[0])+Math.abs(y-signal[1])>1e-13||mag(signal)<thresholds[1]||Math.abs(y)>thresholds[0])throw Error('Decision changed')
 function camera(rec,t,n=.5,close=false){
    return panel(true,rec,t,(cam,_,f,tt,a)=>{
        const ang=mix(-.91,-.32,n),d=close?195-20*n:293-n*33
        look(cam,a,[43+d*Math.cos(ang),d*Math.sin(ang),249+42*n],[46,0,close?208:197],close?46:48,.026-.047*n)
    },{focus:close?169:245,dof:.012,exposure:1.1})
 }
 function intro(t,clean=false){
    if(t<1.05)billboard(t,true)
    else camera(normal,6.8+(t-1.05)*1.2,clamp(t-1.05))
    if(!clean){overline('FLIGHT SIM');headline('I TRAINED A DUCK','TO CATCH THIS.',gold,152)}
 }
 function normalWind(t){
    if(t<4.12){
       const u=clamp((t-2.04)/2.08)
       const at=mix(5.2,normal.hand[0]-.36,u)
       panel(false,normal,at,(cam,hull,f,tm,a)=>{
          const {x,y,z}=hull.position
          const ang=mix(.95,.39,u),d=152-42*u
          look(cam,a,[x+d*Math.sin(ang),y-d*Math.cos(ang),z+55-u*62],[x-8,y,z-14+6*u],45,-.11+.124*u)
       },{focus:130,wind:.74})
       overline(id)
       gradient(720,1350,1)
       title('NORMAL WIND.',49,1238,154,paper)
       return
    }
    const u=clamp((t-4.12)/2.28),dt=mix(-.3,1.8,smooth(0,.71,u))
    panel(false,normal,normal.hand[0]+dt,(cam,hull,f,at,a)=>{
       const target=new T.Vector3(0,-6.45,29).applyQuaternion(hull.quaternion).add(hull.position)
       look(cam,a,[target.x+9.35-u*3.2,-13+u*1.07,114.55-u*1.4],[target.x,-6.56,112.14-u*.55],38,-.027+u*.045)
    },{focus:9,dof:.0023,wind:0,exposure:1.15})
    overline(id)
    gradient(710,1350,1)
    if(dt>=0){
       const a=supportAt(normal,normal.hand[0]+dt)
       const both=a[10]>.05&&a[11]>.05
       if(both)smallBox(56,912,'BOTH RAILS LOADED',mint,32)
    }
    title(dt<0?'FINAL APPROACH':dt>=1.8-1e-8?'CAUGHT.':'CONTACT.',47,1244,187,dt>=0?mint:paper)
 }
 function compass(left,cy,v,accent,rad=86){
    const n=mag(v),dx=v[0]/n,dy=-v[1]/n
    circ(left,cy,rad+4,'#0c1420',0,.85);circ(left,cy,rad,'#778799',2)
    for(const [a,b] of [[0,1],[1,0]]){
       line(left-a*rad,cy-b*rad,left+a*rad,cy+b*rad,'#516276',2)
    }
    const ex=left+dx*rad*.79,ey=cy+dy*rad*.79
    line(left,cy,ex,ey,accent,9)
    for(const k of [-1,1])line(ex,ey,ex-dx*20-dy*k*14,ey-dy*20+dx*k*14,accent,9)
    circ(left,cy,7,paper)
 }
 function wind(t){
    const u=clamp((t-6.4)/3.6)
    const at=mix(fork-3.07,fork,smooth(0,.51,u))
    const v=panel(false,watch,at,(cam,hull,f,tt,a)=>{
       const {x,y,z}=hull.position,angle=mix(.24,.63,u),d=129-28*u
       look(cam,a,[x+d*Math.sin(angle),y-d*Math.cos(angle),z-32+44*u],[x-6,y,z+3],49,.043-.085*u)
    },{wind:.98,focus:118,exposure:1.12})
    const flip=at>=fork-1e-7
    overline('SAME START',red);gradient(536,1350,1)
    if(!flip){
       mono('HEIGHT LEFT',59,1016,36,paper)
       title(Math.max(v[3],0).toFixed(2)+' m',47,1245,207,gold)
    }else{
          compass(171,877,winds.normal.windAtTrigger,paper,82)
       compass(489,877,winds.reversal.windAtTrigger,red,82)
       line(281,877,368,877,gold,7)
       line(365,877,344,860,gold,7);line(365,877,344,894,gold,7)
       headline('AT 5 METRES,','I FLIPPED THE WIND.',red,129)
    }
 }
 function sense(t){
    if(t<12){
       const u=(t-10)/2
       camera(watch,fork-.55+u*.55,u,true)
       overline('ONBOARD',gold)
       gradient(756,1350,1)
       headline('THE DUCK TOOK','SIX READINGS.',gold,151)
       return
    }
    const u=clamp((t-12)/2.2),n=Math.min(6,1+Math.floor((t-12)/.293))
    const at=fork+n/50+(n===6?clamp((t-13.50)/.70)*.25:0)
    panel(true,watch,at,(cam,_,f,tt,a)=>{
       look(cam,a,[247-37*u,-114+60*u,228+34*u],[80,0,182],41+u*2,-.09+.054*u)
    },{focus:142,dof:.009,exposure:1.17})
    overline('20 ms PER READING',gold)
    gradient(518,1350,1)
    for(let i=0;i<6;i++){
       const h=i<n?44+mag(input[i])*60:103,x=54+164*i,y=880
       const clr=i<n?(n===6?mint:gold):'#42505d'
       rect(x,y-h,148,h,clr,i<n?1:.7)
       mono('0'+(i+1),x+74,y+44,29,i<n?paper:'#b6bec9','center',2)
    }
    mono(n===6?'EXTRA CORRECTION ON':'MEASURING MOTION',55,1021,37,n===6?mint:paper)
    title(String(n*20)+' ms',49,1248,224,n===6?mint:gold)
 }
 function twin(t){
    const close=t>=16.44
    let dt=close?t<17.52?mix(0,.75,(t-16.44)/1.08):t<=18.51?.75:mix(.75,1.8,clamp((t-18.51)/.75)):0
    const done=dt>=1.8-1e-7
    const freeze=dt===.75
    for(let i=0;i<2;i++){
       const rec=pair[i],l=i*542,x=l+269,color=colors[i],u=clamp((t-14.2)/1.90)
       const tm=close?rec.hand[0]+dt:mix(decision,rec.hand[0],u)
       const rig=supportAt(rec,tm)
       const frame=panel(false,rec,tm,(cam,hull,f,now,a)=>{
          if(!close){
             const {x,y,z}=hull.position
             const d=135-16*u,q=.29+.098*u
             look(cam,a,[x+d*Math.sin(q)-7,-d*Math.cos(q)+y,z+4+18*u],[x-7,y,z+2],41,.005)
          }else{
             const end=new T.Vector3(0,-6.54,29).applyQuaternion(hull.quaternion).add(hull.position)
             const step=clamp((t-16.44)/3.56)
             const z=111.6+(rig?.[8]||0)
             look(cam,a,[end.x+5.99-step*.87,-11.42+step*.34,z+1.09],[end.x,-6.4,z+.58],39,.008)
          }
       },{focus:close?7.2:134,wind:close?0:.68,dof:close?.0015:.0034,exposure:1.10},[l,0,538,1350])
       gradient(353,0,.97,l,538);gradient(825,1350,1,l,538)
       if(!close){
          const cm=(u>=1?rec.support.split:Math.abs(split(frame)))*100
          mono('PIN GAP',x,1062,33,paper,'center')
          title(cm.toFixed(1)+' cm',x,1219,123,cm>=42?red:paper,'center',462)
       }else{
          if(freeze){
             const loaded=rig[10]>.05
             hud(x,683,363,294,loaded?mint:red)
          }
          const seen=dt>=rec.support.firstPort
          const msg=done?(rec.support.held?'HELD':'MISSED'):freeze?(seen?'LOADED':'NO LOAD'):(dt<0?'ENTRY':seen?'LOADED':'WAITING')
          title(msg,x,1112,111,done||freeze?color:paper,'center',469)
          mono('2ND RAIL',x,1177,26,paper,'center')
          mono(seen?rec.support.firstPort.toFixed(2)+' s':'—',x,1247,49,seen?color:paper,'center')
       }
    }
    rect(538,0,4,1350,navy)
    overline(close?'STANDARD RAILS':'WIND REVERSAL',gold)
    for(let i=0;i<2;i++)mono(i?'REFLEX':'EARLY TRIM',i*542+269,195,36,colors[i],'center',2.4)
    if(freeze){
       rect(256,842,568,75,gold)
       mono('0.75 s  /  DEADLINE',540,893,36,navy,'center')
    }
 }
 function result(t){
    const u=clamp((t-20)/2.94)
    panel(false,watch,watch.hand[0]+1.8,widePad(.38+u*.4,125+u*12,17-19*u,.04-u*.058,39),{wind:0,dof:.004})
    rect(0,0,1080,1350,'#030a12',.76)
    overline('REFLEX vs EARLY TRIM',mint)
    title(count(codes.length)+' FLIGHT PAIRS',52,239,116,paper)
    const group=(y,key,lab)=>{
       const [,loss,win]=scores[key]
       mono(lab,56,y,37,paper)
       for(const [j,n] of [win,loss].entries()){
          const x=j?1022:49,align=j?'right':'left',color=j?red:mint
          title(count(n),x,y+177,181,color,align,455)
          mono(j?'LOST':'GAINED',j?1019:56,y+243,41,color,align)
       }
    }
    group(382,'reversal','WIND REVERSED AT 5 m')
    line(56,717,1025,717,'#87919c',2,.82)
    group(820,'normal','NORMAL WIND')
    mono('SAME STARTS   /   TWO WINDS',55,1234,31,paper,'left',1.7)
 }
 return input=>{
    if(input==='cover'||input==='clean'||Number(input)<2.04)return intro(Number.isFinite(+input)?+input:.36,input==='clean')
    const t=Number(input)
    if(t<6.4)return normalWind(t)
    if(t<10)return wind(t)
    if(t<14.2)return sense(t)
    if(t<20)return twin(t)
    if(t<22.91)return result(t)
    panel(true,watch,13.47+.41*(t-22.91),(cam,hull,f,at,a)=>{
      const j=clamp((t-22.91)/1.09)
      look(cam,a,[298-40*j,-57+68*j,263+26*j],[31,0,218],43-.7*j,.027*j-.01)
    },{focus:223,dof:.011,exposure:1.16})
    overline('SIMULATION')
    headline('MINE’S STILL','IN THE MAIL.',gold,153)
 }
}
