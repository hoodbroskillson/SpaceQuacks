// Moving field cues derived from the measured disturbance. They are
// illustrative tracers, not particle trajectories from the air-flow solver.
import {T,rng,clamp,smooth} from './kit.js'
export function streamlines(scene,high=false){
 const count=high?560:305, segments=9, length=count*segments*6
 const rand=rng(23783)
 const xyz=new Float32Array(3*length),colors=new Float32Array(4*length)
 const g=new T.BufferGeometry(),pts=new T.BufferAttribute(xyz,3),tint=new T.BufferAttribute(colors,4)
 g.setAttribute('position',pts);g.setAttribute('color',tint)
 const mat=new T.MeshBasicMaterial({transparent:true,depthWrite:false,vertexColors:true,side:T.DoubleSide,blending:T.AdditiveBlending})
 mat.forceSinglePass=true
 const lines=new T.Mesh(g,mat);lines.frustumCulled=false;lines.renderOrder=3;scene.add(lines)
 const seeds=Array.from({length:count},()=>[rand()*250,rand()*145-60,rand()*122+22,.4+.78*rand(),rand()*6.28,rand()**2])
 const indices=[0,1,2,2,1,3]
 function draw(f,time,intensity=1){
    const ax=f[42]-f[48],ay=f[43]-f[49],n=Math.hypot(ax,ay)
    if(intensity<=0||f[41]<0||n<.012||!Number.isFinite(n)){lines.visible=false;return}
    lines.visible=true
    const angle=Math.atan2(ay,ax),co=Math.cos(angle),si=Math.sin(angle),power=smooth(.08,2.2,n)
    const speed=39,seq=(f[41]+1)*.02
    mat.opacity=intensity*(.15+power*.78)*smooth(0,.23,seq)
    let id=0
    for(let i=0;i<count;i++){
      const [sx,sy,sz,k,phase,rare]=seeds[i]
      const x=(sx+speed*seq*k)%250-125
      const len=(6+16*power)*(1+rare)*k
      const wide=.032+.063*rare+.053*power
      const y=sy+2*Math.sin(phase+seq*1.3)
      const z=sz+Math.sin(phase+seq*.77)*2
      const alpha=clamp((105-Math.abs(x))/22)*(.25+.67*rare)
      for(let j=0;j<segments;j++)for(const ix of indices){
         const u=(j+(ix>>1))/segments
         const X=x-len*u
         const wave=phase+X*.074+2*u-seq*1.4
         const Y=y+Math.sin(wave)*2.8*k
         const Z=z+Math.cos(wave*.83)*1.76*k+(ix%2?1:-1)*wide*(1-u)
         xyz[id*3]=X*co-Y*si;xyz[id*3+1]=X*si+Y*co;xyz[id*3+2]=Z
         colors[id*4]=.46;colors[id*4+1]=1.12;colors[id*4+2]=1.48;colors[id*4+3]=alpha*(1-u)
         id++
      }
    }
    pts.needsUpdate=tint.needsUpdate=true
 }
 return draw
}
