// Sample poses saved at 100 Hz. Keep discrete contact flags on completed ticks.
// Render orientation by normalized short-arc interpolation.
export function supportAt(r,time){
 if(!r?.poses?.length||time<r.hand[0]-1e-10)return null
 const x=Math.min(r.poses.length-1,Math.max(0,(time-r.hand[0])*100)),i=Math.floor(x),u=x-i
 const a=r.poses[i],b=r.poses[Math.min(i+1,r.poses.length-1)]
 const p=Array.from(a)
 const sign=a[4]*b[4]+a[5]*b[5]+a[6]*b[6]+a[7]*b[7]<0?-1:1
 for(let j=0;j<10;j++)p[j]=a[j]*(1-u)+(j>=4&&j<8?sign:1)*b[j]*u
 return p
}
export function supportedFrame(f,rig,time){
 if(!rig)return f
 const g=f.slice()
 g[0]=time;g[1]=rig[1];g[2]=rig[2];g[3]=rig[3]-83
 g[11]=0;g[22]=0;g[41]=-1
 const [w,x,y,z]=rig.slice(4,8)
 g[23]=g[1]+58*(x*z+w*y)
 g[24]=g[2]+58*(y*z-w*x)
 return g
}
