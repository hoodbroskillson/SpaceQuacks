// Reuse the studio cameras and post-processing without changing the earlier films.
import {chromium} from 'playwright-core'
import {build} from 'esbuild'
import {readFileSync,writeFileSync,mkdirSync,existsSync} from 'node:fs'
import {pathToFileURL} from 'node:url'
import path from 'node:path'
import assert from 'node:assert/strict'
const [action='stills',pixels='720',...points]=process.argv.slice(2)
const video=action==='movie',width=+pixels
const root='.staging/five-'+(video?'frames':'stills')
mkdirSync(root,{recursive:true})
const engine=readFileSync('film/storm.js','utf8')
const script=engine.replace("import {reflexCut} from './reflex.js'","import {five as reflexCut} from '../Rail-check/cut.js'")
                   .replace("reflex=slug==='reflex'","reflex=slug==='five'")
assert.ok(script.includes('five as reflexCut')&&script.includes("reflex=slug==='five'"))
await build({
 stdin:{contents:script,sourcefile:'five.js',resolveDir:path.resolve('film')},
 bundle:true,format:'esm',external:['module','node:*'],outfile:'.staging/five-stage.mjs'
})
const template=readFileSync('film/stage.html','utf8').replace('../.staging/stage.mjs','./five-stage.mjs')
const stage=path.resolve('.staging/five-stage.html')
writeFileSync(stage,template)
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--enable-gpu','--allow-file-access-from-files','--disable-renderer-backgrounding','--force-color-profile=srgb','--enable-unsafe-swiftshader','--mute-audio']})
try{
 const page=await browser.newPage({offline:true,viewport:{width:1280,height:900}})
 let fault
 page.on('request',r=>{if(/^https?:/.test(r.url()))fault=Error('Network dependency')})
 page.on('pageerror',err=>{fault=err;console.error(err)})
 await page.addInitScript(cfg=>window.cfg=cfg,{width,hi:video||process.env.HQ==='1',fps:60,slug:'five'})
 await page.goto(pathToFileURL(stage).href)
 if(fault)throw fault
 await page.waitForFunction(()=>window.ready,null,{timeout:90000})
 const span=await page.evaluate(()=>window.duration)
 assert.equal(span,24)
 const start=Number(points[0]||0),end=Number(points[1]||1440)
 const frames=video?Array.from({length:end-start},(_,j)=>j+start):points
 let count=0;const tick=Date.now()
 for(const j of frames){
   if(fault)throw fault
   const t=video?j/60:j==='cover'?j:+j
   if(t!=='cover')assert.ok(t>=0&&t<span)
   const dest=path.join(root,(video?String(j).padStart(5,'0'):j)+'.jpg')
   if(video&&process.env.SKIP==='1'&&existsSync(dest))continue
   const raw=Buffer.from(await page.evaluate(t=>window.snapshot(t),t),'base64')
   assert.ok(raw.length>5000)
   writeFileSync(dest,raw)
   count++
   if(!video||count===1||count%60===0)console.log(j,raw.length,Math.round((Date.now()-tick)/1000),'s')
 }
 if(fault)throw fault
 console.log('Rendered',count,'frames, no network requests')
}finally{await browser.close()}
