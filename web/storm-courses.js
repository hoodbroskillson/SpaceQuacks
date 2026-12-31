import {T,WIDTH,forecast} from './storm-port.js'
// A distinct practice distribution, never included in the published test panel.
export const names={Legacy:'Pilot 58',A:'Local',C:'Forecast',D:'Transport',E:'Oracle',F:'Pilot F',Watch:'Cross-check',Lab:'My pilot',Packet:'Warning',RigLocal:'Rail local',RigCheck:'Rail check',RigForecast:'Rail forecast',Bypass:'Check off',Earlier:'Early local',Level:'Early trim',Pulse:'Pulse',Careful:'Careful',Reflex:'Reflex',Standard:'Standard',Mixed:'Mixed',Snapshot:'Snapshot',Tracking:'Tracking',KeepUpdating:'Updates on',StopUpdating:'Updates off',LateTrim:'Late trim',LevelCheck:'Trim + check',BeforeOnly:'Before only',AfterOnly:'After only'}
export function random(seed){
 let x=seed>>>0
 return ()=>{x+=0x6D2B79F5;let z=x;z=Math.imul(z^(z>>>15),z|1);z^=z+Math.imul(z^(z>>>7),z|61);return ((z^(z>>>14))>>>0)/4294967296}
}
export function practice(id,level=1){
 const u=random(id),r=(a,b)=>a+(b-a)*u()
 const normal=()=>Math.sqrt(-2*Math.log(1-u()))*Math.cos(u()*Math.PI*2)
 const a=level?2.27:1,x=r(22,53)*a,y=r(-36,36)*a,h=r(245,340)
 const c=[x,y,-x/9+r(-3,3)*a,-y/9+r(-3,3)*a,r(-.12,.12)*a,r(-.12,.12)*a,h,-Math.sqrt(h)*r(2.65,3.30),r(-.44,.44)*a,r(-.44,.44)*a,r(0,6.28),r(.962,1.038),185,0]
 let switches=new Int32Array(1050),v=0
 for(let j=0;j<8;j++){
   const tick=Math.floor(86+(j+u())*585/8)
   v=(v+1+Math.floor(u()*3))%4;switches[tick]=v||4
 }
 const health=u()<.79?3:2,age=health===3?3:8
 const ages=Array.from({length:T},()=>age+Math.floor(3*u())),available=ages.map(()=>u()>.025)
 const lag=1.3+normal()*(health===3?.052:.19),drift=normal()*(health===3?.07:.32),gain=Math.min(2,Math.max(.2,1+normal()*(health===3?.06:.20)))
 const amp=r(2.8,5.7)*(level?1:.48),onset=r(1.05,2.72),span=r(.61,1.06),phi=r(0,6.28),extra=phi+r(-.8,.8)
 const freq=r(1.8,5.5),other=r(3,6),second=r(.24,.95),reverse=r(.39,.94),phase=r(0,6.28)
 const miss=u()<.07,blind=!miss&&u()<.045
 const wave=x=>x>0&&x<1?Math.sin(x*Math.PI)**2:0
 function at(t,up){
   const k=(t-onset)/span
   const z=(up?blind:miss)?0:amp
   const m=wave(k)*z,n=wave((k-second)/.88)*z*reverse
   const angle=up?drift:0
   return [m*Math.cos(phi+angle)-n*Math.cos(extra+angle)+.29*Math.sin(t*freq+phase),
           m*Math.sin(phi+angle)-n*Math.sin(extra+angle)+.22*Math.cos(t*other+phase)]
 }
 const wind=new Float64Array(T*2),probes=new Float64Array(490*2),ideal=new Float64Array(T*WIDTH)
 for(let k=0;k<T;k++){
    wind.set(at(k*.02,false),2*k)
    ideal.set([k,k,k,3],k*WIDTH)
    for(let lead=0;lead<7;lead++)ideal.set(at(k*.02+lead*.2,false),k*WIDTH+4+2*lead)
 }
 for(let j=0;j<490;j++)probes.set(at((j-150)*.02+lag,true).map(z=>gain*z+normal()*(health===3?.05:.13)),2*j)
 return {id,c,switches,wind,ideal,probes,ages,available,health,kind:2,title:'Practice flight',name:'practice',left:'A',right:'F',flipped:false}
}
export function packets(d,model,flipped=false,delay=0,method='C'){
 if(method==='E')return d.ideal
 if(d.fixed)return d.packet
 return forecast(flipped?d.probes.map(v=>-v):d.probes,d.ages,d.health,d.available,model,delay,method)
}
export function mapCourse(base,v){
 const {onset,width,ux,uy}=base
 const s=(t,on)=>{
    const x=(t-on)/width
    return x>0&&x<1?Math.sin(Math.PI*x)**2:0
 }
 const wind=new Float64Array(2*T),packet=new Float64Array(WIDTH*T)
 const release=Math.ceil((onset-20-v.requested)/20)
 for(let k=0;k<T;k++){
    const a=s(k*20,onset);wind[2*k]=ux*a;wind[2*k+1]=uy*a
    if(k<release){packet[k*WIDTH]=-1000;continue}
    packet.set([release-1,release,release,3],k*WIDTH)
    for(let j=0;j<7;j++){
        const b=s(20*k+200*j,onset+v.error)
        packet.set([ux*b,uy*b],k*WIDTH+4+2*j)
    }
 }
 return {...base,name:'grid',title:'Timing test',id:1,kind:1,fixed:true,v,wind,packet,left:'A',right:'Packet',flipped:false}
}
export function sample(log,t){
 const tick=Math.min(Math.max(0,t*50+1e-7),log.n-1),i=Math.floor(tick)
 const p=log.rows[i],q=log.rows[Math.min(i+1,log.n-1)],f=p.slice()
 for(let j=0;j<p.length;j++)if(![20,21,22,26,40,41,50,51,54].includes(j))f[j]+=(q[j]-p[j])*(tick-i)
 return f
}
export function vectors(log,packet,k){
 let x=0,y=0,a=0,b=0,xx=0,yy=0,xy=0,count=0
 for(let j=0;j<Math.min(20,k);j++){
   const v=log.rows[log.stats[20]+j+1],p=j*WIDTH
   if(!v||packet[p]<-90||j-packet[p]>12||!packet[p+3])continue
   const px=packet[p+4],py=packet[p+5],u=v[44]-v[48],r=v[45]-v[49]
   x+=px;y+=py;a+=u;b+=r;xx+=px*px+py*py;yy+=u*u+r*r;xy+=px*u+py*r;count++
 }
 const n=count||1
 return {sensor:[x/n,y/n],body:[a/n,b/n],count,cos:xy/(Math.sqrt(xx*yy)||1)}
}
export function peak(wind){
 let i=0,top=0
 for(let j=0;j<T;j++){const n=Math.hypot(wind[2*j],wind[2*j+1]);if(n>top){top=n;i=j}}
 return top>.05?i*.02:-1
}

export function validPilot(cfg,info){
 if(!Array.isArray(cfg)||![26,40].includes(cfg.length)||!cfg.every(Number.isFinite))return false
 if(cfg.length===40)return cfg.every((v,i)=>i<16?v===info.rigPilots.RigLocal[i]:i<26?v===0:Math.abs(v)<10)
 if(cfg[1]===1)return cfg.slice(0,4).every((v,i)=>v===[1,1,0,0][i])&&cfg.slice(4,16).every(v=>Math.abs(v)<40)&&cfg.slice(16).every(v=>v===0)
 return cfg.every((v,i)=>i<16?v===info.pilots.C[i]:Math.abs(v)<2)
}
