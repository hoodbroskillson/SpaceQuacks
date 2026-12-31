// Kinematic veto and hinge animation in the packaged WASM port.
import {readFileSync as read,writeFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import {makeStormPort} from '../web/storm-port.js'
import {opening} from '../web/arm-motion.js'
import {packets} from '../web/storm-courses.js'
import {intercept} from '../web/cradle-physics.js'
const sim=await makeStormPort(read('node_modules/@mujoco/mujoco/mujoco.wasm'),read('web/storm.wasm'),String(read('sim/cockpit.xml')))
const {cases,rules}=JSON.parse(read('.staging/sweep-test.json'))
const {genes,model}=JSON.parse(read('.staging/stories.json'))
const data={examples:cases.length,flights:0,clear:0,intersections:0,missed:0,hingeFrames:0,maxDifference:0}
for(const {story:d,checks} of cases)for(const flip of [0,1]){
 const p=packets(d,model,Boolean(flip),0)
 for(const [key,target] of Object.entries(checks[flip])){
    const rule=rules[key]
    const f=sim.fly({...d,packet:p,genes},rule,rule[1])
    const hand=intercept(f.rows)
    const row=sim.inspect(f,hand)
    for(const k of ['status','vehicle','obstacle','intervals','depth'])assert.equal(row[k],target.result[k],key+' '+d.id+' '+k)
    for(const [k,v] of Object.entries(row))data.maxDifference=Math.max(data.maxDifference,Math.abs(v-target.result[k]))
    if(target.verdict!==undefined)assert.equal(f.stats[0],target.verdict)
    data.flights++
    if(row.status===0){data.clear++;assert.ok(row.lowerBound>0)}
    if(row.status===1){data.intersections++;assert.ok(row.gap<=0)}
    if(row.status===3){data.missed++;assert.equal(hand,null)}
    for(const f0 of f.rows){
       if(hand&&f0[0]>hand[0])break
       const u=opening(f0)
       assert.ok(Number.isFinite(u)&&u>=0&&u<=1)
       data.hingeFrames++
    }
    if(hand)assert.ok(opening(hand)<1e-20)
 }
}
assert.ok(data.maxDifference<1e-8&&data.clear&&data.intersections&&data.missed)
assert.throws(()=>sim.inspect({n:1052},null))
assert.throws(()=>sim.inspect({n:4,samples:[]},null))
assert.throws(()=>sim.inspect({n:2,samples:new Float64Array(118)},[Infinity]))
console.log(data)
writeFileSync('Evidence/Storm/Cradle/Approach/wasm.json',JSON.stringify(data,null,2)+'\n')
