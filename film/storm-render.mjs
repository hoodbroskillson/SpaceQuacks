import {chromium} from 'playwright-core'
import {build} from 'esbuild'
import fs from 'node:fs'
import path from 'node:path'
import {pathToFileURL} from 'node:url'
const [mode='stills',width='720',...frames]=process.argv.slice(2)
const W=Number(width),fps=Number(process.env.FPS||60),live=mode==='movie',slug=process.env.CUT||'storm'
const base='.staging/'+slug+(live?'-frames':'-stills')
fs.mkdirSync(base,{recursive:true})
await build({entryPoints:['film/storm.js'],bundle:true,external:['module','node:*'],format:'esm',outfile:'.staging/'+slug+'-stage.mjs'})
const pageSrc=fs.readFileSync('film/stage.html','utf8').replace('../.staging/stage.mjs','./'+slug+'-stage.mjs')
const file='.staging/'+slug+'-stage.html'
fs.writeFileSync(file,pageSrc)
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--enable-gpu','--allow-file-access-from-files','--disable-renderer-backgrounding','--force-color-profile=srgb','--enable-unsafe-swiftshader']})
let failure
try{
 const page=await browser.newPage({viewport:{width:1280,height:875}})
 page.on('console',m=>{if(!/GPU stall|ReadPixels/.test(m.text()))console.log(m.text().slice(0,600))})
 page.on('pageerror',e=>{failure=e;console.error(e)})
 await page.addInitScript(cfg=>{window.cfg=cfg},{width:W,hi:live||process.env.HQ==='1',fps,slug})
 await page.goto(pathToFileURL(path.resolve(file)).href)
 if(failure)throw failure
 await page.waitForFunction(()=>window.ready,null,{timeout:60000})
 const duration=await page.evaluate(()=>{const gl=window.renderer.getContext();console.log(gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL));return window.duration})
 const start=Number(frames[0]||0),end=Number(frames[1]||Math.round(fps*duration))
 const list=live?Array.from({length:end-start},(_,i)=>i+start):frames
 let n=0,t0=Date.now()
 for(const i of list){
    const dest=base+'/'+(live?String(i).padStart(5,'0'):i)+'.jpg'
    if(process.env.SKIP==='1'&&fs.existsSync(dest)&&fs.statSync(dest).size>1000)continue
    if(failure)throw failure
    const str=await page.evaluate(t=>window.snapshot(t),live?i/fps:i)
    const bytes=Buffer.from(str,'base64')
    if(bytes.length<5000)throw Error('Empty frame '+i)
    fs.writeFileSync(dest,bytes)
    n++
    if(n%60===0||n===1||!live)console.log(i,bytes.length+' B',((Date.now()-t0)/1000).toFixed(2)+' s',Math.round((Date.now()-t0)/n)+'ms/f')
 }
 console.log('Frames written',n)
}finally{await browser.close()}
