"""Split calibration and gate certification, disjoint from final evaluation."""
from engine import *
from weather import histories,groups,error_metrics
from bounds import P,G,band,certificate
import hashlib, time

def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def rng_mix(seed,n):return np.random.default_rng(seed+30_000_000).integers(0,2,n)
def weights(name):
    return np.asarray(json.loads((OUT/'Training'/(name+'.json')).read_text())['params'])

def check_off(data,j,i):
    off=data[:,j,COL['enabled']]==0
    np.testing.assert_array_equal(data[off,j],data[off,i])
    return int(off.sum())

def stage(name,p,model):
    info=P['partitions'][name]
    rows=[]
    for j in range(info['blocks']):
        seed=info['base']+j;n=info['n']
        hard=rng_mix(seed,n)
        w,z=histories(seed,n,hard,model)
        group=groups(z.sensors)
        err,rms,count=error_metrics(z,w.streams[:,0])
        log=[np.full(n,seed),np.arange(n),hard,group,err,rms,count]
        if name=='certification':
            # Each eligible group is evaluated under the exact proposed gate
            # including per-step expiry. Masks only depend on group membership.
            m=w.fly([spec(1,p),spec(3,p,mask=7)])
            np.testing.assert_array_equal(m[:,1,COL['enabled']],group>0)
            np.testing.assert_array_equal(m[:,1,COL['group']],group)
            check_off(m,1,0)
            log.extend([m[:,0,0],m[:,1,0],m[:,1,COL['strike']],m[:,1,COL['abort']]])
        rows.append(np.column_stack(log))
        if (j+1)%32==0:print(name,j+1,'/',info['blocks'],flush=True)
    return np.vstack(rows)

def decide(cal,cert):
    bins={}
    for q in G['group_codes']:
        c=cal[cal[:,3]==q,4]; radius=band(c)
        sub=cert[cert[:,3]==q]
        ok=np.zeros(len(sub),bool) if radius is None else sub[:,4]*1000<=radius
        bins[str(q)]=certificate(len(c),radius,ok,*sub[:,7:].T)
    mask=sum((1<<(int(q)-1)) for q,t in bins.items() if t['accept'])
    return dict(mask=mask,groups=bins,scale=G['scale'],target=G['domain'])

FROZEN=['research/'+name for name in ['protocol.json','train.py','weather.py','calibrate.py','bounds.py',
 'engine.py','build.py','policy.hpp','world.hpp','native.hpp','diagnostic.py']]+[
 'sim/core.cpp','sim/cockpit.xml','runs/flightline/pilot.json','Evidence/Storm/predictor.json',
 'Evidence/Storm/Training/local-3000.json','Evidence/Storm/Training/preview-3001.json']

def files(paths):return {file:digest(ROOT/file) for file in paths}
def main():
    model=json.loads((OUT/'predictor.json').read_text())
    p=weights(P['policy']['main'])
    np.testing.assert_array_equal(p[:12],weights('local-3000')[:12])
    file=OUT/'precert.json'
    pinned=files(FROZEN)
    if file.exists() and pinned!=json.loads(file.read_text()):raise ValueError('Precertification inputs changed')
    write_json(file,pinned)
    before=time.perf_counter()
    data={}
    for part in ('calibration','certification'):
        path=OUT/(part+'.npy')
        if path.exists():data[part]=np.load(path)
        else:
            data[part]=stage(part,p,model)
            np.save(path,data[part])
    result=decide(*data.values())
    if files(FROZEN)!=pinned:raise RuntimeError('Inputs changed during execution')
    write_json(OUT/'gate.json',result)
    print(json.dumps(result,indent=2),'seconds',time.perf_counter()-before)
if __name__=='__main__':main()
