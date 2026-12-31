"""Independent row-level checks for this companion. Run in the studio .venv."""
from pathlib import Path
import numpy as np
import json,sys,math
here=Path(__file__).resolve().parent
project=here.parent
source=project/'Evidence/Storm/Cradle/Reflex'
data=np.load(here/'paired.npz')
q=json.loads((here/'new-check.json').read_bytes())
assert len(set(data['tag']))==8192
for f in ['normal','reversal','late','ordinary','fluid','turned']:
    assert not set(data['tag']).intersection(set(np.load(source/(f+'.npz'))['digest']))
for w in ['normal','reversal']:
    outcomes=data[w]
    counts=[[0]*7 for _ in range(5)]
    for (a,b,ready,act),raw in zip(data[w+'_reading'],outcomes,strict=True):
        line=list(map(int,raw))
        e,p=line[:2]
        assert all(z in [0,1,2,4,6] for z in line)
        choices=[False, bool(ready),ready and math.hypot(a,b)>=.3,ready and abs(b)<=.625,bool(act)]
        assert choices[4]==bool(choices[2] and choices[3])
        for j,(active,z) in enumerate(zip(choices,line)):
            assert z==(p if active else e)
            for k,i in enumerate([bool(active),z==1,z==1 and e!=1,z!=1 and e==1,bool(z&2),bool(z&2) and not(e&2),bool(z&4)]):
                counts[j][k]+=i
    assert counts==[list(q[w]['pilots'][name].values()) for name in ('Early','Pulse','strength only','side limit only','Reflex')]
    assert (outcomes[:,1]&2==outcomes[:,2]&2).all()
    assert (outcomes[:,3]&2==outcomes[:,4]&2).all()
    print(w,counts)
sys.path.insert(0,str(project/'research'))
from reflex_study import pilots, get_inputs, histories, change, perform, metric, scenario_hash, REFLEX
model,_,_=get_inputs()
cfg,_=pilots()
variants=cfg[[5,5,5,3,0]].copy()
variants[1,3]=0
variants[2,2]=10
for b in (0,27,63):
    sim,_=histories(3745000+b,64,1,model)
    span=slice(64*b,64*b+64)
    for i,name in enumerate(['normal','reversal']):
        if i:change(sim,np.ones(64,bool))
        tag=(2*b+i)*64
        np.testing.assert_array_equal(scenario_hash(sim),data['tag'][tag:tag+64])
        g,c,s,h,o,_=perform(sim,variants)
        holds,interference,missing=metric(g,c[:,:,0],s)
        code=holds+2*interference+4*missing
        np.testing.assert_array_equal(code[:,::-1],data[name][span])
        np.testing.assert_array_equal(o[:,0],data[name+'_reading'][span])
print('All 40960 outcomes recounted. 1920 flights reproduced in reverse pilot order.')
