import {T,V,engine,room,look,pi,tau,clamp,mix,smooth} from '../web/kit.js';
import {sample} from './shared.js';
import {fmt,snow,warm,bad,ice,ink} from './type.js';
const easing=(u)=>1-(1-clamp(u))**3;
export function story(c,panel,type,data){
    const {hero,twin,history,report}=data;
    const {rect,circ,line,gradient,letter,mono,title,label,mark,slate,bottom,tag,bracket}=type;
    const boxCam=(p,target,fo,roll=0)=>(cam,_,f,t,asp)=>look(cam,asp,p,target,fo,roll);
    function stick(f,x,y,r){
        circ(x,y,r+9,ink,0,.56);
        circ(x,y,r,snow,2,.32);circ(x,y,r*.5,snow,2,.19);
        for(let i=0;i<36;i++){
            let a=i*pi/18,len=i%9?7:21;
            line(x+r*Math.cos(a),y+r*Math.sin(a),x+(r-len)*Math.cos(a),y+(r-len)*Math.sin(a),snow,i%9?2:4,.55);
        }
        line(x-r,y,x+r,y,snow,2,.34);line(x,y-r,x,y+r,snow,2,.34);
        let phi=Math.atan2(f[12],f[13]),mag=Math.min(1,Math.hypot(f[13],f[12]));
        let j=x+r*mag*Math.cos(phi),k=y-r*mag*Math.sin(phi);
        line(x,y,j,k,warm,6);circ(j,k,24,warm,0,.32);circ(j,k,13,warm)
    }
    function meters(f){
        gradient(952,1350,.75);
        const info=[['TO CATCH',Math.max(0,f[3]),'m'],['DESCENT',Math.abs(f[6]),'m/s'],['OFFSET',Math.hypot(f[23],f[24]),'m']];
        const start=57;
        for(let i=0;i<3;i++){
            const x=start+333*i,[name,v,unit]=info[i];
            mono(name,x,1142,27,warm);
            let n=title(fmt(v,v<1?2:1),x-1,1238,96,snow);
            label(unit,x+n+12,1236,39,snow);
            if(i<2)line(x+290,1116,x+290,1242,snow,2,.23)
        }
    }
    function compare(t){
        const u=t-16.10;
        const sec=2.72+(u<.52?u*.35:.182+(u-.52)*.987);
        const face=(cam,h,f,r)=>{
            let {x,y,z}=h.position;
            let a=.56-.13*(sec-2.72),d=158+22*smooth(3.6,4.85,sec);
            look(cam,.4,[x+d*Math.sin(a),y-d*Math.cos(a),z+27],[x,y,z-6],49,0);
        };
        let a=panel(false,twin,sec,face,{focus:166},[0,0,539,1350]);
        let b=panel(false,hero,sec,face,{focus:166},[541,0,539,1350]);
        let failed=a[22]>0;
        if(failed){
            rect(0,0,540,1350,'#780700',.19);
            let z=clamp((sec-4.72)*3.6);
            c.save();c.globalAlpha=z;
            rect(0,645,540,95,bad,.89);
            letter('LOST CONTROL',270,710,54,ink,'center','Cond',900,.5,490,false);c.restore()
        }
        rect(537,0,6,1350,'#0f161c',.85);
        gradient(420,0,.9);
        mono('SAME PILOT',270,83,28,snow,'center');mono('SAME START',810,83,28,snow,'center');
        title('CORRECTION OFF',270,172,62,'#ff8d68','center',475);
        title('CORRECTION ON',810,172,62,ice,'center',475);
        gradient(930,1350,.91);
        if(u>.49){
            const latency=(hero.stats.identified-hero.stats.swapped).toFixed(2);
            title('REMAPPED IN '+latency+' s',540,1214,110,ice,'center',980)
        }else title('STEERING REVERSED',540,1214,105,snow,'center',960);
    }
    return t=>{
        if(t<10.25){
            const u=(t-8.7)/1.55,s=smooth(0,1,u),at=.94*u;
            const f=panel(true,hero,at,boxCam([287-34*s,-147+60*s,246+21*s],[54,0,206],35-1*s,.036-.076*s),{focus:213-38*s,dof:.011});
            slate('MICRODUCK','GENERATION 58');
            gradient(820,1350);mono('BEAK',55,1097,45,snow);
            title('STEERING',51,1232,144,warm,'left',682);stick(f,881,1117,124)
        }else if(t<11.7){
            const u=(t-10.25)/1.45,s=smooth(0,1,u),at=.94+.53*u;
            const f=panel(true,hero,at,boxCam([142-27*s,-184-4*s,84+12*s],[38,-42,35],38-5*s,-.06+.12*s),{focus:159-12*s,dof:.016,exposure:1.22});
            slate('MICRODUCK','GENERATION 58');
            gradient(823,1350);mono('FOOT',55,1097,45,snow);
            title('THROTTLE',51,1232,144,warm,'left',682);
            title(Math.round(f[14]*100)+'%',1013,1173,109,snow,'right',247);
            for(let i=0;i<24;i++)rect(785+9.5*i,1199,6.3,35,(i+.5)/24<f[14]?warm:'#52606d')
        }else if(t<13.85){
            const u=(t-11.7)/2.15,at=1.47+u*.94;
            if(u<.313){
                panel(false,hero,at,(cam,h,f,r)=>{
                    let base=V(0,0,-31).applyQuaternion(h.quaternion).add(h.position);
                    let a=.43+u*.79;
                    look(cam,.8,[base.x+35*Math.sin(a),base.y-35*Math.cos(a),base.z-24-u*18],[base.x,base.y,base.z-1.8],42+.9*u,-.198+.18*u)
                },{focus:41,dof:.0038,bloom:.67,exposure:.94});
            }else{
                panel(false,hero,at,(cam,h,f,r)=>{
                    let {x,y,z}=h.position;
                    let a=.76-.59*(u-.313),d=111+35*u;
                    look(cam,.8,[x+d*Math.sin(a),y-d*Math.cos(a),z-39+64*u],[x-3,y,z-13],47,-.083+.09*u)
                },{focus:130,dof:.003})
            }
            slate('FLIGHT 0906','GENERATION 58');gradient(779,1350);
            title(fmt(report.training_flights),51,1134,172,warm);
            title('TRAINING FLIGHTS LATER',53,1232,87,snow);
        }else if(t<16.1){
            let u=(t-13.85)/2.25,at=2.41+.31*smooth(0,.68,u),s=smooth(0,1,u),v=smooth(.46,.7,u);
            const lens=boxCam([285-47*s,-207+128*s,257+9*s],[46,0,207+6*s],36+.9*s,-.019-.05*v);
            let f=panel(true,hero,at,lens,{focus:266-93*s,dof:.009,exposure:1.02});
            slate('FLIGHT 0906','T+ 0'+at.toFixed(2)+' s',u>.48?bad:warm);
            let red=smooth(.51,.61,u);
            if(red>0){
                const g=c.createRadialGradient(540,674,177,540,675,814);
                g.addColorStop(0,'#ff392000');g.addColorStop(1,'#ff340b');rect(0,0,1080,1350,g,red*(.28+.08*Math.cos(u*42)));
            }
            gradient(736,1350);
            if(u>.35){
                let e=easing((u-.35)/.39);
                c.save();c.globalAlpha=e;
                tag('180°',54,966,bad,55);
                c.translate(307,943);c.rotate(pi*e);
                circ(0,0,42,snow,4,.7);line(0,24,0,-22,snow,6);line(-19,-5,0,-25,snow,6);line(19,-5,0,-25,snow,6);c.restore()
            }
            title('THEN I REVERSED',52,1104,110,snow);
            title('THE STEERING.',51,1231,138,u<.53?warm:bad)
        }else if(t<19.30){
            compare(t)
        }else if(t<20.90){
            const u=(t-19.30)/1.6,at=5.54+2.96*u;
            const f=panel(false,hero,at,(cam,h,f,r)=>{
                let {x,y,z}=h.position,a=1.28-.55*u,d=28+29*u;
                look(cam,.8,[x+d*Math.sin(a),y-d*Math.cos(a),z+77-11*u],[x-9,y,z-29],48,.31-.29*u)
            },{focus:90,dof:.003});
            slate('FINAL APPROACH','T+ 0'+at.toFixed(2)+' s');
            meters(f)
        }else if(t<23.65){
            const u=(t-20.9)/2.75,at=8.5+3.75*u;
            const f=panel(false,hero,at,(cam,h,f,r)=>{
                let {x,y,z}=h.position,a=.54-.245*u,d=148-23*u;
                look(cam,.8,[x+d*Math.sin(a),y-d*Math.cos(a),z+17+8*u],[x-10,y,z-8],46,.006*Math.cos(u*pi))
            },{focus:141,dof:.0022});
            slate('FINAL APPROACH','T+ '+at.toFixed(2).padStart(5,'0')+' s');meters(f)
        }else if(t<25.975){
            const u=(t-23.65)/2.325;
            const at=12.25+(t-23.65)*(14.82-12.25)/(25.72-23.65);
            const f=panel(false,hero,at,(cam,h,f,r)=>{
                const shake=clamp(at-14.82)*Math.exp(-7*(at-14.82))*1.33;
                look(cam,.8,[8-4*u,-23+7*u,115-1*u],[0+shake*Math.sin(113*r),-6.1,112.23+.8*(1-u)+shake*Math.sin(94*r)],36-5*u,-.018+.038*u)
            },{focus:18-7*u,dof:.013,exposure:1.19});
            slate('CATCH ARMS','T+ '+at.toFixed(2)+' s',f[22]?ice:warm);
            gradient(922,1350);mono(f[22]?'PIN SECURED':'TO CONTACT',55,1115,34,snow);
            const gap=f[3]>.1?fmt(f[3],2)+' m':fmt(f[22]?0:Math.max(1,Math.round(1000*f[3])))+' mm';
            title(gap,51,1233,126,f[22]?ice:warm)
        }else if(t<27.90){
            const u=(t-25.975)/1.925,at=15.137+1.925*u;
            const f=panel(false,hero,at,(cam,h,f,r)=>{
                let {x,y,z}=h.position,d=132+29*u,a=.35+.165*u;
                look(cam,.8,[x+d*Math.sin(a),y-d*Math.cos(a),z+13+7*u],[x-9.6,y,z-13],46,.002)
            },{focus:143,dof:.002});
            slate('FLIGHT 0906','SIMULATION',ice);
            gradient(845,1350,.88);
            title('CAUGHT.',51,1136,163,ice);
            label(fmt(hero.stats.miss*100,1)+' cm off center',57,1221,65,snow)
        }else{
            const u=(t-27.90)/3.3,s=smooth(0,1,u);
            panel(true,hero,1.17+u*1.51,boxCam([269-24*s,-197+114*s,270+6*s],[34,0,201+19*s],37-3*s,-.012+.045*s),{focus:259-73*s,dof:.009});
            gradient(245,0,.68);
            mark(90,83,78);letter('SPACEQUACKS',147,102,48,snow,'left','Barlow',900,-1.3);
            mono('SIMULATION',1023,96,27,snow,'right',1.65);
            gradient(711,1350,.98);
            const p=report.results.rewired;
            mono('NEW TEST FLIGHTS',56,968,31,snow);
            title(fmt(p.caught)+' / '+fmt(p.n),50,1135,178,ice);
            label('catches with scrambled steering',54,1227,59,snow)
        }
    }
}
