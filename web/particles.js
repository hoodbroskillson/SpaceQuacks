// Decorative effects begin only after the game has returned a verdict.
// Seeded particles use absolute time so that a scrub matches forward play.
import {T,V,group,mesh,cyl,mat,lit,bake,glow,pi,tau,clamp,mix,smooth,rng} from './kit.js';
export function fragments(scene,hi){
    const r=rng(2211),n=hi?1270:540;
    const hot=new T.InstancedMesh(new T.BoxGeometry(1,1,1),new T.MeshBasicMaterial({toneMapped:true}),n);
    hot.frustumCulled=false;scene.add(hot);
    const flares=new T.PointLight(0xff8b33,0,206,2);scene.add(flares);
    const colors=[new T.Color(.052,.037,.032),new T.Color(1.1,.134,.024),new T.Color(7.,2.3,.23),new T.Color(19.,14.,5.)];
    let fragments=Array.from({length:n},(_,i)=>{
        let a=tau*r(),h=r()*1.61-.64;
        let fan=Math.sqrt(1-h*h),debris=i%10===0;
        let speed=(debris?35:97)*(.36+r()*.96);
        return {vel:V(Math.sin(a)*fan*speed,Math.cos(a)*fan*speed,h*speed),debris,sz:debris?.22+.86*r():.036+r()*.112,
            rate:r()*15,delay:r()**2*.36,life:.3+r()*.89,angle:a,start:r()**2*35}
    });
    const po=new T.Object3D(),z=V(0,0,1);
    return (base,tail,broken,axis)=>{
        hot.visible=broken&&tail<2.5&&tail>0;
        flares.position.copy(base);flares.position.y-=7;
        flares.intensity=hot.visible?175000*clamp(tail*27)*Math.exp(-tail*4):0;
        if(!hot.visible)return;
        let j=0;
        for(let {debris,sz,vel,delay,life,angle,rate,start} of fragments){
            let t=tail-delay,u=t/life;
            if(t<0||(!debris&&u>=1))continue;
            let s=1.7*(1-Math.exp(-t/1.7));
            po.position.copy(base).addScaledVector(axis,-start).addScaledVector(vel,s);
            po.position.z-=4.905*t*t;
            if(!debris){
                po.scale.set(sz*(1-u),sz*(1-u),sz*(1-u)*34);
                po.quaternion.setFromUnitVectors(z,vel.clone().normalize());
                hot.setColorAt(j,colors[u>.53?1:u>.26?2:3])
            }else{
                po.scale.set(sz,sz*.16,sz*1.74);
                po.rotation.set(rate*t,angle,1.3*rate*t+angle);
                hot.setColorAt(j,colors[u>.3?0:1])
            }
            po.updateMatrix();hot.setMatrixAt(j++,po.matrix)
        }
        hot.count=j;hot.instanceMatrix.needsUpdate=true;
        if(hot.instanceColor)hot.instanceColor.needsUpdate=true;
    }
}
