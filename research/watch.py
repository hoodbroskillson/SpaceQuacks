"""Independent fault study. Neither the original F nor its holdouts change."""
from experiment import *
from weather import Sensors,make_packets
from calibrate import files
from bounds import M
import ctypes as ct

NEW=ct.CDLL(str(TEMP/('watch.dll' if os.name=='nt' else 'watch.so')))
NEW.init.argtypes=STORM.init.argtypes
NEW.init.restype=STORM.init.restype
if NEW.init(str(SIM/'cockpit.xml').encode())!=1:raise RuntimeError('Watch rejected rig')
NEW.experiment.argtypes=STORM.experiment.argtypes
NEW.experiment.restype=None
PLAN=json.loads((HERE/'watch-plan.json').read_text())

def armed(p,mask):return spec(5,p,mask=mask)
def run(w,cfg,log=False):
    """Fixed little experiment only. One typed stream per frozen rule."""
    n=len(w)
    if log and (n!=1 or len(cfg)!=1):raise ValueError('Single trajectory required')
    def arr(a,shape,typ=float):
        if np.shape(a)!=shape or not np.isfinite(a).all() or np.max(abs(a))>1e6:
            raise ValueError('Input range or shape mismatch')
        return np.ascontiguousarray(a,dtype=typ)
    rules=arr(np.broadcast_to(cfg,(n,len(cfg),NC)),(n,len(cfg),NC))
    if (rules[:,:,:4]<0).any() or (rules[:,:,:4]>[5,0,7,1]).any() or (rules[:,:,:4]!=np.floor(rules[:,:,:4])).any():
        raise ValueError('Unexpected mode or stream')
    m=np.empty((n,len(cfg),len(FIELDS)))
    tr=np.empty((1051,len(FRAME))) if log else None
    NEW.experiment(n,len(cfg),1,JOBS,1,GENES,arr(w.cases,(n,14)),arr(w.swaps,(n,1050),np.int32),
      arr(w.field,(n,T,2)),arr(w.kinds,(n,),np.int32),arr(w.streams,(n,1,T,NP)),
      rules,m,tr.ctypes.data if log else None)
    if not np.isfinite(m).all():raise ValueError('Nonfinite test output')
    if not log:return m
    return tr[:int(m[0,0,2]*50+.5)+1],m[0,0]

def verify_case(w,cfg):
    # Independent observation-only recomputation of the path decision.
    a,_=w.fly(cfg['A'],trace=True)
    p=int(round(run(w,[cfg['A']])[0,0,COL['branch']]))
    signal=w.streams[0,0,:20,:]
    v=a[p+1:p+21]
    take=(signal[:,0]>=-90)&(np.arange(20)-signal[:,0]<=12)
    for k in ('Watch','Wide'):
        b,r=run(w,[cfg[k]],True)
        np.testing.assert_array_equal(a[:p+21],b[:p+21])
        if len(v)<20 or len(a)<=p+21:
            assert not r[COL['enabled']];continue
        x=signal[take,4:6]
        y=(v[:,43+1:46]-v[:,48:50])[take]
        sx=np.sum(x*x);sy=np.sum(y*y)
        ok=bool(len(x)>=14 and min(sx,sy)>=.0004*len(x) and max(sx,sy)<=16*min(sx,sy)
                and (x*y).sum()>=.5*np.sqrt(sx*sy))
        code=int(r[COL['group']])
        ok=ok and code>0 and bool((int(cfg[k][2])>>(code-1))&1)
        if ok!=bool(r[COL['enabled']]):raise AssertionError('Cross-check decision mismatch')
        if not ok:np.testing.assert_array_equal(a,b)

def main():
    model,p,g=get_inputs()
    cfg=dict(A=spec(1,p),F=spec(3,p,mask=g['mask']),Watch=armed(p,g['mask']),Wide=armed(p,7),C=spec(2,p))
    fixed={'parent':verify_freeze(),**files(['research/'+f for f in ('watch.py','watch_build.py','monitor.hpp','watch-plan.json')])}
    dest=OUT/'watch-freeze.json'
    if dest.exists() and fixed!=json.loads(dest.read_text()):raise ValueError('Watch plan changed')
    # Smoke tests only use the development range.
    w,z=histories(460430,24,1,model)
    for j in range(len(w)):verify_case(w.take([j]),cfg)
    m=run(w,list(cfg.values()))
    np.testing.assert_array_equal(m[:,[0,1,4]],w.fly([cfg['A'],cfg['F'],cfg['C']]))
    write_json(dest,fixed)
    dest=DATA/'monitor.npz'
    if not dest.exists():
        rows=[];t0=time.perf_counter()
        for i in range(PLAN['blocks']):
            w,z=histories(PLAN['seed']+i,PLAN['n'],1,model)
            x=z.sensors
            a=run(w,list(cfg.values()))
            inv=Sensors(-x.probes,x.age,x.status,x.present)
            w.streams[:,0]=make_packets(inv,model)
            b=run(w,list(cfg.values()))
            np.testing.assert_array_equal(a[:,0],b[:,0])
            for group in (a,b):
                for j in (1,2,3):check_off(group,j,0)
            rows.append(np.stack([a,b],axis=1))
            if i%8==7:print('Watch',i+1,'elapsed',round(time.perf_counter()-t0,1),flush=True)
        save(dest,stats=np.vstack(rows),arms=np.array(list(cfg)),fields=np.array(FIELDS))
    with np.load(dest) as f:m=f['stats']
    report={}
    for idx,label in enumerate(('normal','inverted')):
        arms=dict(zip(cfg,m[:,idx].transpose(1,0,2)))
        tab={a+'-'+b:paired(arms[a],arms[b],2*len(PLAN['contrasts'])) for a,b in PLAN['contrasts']}
        report[label]=dict(arms={k:describe(v) for k,v in arms.items()},contrasts=tab)
        print(label,{k:int(v[:,0].sum()) for k,v in arms.items()},flush=True)
    write_json(OUT/'monitor.json',report)
if __name__=='__main__':main()
