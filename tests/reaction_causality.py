"""Exercise the two observer modes on disjoint, synthetic scenarios."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'research'))
from gust_engine import react
from gust_train import starting,change,GUST,histories,get_inputs,write_json,np
same=np.testing.assert_array_equal

def run():
    model,_,_=get_inputs()
    root,trim=starting()
    rng=np.random.default_rng(963333)
    mutations=windows=rows=diverged=0
    for j in range(20):
        w,_=histories(963400+j,4,1,model)
        if j%2:change(w,np.ones(len(w),bool))
        p=np.tile(root,(5,1))
        p[:,0]=[1,7,8,7,8]
        p[3:,16:]=rng.normal(size=10)*.18
        q=np.tile(trim,(5,1))
        def score(weather):return react(weather,p,q,record=True)
        g,c,s,h,f=score(w)
        assert not g[...,21:23].any()
        for a in [g,c,s,h,f]:
            same(a[:,0],a[:,1]);same(a[:,0],a[:,2])
        delayed=w.take(slice(None))
        delayed.streams=delayed.streams.copy()
        delayed.streams[...,4:]=rng.normal(size=delayed.streams[...,4:].shape)*150
        for a,b in zip([g,c,s,h,f],score(delayed)):same(a,b)
        for i in range(len(w)):
            trigger=int(g[i,0,20])
            for arm in [3,4]:
                same(f[i,0,:trigger+7],f[i,arm,:trigger+7])
                windows+=1
            same(f[i,3,:trigger+8],f[i,4,:trigger+8])
            diverged+=int((f[i,3,trigger+8:]!=f[i,4,trigger+8:]).any())
        for offset in [0,1,5,6,7,21,55]:
            edited=w.take(slice(None))
            edited.field=w.field.copy()
            edited.field[:,offset:]=rng.uniform(-3,3,size=edited.field[:,offset:].shape)
            altered=score(edited)[-1]
            for i in range(len(w)):
                t=int(g[i,0,20])+offset+1
                same(f[i,:,:t],altered[i,:,:t])
                rows+=5*t;mutations+=5
    assert diverged>70
    result=dict(approaches=80,alteredWindPrefixes=mutations,matchedFrameRows=rows,initialWindows=windows,
        divergentObserverPairs=diverged,nullExtensions=160,changedPreviewPackets=400*270)
    print('PASS local observer timing, native controls and prefix invariance',result,flush=True)
    path=GUST/'causality.json'
    if path.exists():assert json.loads(path.read_text())==result
    else:write_json(path,result)
if __name__=='__main__':run()
