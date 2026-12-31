import {readFileSync as read,writeFileSync} from 'node:fs'
import {makeStormPort,forecast,ROW,OBS,T} from '../web/storm-port.js'
const engine=await makeStormPort(read('node_modules/@mujoco/mujoco/mujoco.wasm'),read('web/storm.wasm'),String(read('sim/cockpit.xml')))
const data=read('.staging/port.f64')
const xs=new Float64Array(data.buffer,data.byteOffset,data.length/8)
let at=0,count=0,frames=0,max=0,verdictMismatch=0,packetChecks=0,forecastMax=0,metadataChecks=0
const next=n=>{const y=xs.subarray(at,at+n);at+=n;return y}
function compare(a,b){
 if(a.length!==b.length)throw Error('Wrong length')
 let e=0
 for(let i=0;i<a.length;i++)e=Math.max(e,Math.abs(a[i]-b[i]))
 return e
}
while(at<xs.length){
 const [n,kind,sub]=next(3),z={genes:next(26),c:next(14),switches:next(1050),wind:next(2*T),packet:next(18*T),kind,sub}
 const cfg=next(26),stats=next(OBS),rows=next(n*ROW)
 const out=engine.fly(z,cfg)
 const error=Math.max(compare(out.samples,rows),compare(out.stats,stats))
 if(out.stats[0]!==stats[0]||out.stats[7]!==stats[7])verdictMismatch++
 if(!(error<1e-8))throw Error('Mismatch '+JSON.stringify({count,n,sub,kind,error}))
 max=Math.max(max,error);frames+=n;count++
}
const {model,preds,grid}=JSON.parse(read('.staging/sensor-qa.json'))
for(const {probes,ages,health,available,expected} of preds){
 for(const which of ['C','D','shift']){
  const arr=forecast(probes,ages,health,available,model,0,which)
  forecastMax=Math.max(forecastMax,compare(arr,expected[which]));packetChecks++
 }
}
// Every valid and invalid health/age/mask tuple over an extended finite grid.
for(let health=0;health<=4;health++)for(let age=-2;age<=92;age++)for(let mask=0;mask<8;mask++)for(let domain=0;domain<=1;domain++){
 const ok=health>0&&health<4&&age>=1&&age<=12
 const group=!ok?0:health>=3&&age<=6?1:health>=2&&age<=10?2:3
 const expected=domain===0&&group>0&&!!(mask&(1<<(group-1)))
 if(engine.permit([-age,-1,0,health],mask,domain)!==expected)throw Error('Authorization mismatch')
 metadataChecks++
}
if(at!==xs.length||!count||verdictMismatch||!(forecastMax<1e-12))throw Error('Incomplete validation '+JSON.stringify({at,count,verdictMismatch,forecastMax}))
const {mapCourse,packets,vectors}=await import('../web/storm-courses.js')
const info=JSON.parse(read('.staging/stories.json'))
let gridChecks=0,curatedChecks=0,gridMax=0,curatedMax=0,watchChecks=0
const policy=[4,0,0,0,...info.pilots.C.slice(4)]
for(let i=0;i<info.grid.length;i++){
 const cells=info.timing.cells.filter(v=>2*v.phase+v.level===i)
 if(cells.length!==42)throw Error('Bad grid')
 for(const [j,v] of cells.entries()){
    const scenario={...mapCourse(info.grid[i],v),genes:info.genes}
    const result=engine.fly(scenario,policy)
    if(j===0)gridMax=Math.max(gridMax,compare(engine.fly(scenario,info.pilots.A).stats,grid[i][0]))
    gridMax=Math.max(gridMax,compare(result.stats,grid[i][j+1]))
    if(!(gridMax<1e-8))throw Error('Browser timing mismatch '+JSON.stringify({i,j,gridMax,v}))
    gridChecks++
 }
}
for(const d of info.deck)for(const flip of [true,false])for(const [name,cfg] of Object.entries(info.pilots)){
 const q=packets(d,model,flip,0,name)
 const r=engine.fly({...d,genes:info.genes,packet:q},cfg)
 const diff=compare(r.stats,d.expected[flip?'inv':'ok'][name])
 if(!(diff<1e-8))throw Error('Browser flight mismatch '+JSON.stringify({name,flip,d:d.id,diff}))
 if(name==='Watch'){
    const v=vectors(r,q,20)
    if(r.stats[21]&&(!(v.count>=14&&v.cos>=.5)||r.stats[23]<20))throw Error('Watch reading mismatch')
    if(!r.stats[21]){
      const ref=engine.fly({...d,genes:info.genes,packet:q},info.pilots.A)
      if(compare(r.samples,ref.samples)!==0)throw Error('Watch fallback mismatch')
    }
    watchChecks++
 }
 curatedMax=Math.max(curatedMax,diff);curatedChecks++
}
if(gridChecks!==252||curatedChecks!==252||watchChecks!==36)throw Error('Incomplete app coverage')
const q={gridChecks,gridMax,curatedChecks,curatedMax,watchChecks,count,frames,values:frames*ROW+count*OBS,max,verdictMismatch,packetChecks,forecastMax,metadataChecks}
writeFileSync('Evidence/Storm/wasm-check.json',JSON.stringify(q,null,2)+'\n');console.log(q)
