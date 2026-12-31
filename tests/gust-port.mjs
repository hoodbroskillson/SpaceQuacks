// Compare every included paired wind condition, including interventions on
// the memory rule with weights held fixed. Each call integrates from reset.
import fs from 'node:fs'
import assert from 'node:assert/strict'
import {Worker,isMainThread,parentPort,workerData} from 'node:worker_threads'
import {makeStormPort} from '../web/storm-port.js'
import {cradle} from '../web/cradle-physics.js'
import {readGust,compareScore,windCodes,reflexReading} from '../web/level-bank.js'
import {createHash} from 'node:crypto'
const read=p=>fs.readFileSync(p)
const json=p=>JSON.parse(read(p))
const isReflex=process.argv.includes('--reflex')||!!workerData?.reflex
const type=isReflex?'reflex':'gust',N=isReflex?8192:4096
const dir='Evidence/Storm/Cradle/'+(isReflex?'Reflex':'Gust')+'/'
const ref=json(dir+'bank.json'),paper=json(dir+'result.json')
const {arms,settings,comparisons}=ref
if(isMainThread){
 const all=process.argv.includes('--all')
 const n=all?N:24,threads=Math.min(8,Math.max(1,Number(process.env.BANK_WORKERS||4)))
 const raw=read('.staging/'+type+'-bank.bin')
 assert.equal(createHash('sha256').update(raw).digest('hex'),ref.scenarios)
 const blob=raw.toString('base64')
 const invalid=(data,id=142,weather='normal',a='Level',b='Mixed')=>assert.throws(()=>readGust(data,id,arms,weather,a,b))
 invalid(blob,N+1);invalid(blob,0);invalid(blob.slice(0,-4));invalid(blob,1,'mist');invalid(blob,1,'normal','none');invalid(blob,32,'normal','Level','Level')
 const flags={}
 for(const setting of settings){
   const report=paper.groups[setting]
   flags[setting]={}
   for(const [right,left] of comparisons){
      const key=right+'-'+left
      const codes=windCodes(ref,setting,left,right)
      const groups=[0,0,0,0]
      for(let id=1;id<=N;id++){
          const p=readGust(blob,id,arms,setting,left,right)
          const code=p.scores[left].held+2*p.scores[right].held
          assert.equal(codes[id-1],code)
          groups[code]++
      }
      assert.equal(report.pairs[key].gain,groups[2]);assert.equal(report.pairs[key].loss,groups[1])
      assert.equal(report.pilots[left].held,groups[1]+groups[3]);assert.equal(report.pilots[right].held,groups[2]+groups[3])
      flags[setting][key]=groups
   }
 }
 const jobs=Array.from({length:threads},(_,worker)=>new Promise((resolve,reject)=>{
    const w=new Worker(new URL(import.meta.url),{workerData:{worker,n,threads,reflex:isReflex}})
    let final
    w.on('message',v=>{if(v.done)final=v;else if(worker===0)console.log('Wind checks',Math.min(n,v.step*threads),'of',n,'x '+(2*arms.length)+' approaches')})
    w.on('error',reject)
    w.on('exit',code=>{if(!final||code)reject(Error('Flight worker exited early'));else resolve(final)})
 }))
 const partial=await Promise.all(jobs)
 const report={starts:n,approaches:arms.length*2*n,trajectoryFrames:partial.reduce((a,x)=>a+x.frames,0),
    reference:ref.scenarios,maxMetricError:Math.max(...partial.map(t=>t.error)),outcomes:flags}
 if(all)fs.writeFileSync(dir+'wasm.json',JSON.stringify(report,null,2)+'\n')
 console.log(report.approaches,'wind replays matched. Worst error',report.maxMetricError)
}else{
 const {worker,n,threads}=workerData
 const sim=await makeStormPort(read('node_modules/@mujoco/mujoco/mujoco.wasm'),read('web/storm.wasm'),String(read('sim/cockpit.xml')))
 const bench=cradle(sim.physics,String(read('research/cradle.xml')))
 const {genes}=json('.staging/stories.json'),cfg=json('.staging/'+type+'-fleet.json')
 const db=read('.staging/'+type+'-bank.bin').toString('base64')
 let error=0,frames=0,step=0
 for(let idx=worker;idx<n;idx+=threads){
    const id=n===N?idx+1:Math.round(idx*(N-1)/(n-1))+1
    let initial
    for(const weather of settings){
       const d=readGust(db,id,arms,weather,'Level','Mixed',true)
       if(initial){
          assert.deepEqual(initial.c,d.c)
          assert.deepEqual(initial.switches,d.switches)
          assert.deepEqual(initial.packet,d.packet)
          assert.ok(initial.wind.every((v,i)=>v-2*initial.c[8+(i%2)]*(i%2?.76:.7)===d.wind[i]))
       }else initial=d
       const branches={}
       for(const key of arms){
          const q=cfg[key]
          const r=sim.fly({...d,genes},q.policy,1,q.trim)
          r.name=key;r.bench=bench.fly(r,0)
          r.bench.check=sim.inspect(r,r.bench.hand)
          if(isReflex){
             if(key==='Reflex'){
                r.reflex=reflexReading(r,q.policy)
                const target=branches[r.reflex.allowed?ref.source:'Level']
                assert.deepEqual(r.samples,target.samples)
                assert.deepEqual(r.stats,target.stats)
                assert.deepEqual(r.bench.support,target.bench.support)
                if(!step){
                   const altered={...d,decision:{...d.decision,allowed:!d.decision.allowed}}
                   assert.throws(()=>compareScore(altered,r))
                   for(const bad of [-1,11]){
                      const params=q.policy.slice();params[2]=bad
                      assert.throws(()=>sim.fly({...d,genes},params,1,q.trim))
                   }
                }
             }else branches[key]=r
          }
          error=Math.max(error,compareScore(d,r));frames+=r.n
          assert.equal(r.stats[21],0);assert.equal(r.stats[22],0)
          if(!step&&q.policy[0]>=7){
             assert.throws(()=>sim.fly({...d,genes},q.policy,1))
             const fake={...d,scores:{...d.scores,[key]:{...d.scores[key],held:1-d.scores[key].held}}}
             assert.throws(()=>compareScore(fake,r))
          }
       }
    }
    if(++step%64===0)parentPort.postMessage({step})
 }
 parentPort.postMessage({done:true,error,frames})
}
