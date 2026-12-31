// A selected counterexample for hard weather. The same trial is replayed
// with all five measured post-handoff trajectories for each pilot.
import {mix,clamp,smooth} from '../web/kit.js'
import {supportAt} from '../web/cradle-play.js'
import {split} from '../web/pins.js'
export function five(api){
 const {T,look,ctx,panel,overline,headline,smallBox,hud,billboard,widePad,blind,watch,story,
    contact,mint,paper,red,navy,gold,rect,line,circ,gradient,title,mono}=api
 const {normal,reversal}=contact.details.conditions
 const clean=contact.honest.Reflex
 const tick=reversal.trigger
 const switchAt=tick/50,action=switchAt+.12
 const colors=[red,mint]
 const pair=[blind,watch]
 const sets=contact.modes.map((name,m)=>pair.map(p=>({...p,...p.variations[m]})))
 const [left,right]=sets[4]
 const later=p=>Math.max(p.support.firstPort,p.support.firstStar)
 if(story.id!==7423||!reversal.decision[3]||normal.decision[3]||contact.details.alwaysGained!==709||
    contact.modes.join('/')!=='nominal/half/quarter/lowFriction/stiff'||!clean.support.held)throw Error('Wrong case')
 for(const [a,b] of sets){
    if(a.support.held||!b.support.held||!(later(a)>.75&&later(b)<=.75)||a.poses.length!==180||b.poses.length!==180)throw Error('Verification failed')
 }
 if(later(left)!==1.6575||later(right)!==.445)throw Error('Stiffness')
 const mark='FLIGHT 07423'
 const forward=(t,rec,x,close=0)=>{
    panel(true,rec,t,(cam,_,f,tt,aspect)=>{
       const angle=mix(-.93,-.35,x),dist=close?193-12*x:286-38*x
       look(cam,aspect,[38+dist*Math.cos(angle),dist*Math.sin(angle),260+34*x],[44,0,197+8*close],45,.047-.073*x)
    },{focus:close?166:242,dof:.011,exposure:1.13})
 }
 function sideShot(rec,at,u,zoom,box,warm=true){
   const rig=supportAt(rec,at)
   panel(false,rec,at,(cam,hull,f,t,a)=>{
     const q=new T.Vector3(0,-6.54,29).applyQuaternion(hull.quaternion).add(hull.position)
     const z=111.6+(rig?.[8]||0)
     const d=zoom?5.98-.58*u:8.1-u
     look(cam,a,[q.x+d,-11.28+.3*u,z+1.28-.31*u],[q.x,-6.39,z+.58],zoom?39:35,-.006)
   },{focus:zoom?7.2:9,wind:0,dof:.0013,exposure:warm?1.13:1.04},box)
 }
 function cover(t=0){
    billboard(t,true)
    overline('FLIGHT SIM')
    headline('THIS PILOT HAS','A BEAK.',gold,191)
 }
 function first(t){
    if(t<1.04)return cover(t)
    const u=clamp((t-1.04))
    forward(6+t,clean,u)
    overline('FLIGHT SIM')
    headline('THIS PILOT HAS','A BEAK.',gold,191)
 }
 function intro(t){
    if(t<4.12){
       const u=clamp((t-2.04)/2.08),at=mix(4,clean.hand[0]-.7,u)
       panel(false,clean,at,(cam,hull,f,now,a)=>{
         const {x,y,z}=hull.position
         const angle=1.01-u*.68,d=164-57*u
         look(cam,a,[x+d*Math.sin(angle),y-d*Math.cos(angle),z+56-91*u],[x-12,y,z-9],46,-.09+.14*u)
       },{focus:125,wind:.93})
       overline(mark)
       headline('I TRAINED IT TO','CATCH THIS.',gold,154)
       return
    }
    const u=clamp((t-4.12)/2.28),dt=mix(-.23,1.8,smooth(0,.71,u))
    sideShot(clean,clean.hand[0]+dt,u,false)
    overline('NORMAL WIND',mint)
    gradient(685,1350,1)
    if(dt>=0){
       const rig=supportAt(clean,clean.hand[0]+dt)
       if(rig[10]>.05&&rig[11]>.05)smallBox(55,951,'BOTH RAILS LOADED',mint,32)
    }
    title(dt<0?'APPROACH.':dt<1.799?'CONTACT.':'HELD.',49,1240,205,dt<1.799?paper:mint)
 }
 function dial(cx,cy,v,c){
   const m=Math.hypot(...v),dx=v[0]/m,dy=-v[1]/m
   circ(cx,cy,77,'#0a151f',0,.88)
   circ(cx,cy,75,'#c2d3df',2,.78)
   for(let j=0;j<16;j++){
     const a=j*Math.PI/8
     line(cx+74*Math.cos(a),cy+74*Math.sin(a),cx+64*Math.cos(a),cy+64*Math.sin(a),'#cfdfef',2,.8)
   }
   line(cx-32*dx,cy-32*dy,cx+47*dx,cy+47*dy,c,8)
   for(const sign of [-1,1])line(cx+47*dx,cy+47*dy,cx+27*dx+sign*dy*19,cy+27*dy-sign*dx*19,c,8)
 }
 function reversalShot(t){
   const u=clamp((t-6.4)/1.94)
   const at=mix(switchAt-2.93,switchAt,smooth(0,.62,u))
   panel(false,watch,at,(cam,hull,f,tm,a)=>{
     const {x,y,z}=hull.position,angle=.25+u*.46,d=142-u*30
     look(cam,a,[x+d*Math.sin(angle),y-d*Math.cos(angle),z-25+30*u],[x-10,y,z+2],45,.04-.08*u)
   },{wind:.94,focus:131})
   overline('SAME START',gold)
   gradient(530,1350,1)
   dial(145,846,normal.wind,paper)
   line(243,846,350,846,gold,6)
   line(352,846,331,826,gold,6);line(352,846,331,866,gold,6)
   if(at>=switchAt-1e-6)dial(448,846,reversal.wind,red)
   headline('AT 5 METRES,','I FLIPPED THE WIND.',red,128)
 }
 function stiff(t){
   if(t<10){
     const q=clamp((t-8.34)/1.66)
     const at=mix(left.hand[0]-.34,left.hand[0]+.75,smooth(0,1,q))
     sideShot(left,at,q,false)
     overline('HARDER TEST',red)
     gradient(542,1350,1)
     smallBox(55,866,'BOTH RAILS',gold,32)
     headline('THEN I DOUBLED','SPRING STIFFNESS.',gold,131)
   }else{
     const u=clamp((t-10)/2)
     const dt=.75+Math.max(0,u-.46)/.54*1.05
     sideShot(left,left.hand[0]+dt,u,true)
     overline('EARLY TRIM',red)
     gradient(612,1350,1)
     smallBox(55,871,'0.75 s DEADLINE',red,33)
     headline('THE SECOND RAIL','WAS TOO LATE.',red,139)
   }
 }
 function steer(t){
   const u=clamp((t-12)/2.2),n=Math.min(6,1+Math.floor((t-12)/.24))
   const at=switchAt+.02*n+clamp((t-13.35)/.85)*.36
   panel(true,watch,at,(cam,_,f,v,a)=>{
      look(cam,a,[261-u*53,-115+63*u,223+47*u],[78,0,181],41+3*u,-.065+.082*u)
   },{focus:147,dof:.008,exposure:1.18})
   overline('REFLEX',mint)
   gradient(533,1350,1)
   for(let i=0;i<6;i++){
     const h=55+Math.hypot(...reversal.samples[i])*53,x=54+164*i
     rect(x,906-(i<n?h:16),146,i<n?h:16,i<n?(n===6?mint:gold):'#8292a3')
   }
   mono(n===6?'SIX READINGS. ONE CORRECTION.':'MEASURING MOTION',56,1004,40,paper)
   title(String(n*20)+' ms',49,1246,226,n===6?mint:gold)
 }
 function paired(t){
   const close=t>=16.35,u=clamp((t-14.2)/1.9)
   const dt=!close?0:t<17.26?.75*(t-16.35)/.91:t<=17.86?.75:.75+1.05*clamp((t-17.86)/.74)
   for(let i=0;i<2;i++){
     const item=sets[4][i],l=i*542,c=l+269,tint=colors[i]
     const tm=close?item.hand[0]+dt:mix(action,item.hand[0],u)
     const box=[l,0,538,1350]
     let cm=item.support.split*100
     if(close)sideShot(item,tm,clamp((t-16.35)/2.67),true,box)
     else{
        const frame=panel(false,item,tm,(cam,hull,f,now,a)=>{
           const {x,y,z}=hull.position,d=137-u*17,q=.29+.11*u
           look(cam,a,[x+d*Math.sin(q)-7,y-d*Math.cos(q),z+4+18*u],[x-7,y,z+1],42,.007)
        },{focus:130,wind:.71},box)
        if(u<1)cm=Math.abs(split(frame))*100
     }
     gradient(359,0,.98,l,538);gradient(786,1350,1,l,538)
     if(!close){
       mono('PIN GAP',c,1050,33,paper,'center')
       title(cm.toFixed(1)+' cm',c,1214,117,cm<42?paper:red,'center',460)
     }else{
       const seen=dt>=later(item)-1e-7
       const label=dt>=1.8-1e-7?(item.support.held?'HELD':'MISS'):dt>=.75-1e-7?(seen&&later(item)<=.75?'IN TIME':'LATE'):seen?'LOADED':'WAIT'
       title(label,c,1102,122,dt<.75&&!seen?paper:tint,'center',451)
       const ts=seen?later(item).toFixed(4).replace(/0$/,'')+' s':'—'
       mono(ts,c,1213,51,seen?tint:paper,'center',.5,464)
     }
   }
   rect(538,0,4,1350,navy)
   overline(close?'SECOND RAIL':'SAME WIND',gold)
   for(let j=0;j<2;j++)mono(j?'REFLEX':'EARLY TRIM',j*542+269,184,37,colors[j],'center',1.5)
   if(close&&dt===.75){
     rect(264,865,552,80,gold)
     mono('0.75 s DEADLINE',540,920,40,navy,'center')
   }else if(!close&&u===1){
     rect(278,871,524,69,gold)
     mono('42 cm LIMIT',540,918,36,navy,'center')
   }
 }
 function mosaic(t){
   const u=clamp((t-19.07)/2.14),dt=mix(-.09,1.8,smooth(0,1,u))
   const names=['400 Hz','800 Hz','1600 Hz','LOW GRIP','STIFFER']
   rect(0,0,1080,1350,navy)
   overline('ONE SELECTED PAIR',gold)
   title('5 CONTACT SETTINGS',49,232,112,paper)
   const tally=[0,0]
   for(let j=0;j<5;j++){
     const y=345+j*145
     rect(49,y,978,137,'#12202c')
     mono(names[j],151,y+79,25,paper,'center',.15,178)
     for(let k=0;k<2;k++){
        const item=sets[j][k],l=253+389*k,c=colors[k],tm=item.hand[0]+dt
        const held=!!item.support.held
        const z=111.6+(supportAt(item,tm)?.[8]||0)
        panel(false,item,tm,(cam,hull,f,now,aspect)=>{
          const target=new T.Vector3(0,-6.54,29).applyQuaternion(hull.quaternion).add(hull.position)
          look(cam,aspect,[target.x+5,-10.05,z+.91],[target.x,-6.38,z+.58],20,0)
        },{focus:6.1,wind:0,dof:.0011,exposure:1.17,bloom:.49},[l,y,377,137])
        const seen=dt+.000001>=later(item)
        const shown=dt>=.75-1e-7||seen
        if(u>=1){
           rect(l,y,377,137,navy,.41)
           rect(l,y+132,377,5,c)
           mono(held?'HELD':'MISS',l+188,y+88,48,c,'center',2)
        }else{
           rect(l,y+109,377,28,navy,.77)
           rect(l,y+130,clamp(dt/1.8)*377,7,shown?c:gold)
           if(shown)circ(l+349,y+23,11,c)
        }
        if(held)tally[k]++
     }
   }
   for(let i=0;i<2;i++){
      const x=441+i*389
      mono(i?'REFLEX':'EARLY TRIM',x,307,33,colors[i],'center',1.2)
   }
   if(u<1){
      mono('SECOND RAIL',54,1168,30,paper)
      mono('0.75 s LIMIT',54,1223,34,gold)
      title(Math.max(0,dt).toFixed(2)+' s',1019,1250,153,dt>.75?paper:gold,'right',470)
   }else{
      mono('HOLDS',150,1205,38,paper,'center')
      for(let i=0;i<2;i++)title(tally[i]+' / 5',441+i*389,1251,164,colors[i],'center',340)
   }
 }
 function loop(t){
   const u=clamp((t-22.91)/1.09)
   forward(right.hand[0]-.09,watch,1-u*.88,true)
   overline('SIMULATION')
   headline('MY REAL DUCK IS','STILL IN THE MAIL.',gold,131)
 }
 return t=>{
    if(t==='cover')return cover(.64)
    if(t<2.04)return first(t)
    if(t<6.4)return intro(t)
    if(t<8.34)return reversalShot(t)
    if(t<12)return stiff(t)
    if(t<14.2)return steer(t)
    if(t<19.07)return paired(t)
    if(t<22.91)return mosaic(t)
    loop(t)
 }
}
