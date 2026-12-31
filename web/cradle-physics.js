// Independent JS reconstruction of the C++ capture experiment. Flight inputs
// stop at the first lower lug clearance of 40 mm. The MuJoCo model is local.
const {abs,sqrt,max,min,sin,cos}=Math
const radius=(x,y)=>sqrt(x*x+y*y)
export const labels='held reached time entry offset speed vertical split tilt spin simulated firstPort firstStar peakPort peakStar minLoad dwell travel depth rebound swing collision paired retained escape warning'.split(' ')
export const poseLabels='time x y z qw qx qy qz port star loadPort loadStar dwell collision peakPort peakStar'.split(' ')
export const variants=['Nominal','Half step','Quarter step','Low friction','Stiff rails']
const quat=(x,y)=>{
 const a=radius(x,y),v=a<1e-12?.5:sin(a*.5)/a
 return [cos(a*.5),-y*v,x*v,0]
}
function gap(f){
 const [w,x,y]=quat(f[7],f[8])
 return f[3]+29*(w*w-x*x-y*y-1)-6.3*abs(2*w*x)
}
export function intercept(rows){
 if(rows.length<2||gap(rows[0])<=.04)return null
 const f=new Float64Array(11)
 for(let i=1;i<rows.length;i++){
   const a=rows[i-1],b=rows[i]
   if(gap(b)>.04)continue
   function interpolate(q){
      for(let j=0;j<11;j++)f[j]=a[j]+q*(b[j]-a[j])
   }
   let low=0,hi=1
   for(let j=0;j<42;j++){
      const x=(low+hi)/2;interpolate(x)
      if(gap(f)>.04)low=x;else hi=x
   }
   interpolate(hi);return Array.from(f)
 }
 return null
}
export function cradle(m,xml){
 const xmlFor=v=>v===1?xml.replace('timestep="0.0025"','timestep="0.00125"'):v===2?xml.replace('timestep="0.0025"','timestep="0.000625"'):
   v===3?xml.replace('friction="0.62 ','friction="0.23 '):v===4?xml.replace('stiffness="15"','stiffness="30"'):xml
 const cached=[]
 const mat=new m.DoubleBuffer(9),rot=new m.DoubleBuffer(3),load=new m.DoubleBuffer(6)
 function model(v){
   if(!Number.isInteger(v)||v<0||v>=variants.length)throw Error('Unknown physics setting')
   if(!cached[v]){
     const body=m.MjModel.from_xml_string(xmlFor(v))
     if(body.nq!==9||body.nv!==8||body.ngeom!==8)throw Error('Unexpected body layout')
     const data=new m.MjData(body)
     // Warning storage is a vector owned by this MjData. Only its per-item
     // wrappers belong to the caller. Contact vectors are returned by value.
     cached[v]=[body,data,data.warning]
   }
   return cached[v]
 }
 function run(f,v=0){
   const support=Object.fromEntries(labels.map(k=>[k,0])),poses=[]
   const result={support,poses,hand:f}
   if(!f)return result
   if(f.length!==11||!f.every(x=>Number.isFinite(x)&&abs(x)<10000))throw Error('Invalid initial pose')
   const [body,d,warnings]=model(v)
   m.mj_resetData(body,d)
   const a=quat(f[7],f[8]),eps=.00001,b=quat(f[7]+eps*f[9],f[8]+eps*f[10])
   d.qpos.set([f[1],f[2],83+f[3],...a,0,0])
   m.mju_subQuat(rot,b,a)
   d.qvel.set([f[4],f[5],f[6],...rot.GetView().map(x=>x/eps),0,0])
   m.mju_quat2Mat(mat,a);const R=mat.GetView().slice()
   m.mju_quat2Mat(mat,b);const R2=mat.GetView()
   let offset=0,speed=0,vertical=0
   for(const sign of [-1,1]){
      const s=sign*6.06
      offset=max(offset,radius(f[1]+29*R[2]+s*R[1],f[2]+29*R[5]+s*(R[4]-1)))
      const velocity=k=>{
         const j=k*3+1
         return f[4+k]+(29*(R2[j+1]-R[j+1])+s*(R2[j]-R[j]))/eps
      }
      speed=max(speed,radius(velocity(0),velocity(1)));vertical=max(vertical,abs(velocity(2)))
   }
   const split=12.12*abs(R[7]),tilt=radius(f[7],f[8]),spin=radius(f[9],f[10])
   const entry=offset<1.3&&speed<1.8&&vertical<3.2&&tilt<.07&&spin<.13&&split<.42
   Object.assign(support,{reached:1,time:f[0],entry:+entry,offset,speed,vertical,split,tilt,spin})
   if(offset>6||tilt>.35||spin>.7||vertical>8||speed>12)return result
   const stride=[4,8,16,4,4][v],step=.01/stride,steps=180*stride
   let ticks=0,minLoad=10000,travel=0,depth=0,rebound=0,swing=0,collision=0,escape=0
   const first=[-1,-1],peak=[0,0]
   for(let k=0;k<steps;k++){
     const time=k*step,keep=k%stride===0
     const before=keep?Array.from(d.qpos):null
     m.mj_step(body,d)
     const force=[0,0],norm=[0,0]
     if(d.ncon){
       const vec=d.contact
       try{
         for(let j=0;j<d.ncon;j++){
            const c=vec.get(j)
            try{
             if(c.efc_address<0)continue
             m.mj_contactForce(body,d,j,load)
             const lf=load.GetView()
             if(lf[0]<=0)continue
             let [one,two]=c.geom
             const inverse=one>two
             if(inverse)[one,two]=[two,one]
             depth=max(depth,-c.dist)
             if(!((one===2&&two===4)||(one===3&&two===6))){collision=1;continue}
             const u=c.frame,z=u[2]*lf[0]+u[5]*lf[1]+u[8]*lf[2]
             force[one-2]+=(inverse?z:-z)/9.81
             norm[one-2]+=lf[0]/9.81
            }finally{c.delete()}
         }
       }finally{vec.delete()}
     }
     const q=d.qpos
     for(let j=0;j<2;j++){
       if(force[j]>.05&&first[j]<0)first[j]=time
       peak[j]=max(peak[j],norm[j]);travel=max(travel,abs(q[7+j]))
     }
     ticks=force[0]>.05&&force[1]>.05?ticks+1:0
     if(k>=steps-50*stride)minLoad=min(minLoad,force[0],force[1])
     if(first[0]>=0||first[1]>=0)rebound=max(rebound,d.qvel[2])
     swing=max(swing,radius(q[0]+58*(q[4]*q[6]+q[3]*q[5]),q[1]+58*(q[5]*q[6]-q[3]*q[4])))
     if(q[2]<76)escape=1
     if(keep)poses.push([time,...before,...force,ticks*step,collision,...peak])
   }
   for(let i=0;i<warnings.size();i++){
     const item=warnings.get(i)
     try{if(item.number)throw Error('Physics solver warning')}finally{item.delete()}
   }
   const paired=first[0]>=0&&first[1]>=0&&max(...first)<=.75&&abs(first[0]-first[1])<=.5
   const retained=paired&&ticks>=50*stride&&!escape&&!collision&&max(...peak)<=4&&travel<=1.1&&depth<=.1&&rebound<=1.6&&swing<=1.85
   Object.assign(support,{held:+(entry&&retained),simulated:1,firstPort:first[0],firstStar:first[1],peakPort:peak[0],peakStar:peak[1],
      minLoad,dwell:ticks*step,travel,depth,rebound,swing,collision,paired:+paired,retained:+retained,escape,warning:0})
   if(!Object.values(support).every(Number.isFinite)||!poses.every(row=>row.every(Number.isFinite)))throw Error('Non-finite contact solution')
   return result
 }
 return {run,fly:(flight,v)=>run(intercept(flight.rows),v)}
}

export function railVerdict(s,stats){
 if(s.held)return 'HELD'
 if(s.reached)return 'MISS'
 return stats[16]?'STRIKE':stats[17]?'ABORT':'MISS'
}
