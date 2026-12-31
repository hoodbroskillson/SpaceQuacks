import {T,V,look,engine,clamp} from './kit.js';
import {ensemble} from '../film/sweep.js';
import {optics} from '../film/optics.js';

const names=['In flight','Caught','Off target','Hard landing','Unstable','Tower strike','Lost control','Timed out'];
const $=id=>document.getElementById(id);
const amber='#ffbf3f',mint='#69efd1';
const number=i=>'#'+String(i+1).padStart(5,'0');

export function explorer(fly,choose){
    const modal=$('cloud'),view=$('cloudView'),ink=$('cloudInk'),pen=ink.getContext('2d');
    const cursor=new T.Vector3();
    let gpu,cloud,ref,stage,post,hi,selected=0,clock=0,rate=2,play=true,last=0;
    let w=0,h=0,azimuth=-.42,elevation=.19,zoom=1,auto=true,drag=null,drawn=false;
    let max=21,champ=true,dirty=true;
    const position=(x,y,z)=>{
        cursor.set(x,y,z).project(stage.cam);
        return [.5*w*(cursor.x+1),.5*h*(1-cursor.y)]
    };
    function resize(){
        let cw=ink.clientWidth,ch=ink.clientHeight;
        if(!cw||!ch)return;
        if(w===cw&&h===ch)return;
        w=cw;h=ch;dirty=true;
        let d=Math.min(2,devicePixelRatio||1);
        ink.width=Math.round(w*d);ink.height=Math.round(h*d);
        pen.setTransform(d,0,0,d,0,0);
        let q=Math.min(1.4,d,Math.sqrt(1540000/(w*h)));
        const W=Math.round(w*q),H=Math.round(h*q);
        gpu.setSize(W,H,false);
        post?.dispose();post=hi?optics(gpu,W,H,false):null;
    }
    function chooseIndex(i){
        selected=(i+cloud.n)%cloud.n;dirty=true;
        const end=cloud.heads[3*selected+1]/50;
        $('cloudWho').textContent='Pilot '+number(selected);
        $('cloudWhat').textContent=names[cloud.heads[3*selected+2]]+' at '+end.toFixed(2)+' s';
        choose(selected)
    }
    function setPlaying(on){
        play=on;dirty=true;
        $('cloudPlay').querySelector('use').setAttribute('href',play?'#pause':'#play');
        if(play&&clock>=max)clock=0
    }
    function open(paths,reference,i){
        cloud=paths;ref=reference;
        if(!gpu){
            gpu=engine(view,false);
            hi=!!gpu.extensions.has('EXT_color_buffer_float');
            stage=ensemble(cloud);
            max=cloud.duration;$('cloudSeek').max=Math.round(max*50)
        }
        modal.showModal();
        chooseIndex(i);reset();
        clock=4.52;setPlaying(true);last=0;
        ink.focus({preventScroll:true});
        resize();drawn=false;
    }
    function reset(){
        azimuth=-.42;elevation=.19;zoom=1;auto=true;dirty=true
    }
    function icon(x,y,color,label,below){
        if(!Number.isFinite(x+y))return;
        const constrain=v=>Math.max(9,Math.min(h-9,v));
        pen.save();
        pen.shadowColor='#04060c';pen.shadowBlur=6;
        pen.strokeStyle=color;pen.lineWidth=2;
        pen.beginPath();pen.arc(x,y,6.5,0,2*Math.PI);pen.stroke();
        const side=x>w*.68?-1:1;
        let y2=constrain(y+(below?27:-29));
        pen.beginPath();pen.moveTo(x+5*side,y+(below?5:-5));pen.lineTo(x+26*side,y2);pen.lineTo(x+34*side,y2);
        pen.stroke();pen.shadowBlur=0;pen.font='500 12px Plex';
        let size=pen.measureText(label).width+16;
        let base=side>0?x+34:x-34-size;
        let left=clamp(base,4,Math.max(4,w-size-4));
        y2=clamp(y2,15,h-15);
        pen.fillStyle='#07121df2';pen.fillRect(left,y2-12,size,24);
        pen.fillStyle=color;pen.fillText(label,left+8,y2+4);pen.restore()
    }
    function path(leader){
        const id=selected,off=cloud.index[id],dt=leader?.02:.1;
        const stop=leader?ref.stats.seconds:cloud.heads[3*id+1]/50;
        const to=leader?ref.path.length-1:cloud.heads[3*id]-1;
        const end=Math.min(clock,stop);
        const color=leader?mint:amber;
        pen.save();pen.beginPath();pen.strokeStyle=color;pen.lineWidth=2;
        let current;
        for(let j=0;j<=Math.min(to,Math.floor(end/dt));j++){
            const ptr=off+6*j;
            current=leader?position(...ref.path[j]):position(cloud.rows[ptr]*.01,cloud.rows[ptr+1]*.01,cloud.rows[ptr+2]*.02);
            pen.lineTo(...current)
        }
        if(!leader){
            current=position(...stage.here.subarray(id*3,id*3+3));pen.lineTo(...current)
        }
        pen.globalAlpha=.8;pen.strokeStyle='#081323';pen.lineWidth=4;pen.stroke();
        pen.globalAlpha=1;pen.strokeStyle=color;pen.lineWidth=2.1;pen.stroke();
        pen.restore();
        const label=leader?(clock>=stop?'CHAMPION · CAUGHT':'CHAMPION'):number(id);
        return [current[0],current[1],color,label,leader]
    }
    function pick(x,y){
        let delta=Infinity,winner=-1;
        const p=stage.here;
        for(let i=0;i<cloud.n;i++){
            let [a,b]=position(p[3*i],p[3*i+1],p[3*i+2]);
            let d=(a-x)**2+(b-y)**2;
            if(d<delta){winner=i;delta=d}
        }
        if(winner>=0&&delta<48*48)chooseIndex(winner)
    }
    function tick(now){
        if(!modal.open||!stage)return;
        resize();if(!w||!h)return;
        const dt=last?clamp((now-last)*.001,0,.09):0;last=now;
        if(play){
            clock=Math.min(max,clock+dt*rate);
            if(auto)azimuth+=dt*.102;
            if(clock>=max)setPlaying(false)
        }
        if(!dirty&&!play&&drawn)return;
        dirty=false;
        const done=stage.set(clock,clock/max,gpu.domElement.width,w/h);
        const dist=(590+Math.max(0,1.04-w/h)*393)/zoom;
        const z=146;
        look(stage.cam,w/h,[13+dist*Math.cos(elevation)*Math.sin(azimuth),-dist*Math.cos(elevation)*Math.cos(azimuth),z+dist*Math.sin(elevation)],[13,0,z],42,0);
        if(post)post(stage,{focus:dist,dof:0,contact:0,bloom:1.08,exposure:1.02,at:clock});
        else gpu.render(stage.scene,stage.cam);
        pen.clearRect(0,0,w,h);
        const a=path(false),b=champ&&path(true);
        icon(...a);if(b)icon(...b);
        let catches=0;
        for(let i=0;i<cloud.n;i++)if(cloud.heads[3*i+2]===1&&cloud.heads[3*i+1]<=clock*50)catches++;
        $('cloudCaught').textContent=catches.toLocaleString('en-US');
        $('cloudDone').textContent=done.toLocaleString('en-US');
        $('cloudTime').textContent='T+ '+clock.toFixed(2).padStart(5,'0');
        $('cloudSeek').value=Math.round(clock*50);drawn=true
    }
    const zoomBy=f=>{zoom=clamp(zoom*f,.58,2.65);dirty=true};
    $('cloudPlus').onclick=()=>zoomBy(1.22);
    $('cloudMinus').onclick=()=>zoomBy(1/1.22);
    $('cloudReset').onclick=reset;
    $('cloudRef').onclick=()=>{champ=!champ;$('cloudRef').setAttribute('aria-pressed',String(champ));dirty=true};
    $('cloudClose').onclick=()=>modal.close();
    $('cloudPrev').onclick=()=>chooseIndex(selected-1);
    $('cloudNext').onclick=()=>chooseIndex(selected+1);
    $('cloudFly').onclick=()=>{modal.close();fly({seed:0,gen:-2,cadet:selected,first:1})};
    $('cloudLeader').onclick=()=>{modal.close();fly({seed:0,gen:-1,first:1})};
    $('cloudSeek').oninput=e=>{clock=+e.target.value/50;setPlaying(false)};
    $('cloudPlay').onclick=()=>setPlaying(!play);
    $('cloudSpeed').onclick=()=>{rate=({1:2,2:4,4:.5,.5:1})[rate];$('cloudSpeed').textContent=rate+'×'};
    ink.onwheel=e=>{e.preventDefault();zoomBy(Math.exp(-.001*e.deltaY))};
    ink.onpointerdown=e=>{
        if(drag)return;
        drag={id:e.pointerId,x:e.clientX,y:e.clientY,a:azimuth,b:elevation,moved:false};
        ink.setPointerCapture(e.pointerId)
    };
    ink.onpointermove=e=>{
        if(!drag||drag.id!==e.pointerId)return;
        let dx=e.clientX-drag.x,dy=e.clientY-drag.y;
        if(!drag.moved&&Math.hypot(dx,dy)<4)return;
        drag.moved=true;azimuth=drag.a-dx*.0075;elevation=clamp(drag.b+dy*.007,-1.27,1.43);
        auto=false;dirty=true
    };
    ink.onpointerup=e=>{
        if(!drag||drag.id!==e.pointerId)return;
        let box=ink.getBoundingClientRect();
        if(!drag.moved&&drawn)pick(e.clientX-box.left,e.clientY-box.top);drag=null
    };
    ink.onlostpointercapture=()=>{drag=null};
    ink.onkeydown=e=>{
        if(e.key==='ArrowLeft')chooseIndex(selected-1);
        else if(e.key==='ArrowRight')chooseIndex(selected+1);
        else if(e.key===' ')setPlaying(!play);
        else if(e.key==='+'||e.key==='=')zoomBy(1.22);
        else if(e.key==='-')zoomBy(1/1.22);
        else return;
        e.preventDefault()
    };
    return {open,tick}
}
