"""Falsification tests for the local six-sample decision and shared prefixes."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'research'))
from reflex_study import *
same=np.testing.assert_array_equal

def test():
    equivalence()
    model,_,_=get_inputs()
    policy,index=pilots()
    base=policy[0];raw=policy[index];gate=policy[-1]
    assert gate[0]==9 and raw[0]==7
    rng=np.random.default_rng(984000)
    tested=branches=opened=0
    rows=mutated=0
    for k in range(24):
        w,_=histories(984100+k,8,1,model)
        change(w,np.arange(8)%3!=0)
        empty=gate.copy();empty[2:4]=0.,10.
        full=gate.copy();full[2:4]=10.,0.
        q=np.array([base,raw,gate,full,empty])
        z=perform(w,q,record=True)
        g,c,s,h,o,f=z
        for v in [g,c,s,h,f]:
            same(v[:,0],v[:,4]);same(v[:,1],v[:,3])
        for i in range(len(w)):
            trigger=int(g[i,0,20]);last=int(round(g[i,0,2]*50))
            assert last>trigger+6
            sample=np.zeros(2)
            for j in range(1,7):
                line=f[i,0,trigger+j]
                assert line[41]==j-1
                sample=sample*(1-1./j)+(line[44:46]-line[48:50])*(1./j)
            same(sample,o[i,2,:2])
            b=abs(sample[1])<=gate[2] and sample[0]*sample[0]+sample[1]*sample[1]>=gate[3]*gate[3]
            assert b==o[i,2,3] and o[i,2,2]==1
            for v in [g,c,s,h,f]:same(v[i,2],v[i,int(b)])
            for a in range(1,5):
                same(f[i,0,:trigger+7],f[i,a,:trigger+7]);branches+=1
            tested+=1;opened+=int(b)
        # Replacing the entire predictor history must not alter any state.
        alt=w.take(slice(None));alt.streams=w.streams.copy()
        alt.streams[...,4:]=rng.normal(size=w.streams[...,4:].shape)*250
        for a,b in zip(z,perform(alt,q,record=True)):same(a,b)
        for stage in [0,1,5,6,7,23,75]:
            alt=w.take(slice(None));alt.field=w.field.copy()
            alt.field[:,stage:]=rng.uniform(-4,4,size=alt.field[:,stage:].shape)
            new=perform(alt,q,record=True)
            if stage>=6:same(o,new[4])
            for i in range(len(w)):
                end=int(g[i,0,20])+stage+1
                same(f[i,:,:end],new[-1][i,:,:end])
                rows+=end*5;mutated+=5
    assert 0<opened<tested
    # Also reject invalid controller settings at the Python boundary.
    for bad in [-1.,11.,np.inf,np.nan]:
        p=gate.copy();p[2]=bad
        try:perform(w,[p])
        except ValueError:pass
        else:raise AssertionError('Bad observer settings accepted')
    stats=dict(checked=tested,accepted=opened,declined=tested-opened,commonPrefixes=branches,
          changedMastPackets=tested*270,modifiedFutures=mutated,identicalPrefixRows=rows,freeze=fingerprint())
    print('PASS reflex cause/effect check',stats,flush=True)
    destination=REFLEX/'prefixes.json'
    if destination.exists():assert json.loads(destination.read_text())==stats
    else:write_json(destination,stats)
if __name__=='__main__':test()
