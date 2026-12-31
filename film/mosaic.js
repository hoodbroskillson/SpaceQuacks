import {T,look,mix,clamp,smooth} from '../web/kit.js';
import {sample,src,albumFrames,idAt} from './shared.js';
export async function mosaic(c,panel,ink,rec){
    const shots=await Promise.all(Array.from({length:25},async(_,i)=>{
        const im=new Image();im.src=src('album/'+String(i).padStart(5,'0')+'.jpg');
        await im.decode();return im
    }));
    const poses=await albumFrames();
    const {mono,rect,label,gradient,title}=ink;
    const chips=new Map();
    function cell(id,x,y,s){
        if(!chips.has(id)){
            // Preserve full definition when the first ring enters the frame.
            const frame=Array.from(poses.subarray(id*41,id*41+41));
            const pic=document.createElement('canvas');pic.width=pic.height=600;
            const pp=pic.getContext('2d');
            panel(true,{frames:[frame]},.22,(cam)=>look(cam,1,[294,-199,267],[34,0,206],35,.012),{focus:303,dof:.0054,exposure:1.05},[0,0,600,600],pic);
            chips.set(id,pic);
        }
        c.drawImage(chips.get(id),x,y,s,s)
    }
    return t=>{
        const shift=smooth(.75,2.24,t);
        // Move continuously from one optical closeup to a 100 x 100 contact sheet.
        const size=1352*Math.pow(10.24/1352,shift);
        let mid=540+size*.5*smooth(1.4,2.23,t),cy=675+size*.5*smooth(1.4,2.23,t)-110*smooth(1.2,2.3,t);
        let left=mid-50.5*size,top=cy-50.5*size;
        if(t>.725){
            rect(0,0,1080,1350,'#070b14');
            for(let j=0;j<5;j++)for(let i=0;i<5;i++){
                let x=left+i*size*20,y=top+j*size*20,l=20*size;
                if(x>1080||x+l<0||y>1350||y+l<0)continue;
                c.drawImage(shots[i+5*j],x,y,l+.42,l+.42)
            }
            if(size>90){
                let rad=size>235?2:3;
                for(let j=-rad;j<=rad;j++)for(let i=-rad;i<=rad;i++){
                    let x=mid+(i-.5)*size,y=cy+(j-.5)*size;
                    if(x>1080||x+size<0||y>1350||y+size<0)continue;
                    let num=idAt((50+j)*100+50+i);
                    if(Math.abs(i)<=1&&Math.abs(j)<=1&&size>115){
                        c.save();c.globalAlpha=smooth(115,295,size);
                        cell(num,x,y,size);c.restore()
                    }
                    c.save();c.globalAlpha=smooth(90,200,size)*smooth(.8,.95,t);
                    let b=size*.009;
                    rect(x,y,b,size,'#050b13');rect(x,y,size,b,'#050b13');
                    c.globalAlpha*=.92*(1-smooth(440,730,size));
                    mono(String(num+1).padStart(5,'0'),x+.045*size,y+.94*size,.07*size,'#f4f8ff');
                    c.restore()
                }
            }
        }
        if(t<=.75){
            let a=smooth(-.31,.75,t);
            panel(true,rec,Math.min(.22,t*.32),(cam)=>look(cam,1,[mix(265,294,a),mix(-91,-199,a),mix(267,267,a)],[mix(50,34,a),0,mix(226,206,a)],mix(31,35,a),mix(-.079,.012,a)),
                {focus:mix(189,303,a),dof:mix(.015,.0054,a),exposure:1.05},[mid-size/2,cy-size/2,size,size]);
        }
        gradient(805,1350,.98);
    }
}
