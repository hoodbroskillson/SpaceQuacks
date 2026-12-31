import {look,clamp,pi,tau,smooth,mix} from '../web/kit.js';
import {sample} from './shared.js';
import {fmt,snow,warm,bad,ice,ink} from './type.js';

export function replay(c,panel,type,data){
    const {hero,twin}=data;
    const {rect,circ,line,gradient,letter,mono,title,label,mark,slate,bottom,tag,bracket}=type;
    const light='#a6bac9',W=669,H=874;
    const pad=v=>v.toFixed(2).padStart(5,'0');
    const center=[0,672];
    const head=(t,x,y,size,color=snow,align='left')=>letter(t,x,y,size,color,align,'Barlow',700,-.65);
    function side(t,use){
        const x=center[use?1:0],v=use?hero:twin;
        const corrected=t>=hero.stats.identified,over=t>=v.stats.seconds;
        const time=Math.min(v.stats.seconds+(use?2.58:.06),t);
        const f=panel(false,v,time,(cam,h,f,r)=>{
            let {x,y,z}=h.position;
            let a=.5-.046*Math.sin(.64*r),d=158-9*smooth(1,116,Math.max(0,f[3]));
            let off=use?mix(10,1,smooth(65,128,Math.max(0,f[3]))):0;
            look(cam,W/H,[x+d*Math.sin(a),y-d*Math.cos(a),z+13],[x-off,y,z-7],48,0)
        },{focus:154,dof:.001},[x,104,W,H]);
        if(!use&&over)rect(x,104,W,H,'#400400',.33);
        gradient(348,104,.93,x,W);gradient(744,978,.92,x,W);
        head(use?'Correction on':'Correction off',x+36,173,45);
        let status=use?(corrected?'ADAPTED':'ORIGINAL MAP'):(over?'LOST CONTROL':'FIXED MAP');
        let col=use?ice:'#ffa27b';
        circ(x+45,214,7,col);
        mono(status,x+65,224,25,col);
        if(over){
            let bx=x+W/2,by=588;
            rect(x+36,by-74,W-72,104,use?ice:bad,.94);
            letter(use?'BOOSTER CAUGHT':'LOST CONTROL',bx,by,64,ink,'center','Cond',900,.08,580,false);
            if(!use){mono('T+ '+pad(v.stats.seconds)+' s',bx,668,31,snow,'center')}
        }
        const gauge=(label,x,v)=>{mono(label,x,864,23,snow);title(v,x,937,66,snow,'left',202)};
        gauge('TO CATCH',x+35,fmt(Math.max(0,f[3]),1)+' m');
        gauge('TILT',x+263,fmt(Math.hypot(f[7],f[8])*180/pi,1)+'°');
        const offset=Math.hypot(f[23],f[24]);
        gauge('OFFSET',x+436,offset<1?fmt(offset*100,1)+' cm':fmt(offset,1)+' m');
        return f
    }
    return t=>{
        rect(0,0,1920,1080,'#080e15');
        mark(83,54,70);letter('SPACEQUACKS',136,72,47,snow,'left','Barlow',900,-1.35);
        mono('FLIGHT 0906   /   SIMULATION',583,66,29,light);
        mono('1×   •   T+ '+pad(Math.min(t,14.82))+' s',1873,67,33,snow,'right');
        const disabled=side(t,false),f=side(t,true);
        const observed=t>=2.72,learned=t>=2.76;
        panel(true,hero,t,'pilot',{focus:274,dof:.009},[1344,104,576,459]);
        gradient(433,563,.84,1344,576);
        head('Microduck',1375,524,43);mono('GEN 058',1880,523,25,warm,'right');
        rect(1344,566,576,412,'#101a25');
        let x=1494,y=731,r=92;
        mono('BEAK / STICK',x,621,24,light,'center');
        circ(x,y,r,'#080f17');
        for(let k of [1,.5])circ(x,y,k*r,'#506170',1.5);
        line(x-r,y,x+r,y,'#51616c',1.5);line(x,y-r,x,y+r,'#51616c',1.5);
        for(let i=0;i<24;i++){
            let a=i*pi/12,l=i%3==0?13:6;
            line(x+r*Math.cos(a),y+r*Math.sin(a),x+(r-l)*Math.cos(a),y+(r-l)*Math.sin(a),'#8193a1',1.5)
        }
        let dx=r*f[13],dy=-r*f[12],mag=Math.max(1,Math.hypot(f[12],f[13]));dx/=mag;dy/=mag;
        line(x,y,x+dx,y+dy,warm,3.5);circ(x+dx,y+dy,21,warm,0,.23);circ(x+dx,y+dy,11,warm);
        mono('FOOT / PEDAL',1758,621,24,light,'center');
        title(Math.round(f[14]*100)+'%',1758,744,100,snow,'center');
        for(let i=0;i<20;i++)rect(1656+i*10.2,774,7.5,34,f[14]>(i+.5)/20?warm:'#425262');
        line(1378,851,1884,851,'#344451',2);
        mono('STEERING',1375,906,24,light);mono('DUCK ESTIMATE',1658,906,24,light);
        mono(observed?'180°':'0°',1375,951,38,observed?bad:snow);mono(learned?'180°':'0°',1658,951,38,learned?ice:snow);
        let caption=t<2.72?'Same pilot and start. Only the right duck can change its steering map.':
          t<3.5?'Steering reversed on both boosters at T+ 02.72 s.':
          t<8?'The right duck figured it out in 0.04 s from how the booster moved.':
          t<14.82?'Four simulated motors move the head and foot. The stick and pedal drive the booster.':
          'Caught at T+ 14.82 s. Pin offset 2.6 cm. Descent 0.08 m/s.';
        head(caption,960,1042,36,t>=14.82?ice:snow,'center')
    }
}
