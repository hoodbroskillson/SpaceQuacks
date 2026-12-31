import {port} from './wasm.js'
export const T=270, WIDTH=18, ROW=59, OBS=38
export const fieldNames='t x y h vx vy vz pitch bank dp db engine stickX stickY pedal steerX steerY neck yaw foot estimate swapped reason pinX pinY used votes error qneck qpitch qyaw qfoot slideX slideY slideZ pedalAngle tauN tauP tauY tauF hiddenMap tick wx wy instantX instantY estX estY trimX trimY enabled fresh previewX previewY sampleAge memoryX memoryY meanX meanY'.split(' ')
export const columns=Object.fromEntries(fieldNames.map((s,i)=>[s,i]))
const bounded=(v,size,limit=1e6)=>v?.length===size && v.every(x=>Number.isFinite(x)&&Math.abs(x)<=limit)
function weatherExt(x,doubles,m){
    const config=doubles(x.configptr(),26),packets=doubles(x.packetptr(),T*WIDTH)
    const rules=doubles(x.inputs(),26),course=doubles(x.course(),14)
    const field=doubles(x.fieldptr(),T*2),wiring=new Int32Array(x.memory.buffer,x.wireptr(),1050)
    return {
        physics:m,
        inspect(flight,hand){
            const {n,samples}=flight
            if(!Number.isInteger(n)||n<2||n>1051||!bounded(samples,ROW*n)||(hand&&!bounded(hand,11)))throw Error('Bad trajectory')
            doubles(x.traceptr(),ROW*n).set(samples)
            if(hand)doubles(x.handptr(),11).set(hand)
            const row=doubles(x.sweepcheck(n,+!!hand),9).slice()
            if(!row.every(Number.isFinite)||![0,1,2,3].includes(row[0]))throw Error('Bad clearance result')
            const [status,witnessS,vehicle,obstacle,gap,lowerBound,intervals,depth,handoffS]=row
            return {status,witnessS,vehicle,obstacle,gap,lowerBound,intervals,depth,handoffS}
        },
        permit(stamp,mask,domain=0){
            if(!bounded(stamp,4))return false
            packets.set(stamp)
            return !!x.authorized(mask,domain)
        },
        fly({genes,c,switches,wind,packet,kind=2,sub=1},cfg,profile=0,trim=null){
            if(!bounded(genes,26)||!bounded(c,14)||!bounded(wind,T*2,10000)
                ||!bounded(packet,T*WIDTH)||!bounded(cfg,26)||!bounded(switches,1050,4)
                ||!switches.every(z=>z>=0&&Number.isInteger(z))
                ||![1,2,4].includes(sub)||![0,1,2].includes(kind)
                ||![0,1,2,3,4,5,6,7,8,9].includes(cfg[0]))throw Error('Invalid flight inputs')
            if(cfg[0]===9){
                if(cfg[2]<0||cfg[2]>10||cfg[3]<0||cfg[3]>10)throw Error('Invalid observer limits')
            }else if(![0,1].includes(cfg[3])||!Number.isInteger(cfg[2])||cfg[2]<0||cfg[2]>7)throw Error('Invalid pilot flags')
            course.set(c);rules.set(genes);field.set(wind);wiring.set(switches)
            config.set(cfg);packets.set(packet)
            if(![0,1].includes(profile))throw Error('Unknown steering schedule')
            if(cfg[0]>=7&&(!trim||trim[14]!==0||profile!==1||cfg[1]!==1))throw Error('Missing observer profile')
            if(trim){
                if(!bounded(trim,15,40)||![0,1].includes(trim[14])||profile!==1||![1,5,7,8,9].includes(cfg[0]))throw Error('Invalid trim pilot')
                doubles(x.trimptr(),15).set(trim)
            }
            const n=x.simulate(kind,sub,profile,+!!trim)
            if(n<1||n>1051)throw Error('Trace out of bounds')
            const samples=doubles(x.traceptr(),ROW*n).slice()
            const stats=doubles(x.resultptr(),OBS).slice()
            const rows=Array.from({length:n},(_,i)=>samples.subarray(ROW*i,ROW*(i+1)))
            if(!samples.every(Number.isFinite)||!stats.every(Number.isFinite))throw Error('Non-finite trace')
            return {samples,stats,rows,n,duration:stats[2],trigger:stats[20]/50}
        }
    }
}
export const makeStormPort=(binary,wasm,xml)=>port(binary,wasm,xml,weatherExt)

// Forecast from only delivered probe values. Negative indices are preflight
// observations, with index zero at T-3 s relative to final approach.
export function forecastTick(probes,ages,health,available,model,delay=0,mode='C'){
    const taps=model.taps,coef=model.coeff[health]
    const sample=(k,j)=>probes[(150+Math.max(-150,k))*2+j]
    return (k,packets,row=0)=>{
        const latest=k-ages[k]-delay
        if(!available[k]||health===0){
            packets.fill(0,row,row+WIDTH);packets[row]=-1000;return
        }
        packets[row]=latest;packets[row+1]=k-1;packets[row+2]=k;packets[row+3]=health
        for(let lead=0;lead<7;lead++){
            const f=k+10*lead-model.lag-(mode==='shift'?25:0)
            for(let j=0;j<2;j++){
                let v=0
                if(mode==='D')v=sample(Math.min(f,latest),j)
                else for(let l=0;l<taps.length;l++)v+=sample(Math.min(f+taps[l],latest),j)*coef[lead][l]
                packets[row+4+2*lead+j]=v
            }
        }
    }
}

export function forecast(probes,ages,health,available,model,delay=0,mode='C'){
    const packets=new Float64Array(T*WIDTH)
    const tick=forecastTick(probes,ages,health,available,model,delay,mode)
    for(let k=0;k<T;k++)tick(k,packets,k*WIDTH)
    return packets
}
