"""Replay all three local policies with the same absolute reference field."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'research'))
from level_study import *
ABS=ct.CDLL(str(TEMP/('anchor.dll' if os.name=='nt' else 'anchor.so')))
for key,target in [('init',SIM/'cockpit.xml'),('cradle_init',HERE/'cradle.xml')]:
    f=getattr(ABS,key);f.argtypes=[ct.c_char_p];f.restype=I
    if not f(str(target).encode()):raise ValueError('Models failed to load')
ABS.anchored_batch.argtypes=[IA,*LEVEL.level_batch.argtypes]
ABS.anchored_batch.restype=None
def anchored(w,reference,cfg,a,late):
    n=len(w);m=len(cfg)
    assert (n,m)==(64,3)
    assert reference.shape==(n,) and np.all(reference==np.rint(reference)) and np.all((reference>0)&(reference<=1050))
    assert np.all(cfg[:,0]==1) and np.all(cfg[:,1]==1)
    g=np.zeros((n,m,len(FIELDS)));s=np.zeros((n,m,9));h=np.zeros((n,m,11));c=np.zeros((n,m,len(DETAILS)))
    def asarray(v,shape,dtype=float):
        if np.shape(v)!=shape or not np.isfinite(v).all():raise ValueError('Shape')
        return np.ascontiguousarray(v,dtype=dtype)
    ABS.anchored_batch(asarray(reference,(n,),np.int32),n,m,JOBS,GENES,asarray(w.cases,(n,14)),
       asarray(w.swaps,(n,1050),np.int32),asarray(w.field,(n,T,2)),asarray(w.kinds,(n,),np.int32),
       asarray(w.streams,(n,1,T,NP)),asarray(cfg,(m,NC)),asarray(np.column_stack([a,late]),(m,15)),
       1,1,g,c,s,h,None)
    assert not c[:,:,25].any()
    return dict(game=g,contact=c,sweep=s,hand=h)
def run():
    stamp=lock()
    model,_,_=get_inputs()
    ix=[0,2,3]
    names=[PLAN['pilots'][k] for k in ix]
    cfg,a,late=[row[ix] for row in lineup()]
    with np.load(TARGET/'hard.npz') as data:
        reference={k:data[k][:,ix] for k in ['game','contact','sweep','hand']}
        ids=data['digest']
    slices=[]
    t=time.monotonic()
    for k in range(128):
        sl=slice(k*64,(k+1)*64)
        w,_=environment(model,'hard',k)
        np.testing.assert_array_equal(scenario_hash(w),ids[sl])
        r=anchored(w,reference['game'][sl,0,20],cfg,a,late)
        for tag,rows in r.items():
            assert np.isfinite(rows).all()
            np.testing.assert_array_equal(reference[tag][sl,::2],rows[:,::2])
            same=reference['game'][sl,1,20]==reference['game'][sl,0,20]
            np.testing.assert_array_equal(reference[tag][sl,1][same],rows[:,1][same])
        slices.append(r)
        if (k+1)%16==0:print('Common clock',k+1,round(time.monotonic()-t,1),'s',flush=True)
    output={k:np.concatenate([r[k] for r in slices]) for k in reference}
    path=TARGET/'absolute.npz'
    if path.exists():
        with np.load(path) as arc:
            for k,v in output.items():np.testing.assert_array_equal(arc[k],v)
            np.testing.assert_array_equal(ids,arc['digest'])
    else:save(path,arms=np.array(names),digest=ids,**output)
    def wins(r):return metric(r['game'],r['contact'],r['sweep'])[0]
    normal=wins(reference);held=wins(output)
    diff=reference['game'][:,1,20]-reference['game'][:,0,20]
    result=dict(freeze=stamp,description='All three local pilots encounter the same reference field at the original trigger frame. The near-tower wake depends on each trajectory. No forecast inputs.',
        num=len(held),offsetHistogram={str(int(k)):int((diff==k).sum()) for k in np.unique(diff)},
        arms={k:dict(normal=int(normal[:,i].sum()),absolute=int(held[:,i].sum()),changed=int((normal[:,i]!=held[:,i]).sum())) for i,k in enumerate(names)},
        gained=int((held[:,1]&~held[:,2]).sum()),lost=int((held[:,2]&~held[:,1]).sum()))
    print(result)
    f=TARGET/'absolute.json'
    if f.exists():assert result==json.loads(f.read_text())
    else:write_json(f,result)
if __name__=='__main__':run()
