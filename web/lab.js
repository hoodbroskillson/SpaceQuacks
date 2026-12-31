import {explorer} from './explore.js';
import {historyData,swarmData,classData} from './data.js';
import {flightCloud,unpack} from './flock.js';
const $=id=>document.getElementById(id);
let space,hist,flock,start=0,selection,run='flightline',last=0,busy=false,poses,portrait,rosterOffset=-1;
let request=0,fetching=false;
const fmt=n=>n.toLocaleString('en-US');
export function fit(el){
    let scale=Math.min(window.devicePixelRatio||1,2);
    let w=Math.round(el.clientWidth*scale),h=Math.round(el.clientHeight*scale);
    if(el.width!==w||el.height!==h){el.width=w;el.height=h}
    let x=el.getContext('2d');x.setTransform(scale,0,0,scale,0,0);x.clearRect(0,0,w,h);
    return [x,w/scale,h/scale]
}
function chart(){
    let [c,w,h]=fit($('learning')),p=hist.progress,N=Math.max(p.length-1,1);
    let lx=40,rx=w-9,by=h-18,ty=8;
    const xx=i=>lx+i*(rx-lx)/N, yy=v=>by-v*(by-ty);
    c.lineWidth=1;c.strokeStyle='#303842';c.font='10px Plex';c.fillStyle='#97a6bb';
    for(let k=0;k<=4;k++){
        let y=yy(k*.25);c.fillText(k*25+'%',1,y+3);c.beginPath();c.moveTo(lx,y);c.lineTo(rx,y);c.stroke();
        c.textAlign='center';c.fillText(Math.floor(N*k/4),xx(Math.floor(N*k/4)),h-2);c.textAlign='left'
    }
    const series=[s=>s.catches/s.attempts,s=>s.validation_hits/s.validation_count];
    for(let j=0;j<2;j++){
        c.lineWidth=1.7;c.strokeStyle=j?'#69efd1':'#ffbc37';c.beginPath();
        p.forEach((s,i)=>c.lineTo(xx(i),yy(series[j](s))));c.stroke();
        if(!j){
            let gradient=c.createLinearGradient(0,ty,0,by);gradient.addColorStop(0,'#ffbc3727');gradient.addColorStop(1,'#ffbc3701');
            c.lineTo(rx,by);c.lineTo(lx,by);c.closePath();c.fillStyle=gradient;c.fill()
        }
    }
    c.strokeStyle='#b9c0ce';c.lineWidth=1;c.setLineDash([3,3]);c.beginPath();c.moveTo(xx(selection),ty);c.lineTo(xx(selection),by);c.stroke();c.setLineDash([]);
    for(let j=0;j<2;j++){
        c.fillStyle=j?'#69efd1':'#ffbc37';c.beginPath();c.arc(xx(selection),yy(series[j](p[selection])),4,0,Math.PI*2);c.fill()
    }
}
function showGen(i){
    selection=Math.max(0,Math.min(hist.progress.length-1,i));let s=hist.progress[selection];
    $('gen').value=selection;
    $('genN').textContent='GEN '+String(selection).padStart(3,0);
    $('gen').style.setProperty('--done',(100*selection/Math.max(1,hist.progress.length-1))+'%');
    $('genDetails').textContent=fmt(s.catches)+' catches in '+fmt(s.attempts)+' training flights. This generation’s top pilot caught '+s.validation_hits+' of 64 validation flights.';
    chart()
}
export async function loadLab(experiment='flightline',refresh=false){
    let ticket=++request;
    const keep=hist&&hist.run===experiment;
    if(!keep)$('gen').disabled=$('flyGen').disabled=true;
    fetching=true;last=performance.now();
    let next;
    try{next=await historyData(experiment)}finally{if(ticket===request)fetching=false}
    if(ticket!==request)return;
    hist=next;run=experiment;
    $('gen').disabled=$('flyGen').disabled=false;
    let p=hist.progress,end=p.at(-1);
    $('runlist').replaceChildren(...hist.experiments.map(n=>new Option(n==='flightline'?'Flight school 01':n,n,false,n===run)));
    $('runlist').hidden=hist.experiments.length<=1;
    $('jobState').textContent=p.length<hist.options.generations?'In progress':'Complete';
    const stats={'Founding pilots':fmt(p[0].candidates),'Generations':fmt(p.length),'Training flights':fmt(end.training_flights),'Best pilot':'Gen '+hist.leader};
    $('popnums').innerHTML=Object.entries(stats).map(([k,v])=>'<article><small>'+k+'</small><strong>'+v+'</strong></article>').join('');
    $('gen').max=end.generation;$('genmax').textContent=end.generation;
    showGen(keep?selection:hist.leader);
    if(!flock){flock=unpack(await swarmData())}
    if(!refresh){
        start=performance.now();
        if(!poses)poses=new Float32Array(await classData());
        roster();$('openCloud').disabled=false;
    }
}
function roster(){
    if(!poses||!$('student').checkValidity())return;
    let selected=Number($('student').value)-1;
    let n=innerWidth<620?4:innerWidth<850?6:8;
    let offset=Math.min(10000-n,Math.max(0,selected-Math.floor(n/2)));
    if(rosterOffset===offset&&$('portraits').children.length===n){
        for(const item of $('portraits').children)item.classList.toggle('picked',+item.dataset.index===selected);
        return
    }
    rosterOffset=offset;
    $('portraits').replaceChildren();
    for(let i=offset;i<offset+n;i++){
        let f=Array(41).fill(0),a=i*10;
        f[0]=.22;f[11]=poses[a];f[14]=poses[a+1];
        for(let k=0;k<8;k++)f[28+k]=poses[a+2+k];
        const button=document.createElement('button'),pic=document.createElement('canvas'),name=document.createElement('span');
        button.className='photo'+(i===selected?' picked':'');
        button.dataset.index=i;
        name.textContent='#'+String(i+1).padStart(5,'0');
        button.title='Replay pilot '+(i+1);
        button.append(pic,name);$('portraits').appendChild(button);portrait(pic,f)
    }
}
export function initLab(fly,draw){
    portrait=draw;
    space=explorer(fly,i=>{$('student').value=i+1;roster()});
    $('openCloud').onclick=()=>space.open(flock,hist.reference,$('student').checkValidity()?+$('student').value-1:6522);
    const watch=i=>fly({seed:0,gen:-2,cadet:i,first:1});
    $('portraits').onclick=e=>{
        let target=e.target.closest('button');
        if(!target)return;
        $('student').value=+target.dataset.index+1;roster();watch(+target.dataset.index)
    };
    $('student').onchange=()=>{rosterOffset=-1;roster()};
    $('randomStudent').onclick=()=>{$('student').value=1+Math.floor(Math.random()*10000);$('student').onchange()};
    $('classform').onsubmit=e=>{e.preventDefault();watch(Number($('student').value)-1)};
    $('suite').onchange=()=>{
        let n=['normal','rewired'].includes($('suite').value)?2048:1024;
        $('trial').max=n;
        if(+$('trial').value>n)$('trial').value=n;
        $('trialHint').textContent='Trial (1–'+fmt(n)+')'
    };
    $('chooseTrial').onsubmit=e=>{
        e.preventDefault();
        const suite=$('suite').value;
        fly({suite,trial:+$('trial').value,seed:906,level:suite==='stress'?1.7:1},e.submitter?.id==='duoTrial')
    };
    $('gen').oninput=()=>showGen(+$('gen').value);
    $('learning').onclick=e=>hist&&showGen(Math.round((e.offsetX-40)/Math.max(1,$('learning').clientWidth-49)*(hist.progress.length-1)));
    $('swarmPlay').onclick=$('flock').onclick=()=>start=performance.now();
    $('runlist').onchange=e=>loadLab(e.target.value);
    $('flyGen').onclick=()=>fly({seed:906,gen:selection,mode:0,run,level:1,turn:2});
    addEventListener('resize',()=>{if(hist&&!$('lab').hidden){chart();roster()}})
}
export function updateLab(now){
    if(!flock||!hist)return;
    if($('cloud').open){space.tick(now);return}
    if(now-last>6000&&!busy&&!fetching&&!window.SQ){
        last=now;busy=true;loadLab(run,true).catch(()=>{$('jobState').textContent='Offline'}).finally(()=>busy=false)
    }
    let [ctx,w,h]=fit($('flock'));
    let t=(now-start)*.002%(flock.duration+2);
    let ended=flightCloud(ctx,flock,t,w,h,{span:2.4,mag:1.06});
    $('swarmcap').textContent='T+ '+t.toFixed(1)+' s   /   '+fmt(ended)+' of '+fmt(flock.n)+' finished'
}
export async function report(){
    let data=await historyData('flightline'),report=data.verified;
    if(!report){$('tests').textContent='Verification is running. Check back after training.';return}
    let names={normal:'Original controls',rewired:'Steering changed',frozen:'Correction disabled',disconnected:'Controls unplugged',stress:'High winds + wider starts'};
    let rows=Object.entries(report.results).map(([k,v])=>'<tr><td>'+names[k]+'</td><td>'+fmt(v.caught)+' / '+fmt(v.n)+'</td><td class="'+(v.rate>.5?'pass':'fail')+'">'+(100*v.rate).toFixed(1)+'%</td><td>'+v.median_miss_m.toFixed(3)+' m</td></tr>').join('');
    $('tests').innerHTML='<table><thead><tr><th>Test condition</th><th>Catches</th><th>Rate</th><th>Median offset</th></tr></thead><tbody>'+rows+'</tbody></table><p>The first four tests share '+fmt(report.results.normal.n)+' fresh starts. Steering rotates by 90°, 180° or 270° without warning in the last three of those tests. The stress test increases wind, tilt and lateral starting errors by 70%.</p>';
    if(data.gauntlet){
        const list=Object.values(data.gauntlet.tests);
        let rows=list.map(v=>'<tr><td>'+v.planned+'</td><td class="pass">'+fmt(v.caught)+' / '+fmt(v.n)+'</td><td class="fail">'+fmt(v.fixed_caught)+' / '+fmt(v.n)+'</td><td>'+fmt(v.inferred)+' / '+fmt(v.events)+'</td></tr>').join('');
        $('switchstats').innerHTML='<table><thead><tr><th>Switches</th><th>Correction on</th><th>Off</th><th>Maps matched</th></tr></thead><tbody>'+rows+'</tbody></table><p>A map counts as matched when the pilot’s estimate agrees with it for at least one simulation step before the next change. A duck can catch without matching every map.</p>';
    }
    $('explain').innerHTML='<article class="labpanel"><h3>How the pilot works</h3><p>Each duck inherits 26 numbers. Twenty steer and brake. Six update its memory of how the stick moves the booster. Selection uses flight scores, without examples of correct moves. The pilot reads simulated telemetry and knows the four possible steering layouts.</p><p>Four simulated servos move the neck, head and ankle. A socket clips the beak to the sprung stick. A separate pedal reads the foot. The pilot has no direct engine command.</p></article><article class="labpanel"><h3>What counts as a catch?</h3><p>The pins must cross within 1.3 m of the target at less than 3.2 m/s down and 1.8 m/s sideways. Tilt must stay below 0.07 rad (about 4°) and rotation below 0.13 rad/s at contact.</p><p>The only stress-test loss was trial 821. It arrived tilted 4.16°, just beyond the cutoff.</p><p>This is a simplified tower-catch game with a seated Microduck in MuJoCo. The booster uses two tilt axes, a throttle and a gust field. Tower contact is scored by those limits. No physical robot or flight hardware has been tested.</p></article>'
}
