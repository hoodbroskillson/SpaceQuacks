import {trainingAssets} from './data.js';
import {pool} from './pool.js';
import {settings,evolve} from './evolve.js';
const $=name=>document.getElementById(name),fmt=x=>Number(x).toLocaleString('en-US');
const threads=Math.max(1,Math.min(8,Math.floor((navigator.hardwareConcurrency||4)*.62)));
let current=null,running=null;
function config(){
    const q=settings[$('profile').value];
    const steps=q.founders*q.tests+q.pop*((q.gens-1)*q.tests+2*(q.gens-Math.ceil(.6*q.gens)));
    $('coachTip').textContent=fmt(steps)+' training flights plus validation and a fresh 128-flight test. Uses '+threads+' CPU worker'+(threads===1?'':'s')+'. '+(q.gens>30?'Large runs can take a while. ':'')+'Keep this tab open and save your pilot before closing it.';
    return steps
}
export const myPilot=()=>current?.best?{weights:current.best.weights,trained:current.best.generation}:{};
function plot(){
    let panel=$('trainingChart');
    if(!panel.clientWidth)return;
    const d=Math.min(2,devicePixelRatio||1),w=panel.clientWidth,h=panel.clientHeight;
    panel.width=Math.round(d*w);panel.height=Math.round(d*h);
    const x=panel.getContext('2d');x.scale(d,d);
    const total=settings[current?.profile||'quick'].gens;
    const yy=y=>(h-22)*(1-y)+10;
    x.strokeStyle='#2a3540';x.font='11px Plex';x.fillStyle='#879aaf';
    for(let i of [0,.5,1]){
        let y=yy(i);x.fillText(Math.round(i*100)+'%',0,y+3);
        x.beginPath();x.moveTo(40,y);x.lineTo(w,y);x.stroke()
    }
    if(!current?.history?.length)return;
    for(let test of [false,true]){
        x.lineWidth=2.2;x.beginPath();x.fillStyle=x.strokeStyle=test?'#69efd1':'#ffbc37';
        let tx,ty;
        current.history.forEach((o,k)=>{
            tx=40+(w-45)*k/(total-1);ty=yy(test?o.validationHits/current.valid:o.hits/o.attempts);x.lineTo(tx,ty)
        });
        x.stroke();x.beginPath();x.arc(tx,ty,3,0,Math.PI*2);x.fill()
    }
}
function actions(){
    const yes=!!current?.best;
    $('savePilot').hidden=$('flyPilot').hidden=$('myOption').hidden=$('myOption').disabled=!yes;
    $('myOption').textContent=yes?'My pilot · gen '+current.best.generation:'My pilot';
    $('loadPilot').disabled=$('profile').disabled=$('seedCoach').disabled=!!running;
    $('startCoach').hidden=!!running;$('stopCoach').hidden=!running;
    $('openCoach').firstChild.nodeValue=running?'Training… ':'Train pilots ';
    $('startCoach').textContent=yes?'Train again':'Start training'
}
function display(){
    if(!current)return;
    const {best,history,test,flights}=current;
    $('coachActive').hidden=false;
    $('classStats').textContent=test?'Best pilot from generation '+best.generation+' caught '+test.hits+' of '+test.cases+' new test flights.':
        best?'Leader from generation '+best.generation+' caught '+best.hits+' of '+best.valid+' validation flights.':'Running the first generation…';
    if(best){
        const imported=!history.length;
        const tag=imported?'Saved native pilot':history.length+' generations';
        $('coachCaption').textContent=tag+' · '+fmt(flights)+' training flights'+(current.seed?' · Seed '+current.seed:'');
        $('trainingChart').hidden=$('trainingChart').nextElementSibling.hidden=imported;
        const p=imported?100:Math.min(100,100*history.length/(settings[current.profile]?.gens||1));
        $('filled').style.width=p+'%';$('coachPercent').textContent=Math.floor(p)+'%'
    }
    plot();actions()
}
function warning(msg){
    $('coachWarning').hidden=false;$('coachWarning').textContent=msg;
}
function reveal(open){
    $('courseLab').hidden=$('archiveName').hidden=!open;
    $('openCoach').setAttribute('aria-expanded',String(open));if(open)plot()
}
export function trainer(fly){
    $('openCoach').onclick=()=>reveal($('courseLab').hidden);
    $('profile').onchange=config;config();
    $('loadPilot').onclick=()=>$('pilotFile').click();
    $('flyPilot').onclick=()=>{if(current?.best)fly({seed:906,turn:2,...myPilot()})};
    $('savePilot').onclick=()=>{
        if(!current?.best)return;
        const el=document.createElement('a'),blob=new Blob([JSON.stringify({format:'spacequacks-v1',...current,weights:current.best.weights},null,2)],{type:'application/json'});
        el.href=URL.createObjectURL(blob);el.download='SpaceQuacks-pilot-'+(current.seed||'native')+'-gen-'+current.best.generation+'.json';
        el.click();setTimeout(()=>URL.revokeObjectURL(el.href),2000)
    };
    $('pilotFile').onchange=async e=>{
        const f=e.target.files?.[0];if(!f)return;
        try{
            if(f.size>1000000)throw Error();
            let q=JSON.parse(await f.text());
            if(!Array.isArray(q.weights)||q.weights.length!==26||!q.weights.every(v=>Number.isFinite(v)&&Math.abs(v)<=100))throw Error();
            if(q.format==='spacequacks-v1'&&Object.hasOwn(settings,q.profile)&&Array.isArray(q.history)&&q.history.length<=161&&
                q.history.every(v=>Number.isFinite(v?.hits)&&v.attempts>0&&Number.isFinite(v?.validationHits))&&q.best&&Number.isInteger(q.best.generation)&&Number.isInteger(q.seed)&&q.valid>0){
                current={seed:q.seed,profile:q.profile,flights:q.flights,history:q.history,valid:q.valid,best:{...q.best,weights:q.weights},test:q.test,first:q.first,count:q.count,validation:q.validation};
                if(q.seed>0&&q.seed<=2147483647){$('profile').value=q.profile;$('seedCoach').value=q.seed;config()}
            }else if(Number.isInteger(q.generation)){
                current={seed:0,profile:'full',flights:Number(q.training_flights)||0,history:[],valid:64,best:{generation:q.generation,weights:q.weights,hits:q.validation_hits||0,valid:q.validation_count||64}}
            }else throw Error();
            $('coachStatus').textContent='Loaded';$('coachWarning').hidden=true;display()
        }catch{warning('Choose a SpaceQuacks pilot JSON file with 26 finite weights.')}
        e.target.value=''
    };
    $('stopCoach').onclick=()=>{
        const job=running;running=null;job?.workers?.close();
        $('coachStatus').textContent='Stopped';
        if(!current?.best)current=job?.previous??null;
        if(current?.best)display();else $('coachActive').hidden=true;
        actions()
    };
    $('coachForm').onsubmit=async e=>{
        e.preventDefault();if(running)return;
        const job=running={},profile=$('profile').value,seed=+$('seedCoach').value;
        const total=config();
        $('coachActive').hidden=false;$('coachWarning').hidden=true;
        const previous=job.previous=current;
        $('trainingChart').hidden=$('trainingChart').nextElementSibling.hidden=false;
        current={seed,profile,history:[]};
        $('coachStatus').textContent='Starting';$('filled').style.width='0%';
        $('coachCaption').textContent='Creating physics workers';$('coachPercent').textContent='0%';
        display();
        const active=()=>job===running;
        function notify(q){
            if(!active())return;
            $('coachStatus').textContent=q.phase==='finished'?'Complete':q.phase==='selecting'?'Validating':'Training';
            if(q.best){
                current={seed,profile,flights:q.flights,count:q.count,history:q.history,validation:q.validation,valid:q.valid,best:q.best,first:q.first,test:q.test};display();
                if(q.gen===settings[profile].gens-1&&!q.test)$('coachStatus').textContent='Testing'
            }
            if(q.phase==='flying'||q.phase==='selecting'){
                $('coachCaption').textContent='Gen '+String(q.gen).padStart(3,'0')+' · '+fmt(q.flights)+' / '+fmt(total)+' flights';
                $('filled').style.width=100*q.flights/total+'%';$('coachPercent').textContent=Math.floor(100*q.flights/total)+'%'
            }
        }
        try{
            const assets=await trainingAssets();if(!active())return;
            job.workers=pool(assets,threads);
            await job.workers.boot();if(!active())return;
            await evolve({seed,profile,score:job.workers.score,active,notify})
        }catch(err){
            if(active()){
                $('coachStatus').textContent='Stopped';
                warning('Training stopped. '+err.message);
                if(!current?.best){current=previous;$('coachActive').hidden=!current;if(current)display()}
            }
        }finally{
            job.workers?.close();
            if(active()){
                running=null;actions()
            }
        }
    };
    addEventListener('resize',()=>{if(!$('lab').hidden)plot()})
}
export function repaintTraining(){if(!$('courseLab').hidden)plot()}
