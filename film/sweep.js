import {T,V,group,box,lit,mat,bake,camera,clamp,look,rng,mix,smooth,pi,glow} from '../web/kit.js';
import {tower,makeBooster} from '../web/hardware.js';
// 10,000 measured paths. The camera is the only transformation of the data.
// Each line vertex carries its exact sample and verdict times in seconds.
export function ensemble(swarm){
    const scene=new T.Scene(),cam=camera(41,.66,4000);
    const {n,heads,rows,index}=swarm;
    const lines=new T.BufferGeometry();
    const positions=new Float32Array((rows.length/6-n)*6);
    const clocks=new Float32Array(positions.length/3*2);
    let L=0;
    for(let i=0;i<n;i++){
        const end=heads[3*i+1]*.02,count=heads[3*i],off=index[i];
        for(let j=0;j<count-1;j++)for(let k=0;k<2;k++){
            let m=j+k,a=off+m*6;
            positions[3*L]=rows[a]*.01;positions[3*L+1]=rows[a+1]*.01;positions[3*L+2]=rows[a+2]*.02;
            clocks[2*L]=Math.min(end,.1*m);clocks[2*L+1]=end;L++
        }
    }
    if(L*3!==positions.length)throw Error('Trajectory count mismatch');
    lines.setAttribute('position',new T.BufferAttribute(positions,3));lines.setAttribute('times',new T.BufferAttribute(clocks,2));
    let uniforms={now:{value:0},scale:{value:1}};
    let lum=new T.ShaderMaterial({
        uniforms,depthWrite:false,transparent:true,depthTest:false,blending:T.AdditiveBlending,
        vertexShader:`attribute vec2 times;varying vec2 v;
            void main(){v=times;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
        fragmentShader:`
        varying vec2 v;uniform float now;uniform float scale;
        void main(){
            float age=now-v.x;
            if(age<0.)discard;
            float stopped=smoothstep(.0,.45,now-v.y);
            vec3 flying=vec3(.25,.65,1.2);
            vec3 ended=vec3(1.3,.103,.023);
            vec3 c=mix(flying,ended,stopped);
            float fromTerminal=min(now,v.y)-v.x;
            float tip=exp(-2.2*fromTerminal);
            float w=smoothstep(.9,5.7,v.x);
            float power=(.015+w*.096)*(1.+.84*tip)*(.65+.35*exp(-age*.6));
            gl_FragColor=vec4(c,scale*power);
        }`});
    const strokes=new T.LineSegments(lines,lum);strokes.renderOrder=2;scene.add(strokes);
    const points=new T.BufferGeometry(),here=new Float32Array(n*3),values=new Float32Array(n*2);
    points.setAttribute('position',new T.BufferAttribute(here,3));points.setAttribute('r',new T.BufferAttribute(values,2));
    const dots=new T.Points(points,new T.ShaderMaterial({uniforms,depthWrite:false,depthTest:false,transparent:true,blending:T.AdditiveBlending,
       vertexShader:`attribute vec2 r;varying vec2 v; uniform float scale;
        void main(){v=r;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); gl_PointSize=(4.3+2.*r.x+9.*r.y)*scale;}`,
       fragmentShader:`varying vec2 v;
        void main(){
            vec2 p=gl_PointCoord-.5;
            float d=dot(p,p);
            vec3 c=mix(vec3(1.5,1.94,3.2),vec3(1.14,.078,.009),v.x);
            c+=vec3(1.8,.59,.12)*v.y*1.85;
            gl_FragColor=vec4(c,(exp(-14.*d)*.23+exp(-60.*d)*.86));
        }`}));
    dots.frustumCulled=false;dots.renderOrder=3;scene.add(dots);
    const base=group(scene,[-1,0,-83]);
    tower(base)(0,false,0);
    base.traverse(o=>{
        if(o.isMesh){o.material=new T.MeshBasicMaterial({color:0x5086ae,wireframe:true,transparent:true,opacity:.112,depthWrite:false})}
        if(o.isSprite)o.visible=false;
    });
    const floor=group(scene);
    const blue=lit(0x326598,.32),orange=lit(0xff9437,2);
    for(let i=-14;i<=14;i++){
        box(floor,blue,[0,i*27,-39],[740,.15,.14]);
        box(floor,blue,[i*27,0,-39],[.15,740,.14])
    }
    for(let j of [-1,1])box(floor,orange,[0,j*6,.1],[24,1,1]);
    bake(floor);glow(scene,[0,0,0],0xfb9a41,46,1.1);
    const rnd=rng(774),dust=new T.BufferGeometry();
    dust.setAttribute('position',new T.Float32BufferAttribute(Array.from({length:9000},()=>1400*(rnd()-.5)),3));
    scene.add(new T.Points(dust,new T.PointsMaterial({color:0x4c88b9,size:1.35,sizeAttenuation:false,transparent:true,opacity:.62})));
    scene.background=new T.Color(0x030812);
    return {scene,cam,here,uniforms,set(t,clock,w,ar){
        let done=0;uniforms.now.value=t;uniforms.scale.value=clamp(w/970,.65,2.8);
        for(let i=0;i<n;i++){
            let end=heads[i*3+1]*.02,last=heads[i*3]-1,time=Math.min(t,end),j=Math.min(last-1,Math.floor(time*10));
            let a=index[i]+6*j,u=clamp((time-j*.1)/(Math.min(.1,end-j*.1)));
            for(let k=0;k<3;k++)here[i*3+k]=mix(rows[a+k],rows[a+k+6],u)*(k==2?.02:.01);
            values[i*2]=end<=t?1:0;
            values[i*2+1]=end<=t?Math.exp((end-t)*2.38):0;
            if(end<=t)done++
        }
        points.attributes.position.needsUpdate=points.attributes.r.needsUpdate=true;
        let y=smooth(0,1,clock),rad=545+139*y;
        let a=-.55+clock*1.27;
        look(cam,ar,[Math.sin(a)*rad,-Math.cos(a)*rad,277-37*y],[16,0,138+46*(1-y)],39+.8*y,.025*(1-y));
        return done
    }}
}
