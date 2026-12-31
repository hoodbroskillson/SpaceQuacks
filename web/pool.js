// The JS UI only schedules trials. A worker owns each physics instance,
// including its own MuJoCo memory. Workers are terminated on stop or finish.
export function pool(resources,threads){
    const {code,...init}=resources;
    const uri=URL.createObjectURL(new Blob([code],{type:'text/javascript'}));
    const lanes=[],pending=new Set();let open=true,serial=0;
    const submit=(w,m)=>new Promise((accept,reject)=>{
        if(!open){reject(Error('Stopped'));return}
        pending.add(reject);
        w.onmessage=({data})=>{
            pending.delete(reject);
            if(data.error)reject(Error(data.error));
            else if(m.serial!==data.serial)reject(Error('Unexpected trial batch'));
            else accept(data.out)
        };
        w.onerror=e=>{pending.delete(reject);reject(Error(e.message||'The training worker could not start.'))};
        w.postMessage(m)
    });
    async function boot(){
        for(let i=0;i<threads;i++)lanes.push(new Worker(uri));
        await Promise.all(lanes.map(w=>submit(w,{init})))
    }
    async function score(g,c,progress){
        const n=g.length/26,t=c.length/14,r=new Float64Array(2*n*t);
        let tasks=[],counter=0,done=0;
        if(n>=threads){
            const width=Math.min(Math.ceil(n/threads),Math.max(1,Math.floor(20/t)));
            for(let i=0;i<n;i+=width)tasks.push([i*t,g.subarray(i*26,Math.min(n,i+width)*26),c])
        }else{
            const width=Math.min(21,Math.ceil(t/threads));
            for(let i=0;i<n;i++)for(let k=0;k<t;k+=width)
                tasks.push([i*t+k,g.subarray(i*26,i*26+26),c.subarray(k*14,Math.min(t,k+width)*14)])
        }
        async function loop(w){
            while(counter<tasks.length){
                const [k,g,c]=tasks[counter++];
                const part=await submit(w,{serial:++serial,g,c});
                r.set(part,2*k);done+=part.length/2;
                progress?.({done})
            }
        }
        await Promise.all(lanes.map(loop));return r
    }
    async function pairs(g,trials,accept){
        let index=0;
        async function worker(w){
            while(index<trials.length){
                const i=index++, {course:c,program}=trials[i];
                const out=await submit(w,{serial:++serial,pair:true,g,c,program});
                accept(i,out)
            }
        }
        await Promise.all(lanes.map(worker))
    }
    function close(){
        if(!open)return;
        open=false;
        for(const w of lanes)w.terminate();
        for(const fail of pending)fail(Error('Stopped'));
        pending.clear();URL.revokeObjectURL(uri)
    }
    return {boot,score,pairs,close}
}
