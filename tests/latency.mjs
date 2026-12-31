// Asynchronous timing diagnostic. A worker receives the available prefix only.
// The 20 ms release budget is charged once. Late answers are discarded.
// This measures a local CPU and message channel with no physical sensors.
import {Worker,parentPort,workerData,isMainThread} from 'node:worker_threads'
import {readFileSync as read,writeFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import {makeStormPort,T,WIDTH,forecast,forecastTick} from '../web/storm-port.js'

if(!isMainThread){
 const {model}=workerData
 let predict
 const ages=new Int32Array(T),good=new Uint8Array(T),probes=new Float64Array(980)
 parentPort.on('message',({key,health,method,k,age,available,start,samples})=>{
   if(key==='open'){
      probes.fill(NaN)
      predict=forecastTick(probes,ages,health,good,model,0,method)
      parentPort.postMessage('ready');return
   }
   probes.set(samples,start)
   ages[k]=age;good[k]=available
   const packet=new Float64Array(WIDTH)
   const t=process.hrtime.bigint()
   predict(k,packet)
   const ns=Number(process.hrtime.bigint()-t)
   parentPort.postMessage({packet,ns})
 })
}else{
 const info=JSON.parse(read('.staging/stories.json'))
 const deck=JSON.parse(read('.staging/deadline-cases.json'))
 const env=await makeStormPort(read('node_modules/@mujoco/mujoco/mujoco.wasm'),read('web/storm.wasm'),String(read('sim/cockpit.xml')))
 const local=deck.map(x=>x.results.A[0])
 const worker=new Worker(new URL(import.meta.url),{workerData:{model:info.model}})
 const quant=arr=>{
    const x=arr.toSorted((a,b)=>a-b),at=p=>x[Math.ceil(p*x.length)-1]/1e3
    return {p50:at(.5),p95:at(.95),p99:at(.99),p999:at(.999),max:at(1)}
 }
 const measure=async method=>{
    const cpu=[],total=[],lost=[],rows=[]
    const clock=new Float64Array(2*deck.length*T)
    let n=0,dropped=0
    for(const d of deck){
       await new Promise(r=>{worker.once('message',r);worker.postMessage({key:'open',health:d.health,method})})
       const full=forecast(d.probes,d.ages,d.health,d.available,info.model,0,method)
       const original=new Float64Array(T*WIDTH),charged=new Float64Array(T*WIDTH),overrun=new Float64Array(T*WIDTH)
       let start=0
       await new Promise((resolve,reject)=>{
          let k=0,tick
          function send(){
             const age=d.ages[k],finish=(151+k-age)*2
             assert.ok(finish>=start)
             const samples=d.probes.slice(start,finish)
             tick=process.hrtime.bigint()
             worker.postMessage({k,age,available:d.available[k],samples,start})
             start=finish
          }
          function receive({packet,ns}){
            const duration=Number(process.hrtime.bigint()-tick)
            try{
              const j=k*WIDTH
              clock[2*n]=ns;clock[2*n+1]=duration;n++
              assert.ok(packet.every(Number.isFinite))
              original.set(packet,j)
              if(packet[0]>=-90){
                 total.push(duration);cpu.push(ns)
                 if(duration>20000000){lost.push([d.id,k,duration]);packet.fill(0);packet[0]=-1000}
              }
              charged.set(packet,j)
              // Deliberate missed releases, kept separate from measured deadlines.
              if(k%5===0 && packet[0]>=-90){packet.fill(0);packet[0]=-1000;dropped++}
              overrun.set(packet,j)
              if(++k<T)send()
              else {worker.off('message',receive);resolve()}
            }catch(e){reject(e)}
          }
          worker.on('message',receive);send()
       })
       assert.deepEqual(full,original)
       const flights={}
       for(const name of method==='D'?['D']:['C','F']){
          const fly=packet=>env.fly({...d,genes:info.genes,packet},info.pilots[name]).stats
          const uncharged=fly(original),paid=fly(charged),stress=fly(overrun)
          assert.ok(uncharged.every((v,j)=>Math.abs(v-d.results[name][j])<1e-8))
          if(overrun[0]===-1000&&name==='F'){
             const baseline=env.fly({...d,genes:info.genes,packet:overrun},info.pilots.A).stats
             assert.deepEqual(stress,baseline)
             // Column 37 reports the group on the new release schedule.
             assert.equal(stress[37],0)
             assert.ok(stress.every((v,j)=>j===37||Math.abs(v-d.results.A[j])<1e-8))
          }
          flights[name]={idealClock:uncharged[0],charged:paid[0],stress:stress[0]}
       }
       rows.push(flights)
    }
    const summary={}
    for(const key of Object.keys(rows[0])){
       summary[key]={}
       for(const mode of ['idealClock','charged','stress']){
          const m=rows.map(v=>v[key][mode])
          summary[key][mode]={arrivals:m.reduce((a,x)=>a+x,0),rescues:m.filter((v,i)=>v>local[i]).length,
             spoils:m.filter((v,i)=>v<local[i]).length,changed:m.filter((v,i)=>v!==rows[i][key].idealClock).length}
       }
    }
    return {attempts:n,valid:total.length,misses:lost,stressDiscards:dropped,computeMicroseconds:quant(cpu),
        roundTripMicroseconds:quant(total),summary}
 }
 try{
   const report={scope:'First 512 recorded hard approaches. Node worker, 20 ms release slot. Inputs already averaged across probes. Excludes acquisition, physics, rendering and startup. Host timings vary. Stress discards eligible ticks 0,5,10,... in addition to actual misses.',
       version:process.version,n:local.length,local:local.reduce((a,x)=>a+x,0)}
   assert.equal(local.length,512)
   for(const method of ['C','D']){
     report[method]=await measure(method);console.log(method,report[method])
   }
   writeFileSync(process.argv.includes('--record')?'Evidence/Storm/clock.json':'.staging/clock.json',JSON.stringify(report,null,2)+'\n')
 }finally{await worker.terminate()}
}
