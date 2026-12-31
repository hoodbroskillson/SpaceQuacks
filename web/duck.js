// An original suited shell. Dimensions in mm. Pivots use Pollen's joint tree.
import {T,V,group,mesh,box,ring,cyl,ball,beam,hose,mat,lit,label,tile,face,bake,glow,pi,tau,clamp,mix,smooth,rng,look,sun,camera} from './kit.js';
import rig from '../sim/rig.json';
const pearl=mat(0xecece6,.16,.27),sliver=mat(0xb8c2c5,.72,.23),orange=mat(0xff8d0a,.1,.32),
    amber=mat(0xffc12a,.23,.32),dark=mat(0x172431,.58,.36),black=mat(0x080f1c,.37,.34),
    navy=mat(0x233346,.67,.34),alloy=mat(0x516374,.85,.29),soot=mat(0x090c12,.11,.62),
    rubber=mat(0x26323a,.12,.8),red=mat(0xff4b2a,.24,.37),steel=mat(0x909ba5,.92,.32),
    gold=mat(0xdc9326,.79,.28),glass=mat(0x031528,.37,.055),ceramic=mat(0xf6eddb,.02,.31),
    cyan=lit(0x40fffc,3),pink=lit(0xff3017,3),lemon=lit(0xffac1b,3),lamp=lit(0xc4ecff,4);
const aPos=rig.axle.map(v=>v*1000);
const mm=p=>p.map(x=>x*1000);
const blackcap=(g,p,r=1.5,axis='x')=>{
    cyl(g,alloy,p,r,.75,axis,16);
    let q=p.slice();q[axis=='x'?0:axis=='y'?1:2]+=.42;
    cyl(g,black,q,r*.58,.25,axis,6)
};
function lens(g,x,y,z,r){
    let o=group(g,[x,y,z]);
    cyl(o,alloy,[0,0,0],r,3,'x',48);cyl(o,soot,[1,0,0],r*.93,3,'x',48);
    for(let i=0;i<4;i++)ring(o,i==2?sliver:dark,[2+i*.31,0,0],r*(.90-.1*i),.39,'x',48);
    cyl(o,black,[2.5,0,0],r*.57,1,'x',48);ring(o,cyan,[3.6,0,0],r*.51,.27,'x',48);
    ball(o,glass,[3.4,0,0],[2,r*.48,r*.48],32);
    ball(o,lamp,[5.15,-r*.14,r*.16],[.23,r*.084,r*.066]);
    ball(o,cyan,[5.21,r*.093,-r*.125],[.16,r*.044,r*.04]);
}
function helmet(g){
    // Profile sweeps from the rounded hood to a flat, gasketed face.
    const hood=group(g,[0,0,8.53]);
    box(hood,pearl,[-.8,0,28],[107,104,61],22);
    box(hood,ceramic,[11.5,0,21],[84,105,48],13);
    box(hood,alloy,[48,0,24.8],[13,101,51],6.45);
    box(hood,soot,[50,0,24.9],[12,99,49],5.9);
    box(hood,dark,[51.3,0,25.4],[11,96,46],5.3);
    box(hood,black,[52.4,0,26],[10,94,44],4.85);
    cyl(hood,black,[56,0,26],21,5,'x',56);
    ring(hood,alloy,[58,0,26],20,.8,'x');
    cyl(hood,amber,[58.7,0,26],18.7,5,'x',64);
    ring(hood,orange,[61,0,26],17.5,1.25,'x');
    cyl(hood,gold,[61.3,0,26],14.9,1.7,'x',64);
    lens(hood,62,0,26,13.8);
    for(let i=0;i<24;i++){
        let t=i*pi/12;
        let o=box(hood,i%3?gold:soot,[61.33,16.22*Math.cos(t),26+16.22*Math.sin(t)],[.4,1.5,.4]);
        o.rotation.x=t;
    }
    // Optical highlights, secondary lamp, rangefinder and three status pixels.
    cyl(hood,alloy,[57.3,-30,33],6.4,2,'x',36);
    cyl(hood,soot,[58,-30,33],5.6,2,'x',36);
    cyl(hood,glass,[59,-30,33],4.5,2,'x',36);
    ball(hood,lamp,[60,-30,33],[1,2.9,2.9]);glow(hood,[62,-30,33],0x80deff,26,.48);
    box(hood,alloy,[57.7,30,29],[2,17,9],.9);
    box(hood,soot,[58.9,30,29],[2,15,7],.9);
    for(let i=0;i<3;i++){
        cyl(hood,i==0?cyan:steel,[59,26+i*4,19],.9,2,'x',12);
        box(hood,i==1?glass:navy,[60,26+4*i,29],[.8,3.4,4],.35);
        box(hood,alloy,[57.9,-34+4*i,16],[.4,1.6,4],.15);
    }
    for(let k of [-1,1]){
        for(let j of [11,41])blackcap(hood,[57,k*40,j],1.55);
        const ear=group(hood,[0,k*52,24]);
        cyl(ear,soot,[0,0,0],18.3,5,'y',48);cyl(ear,steel,[0,k*2,0],16.8,4,'y',48);
        cyl(ear,pearl,[0,k*4,0],15.5,4,'y',48);
        ring(ear,dark,[0,k*6,0],12,.6,'y');
        cyl(ear,navy,[0,k*5,0],9.6,3,'y',36);
        cyl(ear,orange,[0,k*6,0],6.1,2,'y',36);
        box(ear,black,[0,k*7.1,0],[8,1,2],.3,[0,.55,0]);
        for(let i=0;i<5;i++){
            box(hood,alloy,[23+i*3.7,k*52.48,25],[1.6,.65,8],.22,[0,.22,0]);
        }
        box(hood,orange,[-21,k*52.2,23],[3,1.2,26],.4);
        hose(hood,rubber,[[-3,k*56,12],[-16,k*57,-2],[-46,k*44,-7],[-57,k*16,3]],2.2);
    }
    // Beak. The latch is centred at the mouth_tip in the pitch/yaw frame.
    box(hood,soot,[8,0,2],[99,104,8],3.8);
    box(hood,orange,[17,0,3],[87,105,7],3.35);
    box(hood,amber,[21,0,6],[80,104,4.7],2.3);
    box(hood,soot,[22,0,-.4],[74,99,3.5],1.6);
    box(hood,orange,[15,0,-4.5],[89,102,7.5],3.5,[0,.027,0]);
    box(hood,amber,[31,0,-6.8],[52,95,3.5],1.6,[0,.027,0]);
    for(let k of [-1,1]){
        cyl(hood,orange,[-23,k*50,2.5],9,5,'y',32);
        cyl(hood,gold,[-23,k*52.5,2.5],5.5,1,'y',32);
        cyl(hood,dark,[-23,k*53.2,2.5],3.3,1,'y',6)
    }
    // Crown stripe and flight ID.
    box(hood,orange,[0,-14,58.48],[66,7,.65],.18);
    box(hood,black,[0,-20,58.48],[66,2,.65],.18);
    label(hood,'SQ   /   01',[2,7,58.86],49,16,'#142737','',[0,0,1],[1,0,0]);
    label(hood,'01',[30,-52.92,14],22,9,'#142737','',[0,-1,0]);
    for(let j=0;j<4;j++)box(hood,alloy,[-54,0,20+j*4],[.9,51,1.85],.35);
    bake(hood)
}
function leg(fixed,k){
    let y=k*48;
    box(fixed,black,[2,k*33,97],[32,32,31],5);
    box(fixed,pearl,[3,y,79],[38,23,60],9,[0,.12,0]);
    box(fixed,alloy,[2,k*56,80],[27,7,45],3,[0,.12,0]);
    box(fixed,soot,[2,k*58,79],[20,7,36],3);
    beam(fixed,dark,[2,y,61],[39,y,39],15);
    beam(fixed,sliver,[1,k*59,61],[38,k*59,39],6);
    for(let [x,z,r] of [[4,101,11],[2,61,12],[38,39,12]]){
        cyl(fixed,rubber,[x,k*53,z],r,24,'y');
        cyl(fixed,steel,[x,k*66,z],r*.8,3,'y');
        cyl(fixed,black,[x,k*68,z],r*.52,1.5,'y',6);
        cyl(fixed,amber,[x,k*69,z],r*.22,1,'y',6);
    }
}
function boot(g,k,pedal=g){
    box(g,orange,[2,-k*13,-19],[59,36,14],5);
    box(g,amber,[3,-k*13,-24],[63,36,7],3);
    box(g,soot,[3,-k*13,-28],[64,36,3],1.4);
    box(g,alloy,[0,-k*13,-8],[18,26,20],4);
    box(g,orange,[20,-k*13,-12],[8,33,7],2);
    box(pedal,dark,[6,-k*13,-31],[80,41,4],1.6);
    for(let i=0;i<7;i++)box(pedal,rubber,[-24+10*i,-k*13,-33],[6,39,3]);
    for(let y of [-13,13])beam(pedal,alloy,[-5,-k*13+y,-34],[0,-k*13+y,0],4);
    for(let i=0;i<4;i++)box(pedal,i%2?amber:dark,[43,-k*13-14+i*9,-31],[4,9,5],1);
    for(let v of [-1,1])box(g,steel,[21,-k*13+v*19,-23],[7,3,16],1);
    box(g,dark,[21,-k*13,-14],[9,40,4],1);
}
function bird(root){
    let fixed=group(root);
    box(fixed,soot,[-27,0,123],[74,80,65],18);
    box(fixed,pearl,[-8,0,123],[73,77,56],15);
    box(fixed,dark,[18,0,123],[24,62,41],8);
    box(fixed,navy,[29,0,123],[7,50,28],3);
    box(fixed,alloy,[33,0,122],[3,45,24],1);
    label(fixed,'PILOT   01',[34.6,0,122],39,14,'#edf9ff','#182532');
    for(let k of [-1,1]){
        leg(fixed,k);
        hose(fixed,orange,[[-38,k*24,147],[-7,k*24,154],[20,k*24,149],[31,k*25,134],[31,k*27,105]],4);
        box(fixed,alloy,[30,k*26,112],[9,14,15],2);
        box(fixed,black,[34,k*26,112],[4,10,10],1);
        box(fixed,amber,[37,k*26,112],[2,6,6],.8);
        cyl(fixed,steel,[27,k*16,152.5],10,6,'y')
    }
    const joint=group(root,mm(rig.bones.cable_guide.pos));
    box(joint,dark,[0,-14.5,25],[25,28,53],5);
    box(joint,alloy,[-2,-14.5,35],[22,32,26],4);
    box(joint,soot,[12,-14.5,26],[5,22,31],1);
    for(let i=0;i<6;i++)box(joint,steel,[14.5,-14.5,14+i*4],[2,22,1]);
    for(let k of [-1,1]){
        cyl(joint,black,[0,-14.5+16*k,48],11,6,'y');
        cyl(joint,alloy,[0,-14.5+19*k,48],7.2,2,'y');
        hose(joint,dark,[[-7,-14.5+10*k,0],[-22,-14.5+11*k,14],[-22,-14.5+11*k,43],[0,-14.5+10*k,52]],2.5)
    }
    bake(joint);
    const tilt=group(joint,[.007482,0,50.0229]);
    const az=group(tilt,[0,-14.6,16.7931]);
    // The yaw axis is 16 mm ahead of the shell's roll axis.
    helmet(az);
    let left=group(fixed,[aPos[0],-aPos[1],aPos[2]]);
    boot(left,1);left.rotation.y=-.1;
    bake(fixed);
    let right=group(root,aPos),pedal=group(root,aPos);boot(right,-1,pedal);bake(right);bake(pedal);
    return f=>{
        joint.rotation.y=-f[28];tilt.rotation.y=f[29];az.rotation.z=f[30];
        right.rotation.y=-1.03-f[31];pedal.rotation.y=f[35]-.51
    }
}

function station(g,isolated=false){
    const fx=group(g);
    // Ejection seat, frame and shoulder bolsters.
    box(fx,navy,[-70,0,151],[35,156,299],15,[0,-.1,0]);
    box(fx,soot,[-54,0,147],[39,129,266],16,[0,-.1,0]);
    for(let i=0;i<11;i++){
        box(fx,rubber,[-35-i*2.4,0,45+i*21],[23,113,21],7,[0,-.1,0])
    }
    box(fx,black,[-32,0,42],[105,156,35],9);
    for(let k of [-1,1]){
        box(fx,alloy,[-56,k*69,167],[36,22,251],10,[0,-.1,0]);
        box(fx,orange,[-47,k*69,177],[28,24,102],7,[0,-.1,0]);
        box(fx,dark,[-63,k*78,242],[41,10,110],4,[0,-.1,0]);
        for(let j=0;j<8;j++)box(fx,amber,[-49-j*1.1,k*82,232+j*8],[21,4,3],0,[0,-.42,0]);
        cyl(fx,steel,[-70,k*89,176],4,255);
        hose(fx,navy,[[-32,k*42,89],[-32,k*68,110],[-36,k*73,211],[-63,k*75,270]],7);
    }
    // Built-up capsule bulkhead and internal pressure rings.
    box(fx,navy,[-156,0,180],[37,720,625],18);
    box(fx,dark,[0,0,-36],[800,726,22],6);
    for(let k of [-1,1]){
        box(fx,alloy,[k==1?0:-110,k*308,208],[k==1?660:240,23,640]);
        box(fx,black,[-128,k*177,181],[23,170,246],8);
        box(fx,navy,[-117,k*151,149],[27,115,95],9);
        box(fx,black,[-115,k*155,245],[27,126,67],5);
        box(fx,lamp,[-100,k*155,254],[5,106,10],1.8);
        box(fx,cyan,[-100,k*155,238],[5,106,2],.5);
        for(let i=0;i<12;i++){
            let x=-55+i*35;if(k<0&&x>-5)continue;
            cyl(fx,alloy,[x,k*288,201],9,420);
            beam(fx,navy,[x,k*294,317],[x,k*130,428],25);
            let h=i%3==0;
            box(fx,h?lamp:dark,[x,k*268,243],[22,8,114],3);
            box(fx,steel,[-102,k*(100+i*10),150],[5,6,62],1)
        }
        for(let i=0;i<5;i++)
            hose(fx,i==2?orange:soot,[[-92,k*(212+i*11),60],[-89,k*(212+i*11),317],[-107,k*100,370+i*11],[0,0,410+i*11]],4.4);
        // Instrument rails along both arms.
        let side=group(fx,[28,k*140,k<0?-15:60]);side.rotation.x=-k*.21;
        box(side,navy,[0,0,0],[276,86,70],10);
        box(side,black,[0,0,37],[259,77,12],4);
        for(let j=0;j<8;j++){
            let x=-106+j*29;
            box(side,alloy,[x,0,44],[27,66,3],1);
            box(side,black,[x,0,45],[24,62,3],1);
            for(let l=0;l<5;l++){
                box(side,[red,dark,steel,dark,steel,navy][(j*l+1)%6],[x,24-l*12,49],[16,8,6],1);
                box(side,j%2?(l==2?lemon:cyan):l==3?pink:dark,[x+2,24-l*12,52],[7,2,1]);
            }
        }
    }
    // Harness, pedal brackets, instrument pedestal.
    for(let k of [-1,1]){
        for(let y of [29,75]){
            beam(fx,alloy,[aPos[0],k*y,39],[66,k*y,-24],8);
            cyl(fx,navy,[aPos[0],k*y,39],11,7,'y');
            cyl(fx,steel,[aPos[0],k*(y+4),39],6,3,'y');
        }
    }
    box(fx,dark,[102,0,29],[52,49,113],7);
    box(fx,alloy,[102,0,82],[50,53,18],5);
    cyl(fx,black,[102,0,93],25,11);
    cyl(fx,amber,[102,0,99],23,4);
    ball(fx,soot,[102,0,102],[19,19,15]);
    for(let i=0;i<4;i++)ring(fx,alloy,[102,0,102+i*2.7],19-i*1.45,1.25);
    for(let j=0;j<3;j++)box(fx,j==0?lemon:cyan,[102,-26.7,80+j*3.3],[14,1,1]);
    let instruments=group(fx,[202,0,72]);instruments.rotation.y=-.42;
    box(instruments,dark,[0,0,0],[44,409,98],11);
    for(let j=0;j<4;j++){
        let y=-144+96*j;
        box(instruments,alloy,[-23,y,0],[7,89,80],3);
        box(instruments,black,[-27,y,0],[3,85,75],1);
        for(let u=0;u<6;u++)box(instruments,u==j?lemon:cyan,[-29,y+(-30+12*u),-30],[2,8,4]);
        let lcd=tile(256,180,(c,w,h)=>{
            c.fillStyle='#031526';c.fillRect(0,0,w,h);
            c.fillStyle='#91eeff';c.font='bold 18px monospace';
            c.fillText(['PRESS','ROLL','AVIONICS','FUEL'][j],14,24);
            c.strokeStyle='#318eaa';
            for(let k=0;k<12;k++){c.strokeRect(14,35+k*11,228,11);c.strokeRect(14+k*19,35,19,132)}
            c.lineWidth=4;c.strokeStyle='#6ffdff';c.beginPath();
            for(let x=14;x<240;x++)c.lineTo(x,90+Math.sin(j*6+x*.06)*21+Math.cos(x*.24)*11);
            c.stroke()
        });face(instruments,lit('#fff'),[-30,y,4],76,50,[-1,0,0]).material.map=lcd
    }
    bake(fx);fx.visible=!isolated;
    let post=group(g,[102,0,102]),grip=group(g);
    cyl(post,steel,[0,0,49],4.8,98);
    cyl(post,dark,[0,0,43],7,67);
    cyl(post,orange,[0,0,76],7.5,8);
    cyl(post,black,[0,0,90],8,21);
    for(let i=0;i<14;i++)ring(post,i%4?alloy:rubber,[0,0,14+4*i],7,.55);
    bake(post);
    // Captive T-bar sits in the mouth. At neutral it is 116 mm above the boot.
    cyl(grip,steel,[11,0,-6],4.6,17);
    cyl(grip,black,[10,0,0],6.7,30,'y');
    for(let k of [-1,1]){
        cyl(grip,red,[10,k*15,0],7.6,5,'y');
        cyl(grip,alloy,[10,k*18,0],4.5,1,'y')
    }
    box(grip,sliver,[4,0,0],[16,24,2.5],1.1);
    bake(grip);
    const centre=V(...mm(rig.centre));
    return f=>{
        const end=centre.clone().add(V(f[32]*1000,f[33]*1000,f[34]*1000));
        grip.position.copy(end);grip.rotation.z=f[30];
        const delta=V(11,0,-8).applyQuaternion(grip.quaternion).add(end).sub(post.position);
        post.scale.z=delta.length()/100;post.quaternion.setFromUnitVectors(V(0,0,1),delta.normalize())
    }
}
export function cabin(env,isolated=false){
    const scene=new T.Scene(),cam=camera(38,1,3000);
    scene.background=new T.Color(0x101b27);
    scene.environment=env;scene.environmentIntensity=.52;
    const pivot=group(scene);
    const drive=bird(pivot),stick=station(pivot,isolated);
    scene.add(new T.HemisphereLight(0xc1ddff,0x58443c,.53));
    sun(scene,0xffdcc1,[320,-310,480],2.2,330,2048);
    function light(p,color,pow,d){
        const l=new T.PointLight(color,pow,d,2);l.position.set(...p);scene.add(l);return l
    }
    light([-29,140,314],0x48baff,65000,480);
    light([172,25,157],0x4ad3ff,11800,205);
    const alert=light([55,-90,337],0xff3519,0,370);
    light([-55,-133,105],0xf4601a,14800,240);
    light([173,-91,261],0xffebc7,12500,250);
    const back=light([-55,100,150],0x64baff,34000,340);
    const brake=light([107,-97,53],0xffad42,0,134);
    if(isolated){
        scene.background=null;
        light([-70,85,276],0xffac53,162000,347);
        light([-55,-78,274],0x4098ff,45350,182);
        light([89,58,239],0xffdc9c,9200,172)
    }
    return {scene,cam,set(f,aspect,style='pilot',time=f[0],orbit=0){
        drive(f);stick(f);
        let t=time,vibe=f[11]*(.21*Math.sin(t*57)+.15*Math.cos(t*32));
        alert.intensity=f[20]!==f[40]?42000*(.75+.25*Math.sin(t*18)):0;
        back.intensity=20000+f[11]*15000;
        brake.intensity=1900+f[14]*4400;
        let pos=[258,-228,268],aim=[26,0,201],fov=38;
        if(style==='lens'){pos=[252,-133,287];aim=[38,0,246];fov=25}
        if(style==='boots'){pos=[133,-198,115];aim=[32,-22,40];fov=35}
        if(style==='side'){pos=[151,-284,213];aim=[45,0,191];fov=45}
        if(style==='front'){pos=[370,-60,252];aim=[24,0,181];fov=40}
        if(style==='wide'){pos=[249,-281,305];aim=[29,0,158];fov=48}
        if(style==='grip'){pos=[207,-193,206];aim=[70,0,205];fov=27}
        if(style==='orbit'){pos=[Math.cos(orbit)*330,Math.sin(orbit)*330,250+32*Math.sin(orbit)];aim=[18,0,174];fov=43}
        if(style==='pilot'&&aspect>1.53){pos=[254,-223,260];aim=[32,0,209];fov=35}
        pos[0]+=1.2*Math.cos(t*.67)+vibe;pos[1]+=1.8*Math.sin(t*.34);pos[2]+=.8*Math.sin(t*1.28)+vibe;
        look(cam,aspect,pos,aim,fov*clamp(1.03/aspect,1,1.43),.012*Math.cos(t*.67)+vibe*.003)
    }}
}
