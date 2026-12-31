// One isolated CPU worker per training job. Courses and held-out evaluations
// use distinct deterministic seed ranges, separate from the research panels.
import {cradle,railVerdict} from './cradle-physics.js'
import {makeStormPort} from './storm-port.js'
import {practice,packets,random} from './storm-courses.js'

function loss(s){
 const u=[s[3]/1.3,s[4]/1.8,Math.abs(s[5])/3.2,s[6]/(.07*57.29578),s[14]/.13]
 const peak=Math.max(...u)
 return .85*(1-s[0])+.63*Math.log1p(peak**3)+.64*Math.log1p(u.reduce((v,x)=>v+x*x,0))+
   .34*Math.log1p(Math.max(0,peak-1)*9)+.05*Math.log1p(Math.max(0,s[28])**2)+
   .002*s[13]+.003*s[18]+2*s[16]+3*s[17]
}
function railLoss(s,d){
 const u=[d.offset/1.3,d.speed/1.8,d.vertical/3.2,d.split/.42,d.tilt/.07,d.spin/.13,d.swing/1.85]
 return 1.8*(1-d.held)+.7*(1-d.entry)+.65*(1-d.retained)+1.25*d.collision+
   .55*Math.log1p(u.reduce((a,x)=>a+x*x,0))+.36*Math.log1p(Math.max(...u)**3)+.34*(1-d.paired)+
   .4*Math.max(0,.5-d.dwell)+.015*Math.max(d.peakPort,d.peakStar)+.0008*s[13]+.001*s[18]+
   3*(1-d.simulated)+10*(1-d.reached)+8*s[16]+6*s[17]
}
async function train({binary,core,xml,genes,model,start,seed,rig,trim,railXML}){
 const offset=trim?26:rig?4:16,dimension=trim?14:rig?12:10
 const env=await makeStormPort(binary,core,xml)
 const bench=rig?cradle(env.physics,railXML):null
 const u=random(seed),scale=trim?[.2,.24,.24,.29,.27,.25,.21,.22,.26,.23,.22,.23,.22,.20]:rig?[.12,.18,.23,.07,.09,.12,.09,.17,.23,.23,.25,1.35]:[.024,.023,.025,.025,.026,.027,.028,.017,.027,.018]
 const gauss=()=>Math.sqrt(-2*Math.log(1-u()))*Math.cos(u()*2*Math.PI)
 const cfg=start.slice(0,16).concat(Array(trim?24:10).fill(0)),initial=cfg.slice()
 const panel=(n,id)=>Array.from({length:n},(_,k)=>{
    const row=practice(id+k)
    return {...row,genes,packet:packets(row,model)}
 })
 function test(c,courses){
    if(rig){
       let score=0;const verdicts=[]
       const catches=courses.map(w=>{
          const flight=trim?env.fly(w,c.slice(0,26),1,[...c.slice(26),0]):env.fly(w,c,1)
          const result=bench.fly(flight,0),d=result.support
          const blocked=trim&&[1,2].includes(env.inspect(flight,result.hand).status)
          score+=railLoss(flight.stats,d)+(blocked?3:0)
          verdicts.push(blocked?'MISS':railVerdict(d,flight.stats))
          return blocked?0:d.held
       })
       return {verdicts,loss:score/courses.length,wins:catches.reduce((a,x)=>a+x,0),catches}
    }
    const result=courses.map(w=>env.fly(w,c).stats)
    const catches=result.map(s=>s[0])
    return {loss:result.reduce((a,s)=>a+loss(s),0)/courses.length,
        wins:catches.reduce((a,v)=>a+v,0),catches}
 }
 const base=1000000+seed*512
 const history=[]
 for(let i=0;i<8;i++){
   const conditions=panel(4,base+4*i),candidates=[]
   const step=1-.09*i
   for(let j=0;j<4;j++){
     const delta=scale.map(x=>step*gauss()*x)
     for(const sign of [-1,1]){
       const v=cfg.slice()
       for(let k=0;k<dimension;k++)v[k+offset]+=sign*delta[k]
       candidates.push({v,...test(v,conditions)})
     }
   }
   candidates.sort((a,b)=>a.loss-b.loss)
   for(let k=offset;k<offset+dimension;k++)cfg[k]=.65*candidates[0].v[k]+.25*candidates[1].v[k]+.1*candidates[2].v[k]
   const row={gen:i+1,n:(i+1)*32,catches:candidates.reduce((a,c)=>a+c.wins,0),best:candidates[0].loss,weights:cfg.slice(offset,offset+dimension)}
   history.push(row)
   self.postMessage({progress:row})
 }
 const reserve=panel(24,base+256)
 const local=test(rig?initial:[1,...cfg.slice(1,16),...Array(10).fill(0)],reserve)
 const trained=test(cfg,reserve)
 const rescue=trained.catches.filter((x,i)=>x>local.catches[i]).length
 const spoil=trained.catches.filter((x,i)=>x<local.catches[i]).length
 self.postMessage({done:{seed,objective:trim?'trim':rig?'rail':'arrival',firstCase:base,firstTest:base+256,history,cfg,local,trained,rescue,spoil}})
}
self.onmessage=e=>train(e.data).catch(error=>self.postMessage({error:String(error.message||error)}))
