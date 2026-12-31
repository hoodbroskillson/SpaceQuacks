import {port} from './wasm.js';
let native=!window.SQ,sim=null,pack=null,founders=null,tests=null;
async function inflate(key){
    const ascii=atob(window.SQ[key]),compressed=new Uint8Array(ascii.length);
    for(let k=0;k<ascii.length;k++)compressed[k]=ascii.charCodeAt(k);
    let stream=new Blob([compressed]).stream().pipeThrough(new DecompressionStream('gzip'));
    return new Uint8Array(await new Response(stream).arrayBuffer())
}
async function query(path,body){
    let r=await fetch('/api/'+path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{});
    if(!r.ok)throw Error('Flight service unavailable. Restart SpaceQuacks and reload.');
    return r.json()
}
export async function startup(){
    if(native)return;
    let [mj,wasm,info]=await Promise.all(['engine','core','data'].map(inflate));
    pack=JSON.parse(new TextDecoder().decode(info));
    sim=await port(mj,wasm,pack.xml);
}
export async function trainingAssets(){
    const file=async path=>{const response=await fetch(path);if(!response.ok)throw Error('Missing local trainer files');return new Uint8Array(await response.arrayBuffer())};
    const [mj,wasm,code]=native?await Promise.all(['/api/physics','/api/core','/worker.js'].map(file)):
        await Promise.all(['engine','core','coach'].map(inflate));
    const xml=native?await (await fetch('/api/chair')).text():pack.xml;
    return {mj,wasm,code,xml}
}
export const historyData=run=>native?query('history?run='+encodeURIComponent(run)):Promise.resolve(pack.history);
export const swarmData=async()=>native?(await fetch('/api/swarm')).arrayBuffer():(await inflate('swarm')).buffer;
export const classData=async()=>native?(await fetch('/api/class')).arrayBuffer():(await inflate('portraits')).buffer;
async function preload(q){
    if(q.gen===-2&&!founders)founders=new Float64Array((await inflate('founders')).buffer);
    if(q.suite&&!tests)tests=JSON.parse(new TextDecoder().decode(await inflate('tests')))
}
const stat='caught score seconds miss drift descent degrees reason height socket_error swapped identified fuel twitch'.split(' ');
function prep(q){
    const gen=Number(q.gen)<0||q.gen==null?pack.history.leader:q.gen;
    const n=Number(q.cadet||0),g=q.gen===-2?founders.subarray(n*26,n*26+26):pack.pilots[gen];
    const c=pack.seeds[q.seed].slice();
    for(let k of [0,1,2,3,4,5,8,9])c[k]*=q.level||1;
    let program=[];
    if(q.first)c.splice(0,c.length,...pack.original);
    if(q.suite){
        let i=(q.trial||1)-1;
        let repeat=['three','eight','forty'].includes(q.suite);
        let src=repeat?tests.starts:q.suite==='stress'?tests.stress:tests.cases;
        c.splice(0,c.length,...src[i]);
        if(repeat)program=tests[q.suite][i];
        if(q.suite==='normal')c[13]=0;
    }
    if(q.failure)c.splice(0,c.length,...pack.failure);
    if(q.swap!=null)c[12]=q.swap;
    if(q.turn!=null)c[13]=q.turn;
    if(q.changes){c[13]=0;program=q.changes.split(',').map(item=>item.split('.').map(Number))}
    const row=sim.begin(q.weights||g,c,q.mode);
    return {row,c,gen:q.weights?q.trained:q.gen===-2?0:gen,program}
}
async function custom(q){
    // New randomized pairs use the same WASM seat as their background
    // workers. This also keeps them independent of the native server.
    if(!sim){
        const {mj,wasm,xml}=await trainingAssets();
        sim=await port(mj,wasm,xml)
    }
    const {weights,course:c,generation:gen}=q.exam;
    const program=q.changes?q.changes.split(',').map(x=>x.split('.').map(Number)):q.exam.program;
    return {c,gen,program,row:sim.begin(weights,c,q.mode)}
}
export async function getFlight(q){
    if(native&&!q.exam)return query('flight?'+new URLSearchParams(q));
    if(!q.exam)await preload(q);
    const {row,c,gen,program}=q.exam?await custom(q):prep(q),frames=[row];
    let j=0;
    while(!frames.at(-1)[22]&&frames.length<1051){
        const change=j<program.length&&program[j][0]===frames.length-1?program[j++][1]:0;
        frames.push(sim.step(0,0,0,change))
    }
    let stats=Object.fromEntries(sim.summary().map((v,i)=>[stat[i],v]));
    return {...q,c,gen,frames,stats}
}
export async function beginManual(q){
    if(native)return query('begin',q);
    const {row,c}=prep(q);return {id:'seat',row,c}
}
export async function closeManual(id){if(native&&id)return query('end',{id})}
export async function stepManual(q){
    if(native)return query('step',q);
    let rows=[];
    for(let j=0;j<q.ticks;j++){let f=sim.step(q.x,q.y,q.p,j===0?q.swap:0);rows.push(f);if(f[22])break}
    return {rows}
}
