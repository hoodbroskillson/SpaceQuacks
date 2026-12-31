import {chromium} from 'playwright-core';
import {build} from 'esbuild';
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
const [mode='stills',width='720',...frames]=process.argv.slice(2);
const W=Number(width),fps=Number(process.env.FPS||60);
const album=mode==='album',check=mode==='stills',proof=mode.startsWith('proof'),remix=mode==='remix',live=mode==='movie'||mode==='proof'||remix;
const isHigh=process.env.HQ==='1'||live;
const fid=i=>String(i).padStart(5,'0');
const dir=album?'album':proof?'proof':remix?'remix':live?'master':'stills';
const base='.staging/'+dir;
fs.mkdirSync(base,{recursive:true});
await build({entryPoints:['film/'+(album?'album':'director')+'.js'],bundle:true,format:'esm',outfile:'.staging/stage.mjs',minify:false});
const args=['--enable-gpu','--no-first-run','--disable-background-timer-throttling','--allow-file-access-from-files','--disable-renderer-backgrounding','--enable-unsafe-swiftshader','--disable-backgrounding-occluded-windows','--force-color-profile=srgb'];
const b=await chromium.launch({channel:'chrome',headless:true,args});
let err=null;
try{
 const page=await b.newPage({viewport:{width:1300,height:850}});
 page.on('console',m=>{if(!/GPU stall|ReadPixels/.test(m.text()))console.log(m.text().slice(0,1100))});
 page.on('pageerror',m=>{err=m;console.error(m)});
 await page.addInitScript(cfg=>{window.cfg=cfg},{width:W,hi:isHigh,proof,fps,remix,mosaic:live||frames.some(t=>+t<2.4)});
 await page.goto(pathToFileURL(path.resolve('film/stage.html')).toString(),{waitUntil:'load',timeout:120000});
 if(err)throw err;
 await page.waitForFunction(()=>window.ready,null,{timeout:60000});
 const duration=await page.evaluate(()=>{let gl=window.renderer.getContext();console.log(gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL));return window.duration});
 const t0=Date.now();
 let queue=[];
 if(album)queue=Array.from({length:25},(_,i)=>i);
 else if(live){
    let start=Number(frames[0]||0),end=Number(frames[1]||Math.round(duration*fps));
    for(let i=start;i<end;i++)queue.push(i)
 }else queue=frames;
 let n=0;
 for(const i of queue){
    const dest=base+'/'+(album||live?fid(i):i)+'.jpg';
    if(fs.existsSync(dest)&&fs.statSync(dest).size>900&&process.env.SKIP==='1')continue;
    if(err)throw err;
    let data=album?await page.evaluate(i=>window.renderAlbum(i),i):
      await page.evaluate(t=>window.snapshot(t),live?i/fps:i);
    let bytes=Buffer.from(data,'base64');
    if(bytes.length<500)throw Error('Short frame '+i);
    fs.writeFileSync(dest,bytes);
    n++;
    if(n===1||n%60===0||!live)console.log(i,bytes.length+' B',((Date.now()-t0)/1000).toFixed(1)+' s',((Date.now()-t0)/n).toFixed(1)+' ms/frame');
 }
 if(err)throw err;
 console.log('Rendered '+n+' images in '+((Date.now()-t0)/1000).toFixed(1)+' s');
} finally{await b.close()}
