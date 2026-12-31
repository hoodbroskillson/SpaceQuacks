import * as T from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
export { T };
export const V=(...v)=>new T.Vector3(...v),pi=Math.PI,tau=2*pi,Z=V(0,0,1),Y=V(0,1,0),X=V(1,0,0);
export const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
export const mix=(a,b,t)=>a+(b-a)*t;
export const smooth=(a,b,t)=>{let x=clamp((t-a)/(b-a));return x*x*(3-2*x)};
export const rng=seed=>()=>{seed=Math.imul(1664525,seed)+1013904223|0;return (seed>>>0)/4294967296};
export function group(parent,p=[0,0,0]){let g=new T.Group();g.position.set(...p);parent?.add(g);return g}
export function mat(color,metalness=0,roughness=.47,options={}){return new T.MeshStandardMaterial({color,metalness,roughness,...options})}
export const lit=(color,scale=1)=>new T.MeshBasicMaterial({color:new T.Color(color).multiplyScalar(scale)});
export function mesh(parent,geo,material,p=[0,0,0],rot){
    let o=new T.Mesh(geo,material);o.position.set(...p);
    if(rot)o.rotation.set(...rot);
    o.castShadow=o.receiveShadow=!material.isMeshBasicMaterial && !material.transparent;
    parent.add(o);return o;
}
const unitBox=new T.BoxGeometry(1,1,1),geoCache=new Map();
function cache(key,make){if(!geoCache.has(key))geoCache.set(key,make());return geoCache.get(key)}
export function box(g,m,p,s,bev=0,rot){
    if(bev>0)return mesh(g,cache('b'+[...s,bev],()=>new RoundedBoxGeometry(...s,3,bev)),m,p,rot);
    let o=mesh(g,unitBox,m,p,rot);o.scale.set(...s);return o
}
export function cyl(g,m,p,r,h,axis='z',n=24,r2=r,open=false){
    let geo=cache('c'+[n,r2/r,open],()=>new T.CylinderGeometry(r2/r,1,1,n,1,open));
    let o=mesh(g,geo,m,p);o.scale.set(r,h,r);
    if(axis=='z')o.rotation.x=pi/2;if(axis=='x')o.rotation.z=-pi/2;
    return o;
}
export function ring(g,m,p,r,t,axis='z',segments=48){
    let o=mesh(g,cache('r'+[r,t,segments],()=>new T.TorusGeometry(r,t,8,segments)),m,p);
    if(axis=='x')o.rotation.y=pi/2;if(axis=='y')o.rotation.x=pi/2;return o
}
export function ball(g,m,p,s,n=24){
    let o=mesh(g,cache('s'+n,()=>new T.SphereGeometry(1,n,n/2)),m,p);
    if(Array.isArray(s))o.scale.set(...s);else o.scale.setScalar(s);return o
}
export function beam(g,m,a,b,r,round=false,n=10){
    let v=V(...b).sub(V(...a)),p=v.clone().multiplyScalar(.5).add(V(...a)).toArray(),len=v.length();
    let o=round?cyl(g,m,p,r,len,'y',n):box(g,m,p,Array.isArray(r)?[r[0],len,r[1]]:[r,len,r]);
    o.quaternion.setFromUnitVectors(Y,v.normalize());return o;
}
export function hose(g,m,points,r,n=32){
    let c=new T.CatmullRomCurve3(points.map(p=>V(...p)));return mesh(g,new T.TubeGeometry(c,n,r,8,false),m)
}
export function face(g,m,p,w,h,normal=[1,0,0],up=[0,0,1]){
    let o=mesh(g,new T.PlaneGeometry(w,h),m,p);
    let z=V(...normal).normalize(),x=V(...up).cross(z).normalize(),y=z.clone().cross(x);
    o.quaternion.setFromRotationMatrix(new T.Matrix4().makeBasis(x,y,z));return o
}
export function tile(w,h,draw){
    let c=document.createElement('canvas');c.width=w;c.height=h;let ctx=c.getContext('2d');draw(ctx,w,h);
    const tex=new T.CanvasTexture(c);tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=8;return tex
}
export function label(g,text,p,w,h,color='#15222c',bg='',normal=[1,0,0],up=[0,0,1],font='900 90px Barlow'){
    let map=tile(512,128,(c,x,y)=>{
        if(bg){c.fillStyle=bg;c.fillRect(0,0,x,y)}
        c.fillStyle=color;c.textAlign='center';c.textBaseline='middle';c.font=font;
        c.fillText(text,x/2,y/2,488);
    });
    return face(g,mat(0xffffff,.1,.43,{map,transparent:!bg,depthWrite:!!bg,alphaTest:.2}),p,w,h,normal,up)
}
// Merge only rigid subassemblies. Moving joints live in separate groups.
export function bake(g){
    g.updateWorldMatrix(true,true);
    let inv=g.matrixWorld.clone().invert(),bins=new Map(),items=[];
    g.traverse(o=>{
        if(!o.isMesh || o.material.transparent||o.isInstancedMesh||o.userData.keep)return;
        let geo=o.geometry.index?o.geometry.toNonIndexed():o.geometry.clone();
        geo.applyMatrix4(new T.Matrix4().multiplyMatrices(inv,o.matrixWorld));
        let tag=o.material.uuid;
        if(!bins.has(tag))bins.set(tag,{m:o.material,parts:[]});
        bins.get(tag).parts.push(geo);items.push(o);
    });
    items.forEach(o=>o.removeFromParent());
    for(const {m,parts} of bins.values()){
        const joined=mergeGeometries(parts);if(joined)mesh(g,joined,m);
        parts.forEach(p=>p.dispose());
    }
    return g;
}
export function haloMap(){
    return cache('halo',()=>tile(128,128,(c)=>{
        let grad=c.createRadialGradient(64,64,0,64,64,64);
        for(let [v,a] of [[0,1],[.09,.7],[.22,.3],[.42,.092],[.7,.02],[1,0]])grad.addColorStop(v,'rgba(255,255,255,'+a+')');
        c.fillStyle=grad;c.fillRect(0,0,128,128)
    }))
}
export function glow(g,p,color,size,intensity=1){
    let sp=new T.Sprite(new T.SpriteMaterial({color,map:haloMap(),blending:T.AdditiveBlending,opacity:intensity,transparent:true,depthWrite:false,fog:false}));
    sp.position.set(...p);sp.scale.setScalar(size);g.add(sp);return sp
}
export function room(renderer){
    let pm=new T.PMREMGenerator(renderer);
    let env=new RoomEnvironment();let tex=pm.fromScene(env,.03);env.dispose();pm.dispose();return tex.texture
}
export function sun(scene,color,p,power,span,size=2048){
    const light=new T.DirectionalLight(color,power);light.position.set(...p);
    if(span){
        light.castShadow=true;
        Object.assign(light.shadow.camera,{left:-span,right:span,bottom:-span,top:span,near:.1,far:light.position.length()*2+50});
        light.shadow.mapSize.set(size,size);light.shadow.normalBias=span*.0007;light.shadow.bias=-.0001;
    }
    scene.add(light,light.target);return light
}
export function camera(fov,near=.5,far=20000){
    let c=new T.PerspectiveCamera(fov,1,near,far);c.up.copy(Z);return c;
}
export function look(cam,aspect,p,target,fov,roll=0){
    cam.aspect=aspect;cam.fov=fov;cam.updateProjectionMatrix();
    cam.position.set(...p);cam.lookAt(...target);if(roll)cam.rotateZ(roll);
}
export function engine(canvas,antialias=true){
    let r=new T.WebGLRenderer({canvas,antialias,powerPreference:'high-performance',preserveDrawingBuffer:true});
    r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=1.04;
    r.shadowMap.enabled=true;r.shadowMap.type=T.PCFSoftShadowMap;
    r.outputColorSpace=T.SRGBColorSpace;
    return r;
}
