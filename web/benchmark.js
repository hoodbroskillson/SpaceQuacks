import {trainingAssets,historyData} from './data.js';
import {weather,random} from './evolve.js';
import {pool} from './pool.js';
import {myPilot} from './trainer.js';
const $=x=>document.getElementById(x);
const q=x=>Number($(x).value);
const names=['','Catch','Off target','Hard landing','Unstable','Tower strike','Lost control','Timed out'];

// A seed chooses both the starting conditions and an independent sequence of
// switches. Every new event changes the current mapping by 1, 2 or 3 turns.
export function drawCases(seed,n,count,level){
    const variate=random(seed^0x761340bf);
    const pick=(a,b)=>Math.floor(a+variate()*(b-a));
    return weather(seed,n,false).map(course=>{
        for(const i of [0,1,2,3,4,5,8,9])course[i]*=level;
        const ticks=count===1?[course[12]]:count===3?[pick(130,190),pick(265,343),pick(420,520)]:
            Array.from({length:count},(_,i)=>count===8?104+60*i+pick(-12,13):112+11*i+pick(-2,3));
        let dir=0;
        const program=ticks.map(t=>{dir=(dir+pick(1,4))%4;return [t,dir||4]});
        return {course,program}
    })
}
export function newTests(fly){
    let job=null,rows=[],settings={},hits=[],done=0;
    const shuffle=()=>$('trySeed').value=1+Math.floor(Math.random()*2147483646);
    shuffle();$('tryMix').onclick=shuffle;
    function refresh(){
        if(job)return;
        const fromUser=myPilot();
        $('mineTest').disabled=!fromUser.weights;
        $('mineTest').textContent=fromUser.weights?'My pilot · '+fromUser.trained:'My pilot';
        if(!fromUser.weights)$('tryPilot').value='leader'
    }
    $('bench').ontoggle=refresh;
    function buttons(){
        const active=!!job;
        for(const selector of $('newTest').querySelectorAll('select,input,button:not(#stopTest)'))selector.disabled=active;
        $('runTest').hidden=active;$('stopTest').hidden=!active;
        $('tryExport').disabled=$('tryFly').disabled=$('tryWhich').disabled=!done||active;
        refresh()
    }
    function render(){
        for(let k of [0,1])$(k?'tryOff':'tryOn').textContent=hits[k]+' / '+done;
        $('tryStatus').textContent=done+' / '+rows.length+' PAIRS'
    }
    function receive(i,out){
        rows[i].scores=out;
        for(let k=0;k<2;k++){
            const y=out[k][0];hits[k]+=y;
            const cell=$(k?'tryOffBar':'tryOnBar').children[i];
            cell.className=y?'yes':'no';cell.title='Pair '+(i+1)+' · '+names[out[k][7]];
        }
        done++;render()
    }
    function finish(){
        if(!job)return;
        job.workers?.close();job=null;
        const options=[];
        for(let i=0;i<rows.length;i++){
            if(!rows[i].scores)continue;
            const [a,b]=rows[i].scores;
            const option=new Option((i+1)+' · '+names[a[7]]+' / '+names[b[7]],String(i));
            options.push(option)
        }
        $('tryWhich').replaceChildren(...options);
        $('tryStatus').textContent=done===rows.length?'COMPLETE · '+done+' PAIRS':'STOPPED · '+done+' PAIRS';
        buttons()
    }
    $('stopTest').onclick=finish;
    $('newTest').onsubmit=async e=>{
        e.preventDefault();if(job)return;
        const mine=$('tryPilot').value==='mine',pilot=mine?myPilot():null;
        if(mine&&!pilot.weights){refresh();return}
        const seed=q('trySeed'),count=q('trySwitch'),n=q('tryCount'),level=q('tryLevel');
        const active=job={};done=0;hits=[0,0];rows=drawCases(seed,n,count,level);
        const name=mine?'My pilot':'Champion';
        $('tryError').hidden=true;$('trialResults').hidden=false;
        $('tryWhich').replaceChildren();
        $('tryTitle').textContent=name+' · Seed '+seed+' · '+count+(count===1?' change':' changes')+' · '+level+'×';
        for(const k of ['tryOnBar','tryOffBar'])$(k).replaceChildren(...rows.map(()=>document.createElement('i')));
        buttons();render();
        try{
            const [assets,arc]=await Promise.all([trainingAssets(),mine?null:historyData('flightline')]);
            if(active!==job)return;
            const weights=mine?pilot.weights:arc.leaderWeights;
            settings={mine,generation:mine?pilot.trained:arc.leader,seed,count,n,level,weights};
            active.workers=pool(assets,Math.min(6,Math.max(1,Math.floor((navigator.hardwareConcurrency||4)/2))));
            await active.workers.boot();if(active!==job)return;
            await active.workers.pairs(weights,rows,(i,s)=>{if(active===job)receive(i,s)})
        }catch(e){
            if(active===job){$('tryError').hidden=false;$('tryError').textContent='Test stopped. '+e.message}
        }finally{if(active===job)finish()}
    };
    $('tryFly').onclick=()=>{
        const i=q('tryWhich');
        if(job||!rows[i]?.scores)return;
        const {program,course}=rows[i];
        fly({seed:906,level:settings.level,exam:{...settings,i,program,course}},true)
    };
    $('tryExport').onclick=()=>{
        if(job||!done)return;
        const {mine,generation,seed,count,n,level,weights}=settings;
        const source=mine?'my_pilot':'featured';
        const header=['seed','pairs','switch_count','level','source','generation','trial','correction','caught','score','time_s','miss_m','drift_m_s','descent_m_s','tilt_deg','reason','height_m','max_socket_m','first_switch_s','first_match_s','engine_integral','control_variation','course','switches_tick_map','weights'];
        const text=[header.join(',')];
        rows.forEach(({course,program,scores},i)=>{
            if(!scores)return;
            for(let k of [0,1])text.push([seed,n,count,level,source,generation,i+1,k?'off':'on',...scores[k],course.join(' '),program.map(p=>p.join('.')).join(' '),weights.join(' ')].join(','))
        });
        const a=document.createElement('a');
        a.href=URL.createObjectURL(new Blob([text.join('\r\n')+'\r\n'],{type:'text/csv'}));
        a.download='SpaceQuacks-pairs-'+seed+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),4000)
    };
    return refresh
}
