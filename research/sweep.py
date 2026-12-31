"""Follow-up geometry audit, independent of the existing benchmark scores.

No forces are fed back to the pilot. The moving-arm check uses the rendered
hinge and sliding rail dimensions (omitting visual hardware) up to the handoff.
"""
from decision import PLAN2,DEST,freeze,roster
from trace_rail import *
from pathlib import Path
from hashlib import sha256
import os
SW=ct.CDLL(str(TEMP/('sweep.dll' if os.name=='nt' else 'sweep.so')))
for k,params in {'init':[ct.c_char_p],'sweep_segment':[D,D,I],'sweep_frame':[D,D,I,I],
  'sweep_trace':[D,I,I,D],'sweep_batch':[I,I,I,D,D,IA,D,IA,D,D,D,D,D]}.items():
 fn=getattr(SW,k);fn.argtypes=params;fn.restype=I if k=='init' else None
if not SW.init(str(SIM/'cockpit.xml').encode()):raise RuntimeError('Bad cockpit')
TARGET=CAPTURE/'Approach'
TARGET.mkdir(exist_ok=True)
LABELS='status witnessS vehicle obstacle gap lowerBound intervals depth handoffS'.split()
assert len(LABELS)==9
def sweep(f,old=False):
    if f.ndim!=2 or not 1<=len(f)<=1051 or f.shape[1]!=len(FRAME) or not np.isfinite(f).all():raise ValueError('Invalid trace')
    v=np.zeros(9)
    SW.sweep_trace(np.ascontiguousarray(f,float),len(f),int(old),v)
    return dict(zip(LABELS,v.tolist()))
def panel(w,cfg):
    n=len(w);a=len(cfg)
    if not (1<=n<=128 and 1<=a<=10 and 1<=JOBS<=128):raise ValueError()
    g=np.zeros((n,a,len(FIELDS)));s=np.zeros((n,a,9));h=np.zeros((n,a,11))
    def array(x,shape,t=float):
        y=np.ascontiguousarray(x,dtype=t)
        if y.shape!=shape or not np.isfinite(y).all():raise ValueError('Invalid sweep input')
        return y
    SW.sweep_batch(n,a,JOBS,GENES,array(w.cases,(n,14)),array(w.swaps,(n,1050),np.int32),
        array(w.field,(n,T,2)),array(w.kinds,(n,),np.int32),array(w.streams,(n,1,T,NP)),array(cfg,(a,NC)),g,s,h)
    assert np.isfinite(s).all() and np.isin(s[:,:,0],[0,1,2,3]).all() and (s[:,:,7]<=15).all()
    return g,s,h
def film():
    from flip_story import make_source
    model,p,_=get_inputs();summary={}
    for key,origin,idx in [('late','rail',1962),('vote','vote',3967)]:
        w,story=make_source(idx,origin,model)
        pilots=[story['left'],story['right']]
        rules=test_profiles()
        data={}
        for s,name in enumerate(('normal','reversed')):
            if s:w.streams[:,:,:,4:]*=-1
            results,stats,hands=panel(w,[rules[k] for k in pilots])
            for j,k in enumerate(pilots):
                f,out=trace(w,rules[k])
                np.testing.assert_array_equal(out,results[0,j])
                now=sweep(f);prior=sweep(f,True)
                np.testing.assert_array_equal(list(now.values()),stats[0,j])
                print(idx,name,k,prior['status'],'->',now['status'],'minimum lower bound',now['lowerBound'],flush=True)
                data[name+' '+k]=dict(approach=now,previousAnimation=prior)
        summary[str(idx)]=data
    return summary
def audit(label,arr,detail):
    z={}
    for j,name in enumerate(arr['arms'].tolist()):
        item={}
        for k,sensor in enumerate(['normal','reversed']):
            r=arr['contact'][:,k,j];h=arr['hand'][:,k,j];d=detail[:,k,j]
            if r.ndim==3:r=r[:,0]
            assert np.array_equal(d[:,8],h[:,0]) and np.array_equal(d[:,0]==3,r[:,1]==0)
            ok=d[:,0]==0;held=r[:,0]==1
            assert np.all(d[ok,5]>0)
            invalid=np.flatnonzero(held&~ok)
            item[sensor]=dict(n=len(h),clear=int(ok.sum()),overlap=int((d[:,0]==1).sum()),unresolved=int((d[:,0]==2).sum()),
               noHandoff=int((d[:,0]==3).sum()),held=int(held.sum()),heldAndClear=int((ok&held).sum()),
               excludedHolds=int(len(invalid)),firstExcluded=(int(invalid[0])+1 if len(invalid) else None),
               minBoundAmongClearHolds=float(d[ok&held,5].min()) if (ok&held).any() else None)
        z[name]=item
    print(label,'normal before, after',[(k,y['normal']['held'],y['normal']['heldAndClear']) for k,y in z.items()],flush=True)
    return z
def repeat(label,recompute):
    control=label=='control'
    plan=PLAN2 if control else POP
    n=plan['n'];blocks=plan['blocks'];seed=plan['seed'] if control else plan[label]
    cfg=roster() if control else make_rules()
    source=DEST/'hard.npz' if control else CAPTURE/(label+'.npz')
    with np.load(source) as v:arr={key:v[key] for key in v.files}
    cache=TARGET/(label+'.npz')
    if not recompute and cache.exists():
        with np.load(cache) as v:
            assert v['sourceHash'].item()==digest(source)
            np.testing.assert_array_equal(v['arms'],arr['arms'])
            np.testing.assert_array_equal(v['labels'],LABELS)
            return audit(label,arr,v['sweep'])
    assert arr['arms'].tolist()==list(cfg)
    model,p,_=get_inputs();rows=[]
    t=time.perf_counter()
    for k in range(blocks):
        w,_=histories(seed+k,n,int(label!='ordinary'),model)
        sl=slice(k*n,k*n+n)
        np.testing.assert_array_equal(scenario_hash(w),arr['digest'][sl])
        row=[]
        for j in (0,1):
            if j:w.streams[:,:,:,4:]*=-1
            g,s,h=panel(w,list(cfg.values()))
            np.testing.assert_array_equal(g,arr['game'][sl,j])
            np.testing.assert_array_equal(h,arr['hand'][sl,j])
            row.append(s)
        rows.append(np.stack(row,axis=1))
        if (k+1)%8==0:print('Geometry',label,k+1,'/',blocks,round(time.perf_counter()-t,1),'s',flush=True)
    data=np.vstack(rows)
    if cache.exists():
        with np.load(cache) as v:
            np.testing.assert_array_equal(data,v['sweep'])
            np.testing.assert_array_equal(v['labels'],LABELS)
            np.testing.assert_array_equal(v['arms'],arr['arms'])
            assert v['sourceHash'].item()==digest(source)
    else:np.savez_compressed(cache,sourceHash=digest(source),sweep=data,arms=list(cfg),labels=LABELS)
    return audit(label,arr,data)
def main():
    freeze()
    hero=film()
    if '--film' in sys.argv:return
    summary={name:repeat(name,'--repeat' in sys.argv) for name in ('hard','ordinary','control')}
    record=dict(note='Post-hoc geometric sensitivity only. No change to frozen holds. Same poses and handoffs, with closing arm boxes before the drop. No force model during closing.',
       labels=LABELS,film=hero,panels=summary,source={p:digest(HERE/p) for p in ['sweep.cpp','sweep.hpp','sweep.py','sweep_build.py']})
    write_json(TARGET/'result.json',record)
if __name__=='__main__':main()
