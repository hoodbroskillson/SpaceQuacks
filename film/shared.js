import {T,V,look,mix,clamp,smooth} from '../web/kit.js';
export const output=document.querySelector('canvas#output');
export const src=path=>'../.staging/'+path;
export async function fresh(){
    await Promise.all(Array.from(document.fonts,f=>f.load()));await document.fonts.ready;
}
export async function albumFrames(){
    let f=await (await fetch(src('album.bin'))).arrayBuffer();
    if(f.byteLength!==41*4*10000)throw Error('Rerun record.py --grid');
    return new Float32Array(f)
}
export function idAt(i){return i===5050?94:i===94?5050:i}
export function albumPose(inside,f,time=.22){
    inside.set(f,1,'pilot',time);
    look(inside.cam,1,[294,-199,267],[34,0,206],35,.012)
}
export function sample(flight,t){
    let a=flight.frames,x=clamp(t*50+1e-7,0,a.length-1),i=Math.floor(x),p=a[i],q=a[Math.min(i+1,a.length-1)];
    return p.map((v,k)=>[20,21,22,26,40].includes(k)?v:mix(v,q[k],x-i))
}
