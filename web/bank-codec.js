// The predictor only compresses telemetry. Each reconstructed binary64 also
// includes the exact signed residual of the original native wind sample.
// Plain JS operations avoid cross-engine differences in Math.sin.
const HEADER=0x31425153
const P=26
export function tableStart(n){return (16+4*(n+1)+7)&~7}
export function signature(){return HEADER}
export function parameters(){return P}
function sine(x){
 // All arguments are between 0 and 42. Use the nearest quarter turn.
 const quadrant=Math.round(x*.63661977236758134308)
 const a=(x-quadrant*1.5707963267341256)-quadrant*6.077100506506192e-11
 const z=-a*a
 if(quadrant&1){
   let h=1/6402373705728000
   h=h*z+1/20922789888000;h=h*z+1/87178291200;h=h*z+1/479001600
   h=h*z+1/3628800;h=h*z+1/40320;h=h*z+1/720;h=h*z+1/24;h=h*z+.5
   return (quadrant&2?-1:1)*(1+z*h)
 }
 let h=1/121645100408832000
 h=h*z+1/355687428096000;h=h*z+1/1307674368000;h=h*z+1/6227020800
 h=h*z+1/39916800;h=h*z+1/362880;h=h*z+1/5040;h=h*z+1/120;h=h*z+1/6
 return (quadrant&2?-a:a)*(1+z*h)
}
function wave(t,phase,span){
 const u=(t-phase)/span
 if(u<=0||u>=1)return 0
 const r=sine(Math.PI*u)
 return r*r
}
export function predict(p,f){
 const [scale,power,onset,span,shift,period,ax,ay,bx,by]=p
 for(let k=0;k<270;k++){
   const t=k*.02
   let x=0,y=0
   for(let i=10;i<26;i+=4){
      const w=sine(t*p[i]+p[i+1])
      x+=w*p[i+2];y+=w*p[i+3]
   }
   const a=wave(t,onset,span),b=wave(t,shift,period)
   f[14+2*k]=scale===0?0:x*scale+(a*ax-b*bx)*power
   f[15+2*k]=scale===0?0:y*scale+(a*ay-b*by)*power
 }
}
export function lookup(bytes,expected,step){
 const n=expected,top=tableStart(n)
 if(bytes.byteLength<top||(bytes.byteOffset&7))throw Error('Truncated flight log')
 const v=new Uint32Array(bytes.buffer,bytes.byteOffset,n+5)
 if(v[0]!==HEADER||v[1]!==n||v[2]!==step||v[3]!==P||v[4]!==top||v[n+4]!==bytes.length)throw Error('Unknown flight log')
 return {length:n*step/3*4,row(id){
    if(!Number.isInteger(id)||id<1||id>n)throw Error('Unknown flight')
    const start=v[id+3],end=v[id+4]
    if(start<top||end>bytes.length||start%8||end%8||end-start<step-4320+P*8+540)throw Error('Flight block')
    const raw=new Uint8Array(step)
    raw.set(bytes.subarray(start,start+112))
    const a=new Float64Array(bytes.buffer,bytes.byteOffset+start+112,P)
    const header=start+112+P*8
    let i=header+step-4432
    raw.set(bytes.subarray(header,i),4432)
    predict(a,new Float64Array(raw.buffer))
    const u=new Uint32Array(raw.buffer)
    for(let p=28;p<1108;p+=2){
       let diff=bytes[i++]
       if(diff===0)continue
       if(diff===255){
          raw.set(bytes.subarray(i,i+8),p*4)
          i+=8
          continue
       }
       if(diff===254){diff=bytes[i]+256*bytes[i+1];i+=2}
       const delta=diff&1?-(diff+1)/2:diff/2
       const word=u[p]+delta
       u[p]=word
       if(word<0)u[p+1]--
       if(word>=4294967296)u[p+1]++
    }
    if(i>end||end-i>7)throw Error('Bad flight residual')
    return raw
 }}
}
