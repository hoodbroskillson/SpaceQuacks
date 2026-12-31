// Fixed-size records. A single base64 slice is enough for one approach.
// Local-only pilots do not need mast values. Do keep the diagnostic stamp.
export const metricKeys='held railOnly sweepStatus reached pinOffset pinSpeed split tilt dwell contact handoffS trigger'.split(' ')
function decode(blob,id,count,stride,mark){
 if(!Number.isInteger(id)||id<1||id>count||blob.length!==count*stride)throw Error('Unknown flight')
 let raw
 if(typeof blob==='string'){
    const block=blob.slice((id-1)*stride,id*stride)
    if(Uint8Array.fromBase64)raw=Uint8Array.fromBase64(block)
    else{
      const text=atob(block)
      raw=new Uint8Array(text.length)
      for(let k=0;k<text.length;k++)raw[k]=text.charCodeAt(k)
    }
 }else raw=blob.row(id)
 const u=new Uint16Array(raw.buffer),f=new Float64Array(raw.buffer)
 if(u[2228]!==id||u[2229]!==2||u[2230]!==mark)throw Error('Flight log damaged')
 const switches=new Int32Array(1050)
 for(let i=2216;i<2224;i++)switches[u[i]>>3]=u[i]&7
 const packet=new Float64Array(270*18)
 for(let k=0;k<270;k++)packet[k*18]=-1000
 packet.set(new Int16Array(raw.buffer,4448,4))
 return {f,row:{id,c:f.subarray(0,14),wind:f.subarray(14,554),switches,kind:2,packet,scores:{},
    name:'book',book:true,left:'LateTrim',right:'Level',flipped:false,title:'Flight log',subtitle:'Same weather. Two local pilots.'}}
}
function metrics(f,index){return Object.fromEntries(metricKeys.map((v,j)=>[v,f[558+12*index+j]]))}
export function readFlight(blob,id){
 const {f,row}=decode(blob,id,8192,6208,0)
 for(const [i,key] of [row.left,row.right].entries())row.scores[key]=metrics(f,i)
 return row
}
export function readGust(blob,id,arms,weather,left,right,complete=false){
 const reflex=arms.length===6
 if(!['normal','reversal'].includes(weather)||(!reflex&&arms.length!==8)||new Set(arms).size!==arms.length||
    left===right||!arms.includes(left)||!arms.includes(right))throw Error('Unknown comparison')
 const {f,row}=reflex?decode(blob,id,8192,7552,3):decode(blob,id,4096,8000,2)
 const flip=weather==='reversal'
 if(flip){
    for(let i=0;i<270;i++){
        row.wind[2*i]-=2*row.c[8]*.70
        row.wind[2*i+1]-=2*row.c[9]*.76
    }
 }
 for(const arm of complete?arms:[left,right])row.scores[arm]=metrics(f,arms.length*(+flip)+arms.indexOf(arm))
 if(reflex){
    const t=702+3*(+flip)
    row.decision={x:f[t],y:f[t+1],allowed:!!f[t+2],ready:!!(new Uint16Array(f.buffer)[2231]&(1<<+flip))}
 }
 const title=reflex?(flip?'Reflex · reversal':'Reflex · normal'):(flip?'Wind reversal':'Normal wind')
 return {...row,left,right,weather,name:(reflex?'reflex-':'local-')+weather,title}
}
export function windCodes(info,weather,left,right){
 const masks=Uint8Array.from(atob(info.masks[weather]),c=>c.charCodeAt(0))
 const i=info.arms.indexOf(left),j=info.arms.indexOf(right)
 if(masks.length!==info.count||![4096,8192].includes(info.count)||i===j||i<0||j<0)throw Error('Missing results')
 return masks.map(x=>((x>>i)&1)+2*((x>>j)&1))
}
export function compareScore(entry,r){
 const want=entry.scores[r.name]
 if(!want)throw Error('Flight log pilot mismatch')
 const {support:s,check}=r.bench
 const row=[+(s.held&&check.status===0),s.held,check.status,s.reached,s.offset,s.speed,s.split,s.tilt,s.dwell,s.collision,s.time,r.stats[20]]
 let high=0
 for(const [i,key] of metricKeys.entries()){
    const err=Math.abs(want[key]-row[i])
    if(!Number.isFinite(err)||err>1e-6)throw Error('Flight log mismatch at #'+entry.id+' '+r.name+' '+key)
    high=Math.max(high,err)
 }
 if(r.name==='Reflex'){
    const v=entry.decision,o=r.reflex
    if(!v||!o||o.allowed!==v.allowed||o.ready!==v.ready)throw Error('Reflex decision changed')
    const delta=Math.max(Math.abs(v.x-o.x),Math.abs(v.y-o.y))
    if(!(delta<1e-8))throw Error('Reflex observation mismatch')
    high=Math.max(high,delta)
 }
 return high
}
// Recompute the gate from only the completed, recorded local measurements.
// One sample follows each action, including the first one at the trigger.
export function reflexReading(r,cfg){
 const start=r.stats[20]
 let x=0,y=0,k=1
 for(;k<=6&&start+k<r.n-1;k++){
    const f=r.rows[start+k]
    const a=1/k
    x=x*(1-a)+(f[44]-f[48])*a
    y=y*(1-a)+(f[45]-f[49])*a
 }
 const ready=k===7
 const allowed=ready&&Math.abs(y)<=cfg[2]&&x*x+y*y>=cfg[3]*cfg[3]
 return {x,y,allowed,ready,at:(start+6)/50}
}
