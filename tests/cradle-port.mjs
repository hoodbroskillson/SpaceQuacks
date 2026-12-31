// Validate the actual offline engine and connector on previously sealed cases.
import {readFileSync as read,writeFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import {makeStormPort}from '../web/storm-port.js'
import {packets} from '../web/storm-courses.js'
import {cradle,labels,poseLabels} from '../web/cradle-physics.js'
const sim=await makeStormPort(read('node_modules/@mujoco/mujoco/mujoco.wasm'),read('web/storm.wasm'),String(read('sim/cockpit.xml')))
const bench=cradle(sim.physics,String(read('research/cradle.xml')))
const info=JSON.parse(read('.staging/stories.json')),test=JSON.parse(read('.staging/cradle-proof.json'))
assert.deepEqual(info.genes,test.genes)
assert.deepEqual(test.fields,labels)
assert.deepEqual(test.track,poseLabels)
const stats={flights:0,settings:0,frames:0,values:0,holds:0,collisions:0,notSimulated:0,abstentions:0,delta:{}}
let tag=''
function check(kind,got,want){
 assert.equal(got.length,want.length)
 let high=stats.delta[kind]||0
 for(let i=0;i<got.length;i++){
    const err=Math.abs(got[i]-want[i])
    if(!Number.isFinite(err))throw Error('Bad number '+tag)
    if(err>high)high=err
 }
 stats.delta[kind]=high
 stats.values+=got.length
}
for(const {course:d,expected} of test.courses){
 for(const flag of [0,1]){
    const packet=packets(d,info.model,!!flag,0),ref=expected[flag]
    for(const [i,k] of Object.keys(test.pilots).entries()){
        const cfg=test.pilots[k]
        const early=k.startsWith('Rig')
        const profile=cfg.slice()
        if(early)assert.equal(profile[1],1)
        const r=sim.fly({...d,genes:info.genes,packet},profile,+early)
        tag=[d.name,d.id,flag,k].join(' ')
        check('approach',r.stats,ref.stats[i])
        if(!r.stats[21])stats.abstentions++
        stats.flights++
        for(let j=0;j<5;j++){
           const {hand,support,poses}=bench.fly(r,j)
           const target=ref.score[i][j]
           check('handoff',hand??Array(11).fill(0),ref.hand[i])
           for(const key of ['held','reached','entry','simulated','collision','paired','retained','escape','warning']){
              assert.equal(support[key],target[labels.indexOf(key)],tag+' '+j+' '+key)
           }
           stats.holds+=support.held;stats.collisions+=support.collision
           stats.settings++
           check('support',labels.map(l=>support[l]),target)
           if(!support.simulated){
              stats.notSimulated++
              assert.equal(poses.length,0);continue
           }
           assert.equal(poses.length,180)
           for(let u=0;u<poses.length;u++){
              check('frame',poses[u],ref.poses[i][j][u])
              stats.frames++
           }
        }
    }
 }
}
assert.throws(()=>bench.run([0,0,0,0]))
assert.throws(()=>bench.run(new Array(11).fill(Infinity)))
assert.throws(()=>bench.run(new Array(11).fill(0),5))
console.log(stats)
assert.ok(stats.holds>0&&stats.collisions>0&&stats.notSimulated>0)
assert.ok(stats.delta.approach<1e-8 && stats.delta.handoff<1e-8)
assert.ok(stats.delta.support<1e-5 && stats.delta.frame<1e-5)
writeFileSync('Evidence/Storm/Cradle/browser-check.json',JSON.stringify(stats,null,2)+'\n')
