// Each worker owns an independent MuJoCo simulator. Training can run while
// the main thread keeps an interactive cockpit or an earlier flight open.
import {port} from './wasm.js';
let env;
self.onmessage=async ({data})=>{
    try{
        if(data.init){
            const {mj,wasm,xml}=data.init;
            env=await port(mj,wasm,xml);
            self.postMessage({ready:true});return
        }
        const {serial,g,c}=data;
        if(data.pair){
            if(!env||g.length!==26||c.length!==14)throw Error('Invalid pilot');
            const out=[env.evaluate(g,c,0,data.program),env.evaluate(g,c,1,data.program)];
            self.postMessage({serial,out},out.map(row=>row.buffer));return
        }
        if(!env||g.length%26||c.length%14)throw Error('Invalid training batch');
        const pilots=g.length/26,n=c.length/14,out=new Float64Array(2*pilots*n);
        for(let i=0;i<pilots;i++)for(let j=0;j<n;j++){
            const result=env.evaluate(g.subarray(i*26,i*26+26),c.subarray(j*14,j*14+14));
            out[(i*n+j)*2]=result[0];out[(i*n+j)*2+1]=result[1];
        }
        self.postMessage({serial,out},[out.buffer])
    }catch(e){self.postMessage({error:String(e)})}
}
