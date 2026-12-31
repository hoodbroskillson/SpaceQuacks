import {T,engine,room,mix,clamp,pi,tau} from './kit.js';
import {cabin} from './duck.js';
import {range} from './range.js';
import {startup,getFlight,beginManual,stepManual,closeManual} from './data.js';
import {newTests} from './benchmark.js';
import {trainer,myPilot,repaintTraining} from './trainer.js';
import {annotate,eventAt,changeAt,markers} from './events.js';
import {initLab,loadLab,updateLab,report,fit} from './lab.js';
import {sounds,toggleAudio} from './sound.js';
const $=id=>document.getElementById(id),icon=(el,name)=>$(el).querySelector('use').setAttribute('href','#'+name);
const roundT=t=>String(Math.max(0,t).toFixed(2)).padStart(5,'0');
const shown=x=>Math.abs(x).toFixed(Math.abs(x)<1?2:1);
const fps=50;
let refreshTests,r,outside,inside,main,other,pair=false,tab='flight',running=true,swapped=false,
    rate=1,t=0,now=0,duration=0,auto=true,endTime=0,keys={},orbit=0,
    local={},cabinChoice=0,cam='track',tabRequest=0,loading=false,toastTimer=0,lastRender=0;
const labels={track:'Tracking',tower:'Ground',orbit:'Orbit',wide:'Wide',pins:'Catch arms',burn:'Engines',chase:'Overhead',base:'Launch pad',sky:'Telephoto'};
const ducks=['pilot','boots','grip','front','wide','side'],duckTitles=['Pilot cam','Pedal cam','Stick cam','Head-on','Cabin','Profile'];
const angleName=()=>labels[cam],reasons=['','Caught','Off target','Hard landing','Unstable','Tower strike','Lost control','Timed out'];
const reasonsLong=['','Catch confirmed','Pins out of range','Descent too fast','Tilt, drift or rotation outside limits','Tower collision','Flight envelope exceeded','Time expired'];
function toast(message){
    clearTimeout(toastTimer);$('toast').hidden=false;$('toast').textContent=message;
    toastTimer=setTimeout(()=>$('toast').hidden=true,2900)
}
function setRun(v){
    running=v;icon('playBtn',v?'pause':'play');
    if(!v&&main?.frames.length)sounds(main.frames[0],false);
    if(!v&&local.id)$('handGuide').hidden=false;
    if(v)$('toast').hidden=true
}
function resize(){
    let canvas=$('view'),w=canvas.clientWidth,h=canvas.clientHeight;
    const ratio=Math.min(2,devicePixelRatio||1,Math.sqrt(3100000/(w*h)));
    if(w>0&&h>0){r.setPixelRatio(ratio);r.setSize(w,h,false)}
}
function updateLabels(){
    $('angleName').textContent=swapped?duckTitles[cabinChoice]:angleName();
    $('duckName').textContent=pair?'Fixed map':swapped?angleName():duckTitles[cabinChoice];
    $('idName').textContent=params.weights?'My pilot':params.gen===-2?'Duck '+String((params.cadet||0)+1).padStart(5,'0'):pair?'Correction off':swapped?'Booster 01':main?.mode===3?'Manual pilot':main?.mode===2?'Unplugged':main?.mode===1?'Fixed steering':'Microduck 01';
    $('tagGen').textContent=main?.mode===3?'YOU':params.gen===-2?'ROOKIE':'GEN '+String(main?.gen||0).padStart(3,'0')
}
function setCamera(s){
    cam=s;updateLabels();
    $('lensmenu').hidden=true;
    for(const b of $('lensmenu').children)b.classList.toggle('active',b.dataset.cam===s)
}
function nextDuck(){
    cabinChoice=(cabinChoice+1)%ducks.length;updateLabels()
}
let params={seed:906,gen:-1,mode:0,level:1,turn:2,run:'flightline'};
let pointer=[0,0],lock=false;
function resetHands(){
    if(local.id)closeManual(local.id).catch(()=>{});
    local={held:0,pedal:0,flip:0,acc:0,ended:false};
    pointer=[0,0];$('throttler').value=0;keys={};
}
async function fly(options,compare=false,offset=0,play=true){
    if(loading)return;
    loading=true;
    try{
        setRun(false);
        resetHands();
        t=offset;pair=compare;swapped=false;endTime=0;
        $('flight').classList.toggle('pair',pair);
        params={gen:-1,mode:0,run:'flightline',level:1,...options};
        if(params.mode===3){
            let v=await beginManual(params);local.id=v.id;
            main={frames:[v.row],mode:3,gen:0,seed:params.seed,c:v.c||[],stats:{}};
            duration=21;rate=1;
        }else{
            main=await getFlight(params);duration=main.stats.seconds;
            if(compare)other=await getFlight({...params,mode:1});
        }
        tab='flight';
        $('handGuide').hidden=params.mode!==3;
        $('touch').hidden=params.mode!==3;
        $('seek').disabled=params.mode===3;
        $('pace').disabled=params.mode===3;
        $('pace').textContent=rate+'×';
        $('seek').max=Math.round(duration*fps);
        $('course').textContent=params.failure?'Stress test 0821':(pair?'Correction on · ':'Flight ')+String(main.seed).padStart(4,'0');
        if(params.exam)$('course').textContent='Pair '+(params.exam.i+1)+' · '+params.exam.count+(params.exam.count===1?' change':' changes');
        if(params.first)$('course').textContent=params.gen===-2?'First flight':'First course · Champion';
        if(params.suite)$('course').textContent=({normal:'Original',rewired:'1 switch',stress:'Stress',forty:'40 switches',eight:'8 switches',three:'3 switches'})[params.suite]+' · '+params.trial;
        annotate(main);markers(main,duration,$('marks'));
        $('flip').querySelector('span').textContent='Rewire';
        updateLabels();
        if($('flight').hidden)show('flight');
        resize();now=performance.now();setRun(play&&main.mode!==3);
        if(main.mode===3)toast('Press play or a flight key to start.');
    }finally{loading=false}
}
function interpolate(a,t){
    let x=clamp(t*fps+1e-7,0,a.length-1),i=Math.floor(x),p=a[i],q=a[Math.min(i+1,a.length-1)],f=x-i;
    return p.map((n,k)=>[20,21,22,26,40].includes(k)?n:mix(n,q[k],f))
}
function drawPanel(el,which,style,f,time){
    const rect=$(el).getBoundingClientRect(),container=$('view').getBoundingClientRect();
    let x=rect.left-container.left,y=container.bottom-rect.bottom,w=rect.width,h=rect.height;
    if(w<1||h<1)return;
    r.setViewport(x,y,w,h);r.setScissor(x,y,w,h);
    which.set(f,w/h,style,time,orbit);r.render(which.scene,which.cam)
}
function draw(f,t){
    r.setScissorTest(true);
    const [out,drone]=[cam,ducks[cabinChoice]];
    if(swapped){
        drawPanel('exterior',inside,drone,f,t);drawPanel('cabin',outside,out,f,t)
    }else{
        drawPanel('exterior',outside,out,f,t);
        if(pair){
            let b=interpolate(other.frames,t);
            drawPanel('cabin',outside,'track',b,t);
            $('tagGen').textContent=b[22]?reasons[b[22]].toUpperCase():Math.max(0,b[3]).toFixed(0)+' M';
        }else drawPanel('cabin',inside,drone,f,t)
    }
    r.setScissorTest(false);
}
function sensors(f){
    const [x,w,h]=fit($('scope')),s=Math.min(w,h)*.445;
    x.save();x.translate(w/2,h/2);
    x.fillStyle='#0a0f15';x.beginPath();x.arc(0,0,s,0,tau);x.fill();
    x.lineWidth=1;
    for(let j=0;j<2;j++){
        x.strokeStyle=j?'#26313e':'#455260';x.beginPath();x.arc(0,0,j?s*.55:s,0,tau);x.stroke();
    }
    for(let i=0;i<32;i++){
        let a=i*pi/16,fac=i%8?.94:.79;
        x.strokeStyle=i%8?'#415062':'#8494a8';
        x.beginPath();x.moveTo(s*fac*Math.cos(a),s*fac*Math.sin(a));x.lineTo(s*Math.cos(a),s*Math.sin(a));x.stroke()
    }
    x.strokeStyle='#3a4552';x.beginPath();x.moveTo(0,.78*s);x.lineTo(0,-.78*s);x.moveTo(-.78*s,0);x.lineTo(.78*s,0);x.stroke();
    let length=Math.max(1,Math.hypot(f[12],f[13])),dx=f[13]*s/length,dy=-f[12]*s/length;
    x.strokeStyle='#ffbd3d';x.lineWidth=2;x.beginPath();x.moveTo(0,0);x.lineTo(dx,dy);x.stroke();
    x.shadowBlur=12;x.shadowColor='#ffb52c';x.fillStyle='#ffbc37';x.beginPath();x.arc(dx,dy,5.2,0,tau);x.fill();
    x.restore();
    const [g,bw,bh]=fit($('bars'));
    for(let i=0;i<24;i++){g.fillStyle=i<Math.round(f[14]*24)?'#ffbc37':'#2e3945';g.fillRect(i*bw/24,0,bw/24-2,bh)}
    $('power').firstChild.nodeValue=Math.round(f[14]*100);
}
function instruments(f){
    let tail=t-f[0],ended=!!f[22],ok=f[22]==1,staging=f[3]>140?'Approach':f[3]>29?'Landing burn':f[3]>4?'Aligning':'Capture';
    $('readTime').textContent='T+ '+roundT(f[0]);
    $('height').textContent=shown(Math.max(f[3],0));$('speed').textContent=shown(f[6]);
    $('vertical').textContent=f[6]>0?'Ascent':'Descent';
    $('miss').textContent=shown(Math.hypot(f[23],f[24]));
    $('tilt').textContent=(Math.hypot(f[7],f[8])*180/pi).toFixed(1);
    $('stageStatus').textContent=ended?ok?'Secured':'Failed':staging;
    $('stageStatus').style.color=ended?ok?'var(--mint)':'var(--red)':'';
    if(!lock)$('seek').value=Math.round(f[0]*fps);
    $('seek').style.setProperty('--done',clamp(f[0]/duration)*100+'%');
    let e=eventAt(main,f[0]),hasShift=!!e,matched=f[40]===f[20],learned=main.mode===0&&matched&&hasShift;
    $('direction').textContent=main.mode==2?'Unplugged':hasShift?learned?'Remapped '+f[20]*90+'°':main.mode===1?'Fixed map':main.mode===3?'Rotated '+f[40]*90+'°':'Relearning…':f[20]?'Changed '+f[20]*90+'°':'Normal';
    $('direction').style.color=(!matched||main.mode===2)?'var(--red)':'var(--mint)';
    const popup=$('event'),moment=e?e.tick/fps:Infinity;
    popup.hidden=ended||!hasShift||f[0]-moment>1.65||main.mode===2;
    if(!popup.hidden){
        let elapsed=f[0]-moment;
        popup.classList.toggle('warning',!learned||elapsed<.22);
        popup.textContent=learned&&elapsed>.22&&e.correct!=null?'Map matched in '+((e.correct-e.tick)/fps).toFixed(2)+' s':f[40]?'Steering rotated '+f[40]*90+'°':'Original steering'
    }
    $('flip').disabled=ended||pair||main.mode===2||loading;
    $('flip').querySelector('span').textContent=hasShift?'Flip again':'Rewire';
    $('arrived').hidden=!ended||tail<.42;
    if(ended){
        $('resultTag').textContent=ok?'Flight complete':'Flight ended';
        $('resultTag').style.color=ok?'var(--mint)':'var(--red)';
        $('verdict').textContent=ok?'Booster caught':reasons[f[22]];
        $('outcome').textContent=ok?Math.round(Math.hypot(f[23],f[24])*1000)+' mm offset · '+Math.abs(f[6]).toFixed(2)+' m/s down':reasonsLong[f[22]];
        $('touch').hidden=true;$('handGuide').hidden=true
    }
    sensors(f);sounds(f,running,tail)
}
async function manual(elapsed){
    let u=local;
    if(!u.id||u.ended)return;
    u.acc+=elapsed*fps;
    if(u.busy||u.acc<1)return;
    let n=Math.min(8,Math.floor(u.acc));u.acc-=n;u.busy=true;
    const key=(k)=>keys[k]?1:0;
    const x=clamp(pointer[0]+key('KeyW')-key('KeyS'),-1,1),y=clamp(pointer[1]+key('KeyD')-key('KeyA'),-1,1);
    u.pedal=clamp(u.pedal+.025*n*(key('ArrowUp')-key('ArrowDown')));
    $('throttler').value=u.pedal*100;
    try{
        let change=u.flip;u.flip=0;
        let v=await stepManual({id:u.id,ticks:n,x,y,p:u.pedal,swap:change});
        if(local!==u)return;
        main.frames.push(...v.rows);t=main.frames.at(-1)[0];
        let prev=main.events.length;annotate(main);
        if(main.events.length!==prev)markers(main,duration,$('marks'));
        if(v.rows.at(-1)[22]){
            u.ended=true;u.id=null;duration=t;markers(main,duration,$('marks'));
            $('seek').max=Math.round(duration*fps);$('seek').disabled=false
        }
    }catch(e){setRun(false);toast(e.message)}
    finally{u.busy=false}
}
function animate(timestamp){
    requestAnimationFrame(animate);
    let elapsed=clamp((timestamp-now)/1000,0,.095);now=timestamp;
    if(loading||!main)return;
    if(tab==='lab'){if(timestamp-lastRender>40){updateLab(timestamp);lastRender=timestamp}return}
    if(tab!=='flight')return;
    if(running){
        if(main.mode===3&&!local.ended)manual(elapsed);
        else t+=elapsed*rate;
        if(t>duration+(auto?4.3:2.2)){
            if(auto){t=0;endTime=0}else{t=duration+2.2;setRun(false)}
        }
    }
    if(!running&&timestamp-lastRender<80)return;
    lastRender=timestamp;
    const f=interpolate(main.frames,t);
    draw(f,t);instruments(f)
}
function replay(){
    if(main.mode===3)return fly(params);
    t=0;setRun(true)
}
function toggle(){
    if(t>=duration&&!running)replay();else setRun(!running)
}
function rewire(){
    if($('flip').disabled)return;
    auto=false;
    if(main.mode===3){local.flip=((main.frames.at(-1)[40]+2)%4)||4;setRun(true);return}
    fly({...params,changes:changeAt(main,t)},false,t,true).catch(e=>toast(e.message))
}
function show(v){
    tab=v;auto=false;
    for(let k of ['flight','lab','report'])$(k).hidden=k!==v;
    for(const b of document.querySelectorAll('nav button'))b.classList.toggle('active',b.dataset.tab===v);
    if(v!=='flight')setRun(false);
    if(v==='lab'){repaintTraining();loadLab(params.run).catch(e=>toast(e.message))}
    if(v==='report'){refreshTests();report().catch(e=>toast(e.message))}
    if(v==='flight')resize();
}
function form(){
    let el=$('options'),wasRunning=false;
    $('settings').onclick=()=>{
        wasRunning=running;setRun(false);$('seed').value=params.seed;
        $('pilotChoice').value=params.weights&&myPilot().weights?'mine':params.gen===-2?'cadet':['winner','frozen','off','me'][params.mode];
        $('cadet').value=(params.cadet??6522)+1;
        $('pilotChoice').onchange();
        $('difficulty').value=params.level||1;
        $('eventChoice').value=params.turn||0;
        $('delay').value=main.c[12]!=null?Math.min(main.c[12]/50,12):4;
        $('delay').oninput();$('eventChoice').onchange(); el.showModal()
    };
    $('shuffle').onclick=()=>$('seed').value=Math.floor(Math.random()*1000);
    $('dismiss').onclick=()=>el.close();
    el.onclose=()=>{if(wasRunning)setRun(true)};
    $('shuffleCadet').onclick=()=>$('cadet').value=1+Math.floor(Math.random()*10000);
    $('pilotChoice').onchange=()=>{
        $('cadetNumber').hidden=$('cadet').disabled=$('pilotChoice').value!=='cadet';
        $('pilotNote').textContent={
        mine:'A pilot from your own training run or a loaded file.',
        winner:'The evolved pilot can identify four steering layouts during the flight.',
        frozen:'Same weights as the champion, with its steering memory switched off.',
        cadet:'Choose any of the original 10,000 pilots before selection.',
        off:'Both mechanical links are open. The motors still move.',
        me:'Use W A S D to move the duck’s head. Up and down change pedal pressure. Touch controls work too.'
    }[$('pilotChoice').value];
    };
    $('eventChoice').onchange=()=>$('delayLabel').hidden=$('delay').hidden=+$('eventChoice').value===0;
    $('delay').oninput=()=>$('delayval').textContent=(+$('delay').value).toFixed(2)+' seconds';
    $('flightForm').onsubmit=e=>{
        e.preventDefault();wasRunning=false;el.close();auto=false;
        let p=$('pilotChoice').value;
        fly({seed:+$('seed').value,...(p==='mine'?myPilot():{}),gen:p==='cadet'?-2:-1,cadet:+$('cadet').value-1,mode:({winner:0,mine:0,cadet:0,frozen:1,off:2,me:3})[p],turn:+$('eventChoice').value,level:+$('difficulty').value,swap:Math.round(+$('delay').value*50)}).catch(e=>toast(e.message))
    }
}

function portrait(target,f){
    const ratio=r.getPixelRatio(),gl=r.domElement;
    const w=Math.min(gl.width,300),h=Math.floor(w*.84);
    target.width=w;target.height=h;
    r.setScissorTest(true);r.setViewport(0,0,w/ratio,h/ratio);r.setScissor(0,0,w/ratio,h/ratio);
    inside.set(f,w/h,'pilot',.22);r.render(inside.scene,inside.cam);
    target.getContext('2d').drawImage(gl,0,gl.height-h,w,h,0,0,w,h);
    r.setScissorTest(false)
}
function bind(){
    refreshTests=newTests((q,p)=>fly(q,p).catch(e=>toast(e.message)));
    form();trainer(q=>{auto=false;fly(q).catch(e=>toast(e.message))});
    initLab((q,pair=false)=>{auto=false;fly(q,pair).catch(e=>toast(e.message))},portrait);
    for(let el of document.querySelectorAll('nav button'))el.onclick=()=>show(el.dataset.tab);
    $('compare').onclick=()=>fly({seed:906,turn:2},true);
    $('failure').onclick=()=>fly({seed:821,failure:1,level:1.7});
    $('playBtn').onclick=toggle;$('again').onclick=replay;$('flip').onclick=rewire;
    $('pace').onclick=()=>{
        rate=({1:2,2:.25,.25:.5,.5:1})[rate]||1;$('pace').textContent=rate+'×'
    };
    $('audio').onclick=()=>{
        let on=toggleAudio();icon('audio',on?'sound':'silent');$('audio').setAttribute('aria-label',on?'Mute flight sound':'Enable flight sound')
    };
    $('full').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen().catch(()=>toast('Fullscreen is unavailable.'));
    if(!document.fullscreenEnabled)$('full').hidden=true;
    $('seek').oninput=e=>{setRun(false);t=+e.target.value/fps;if(t>=duration)t=duration+.75;auto=false};
    $('seekbox').onclick=e=>{
        if(e.target===$('seekbox')&&!$('seek').disabled){t=clamp(e.offsetX/e.target.clientWidth)*duration;auto=false;setRun(false)}
    };
    for(let [id,label] of Object.entries(labels)){
        let btn=document.createElement('button');btn.innerHTML='<span>'+String($('lensmenu').children.length+1).padStart(2,'0')+'</span>'+label;btn.dataset.cam=id;
        btn.onclick=()=>setCamera(id);$('lensmenu').append(btn)
    }
    setCamera('track');
    $('angle').onclick=()=>{if(swapped)nextDuck();else $('lensmenu').hidden=!$('lensmenu').hidden};
    $('duckCam').onclick=()=>{if(pair)return;if(swapped)setCamera(Object.keys(labels)[(Object.keys(labels).indexOf(cam)+1)%9]);else nextDuck()};
    $('invert').onclick=()=>{if(pair)return;swapped=!swapped;updateLabels()};
    document.addEventListener('pointerdown',e=>{
        if(!e.target.closest('#angle,#lensmenu'))$('lensmenu').hidden=true;
        if(e.target.closest('footer'))auto=false
    });
    let drag;
    $('exterior').onpointerdown=e=>{
        if(e.target.closest('button,#lensmenu,#touch')||swapped)return;
        drag=e.clientX;$('exterior').setPointerCapture(e.pointerId)
    };
    $('exterior').onpointermove=e=>{
        if(drag==null)return;
        let dx=e.clientX-drag;if(cam!=='orbit'&&Math.abs(dx)<6)return;
        setCamera('orbit');orbit-=.009*dx;drag=e.clientX;$('exterior').classList.add('drag')
    };
    $('exterior').onlostpointercapture=()=>{drag=null;$('exterior').classList.remove('drag')};
    const j=$('joystick');
    function joystick(e){
        let b=j.getBoundingClientRect(),y=clamp((e.clientX-b.left-b.width/2)/30,-1,1),x=clamp((b.top+b.height/2-e.clientY)/30,-1,1);
        pointer=[x,y];j.firstChild.style.transform='translate('+y*30+'px,'+-x*30+'px)';
    }
    j.onpointerdown=e=>{j.setPointerCapture(e.pointerId);joystick(e);setRun(true)};
    j.onpointermove=e=>{if(j.hasPointerCapture(e.pointerId))joystick(e)};
    j.onlostpointercapture=()=>{pointer=[0,0];j.firstChild.style.transform=''};
    $('throttler').oninput=e=>{local.pedal=e.target.value/100;setRun(true)};
    addEventListener('keydown',e=>{
        if(e.altKey||e.metaKey||e.ctrlKey||$('options').open||tab!=='flight'||!main)return;
        if(main.mode===3&&['KeyW','KeyA','KeyS','KeyD','ArrowUp','ArrowDown'].includes(e.code)){
            keys[e.code]=true;e.preventDefault();if(!local.ended)setRun(true);return
        }
        if(e.repeat)return;
        if(e.code==='Escape')$('lensmenu').hidden=true;
        const key=({Space:'playBtn',KeyM:'audio',KeyF:'full',KeyR:'again',KeyX:'flip',KeyC:'duckCam'})[e.code];
        if(key){e.preventDefault();$(key).click();auto=false}
        if(e.code.startsWith('Digit')&&e.code!=='Digit0')setCamera(Object.keys(labels)[Number(e.key)-1]||'track')
    });
    addEventListener('keyup',e=>delete keys[e.code]);
    addEventListener('blur',()=>keys={});
    addEventListener('resize',resize);
    document.addEventListener('visibilitychange',()=>{if(document.hidden&&main)sounds(main.frames[0],false)});
}
async function init(){
    await Promise.all([startup(),document.fonts.ready,...['900 30px Barlow','600 30px Cond','500 13px Plex'].map(f=>document.fonts.load(f))]);
    r=engine($('view'));resize();
    $('bootlabel').textContent='Preparing the range';
    inside=cabin(room(r));outside=range(r);bind();
    await fly(params);
    draw(main.frames[0],0);instruments(main.frames[0]);
    $('boot').hidden=true;
    now=performance.now();
    requestAnimationFrame(animate);
}
init().catch(e=>{
    console.error(e);$('boot').hidden=false;$('bootlabel').textContent='Startup failed. '+e.message+'  Use a current browser with WebGL 2 and hardware acceleration.'
})
