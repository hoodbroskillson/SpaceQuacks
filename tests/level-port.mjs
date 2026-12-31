// Every held-out local pair is reconstructed with the same WASM flight,
// MuJoCo rail model, byte decoder and verdict check used by Storm.html.
import fs from 'node:fs'
import assert from 'node:assert/strict'
import {Worker,isMainThread,parentPort,workerData} from 'node:worker_threads'
import {makeStormPort} from '../web/storm-port.js'
import {cradle} from '../web/cradle-physics.js'
import {readFlight,compareScore} from '../web/level-bank.js'
import {createHash} from 'node:crypto'
const read=p=>fs.readFileSync(p)
const json=p=>JSON.parse(read(p))
const dir='Evidence/Storm/Cradle/Level/'
if(isMainThread){
 const all=process.argv.includes('--all')
 const n=all?8192:64,threads=Math.min(8,Math.max(1,Number(process.env.BANK_WORKERS||4)))
 const raw=read('.staging/flight-bank.bin'),ref=json(dir+'bank.json')
 assert.equal(createHash('sha256').update(raw).digest('hex'),ref.scenarios)
 const blob=raw.toString('base64')
 assert.throws(()=>readFlight(blob,8193));assert.throws(()=>readFlight(blob,0));assert.throws(()=>readFlight(blob,1.5))
 assert.throws(()=>readFlight(blob.slice(0,-4),1))
 const jobs=Array.from({length:threads},(_,worker)=>new Promise((resolve,reject)=>{
    const w=new Worker(new URL(import.meta.url),{workerData:{worker,n,threads}})
    let final
    w.on('message',v=>{if(v.done)final=v;else if(worker===0)console.log('Browser core matched',v.step*threads,'of',n,'pairs')})
    w.on('error',reject)
    w.on('exit',code=>{if(!final||code)reject(Error('Flight worker exited early'));else resolve(final)})
 }))
 const partial=await Promise.all(jobs)
 const report={count:n,approaches:2*n,trajectoryFrames:partial.reduce((a,x)=>a+x.frames,0),reference:ref.scenarios,
    maxMetricError:Math.max(...partial.map(t=>t.error)),outcomes:ref.sums.map((_,i)=>partial.reduce((a,x)=>a+x.count[i],0))}
 if(all){
   assert.deepEqual(report.outcomes,ref.sums)
   fs.writeFileSync(dir+'wasm.json',JSON.stringify(report,null,2)+'\n')
 }
 console.log(report)
}else{
 const {worker,n,threads}=workerData
 const sim=await makeStormPort(read('node_modules/@mujoco/mujoco/mujoco.wasm'),read('web/storm.wasm'),String(read('sim/cockpit.xml')))
 const bench=cradle(sim.physics,String(read('research/cradle.xml')))
 const {genes}=json('.staging/stories.json'),cfg=json('.staging/level-fleet.json')
 const db=read('.staging/flight-bank.bin').toString('base64')
 const codes=Buffer.from(json(dir+'bank.json').outcomes,'base64')
 const count=[0,0,0,0]
 let error=0,frames=0,step=0
 for(let idx=worker;idx<n;idx+=threads){
    const id=n===8192?idx+1:Math.round(idx*8191/(n-1))+1
    const d=readFlight(db,id)
    let code=0
    for(const [j,key] of ['LateTrim','Level'].entries()){
       const q=cfg[key]
       const r=sim.fly({...d,genes},q.policy,1,q.trim)
       r.name=key;r.bench=bench.fly(r,0)
       r.bench.check=sim.inspect(r,r.bench.hand)
       error=Math.max(error,compareScore(d,r))
       code+=(1<<j)*+(r.bench.support.held&&r.bench.check.status===0)
       frames+=r.n
       if(!step){
          const broken={...d,scores:{...d.scores,[key]:{...d.scores[key],split:99}}}
          assert.throws(()=>compareScore(broken,r))
          assert.throws(()=>sim.fly({...d,genes},q.policy,1,[...q.trim.slice(0,14),2]))
       }
    }
    assert.equal(code,codes[id-1]);count[code]++
    if(++step%128===0)parentPort.postMessage({step})
 }
 parentPort.postMessage({done:true,count,error,frames})
}
