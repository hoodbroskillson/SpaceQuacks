import {look,clamp,pi,tau,smooth,mix} from '../web/kit.js';
import {sample} from './shared.js';
import {fmt,snow,warm,bad,ice,ink} from './type.js';

export function redo(c,panel,type,data,makeBird){
    const {forty:run,gauntlet:test}=data;
    const {rect,circ,line,gradient,letter,mono,title,label,mark,slate,bottom,tag,bracket}=type;
    const light='#a3b8c9',H=850,W=1080;
    const pad=v=>v.toFixed(2).padStart(5,'0');
    let solo;
    // Frame i reports the map that was in force from i-1 to i. The estimate is at i.
    const switches=[];
    const frames=run.frames;
    for(let i=1;i<frames.length;i++){
        if(frames[i][40]!==frames[i-1][40])switches.push({at:frames[i-1][0],map:frames[i][40],matched:Infinity});
        const q=switches.at(-1);
        if(q&&q.matched===Infinity&&q.map===frames[i][20])q.matched=frames[i][0]
    }
    if(switches.length!==40)throw Error('Incorrect flight');
    const matched=switches.filter(s=>isFinite(s.matched)).length;
    function plate(t,kind){
        solo??=makeBird();
        const u=clamp(t*.5),s=smooth(0,1,u),at=6.72+.83*t;
        const face=sample(run,.186+t*.182);
        solo.set(face,.8,'pilot',face[0]);
        look(solo.cam,.8,[283-16*s,-207+22*s,258+21*s],[35,0,206],42-1.7*s,-.088+.07*s);
        solo.cam.setViewOffset(1080,1350,255+27*s,-159+32*s,1080,1350);
        panel(false,run,at,(cam,h,f,r)=>{
            let {x,y,z}=h.position,a=.54-.25*u,d=145-12*u;
            look(cam,.8,[x+d*Math.sin(a),y-d*Math.cos(a),z+13-8*u],[x-33,y,z-10],48,-.025)
        },{heroLayer:solo,dof:0,contact:0,bloom:.69,exposure:1.13});
        if(kind==='clean')return;
        gradient(245,0,.72);
        mark(88,82,78);letter('SPACEQUACKS',145,98,48,snow,'left','Barlow',900,-1.3);
        mono('SIMULATION',1025,94,27,snow,'right',1.6);
        gradient(759,1350,.98);
        if(kind==='cover'){
            title('10,000 ROBOT DUCKS.',50,1087,113,snow);
            title('ONE ROCKET.',48,1236,171,warm)
        }else{
            title('I SCRAMBLED ITS',49,1094,120,snow);
            title('STEERING 40 TIMES.',50,1233,141,warm)
        }
    }
    function dial(x,y,v,col,caption){
        const a=v*pi/2,r=69;
        mono(caption,x,y-94,25,light,'center',1,222);
        circ(x,y,r,ink);
        circ(x,y,r,'#46596a',2.8);circ(x,y,r-12,'#243646',1.7);
        for(let i=0;i<32;i++){
            let c=Math.cos(i*pi/16),s=Math.sin(i*pi/16),q=r-(i%8?5:12);
            line(x+r*c,y+r*s,x+q*c,y+q*s,i%8?'#526371':snow,i%8?2:4);
        }
        c.save();c.translate(x,y);c.rotate(a);
        c.beginPath();c.moveTo(0,-49);c.lineTo(30,31);c.lineTo(0,16);c.lineTo(-30,31);c.closePath();
        c.fillStyle=col;c.fill();c.restore();
        mono(Math.round(v*90)+'°',x,y+119,33,col,'center',.4)
    }
    function consoleView(t,f){
        const done=switches.filter(s=>s.at<=t+1e-7);
        const count=done.length,map=done.at(-1)?.map||0;
        const view=(cam,h,f,s,aspect)=>{
            const v=.5+.5*Math.sin(s*.63+.24);
            look(cam,aspect,[275-18*v,-149+65*v,249+16*v],[42,0,212],36+.9*v,-.01+.018*v)
        };
        panel(true,run,t,view,{focus:226,dof:.008,bloom:.58,exposure:1.08},[0,H+4,529,496]);
        gradient(1178,1350,.9,0,529);
        mono('MICRODUCK',42,1295,30,snow);mono('GEN 58',491,1295,25,warm,'right');
        rect(533,H+4,547,496,'#0f1b28');
        const cx=804;
        if(t<11.42){
            mono('STEERING CHANGES',571,935,27,light,'left',1,300);
            title(String(count).padStart(2,'0'),942,944,81,count===40?ice:warm,'right',83);
            mono('/40',962,940,32,snow);
            for(let j=0;j<40;j++){
                const sw=done[j];
                let col=!sw?'#364859':sw.matched<=t+1e-7?ice:done[j+1]?bad:warm;
                rect(572+11.85*j,970,8.55,23,col)
            }
            dial(cx-119,1158,map,warm,'ACTUAL');
            dial(cx+126,1158,f[20],ice,'DUCK’S GUESS');
        }else{
            mono('CHANGES MATCHED',575,935,29,light);
            title(matched+' / '+count,572,1084,146,warm);
            line(577,1123,1029,1123,'#34485b',2);
            const off=Math.hypot(f[23],f[24]);
            mono('PIN OFFSET',575,1189,27,light);
            title(fmt(off*100,1)+' cm',573,1294,100,ice);
        }
    }
    function flight(t){
        const s=t-2;
        const f=panel(false,run,s,(cam,h,f,r)=>{
            let {x,y,z}=h.position,asp=1080/H;
            if(s<4.24){
                const u=s/4.24,a=.88-.57*u,d=122+25*u;
                look(cam,asp,[x+d*Math.sin(a),y-d*Math.cos(a),z-42+77*u],[x-3,y,z-13],51-.6*u,-.074+.065*u)
            }else if(s<6.15){
                const u=(s-4.24)/1.91,a=1.15-.44*u,d=39+24*u;
                look(cam,asp,[x+d*Math.sin(a),y-d*Math.cos(a),z+76-6*u],[x-10,y,z-24],47,.16-.16*u)
            }else if(s<12.21){
                const u=(s-6.15)/6.06,a=.66-.45*u,d=136-18*u;
                look(cam,asp,[x+d*Math.sin(a),y-d*Math.cos(a),z+32-19*u],[x-11,y,z-8.5],51,.012-.021*u)
            }else{
                const u=(s-12.21)/2.45;
                const shake=clamp(s-14.66)*Math.exp(-9*(s-14.66))*1.7;
                look(cam,asp,[9-5*u,-24+7*u,115-1*u],[0+shake*Math.sin(110*s),-6.1,112.18+.9*(1-u)+shake*Math.sin(94*s)],36-4*u,-.018+.038*u)
            }
        },{focus:s>=12.21?13:s>=4.24&&s<6.15?96:133,dof:s>=12.21?.011:.0024,exposure:s>=12.21?1.21:1.10},[0,0,W,H]);
        gradient(226,0,.79);gradient(H-188,H,.86);
        circ(57,66,9,warm); mono('SIMULATION',82,77,28);
        mono('1×   T+ '+pad(Math.min(s,run.stats.seconds))+' s',1034,77,28,snow,'right',1);
        if(s<14.66){
            let gap=Math.max(0,f[3]);
            const str=gap<.1?Math.max(1,Math.round(gap*1000))+' mm':fmt(gap,gap<10?2:1)+' m';
            mono('TO CATCH',44,746,25,snow);
            title(str,42,816,72,warm);
            mono(f[6]>.005?'ASCENT':'DESCENT',1035,746,25,snow,'right');
            title(fmt(Math.abs(f[6]),2)+' m/s',1035,816,72,snow,'right');
        }else tag('PIN SECURED',48,789,ice,36);
        rect(0,H,1080,4,'#060c12');
        consoleView(s,f)
    }
    function end(t){
        const u=(t-17.04)/3.36;
        panel(false,run,t-2,(cam,h,f,r)=>{
            const {x,y,z}=h.position,a=.36+.22*u,d=118+41*u;
            look(cam,.8,[x+d*Math.sin(a),y-d*Math.cos(a),z+15+7*u],[x-11,y,z-15],50,.002)
        },{focus:141,dof:.002});
        slate('TRIAL 0046','SIMULATION',ice);
        gradient(661,1350,.97);
        title('CAUGHT.',48,985,144,ice);
        mono('CATCHES   /   40 SWITCHES EACH',56,1064,30,snow);
        line(56,1097,1021,1097,'#d2e0f3',2,.35);
        for(const [j,name,n,col] of [[0,'CORRECTION OFF',test.fixed_caught,bad],[1,'CORRECTION ON',test.caught,ice]]){
            let x=55+j*494;
            mono(name,x,1158,28,snow);
            title(fmt(n)+' / '+fmt(test.n),x-2,1259,99,col,'left',466)
        }
    }
    return (t,kind)=>{
        if(t<2)plate(t,kind);
        else if(t<17.04)flight(t);
        else end(t)
    }
}
