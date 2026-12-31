"""Lossless packing for the replay archive. Parameter errors change file size only."""
from pathlib import Path
import subprocess,os,sys,json
import numpy as np
from weather import profile,vector
from engine import TEMP,ROOT

def params(seed,n):
    rng=np.random.default_rng(seed)
    profile(rng,n)
    u=lambda lo,hi:rng.uniform(lo,hi,n)
    phase=u(.90,3.34)
    duration=u(.51,1.13)
    amp=u(.45,2.85)+u(.95,2.9)
    direction=u(0,2*np.pi)
    reverse=u(.1,1.05)*(u(0,1)<.69)
    other=u(-.8,.8)
    gap=u(.38,.93)*duration
    ambient=u(.04,.38)*1.45
    modes=[np.column_stack([u(1.4,6.6),u(0,6.28),vector(u(0,6.28))]) for _ in range(4)]
    lottery=u(0,1)
    return np.column_stack([np.where(lottery<.06,0.,ambient*.55),amp*(lottery>=.12),phase,duration,
        phase+gap,duration*.88,vector(direction),reverse[:,None]*vector(direction+other),*modes])
DB={'flight':('level','groups','hard','Level'),'gust':('gust','populations','normal','Gust'),
    'reflex':('reflex','populations','normal','Reflex')}
def compact(key):
    name,table,variant,directory=DB[key]
    seeds=json.loads((ROOT/'research'/(name+'-plan.json')).read_text())[table][variant]
    seed,b,n=seeds
    data=np.vstack([params(seed+k,n) for k in range(b)]).astype('<f8')
    assert data.shape==(b*n,26)
    prefix=TEMP/(key+'-bank')
    prefix.with_suffix('.params').write_bytes(data.tobytes())
    subprocess.run(['node','research/compact.mjs',key],cwd=ROOT,check=True)
    stats=json.loads(prefix.with_suffix('.json').read_text())
    manifest=json.loads((ROOT/'Evidence/Storm/Cradle'/directory/'bank.json').read_text())
    assert stats['originalSha256']==manifest['scenarios'] and stats['records']==manifest['count']
if __name__=='__main__':
    for key in sys.argv[1:] or list(DB):compact(key)
