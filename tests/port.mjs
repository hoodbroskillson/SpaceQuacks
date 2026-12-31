import {port} from '../web/wasm.js';
import {readFileSync} from 'node:fs';
const read=p=>readFileSync(p);
const engine=await port(read('node_modules/@mujoco/mujoco/mujoco.wasm'),read('web/flight.wasm'),String(read('sim/cockpit.xml')));
let err=0,count=0,steps=0;
for(const {g,c,mode,rows,program=[]} of JSON.parse(read('.staging/native.json'))){
 let a=engine.begin(g,c,mode),mx=0;const schedule=new Map(program);
 for(let i=0;i<rows.length;i++){
  if(i)a=engine.step(0,0,0,schedule.get(i-1)||0);
  for(let k=0;k<41;k++)mx=Math.max(mx,Math.abs(a[k]-rows[i][k]));
 }
 if(a[22]!==rows.at(-1)[22])throw Error('Mismatch in verdict');count++;steps+=rows.length;
 err=Math.max(mx,err)
}
console.log({count,steps,maxAbsoluteError:err});
if(!(err<1e-8))process.exitCode=1;
