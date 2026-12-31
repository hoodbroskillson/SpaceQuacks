import {T,V,group,mesh,mat,lit,glow,pi,tau,clamp,mix,smooth,rng,look,camera} from './kit.js';
import {makeBooster,pad,tower,COM,TOWER} from './hardware.js';
import {shore} from './sky.js';
import {exhaust} from './exhaust.js';

import {opening} from './arm-motion.js'
export function range(r,hi=false,closing=false){
    const scene=new T.Scene(),cam=camera(42,.6,23000);
    const sky=shore(scene,r,hi);
    pad(scene,hi);const arms=tower(scene),hull=makeBooster(scene);
    const plume=exhaust(scene,hull,hi);
    const up=V(0,0,1);
    function set(f,aspect,style='track',time=f[0],orbit=0,rig=null){
        let tail=clamp(time-f[0],0,6),t=time,h=f[3],success=f[22]===1,broken=f[22]===5||f[22]===3;
        const drop=arms(h,success,tail,rig,closing?(rig?0:opening(f)):null);
        let [ax,ay]=[f[7],f[8]];
        let m=Math.hypot(ax,ay),k=m===0?1:Math.sin(m)/m;
        hull.quaternion.setFromUnitVectors(up,V(k*ax,k*ay,Math.cos(m)));
        hull.position.set(f[1],f[2],COM+h-drop);
        let x=hull.position.x,y=hull.position.y,z=hull.position.z;
        if(rig){
            hull.position.set(rig[1],rig[2],rig[3]);
            hull.quaternion.set(rig[5],rig[6],rig[7],rig[4]).normalize();
        }
        hull.visible=!broken||tail<.52;
        sky(time);
        let a=.37+.10*Math.cos(time*.32),dist=151,fo=40;
        let px,py,pz,aim,roll=0;
        if(style==='track'){
            let high=smooth(5,215,h);
            dist=mix(138,162,high);fo=45;
            a=.47+.09*Math.sin(.49*time)-.16*high;
            px=x+Math.sin(a)*dist;py=y-Math.cos(a)*dist;pz=z+mix(10,-19,high);
            aim=[x-10.4,y,z-8.4];
        }else if(style==='tower'){
            px=64;py=-178;pz=24;
            aim=[x*.74-9,y*.85,z-9];fo=2*Math.atan(64/Math.hypot(px-x,py-y,pz-z))*180/pi
        }else if(style==='orbit'){
            a=orbit+.52;dist=148;
            px=x+Math.sin(a)*dist;py=y-Math.cos(a)*dist;pz=z+33;
            aim=[x-8,y,z-7];fo=45;
        }else if(style==='wide'){
            let u=smooth(0,260,h);dist=201+u*248;
            px=.54*dist;py=-.85*dist;pz=44+.15*h;aim=[x*.45-10,y*.45,83+h*.53];fo=48
        }else if(style==='base'){
            px=43;py=-73;pz=2.1;aim=[x-8,y,z-11];fo=50
        }else if(style==='burn'){
            let offset=V(0,0,-23).applyQuaternion(hull.quaternion);
            px=x+53;py=y-60;pz=z-58;aim=[x+offset.x,y+offset.y,z-29];fo=32;roll=-.14
        }else if(style==='pins'){
            px=21;py=-49;pz=106+Math.max(0,h-5);
            aim=[x-4,y,z+25];fo=29
        }else if(style==='chase'){
            let d=62;px=x+d*.7;py=y-d*.78;pz=z+74;aim=[x-3,y,z-17];fo=47;roll=.12;
        }else if(style==='sky'){
            px=x-38;py=y-138;pz=z-44;aim=[x+3,y,z-10];fo=41;roll=.035;
        }else if(style==='launch'){
            px=9;py=-66;pz=8;aim=[x-4,y,z-29];fo=36;roll=.04
        }else if(style==='long'){
            px=173;py=-282;pz=121;aim=[x-11,y,z-6];fo=20
        }else{
            px=x+75;py=y-121;pz=z+8;aim=[x-9,y,z-9];fo=42;
        }
        const wob=(.009+f[11]*.025)*(1+.37*Math.sin(t*14));
        px+=.31*Math.cos(t*.68)+wob*Math.sin(t*42);pz+=.35*Math.sin(t*.45)+wob*Math.cos(t*61);
        look(cam,aspect,[px,py,pz],aim,fo*clamp(.84/aspect,1,1.46),roll+.002*Math.sin(t*.8));
        if(typeof style==='function')style(cam,hull,f,time);
        plume(f,time,cam,tail,success,broken)
    }
    return {scene,cam,set,hull}
}
