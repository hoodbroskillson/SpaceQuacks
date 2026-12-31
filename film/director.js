import {T,V,engine,room,look,pi,tau,clamp,mix,smooth} from '../web/kit.js';
import {cabin} from '../web/duck.js';
import {range} from '../web/range.js';
import {unpack} from '../web/flock.js';
import {fresh,output,src,sample} from './shared.js';
import {optics} from './optics.js';
import {redo} from './remix.js';
import {replay} from './proof.js';
import {story} from './story.js';
import {ensemble} from './sweep.js';
import {mosaic} from './mosaic.js';
import {typeset,fmt,snow,warm,bad,ice,ink} from './type.js';
await fresh();
const {width:W,hi,proof,fps,remix}=window.cfg;
const H=proof?Math.round(W*9/16):Math.round(W*1.25);
output.width=W;output.height=H;
const width=proof?1920:1080,height=proof?1080:1350;
const ctx=output.getContext('2d',{alpha:false,desynchronized:false});
ctx.setTransform(W/width,0,0,H/height,0,0);ctx.imageSmoothingQuality='high';
const R=engine(document.createElement('canvas'),false);
R.setSize(W,H,false);
const [data,bin]=await Promise.all([fetch(src('flightData.json')).then(x=>x.json()),fetch(src('first.bin')).then(x=>x.arrayBuffer())]);
const swarm=unpack(bin);
const inside=cabin(room(R)),earth=range(R,hi);
const post=optics(R,W,H,hi);
window.renderer=R;
function panel(pilot,rec,t,camera,settings={},rect=[0,0,width,height],capture=null){
    const f=sample(rec,t);
    const [l,y,w,h]=rect;
    const stage=pilot?inside:earth;
    let aspect=w/h;
    if(pilot&&typeof camera==='function'){
        stage.set(f,aspect,'pilot',t);
        camera(stage.cam,null,f,t,aspect)
    }else stage.set(f,aspect,camera,t,settings.orbit||0);
    post(stage,{focus:pilot?283:145,dof:pilot?.013:.0026,contact:pilot?.79:.48,bloom:pilot?.75:.64,exposure:pilot?1.14:1.08,at:t,...settings});
    (capture?capture.getContext('2d'):ctx).drawImage(R.domElement,l,y,w,h);
    return f
}
const birdStyles=['lens','pilot','boots','widein','side','grip','front'];
function inspect(shot){
    let [style,sec,which='hero',...options]=shot.split('_');
    const rec=data[which]||data.founders[which];
    const settings=Object.fromEntries(options.map(x=>x.split('=' )).map(([k,v])=>[k,+v]));
    panel(birdStyles.includes(style),rec,+sec,style==='widein'?'wide':style,settings)
}
const type=typeset(ctx,width,height);
const {rect,circ,line,gradient,letter,mono,title,label,mark,slate,bottom,tag,bracket}=type;
let fleet,album;
const {hero,founders,twin,off}=data;
const renderStory=story(ctx,panel,type,data),renderPair=replay(ctx,panel,type,data);
const renderRotation=redo(ctx,panel,type,data,()=>cabin(room(R),true));
function cut(t){
    if(remix){renderRotation(t);return}
    if(proof){renderPair(t);return}
    if(t<2.4){
        album(t);
        slate('MICRODUCK');
        title('I TRAINED 10,000',52,1091,123,snow);
        title('ROBOT DUCKS',48,1230,159,warm);
    }else if(t<4.45){
        let u=(t-2.4)/2.05;
        const f=panel(false,hero,6.35+2.28*u,(cam,hull,f,t)=>{
            let {x,y,z}=hull.position,a=.77-.43*u,d=138-14*u;
            look(cam,.8,[x+d*Math.sin(a),y-d*Math.cos(a),z+28-19*u],[x-10,y,z-11],48,.025*(1-u));
        });
        slate('TOWER CATCH');
        bottom('TO LAND','A ROCKET.',warm,1231,161);
    }else if(t<6.15){
        const b=founders[6522],u=(t-4.45)/1.7,at=b.stats.seconds+(t-5.4)*1.25;
        panel(false,b,at,(cam,hull,f,t)=>{
            let {x,y,z}=hull.position,a=.38+.1*u;
            let shake=clamp(t-8.04)*Math.exp(-5*(t-8.04))*11;
            look(cam,.8,[x+126*Math.sin(a),y-126*Math.cos(a),z+8-6*u],[x-6+shake*Math.sin(t*63),y,z-13+shake*Math.sin(t*70)],46-.5*u,-.024)
        });
        slate('PILOT 06523','FIRST FLIGHT',t<5.4?warm:bad);
        if(t>5.4){gradient(830,1350);tag('TOWER STRIKE',55,1225,bad,39)}
    }else if(t<8.7){
        let u=(t-6.15)/2.55;
        fleet??=ensemble(swarm);
        let frame=1.5+19.5*Math.pow(u,1.44);
        let done=fleet.set(frame,u,W,.8);
        post(fleet,{focus:573,dof:.002,contact:0,bloom:1.42,at:t});
        ctx.drawImage(R.domElement,0,0,1080,1350);
        slate('FIRST FLIGHTS','10,000 PILOTS');
        gradient(947,1350);
        if(u<.44)title('10,000 ATTEMPTS',51,1230,121,snow);
        else title('0 CATCHES',47,1230,168,bad);
    }else renderStory(t)
}
if(!proof&&!remix&&window.cfg.mosaic!==false)album=await mosaic(ctx,panel,type,founders[94]);
window.snapshot=(arg)=>{
    ctx.save();
    ctx.fillStyle='#070b11';ctx.fillRect(0,0,width,height);
    if(arg==='cover'||arg==='clean')renderRotation(.98,arg);
    else if(/^r[0-9]/.test(arg))renderRotation(Number(arg.slice(1)));
    else if(isNaN(arg))inspect(arg);else cut(Number(arg));
    ctx.restore();
    if(R.getContext().isContextLost())throw Error('WebGL context lost');
    return output.toDataURL('image/jpeg',hi?.987:.962).split(',')[1]
};
window.duration=proof?17.4:remix?20.4:31.2;
window.ready=true;
