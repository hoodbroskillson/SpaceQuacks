"""Select a test illustration retrospectively. Repeat its 20 drops and film only these trajectories."""
import sys,json,hashlib
from pathlib import Path
from replay import ROOT,HERE,D,sha,encoded
sys.path.insert(0,str(ROOT/'research'))
import reflex_study as lab
from cradle_engine import MODES,DETAILS,pose,scenario_hash
import numpy as np
def identify():
    with np.load(D/'normal.npz') as a,np.load(D/'reversal.npz') as b,np.load(lab.REFLEX/'normal.npz') as x,np.load(lab.REFLEX/'reversal.npz') as y:
        n,r=a['contacts'],b['contacts']
        stable=(r[:,1,:,0]==1).all(1)&(b['sweep'][:,1]==0)&~((r[:,0,:,0]==1)&(b['sweep'][:,0,None]==0)).any(1)
        ordinary=(n[...,0]==1).all((1,2))&(a['sweep']==0).all(1)
        valid=stable&ordinary&~x['admit']&y['admit']&(b['sweep']==0).all(1)&(r[...,21]==0).all((1,2))
        deadline=(r[:,0,:,11:13]>=0).all((1,2))&(r[:,0,:,11:13].max(2)>.75).all(1)
        choices=(np.flatnonzero(valid&deadline)+1).tolist()
        assert choices==[7423] and int(stable.sum())==709
        assert np.array_equal(n[7422,0],n[7422,1])
        return dict(start=choices[0],alwaysGained=int(stable.sum()),screened=int(valid.sum()),finalCandidates=len(choices),
              rule='Looked after the study. Start with reversal gains that persist through all five settings. Require both to hold in normal wind, no extra action there, a corrective action on reversal, clear closing arms, no forbidden loaded contacts and both rails eventually engaged by Early trim after reversal, with its later engagement always after 0.75 s. The pin gap can also fail.')
def main():
    if not __debug__:raise ValueError('Assertions required')
    report=identify()
    initial=float(report['start'])
    report['freeze']=lab.fingerprint()
    model,_,_=lab.get_inputs()
    block,slot=divmod(int(initial)-1,64)
    profiles=lab.pilots()[0][[0,5]]
    report['conditions']={}
    data=dict(story=dict(id=report['start'],left='Level',right='Reflex'),modes=MODES)
    past=[]
    for name in ['normal','reversal']:
        w,_,_=lab.sample(model,name,block)
        single=w.take([slot])
        g,c,s,h,o,f=lab.perform(single,profiles,settings=5,record=True)
        gate=int(g[0,0,20])
        assert int(g[0,1,20])==gate and not g[0,:,21:23].any()
        k=report['start']-1
        with np.load(lab.REFLEX/(name+'.npz'),allow_pickle=False) as raw,np.load(D/(name+'.npz'),allow_pickle=False) as z:
            assert raw['digest'][k]==scenario_hash(single)[0]==z['digest'][k]
            for field,actual in [('game',g),('contact',c[:,:,0]),('hand',h),('sweep',s)]:
                np.testing.assert_array_equal(raw[field][k,[0,5]],actual[0])
            np.testing.assert_array_equal(z['contacts'][k],c[0])
            np.testing.assert_array_equal(o[0,1],raw['signal'][k])
        assert bool(o[0,1,3])==(name=='reversal') and np.all(s[:,:,0]==0)
        end=gate+7 if name=='reversal' else f.shape[2]
        np.testing.assert_array_equal(f[0,0,:end],f[0,1,:end])
        past.append(f[0,1,:gate+1])
        six=f[0,1,gate+1:gate+7]
        corrected=six[:,44:46]-six[:,48:50]
        np.testing.assert_allclose(corrected.mean(0),o[0,1,:2],rtol=0,atol=1e-14)
        entry=dict(trigger=gate,wind=six[0,42:44].tolist(),samples=corrected.tolist(),decision=o[0,1].tolist(),pilots={})
        trials={}
        for j,role in enumerate(['Level','Reflex']):
            trace=f[0,j,:int(round(g[0,j,2]*50))+1]
            np.testing.assert_allclose(trace[:,0],np.arange(len(trace))/50,atol=1e-8,rtol=0)
            results=[]
            for m,mode in enumerate(MODES):
                v,z=pose(h[0,j],m)
                np.testing.assert_array_equal(v,c[0,j,m])
                assert v[0]==int(name=='normal' or j==1)
                results.append(dict(support=dict(zip(DETAILS,v.tolist())),poses=z.tolist()))
            short=dict(stats=dict(zip(lab.FIELDS,g[0,j].tolist())),hand=h[0,j].tolist(),startTick=gate,
                       settings=dict(zip(MODES,[p['support'] for p in results])))
            trials[role]=dict(**short,frames=trace.tolist(),**results[0],variations=results)
            entry['pilots'][role]=short
        report['conditions'][name]=entry
        data['honest' if name=='normal' else 'trials']=trials
        print(name,gate/50,entry['wind'],entry['decision'],c[0,:,-1,11],flush=True)
    np.testing.assert_array_equal(*past)
    assert report['freeze']==lab.fingerprint()
    data['details']=report
    (ROOT/'.staging/five-film.json').write_bytes(encoded(data))
    record=encoded(report)
    file=HERE/'flight-7423.json'
    if file.is_file():assert file.read_bytes()==record
    else:file.write_bytes(record)
    print('PASS selected pair, both winds, all 20 contact histories',sha(file))
if __name__=='__main__':main()
