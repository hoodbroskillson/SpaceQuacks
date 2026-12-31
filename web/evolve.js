// The browser lab is an independent run, with its own random stream. It uses
// the same 26 weights and scores as sim/evolve.py. No archived weights enter.
export const settings={
    quick:{founders:384,pop:72,gens:24,tests:3,valid:16},
    extended:{founders:2000,pop:128,gens:62,tests:4,valid:32},
    full:{founders:10000,pop:224,gens:161,tests:4,valid:64}
};
const scale=[.75,.48,1,.65,1,.70,.86,.48,.32,.55,.70,.87,.88,.60,.55,.62,.27,.43,.35,.22,1,1,1,1,1,1],K=scale.length;
const vec=(fn=()=>0)=>Float64Array.from({length:K},(_,j)=>fn(j));
const matrix=fn=>Array.from({length:K},(_,i)=>vec(j=>fn(i,j)));
export function random(seed){
    let s=seed>>>0;
    return ()=>{
        let t=(s+=0x6D2B79F5)|0;
        t=Math.imul(t^t>>>15,t|1);
        t^=t+Math.imul(t^t>>>7,t|61);
        return ((t^t>>>14)>>>0)/4294967296;
    }
}
export function weather(seed,n,rotate){
    const rand=random(seed),u=(a,b)=>a+(b-a)*rand();
    return Array.from({length:n},(_,i)=>{
        const x=u(22,53),y=u(-36,36),h=u(245,340);
        return [x,y,-x/9+u(-3,3),-y/9+u(-3,3),u(-.12,.12),u(-.12,.12),h,-Math.sqrt(h)*u(2.65,3.3),
            u(-.44,.44),u(-.44,.44),u(0,6.28),u(.962,1.038),Math.floor(u(125,319)),rotate&&i>=Math.floor(n/2)?Math.floor(u(1,4)):0]
    })
}
function lower(A){
    const L=matrix(()=>0);
    for(let i=0;i<K;i++)for(let j=0;j<=i;j++){
        let v=A[i][j];for(let k=0;k<j;k++)v-=L[i][k]*L[j][k];
        L[i][j]=i===j?Math.sqrt(Math.max(v,1e-11)):v/L[j][j]
    }
    return L
}
function flatten(x){return Float64Array.from(x.flatMap(v=>Array.from(v)))}
function measure(arr,idx,size){
    let hits=0,score=0,worst=Infinity;
    for(let i=0;i<size;i++){
        let k=2*(size*idx+i),s=arr[k+1];hits+=arr[k];score+=s;worst=Math.min(worst,s)
    }
    if(!Number.isFinite(score))throw Error('A flight produced an invalid score.');
    return {idx,hits,quality:.78*score/size+.22*worst}
}
export async function evolve({profile,seed,score,notify,active}){
    const config=settings[profile];
    if(!config)throw Error('Invalid training size.');
    let {founders,pop,gens,tests,valid}=config;
    const validate=weather(seed^0x1a3c6bc1,valid,true);
    const rand=random(seed),gaussian=()=>Math.sqrt(-2*Math.log(1-rand()))*Math.cos(2*Math.PI*rand());
    let mean=vec(),cov=matrix((i,j)=>+(i===j)),path=vec();
    const toGenes=x=>vec(j=>x[j]*scale[j]);
    let best=null,total=0,selected=0,validation=0,first=null,history=[];
    for(let gen=0;gen<gens;gen++){
        const count=gen?pop:founders;
        const T=tests+(gen>=gens*.6?2:0);
        const L=lower(cov),cases=weather((seed+gen+1)>>>0,T,gen>0);
        const raw=Array.from({length:count},(_,q)=>{
            if(q===0&&gen!==0)return mean;
            const z=vec(gaussian);
            return vec(i=>{let v=mean[i];for(let k=0;k<=i;k++)v+=L[i][k]*z[k];return v})
        });
        const genes=raw.map(toGenes);
        const rows=await score(flatten(genes),flatten(cases),({done})=>notify({phase:'flying',gen,done,total:count*T,flights:total+done}));
        if(!active())return;
        const ranking=raw.map((x,i)=>measure(rows,i,T)).sort((a,b)=>b.quality-a.quality);
        const hits=ranking.reduce((a,w)=>a+w.hits,0);
        total+=count*T;selected+=count;
        if(hits&&first===null)first=gen;
        const k=Math.max(10,Math.floor(count*(!gen&&count>2000?.015:.12)));
        const elite=ranking.slice(0,k).map(w=>raw[w.idx]);
        const weights=elite.map((_,i)=>Math.log((k+.5)/(1+i))),sum=weights.reduce((a,b)=>a+b);
        const w=weights.map(x=>x/sum);
        const m=vec(i=>elite.reduce((a,g,p)=>a+w[p]*g[i],0));
        path=vec(i=>.72*path[i]+m[i]-mean[i]);
        let spread=gen<35?.085:gen<75?.044:.018;
        const next=matrix((i,j)=>{
            let delta=0;
            for(let p=0;p<k;p++)delta+=w[p]*(elite[p][i]-mean[i])*(elite[p][j]-mean[j]);
            return .64*cov[i][j]+.28*delta+.077*path[i]*path[j]+(i===j?Math.max(.015*cov[i][i],.18*spread**2):0)
        });
        // Bound the exploration variance with a symmetric rescaling. This
        // keeps the browser trainer compact and the covariance positive.
        const D=vec(i=>Math.min(1,Math.sqrt(1.35/next[i][i])));
        cov=matrix((i,j)=>D[i]*D[j]*next[i][j]);
        mean=m;
        let finalists=[toGenes(mean),...ranking.slice(0,profile==='full'?3:1).map(item=>genes[item.idx])];
        notify({phase:'selecting',gen,flights:total});
        const results=await score(flatten(finalists),flatten(validate));
        if(!active())return;
        validation+=valid*finalists.length;
        let current;
        for(let j=0;j<finalists.length;j++){
            let t=measure(results,j,valid);
            const quality=t.quality+1.6*t.hits/valid;
            if(!current||quality>current.quality)current={generation:gen,weights:Array.from(finalists[j]),hits:t.hits,valid,quality}
        }
        if(!best||current.quality>best.quality)best=current;
        history.push({generation:gen,hits,attempts:count*T,validationHits:current.hits});
        notify({phase:'completed generation',gen,flights:total,count:selected,history,first,validation,best,valid});
    }
    // Evaluate the final selection once on fresh cases. These results never
    // update the candidate or optimizer.
    const cases=weather(seed^0x351aef5f,128,true);
    const rows=await score(Float64Array.from(best.weights),flatten(cases));
    const out=measure(rows,0,128);
    const final={seed,profile,history,first,count:selected,validation,flights:total,best,valid,test:{hits:out.hits,cases:128}};
    notify({phase:'finished',gen:gens-1,...final});return final
}
