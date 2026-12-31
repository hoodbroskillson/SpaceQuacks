import loadMujoco from '@mujoco/mujoco';
// One reusable seat in the browser. The native version creates one per thread.
export async function port(binary,wasm,xml,extension=null){
    const m=await loadMujoco({wasmBinary:binary,locateFile:p=>p});
    const seats=[xml,xml.replace(/name="(beak_socket|foot_clip)"/g,'name="$1" active="false"')].map(text=>{
        const model=m.MjModel.from_xml_string(text);return [model,new m.MjData(model)]
    });
    let [model,d]=seats[0];
    if(model.nq!==8||model.neq!==2)throw Error('Cockpit mismatch');
    let cb,active=true;
    const {exp,cos,sin,tanh,log1p}=Math;
    const host={exp,cos,sin,tanh,log1p,
        reset(){active=true},
        step(connected){
            if(active){
                [model,d]=seats[connected?0:1];
                m.mj_resetData(model,d);
                d.qpos.set(cb.subarray(4,12));
                active=false;
            }
            d.ctrl.set(cb.subarray(0,4));m.mj_step(model,d);
            cb.set(d.qpos,4);cb.set(d.actuator_force,12);
            if(connected)cb.set(d.efc_pos.subarray(0,3),16)
        }};
    const {instance:{exports:x}}=await WebAssembly.instantiate(wasm,{host});
    const doubles=(at,n)=>new Float64Array(x.memory.buffer,at,n);
    cb=doubles(x.buffer(),19);
    const row=doubles(x.rowptr(),41);
    let input=doubles(x.inputs(),26),course=doubles(x.course(),14);
    return {
        ...(extension?extension(x,doubles,m):{}),
        begin(g,c,mode){
            if(g.length!==26||c.length!==14)throw Error('Flight parameters invalid');
            input.set(g);course.set(c);x.begin(mode);return Array.from(row)
        },
        step(a=0,b=0,p=0,flip=0){
            x.step(a,b,p,flip);return Array.from(row)
        },
        summary(){return Array.from(doubles(x.summary(),14))},
        evaluate(g,c,mode=0,program=[]){
            input.set(g);course.set(c);x.begin(mode);
            let j=0;
            for(let tick=0;tick<1050;++tick){
                const flip=j<program.length&&program[j][0]===tick?program[j++][1]:0;
                if(x.step(0,0,0,flip))break
            }
            return doubles(x.summary(),14).slice()
        }
    }
}
