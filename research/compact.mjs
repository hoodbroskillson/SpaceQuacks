// Recreate every byte using the same decoder shipped in the standalone lab.
import * as fs from 'node:fs'
import {lookup,predict,signature,parameters,tableStart} from '../web/bank-codec.js'
import {gzipSync,gunzipSync} from 'node:zlib'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
const key=process.argv[2]
if(!['flight','gust','reflex'].includes(key))throw Error('Select a bank')
const prefix='.staging/'+key+'-bank'
const original=fs.readFileSync(prefix+'.bin')
const a=fs.readFileSync(prefix+'.params')
const count=a.byteLength/8/parameters()
const stride=original.length/count
assert.ok([8192,4096].includes(count)&&Number.isInteger(stride)&&stride%24===0)
const out=new Uint8Array(tableStart(count)+count*(stride+1376))
const v=new Uint32Array(out.buffer,0,count+5)
v.set([signature(),count,stride,parameters()])
let p=tableStart(count),exact=0,wide=0,literal=0
const f=new Float64Array(554)
const q=new Uint32Array(f.buffer)
for(let id=0;id<count;id++){
  const src=original.subarray(id*stride,(id+1)*stride)
  const par=a.subarray(id*parameters()*8,(id+1)*parameters()*8)
  const u=new Uint32Array(src.buffer,src.byteOffset,src.byteLength/4)
  v[4+id]=p
  out.set(src.subarray(0,112),p);p+=112
  out.set(par,p);p+=par.byteLength
  out.set(src.subarray(4432),p);p+=stride-4432
  predict(new Float64Array(par.buffer,par.byteOffset,parameters()),f)
  for(let j=28;j<1108;j+=2){
     const diff=(u[j+1]-q[j+1])*4294967296+(u[j]-q[j])
     const code=diff<0?-2*diff-1:2*diff
     if(code===0)exact++
     if(code<254)out[p++]=code
     else if(code<65536){
        out[p++]=254;out[p++]=code&255;out[p++]=code>>8;wide++
     }else{
        out[p++]=255;out.set(src.subarray(j*4,j*4+8),p);p+=8;literal++
     }
  }
  p=(p+7)&~7
}
v[4+count]=p
const packed=gzipSync(out.subarray(0,p),{level:6})
const raw=gunzipSync(packed)
const bank=lookup(raw,count,stride)
assert.throws(()=>bank.row(0));assert.throws(()=>bank.row(count+1))
assert.throws(()=>lookup(raw.subarray(0,raw.length-1),count,stride))
for(let i=0;i<count;i++){
   const val=Buffer.from(bank.row(i+1))
   assert.ok(original.subarray(i*stride,(i+1)*stride).equals(val),'Record '+i+' failed lossless round trip')
}
const hash=bytes=>createHash('sha256').update(bytes).digest('hex')
fs.writeFileSync(prefix+'.gz',packed)
const stats={bank:key,records:count,stride,bytes:original.length,windSamples:540*count,exact,wide,literal,
    encoded:raw.length,gzip:packed.length,originalSha256:hash(original),decodedSha256:hash(raw)}
console.log('Verified lossless bank',JSON.stringify(stats))
fs.writeFileSync(prefix+'.json',JSON.stringify(stats,null,2)+'\n')
