"""Make a self-contained flight simulator. No web server or network needed."""
import base64,json,re,gzip,sys
from pathlib import Path
from serve import chart,read,WEB,RUNS,DEFAULT,jsonbytes
from notices import collect, cockpit_for_browser
from flight import ROOT,DIR,skies,np

def b64(b): return base64.b64encode(b).decode('ascii')
def z(b):return b64(gzip.compress(b,compresslevel=5,mtime=0))
def main():
    folder=RUNS/DEFAULT
    data=chart(folder);data['experiments']=[DEFAULT]
    with np.load(folder/'gen000.npz') as z0:
        founders=z0['weights'].astype('<f8').tobytes()
        original=z0['cases'][0].tolist()
    with np.load(folder/'verification.npz') as v:
        verify=dict(cases=v['cases'].tolist(),stress=v['extreme'].tolist())
    with np.load(folder/'gauntlet.npz') as v:
        verify.update({k:v[k].tolist() for k in ('three','eight','forty','starts')})
    missed=verify['stress'][820]
    setup=dict(history=data,xml=cockpit_for_browser(),
        pilots=[g['weights'] for g in read(folder/'progress.json')],
        original=original,seeds=[skies(1,i,True)[0].tolist() for i in range(1000)],
        failure=missed)
    flight=(WEB/'flight.wasm').read_bytes()
    assert b'.debug_info' not in flight and b'/users/' not in flight.lower().replace(bytes([92]),b'/'), 'Recompile with sim/browser_build.py before exporting'
    assets=dict(data=z(jsonbytes(setup)),founders=z(founders),tests=z(jsonbytes(verify)),
        portraits=b64((folder/'class.bin.gz').read_bytes()),swarm=b64((folder/'swarm.bin.gz').read_bytes()),
        coach=z((WEB/'worker.js').read_bytes()),core=z(flight),
        engine=z((ROOT/'node_modules/@mujoco/mujoco/mujoco.wasm').read_bytes()))
    shell=(WEB/'index.html').read_text(encoding='utf8')
    css=(WEB/'style.css').read_text(encoding='utf8')
    css=re.sub(r'url\((fonts/[^)]*)\)',lambda m:'url(data:font/woff2;base64,'+b64((WEB/m[1]).read_bytes())+')',css)
    svg='data:image/svg+xml;base64,'+b64((WEB/'mark.svg').read_bytes())
    script=(WEB/'flight.js').read_text(encoding='utf8').replace('</script','<\\/script')
    libs=collect()
    info=''
    for p in libs:
        if p.is_file(): info+='\n'+p.parent.name+'/'+p.name+'\n'+p.read_text(encoding='utf8',errors='replace')
    shell=shell.replace('mark.svg',svg).replace('<link rel="stylesheet" href="style.css">','<style>'+css+'</style>')
    shell=shell.replace('<script src="flight.js" defer></script>',
        '<script id="notices" type="text/plain">'+info.replace('</script','<\\/script')+'</script>\n<script>window.SQ='+json.dumps(assets,separators=(',',':'))+';</script>\n<script>'+script+'</script>')
    file=ROOT/'SpaceQuacks.html'
    file.write_text(shell,encoding='utf8')
    print(file,file.stat().st_size)
if __name__=='__main__':main()
