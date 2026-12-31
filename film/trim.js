// All geometry and HUD values come from the selected pair. Time ramps change
// playback speed, and the two views sync to their own first rail handoff.
import {mix,smooth,clamp} from '../web/kit.js'
import {supportAt} from '../web/cradle-play.js'
import {split} from '../web/pins.js'
export function trimCut(api){
 const {T,look,ctx,panel,overline,headline,smallBox,hud,billboard,widePad,blind,watch,
    story,contact,mint,paper,red,navy,gold,rect,line,circ,gradient,title,mono}=api
 const code=Uint8Array.from(atob(contact.codes),s=>s.charCodeAt(0))
 const [,loss,win,both]=contact.outcomes
 const id='FLIGHT '+String(story.id).padStart(5,'0')
 if(story.id!==142||code.length!==8192||code[story.id-1]!==2||blind.support.dwell!==0||
    watch.support.held!==1||blind.support.held!==0||!code.every(c=>c<=3))throw Error('Wrong flight')
 for(const [i,x] of contact.outcomes.entries())if(code.filter(k=>k===i).length!==x)throw Error('Wrong counts')
 const dur=rec=>rec.hand[0],cm=rec=>(rec.support.split*100).toFixed(1)+' cm'
 const pair=[blind,watch],paint=[red,mint],labels=['LATE TRIM','EARLY TRIM']
 const height=(frame)=>Math.max(0,frame[3])
 const pinPair=(hull,cam)=>{
    cam.updateMatrixWorld()
    return [-1,1].map(sign=>{
       const p=new T.Vector3(0,sign*6.06,29).applyQuaternion(hull.quaternion).add(hull.position).project(cam)
       return [(1+p.x)*540,(1-p.y)*675]
    })
 }
 function overhead(t){
    const u=(t-2.04)/2.08
    const at=mix(6.45,9.82,u)
    panel(false,blind,at,(cam,hull,f,tm,a)=>{
      const {x,y,z}=hull.position
      const ang=mix(.83,.34,u),d=mix(147,110,u)
      look(cam,a,[x+d*Math.sin(ang),y-d*Math.cos(ang),z+48-53*u],[x-10,y,z-10+4*u],47,-.1+.115*u)
    },{focus:128,wind:.78,exposure:1.12})
    overline('TOWER CATCH')
    headline('SO I TRAINED TWO','TO CATCH THIS.',gold,145)
 }
 function pilot(t,early){
    const i=+early,rec=pair[i],u=clamp(early?(t-12)/2.2:(t-4.12)/2.28),start=rec.startTick*.02
    const at=start+(u-.41)*(early?1.42:1.12)
    const move=early?1:-1
    const f=panel(true,rec,at,(cam,_,f,t,a)=>{
       const d=249-u*18,ang=-.79+move*(u-.52)*.52
       look(cam,a,[46+d*Math.cos(ang),d*Math.sin(ang),239+32*u],[49,0,201],54-5*u,.033- .04*u)
    },{focus:214,dof:.011,exposure:1.12})
    overline(early?'PILOT 02':'PILOT 01',paint[i])
    gradient(598,1350,1)
    const H=height(f)
    smallBox(57,842,at<start?'DESCENDING   '+H.toFixed(1)+' m':'TRIM ON   '+H.toFixed(1)+' m',at<start?gold:paint[i],32)
    title('ADDS WIND TRIM',50,1070,126,paper)
    title(early?'AT 91 m.':'AT 5 m.',49,1254,193,paint[i])
 }
 function target(t){
    const u=(t-6.4)/1.94
    const sim=mix(blind.startTick/50,blind.hand[0]-.08,u)
    const f=panel(false,blind,sim,(cam,hull,f,tt,a)=>{
      let {x,y,z}=hull.position
      const ang=.215+.14*u,dist=136-46*u
      look(cam,a,[dist*Math.sin(ang)-5,-dist*Math.cos(ang),z-21+38*u],[x-7,y,z+9+6*u],47,-.025+.027*u)
    },{focus:105,wind:.77})
    overline(id,red)
    gradient(737,1350,1)
    mono('LATE TRIM    /    HEIGHT LEFT',57,1064,32,paper)
    title(f[3].toFixed(2)+' m',49,1247,192,gold)
    const n=clamp((5-f[3])/5)
    rect(581,1184,440,9,'#626d75')
    rect(581,1184,n*440,9,gold)
    circ(581+n*440,1188,12,gold)
 }
 function gauge(t){
    const u=clamp((t-8.34)/1.65)
    const simT=dur(blind)-.081*(1-smooth(0,.54,u))
    let points
    panel(false,blind,simT,(cam,hull,f,at,a)=>{
      const pin=new T.Vector3(0,0,29).applyQuaternion(hull.quaternion).add(hull.position)
      const {x,y,z}=pin
      look(cam,a,[x+28.4-u*2.1,y,z+1.68-u*.83],[x,y,z-.72],38,0)
      points=pinPair(hull,cam)
    },{wind:0,focus:26,exposure:1.23,dof:.001})
    overline('PIN HEIGHTS',red)
    if(t>8.55){
       gradient(762,1350,1)
       const u=smooth(8.6,9.23,t)
       const [[l],[r]]=points
       const y0=830,y1=830+(points[1][1]-points[0][1])
       for(const [j,[x,y]] of points.entries()){
          circ(x,y,38,red,4);circ(x,y,8,paper)
          line(x,y+45,x,j?y1:y0,red,2,.82)
       }
       line(l,y0,l+(r-l)*u,y0+(y1-y0)*u,red,9)
       circ(l,y0,14,paper);circ(l+(r-l)*u,y0+(y1-y0)*u,14,paper)
       if(t>9.24){
          mono('VERTICAL GAP AT ENTRY',58,1052,36,paper)
          title(cm(blind),49,1242,189,red)
       }
    }
 }
 function paused(t){
    const u=(t-10)*.5
    panel(false,blind,dur(blind)+u*1.8,(cam,hull,f,at,a)=>{
        const end=new T.Vector3(0,6.56,29).applyQuaternion(hull.quaternion).add(hull.position)
        look(cam,a,[end.x+5.48-u*.42,11.45,end.z+1.67-u*.35],[end.x,6.5,end.z-.09],35,.023)
    },{focus:7.2,dof:.003,exposure:1.1,wind:0})
    overline('LATE TRIM',red)
    gradient(722,1350,1)
    smallBox(57,850,'MEASURED    '+cm(blind),red,32)
    title('THE LIMIT WAS',53,1087,130,paper)
    title('42 cm.',51,1252,178,gold)
 }
 function dual(t){
    const close=t>=16.84
    const dt=close?1.80*clamp((t-16.84)/2.27):-.11*(1-clamp((t-14.2)/1.25))
    for(let i=0;i<2;i++){
       const rec=pair[i],l=i*542,x=l+269,accent=paint[i],at=dur(rec)+dt
       const pos=supportAt(rec,at)
       const f=panel(false,rec,at,(cam,hull,f,at,a)=>{
          if(!close){
             const u=clamp((t-14.2)/2.64)
             const {x,y,z}=hull.position
             look(cam,a,[35-u*11,-115+u*17,z+22*u],[x-6,y,z+2],44,0)
          }else{
             const u=clamp((t-16.84)/3.16)
             const end=new T.Vector3(0,6.61,29).applyQuaternion(hull.quaternion).add(hull.position)
             look(cam,a,[end.x+5.5-u*1.55,10.84-u*.46,113.2-u*.32],[end.x,6.46,112.05-u*.26],39,.003)
          }
       },{focus:close?6.3:105,wind:close?0:.62,dof:close?.0024:.0031},[l,0,538,1350])
       gradient(408,0,.95,l,538);gradient(765,1350,.99,l,538)
       mono(labels[i],x,204,35,accent,'center',2.6)
       title(i?'91 m':'5 m',x,296,84,paper,'center')
       if(!close){
          const gap=dt>=0?rec.support.split:Math.abs(split(f))
          const dy=(i?-1:1)*gap*214
          const y=940
          rect(l+44,y-45,450,90,mint,.095)
          for(const k of [-1,1])line(l+44,y+45*k,l+494,y+45*k,'#69b5a4',2,.8)
          line(x-191,y-dy/2,x+191,y+dy/2,accent,8)
          for(const k of [-1,1]){circ(x+191*k,y+k*dy/2,23,navy);circ(x+191*k,y+k*dy/2,20,accent,7)}
          mono('PIN GAP',x,1098,34,paper,'center',2.5)
          title((100*gap).toFixed(1)+' cm',x,1233,126,dt<0?gold:accent,'center',466)
       }else{
          const done=dt>=1.7999
          const label=done?(i?'HELD':'MISSED'):pos[11]>.05?'LOADED':pos[11]>.004?'LOW LOAD':'NO LOAD'
          title(label,x,1077,111,done?accent:paper,'center',466)
          for(const j of [0,1]){
             const load=pos[10+j],y=1161+j*75,c=load>.05?mint:red
             mono('R'+(j+1),l+48,y,28,paper)
             rect(l+112,y-17,253,13,'#536573')
             rect(l+112,y-17,clamp(load/1.25)*253,13,c)
             mono(load.toFixed(2)+'×',l+491,y,29,c,'right',0)
          }
       }
    }
    rect(537,0,6,1350,navy)
    gradient(164,0,.76)
    mono(close?'RAIL 2    /    LOAD REPLAY':'SAME COURSE   /   42 cm LIMIT',540,92,33,close?gold:paper,'center',2)
 }
 const sorted=['#6c7586',red,gold,mint]
 const grid=document.createElement('canvas')
 grid.width=2048;grid.height=1024
 const g=grid.getContext('2d')
 for(let j=0;j<code.length;j++){
     g.fillStyle=sorted[code[j]]
     g.fillRect(j%128*16+1,Math.floor(j/128)*16+1,13,13)
 }
 function results(t){
    const u=clamp((t-20)/2.9)
    panel(false,watch,dur(watch)+1.8,widePad(.21+u*.32,128+u*9,3-14*u,0,46),{focus:135,dof:.0035,wind:0})
    rect(0,0,1080,1350,'#030d17',.85)
    overline('HARD WEATHER',mint)
    const n=code.length,tag=n=>n.toLocaleString('en-US')
    title(tag(n)+' FLIGHT PAIRS',51,257,121,paper)
    const amount=clamp((t-20)*1.94)
    const rows=Math.max(1,Math.round(64*smooth(0,1,amount)))
    ctx.save()
    ctx.globalAlpha=.23
    ctx.drawImage(grid,52,308,976,488)
    ctx.globalAlpha=1
    ctx.drawImage(grid,0,0,2048,rows*16,52,308,976,rows*488/64)
    ctx.restore()
    for(const [i,delta] of [loss,win].entries()){
       const x=i?1024:54,align=i?'right':'left',count=both+delta
       mono(labels[i],x,916,37,paper,align,2)
       title((100*count/n).toFixed(2)+'%',x,1069,140,i?mint:paper,align,463)
       mono(tag(count)+' HOLDS',x,1134,32,i?mint:paper,align,1)
    }
    line(55,1183,1025,1183,'#8696a0',2,.77)
    circ(78,1248,11,gold);mono(tag(win)+' GAINED',107,1261,37,gold)
    circ(736,1248,11,red);mono(tag(loss)+' LOST',770,1261,37,red)
 }
 return input=>{
    if(input==='cover'||input==='clean'||Number(input)<2.04){
       const t=Number(input)||.40
       if(t<1.08)billboard(t,true)
       else panel(true,watch,4.14+t,(cam,_,f,tm,a)=>{
           const u=clamp(t-1.08)
           look(cam,a,[218+13*u,-143+56*u,272-14*u],[45,0,229],43-u*2.4,.023*u-.017)
       },{focus:209,dof:.01})
       if(input!=='clean'){overline('FLIGHT SIM');headline('MY ROBOT DUCK',"ISN’T HERE YET.",gold,147)}
       return
    }
    const t=input==='pad'?3:Number(input)
    if(t<4.12)return overhead(t)
    if(t<6.4)return pilot(t,false)
    if(t<8.34)return target(t)
    if(t<10)return gauge(t)
    if(t<12)return paused(t)
    if(t<14.2)return pilot(t,true)
    if(t<20)return dual(t)
    if(t<22.94)return results(t)
    panel(true,watch,12.83+(t-22.94)*.5,(cam,_,f,tm,a)=>{
       const q=clamp((t-22.94)*1.4)
       look(cam,a,[301-44*q,-54-27*q,256+24*q],[30,0,207],41+1.4*q,.022*q)
    },{focus:217,exposure:1.15,dof:.009})
    overline('SIMULATION')
    headline('WHERE’S','MY DUCK?',gold,182)
 }
}
