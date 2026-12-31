"""Recreate supporting measurements without altering any film, test or trained weights.
Run with the studio's .venv from the project root after Setup Storm.cmd.
The first pass loads the archival records. --fresh also flies five fixed policies.
"""
import json, sys, tempfile, hashlib
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0,str(ROOT/'research'))
from reflex_study import pilots, get_inputs, REFLEX, histories, change, perform, metric, fluid_panel, scenario_hash
from fluid import velocity_history, DRIFT, DOMAIN, PAD
import fluid

def write(name,data):
    target=HERE/name
    if target.exists():
        assert json.loads(target.read_bytes())==data, name
    else:
        target.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
def count(outcome,r):
    x,y,ready,opened=r.T
    complete=ready==1
    cap=abs(y)<=.625
    strong=x*x+y*y>=.30**2
    masks=[np.zeros_like(cap),complete,complete&strong,complete&cap,complete&cap&strong]
    np.testing.assert_array_equal(masks[-1],opened)
    base,pulse,actual=outcome[:,0],outcome[:,1],outcome[:,-1]
    assert np.array_equal(base[~complete],pulse[~complete])
    results={}
    for j,(a,key) in enumerate(zip(masks,['Early','Pulse','strength only','side limit only','Reflex'])):
        code=np.where(a,pulse,base)
        if outcome.shape[1]==5:np.testing.assert_array_equal(outcome[:,j],code)
        if j==4:np.testing.assert_array_equal(code,actual)
        results[key]=dict(used=int(a.sum()),held=int((code&1).sum()),gained=int(((code&1)>(base&1)).sum()),
            lost=int(((code&1)<(base&1)).sum()),interferences=int(((code&2)>0).sum()),
            added=int(((code&2)>(base&2)).sum()),missing=int(((code&4)>0).sum()))
    return dict(n=len(r),pilots=results)
def flags(h,i,m):
    return h.astype('u1')+2*i.astype('u1')+4*m.astype('u1')
def archival():
    with tempfile.TemporaryDirectory(dir=ROOT/'.staging') as tmp:
        old=fluid.OUT
        try:
            fluid.OUT=Path(tmp)
            test=fluid.validate()
            assert test==json.loads((ROOT/'Evidence/Storm/fluid-check.json').read_bytes())
        finally:fluid.OUT=old
    data={}
    path=REFLEX/'Replication'
    report=json.loads((path/'result.json').read_bytes())
    with np.load(path/'outcomes.npz') as f:
        assert hashlib.sha256((path/'outcomes.npz').read_bytes()).hexdigest()==report['archive']
        for k in ('normal','reversal'):
            data[k]=count(f[k],f[k+'_reading'])
            for p,ref in report['groups'][k]['pilots'].items():
                row=data[k]['pilots']['Early' if p=='Level' else p]
                assert [row[q] for q in ('held','interferences','missing')]==[ref[q] for q in ('held','contacts','missing')]
    for panel in ('fluid','late','turned','ordinary','normal','reversal'):
        with np.load(REFLEX/(panel+'.npz')) as f:
            ix=[list(f['arms']).index(n) for n in ('Level','Pulse','Reflex')]
            data['first-'+panel]=count(flags(*metric(f['game'],f['contact'],f['sweep']))[:,ix],f['signal'])
    write('recount.json',data)
    model,_,_=get_inputs()
    seed=990500
    w,weather,diag,frames=fluid_panel(seed,16,model,32,1,True)
    w.streams=w.streams[:,:1].copy()
    cfg,_=pilots()
    g,c,s,h,o,_=perform(w,cfg)
    with np.load(REFLEX/'fluid.npz') as f:
        np.testing.assert_array_equal(f['digest'][:16],scenario_hash(w))
        for a,k in ((g,'game'),(c[:,:,0],'contact'),(s,'sweep'),(h,'hand'),(o[:,-1],'signal')):
            np.testing.assert_array_equal(a,f[k][:16])
    phase=np.random.default_rng(seed+100).uniform(0,DOMAIN,(16,2))[0]
    # Real spatial vorticity of the archived first example, sampled at 80 ms.
    u,v=np.moveaxis(np.array(frames,dtype=float),1,0)
    k=np.fft.fftfreq(32)*32
    omega=np.fft.ifft2(1j*(np.fft.fft2(v)*k[None,None,:]-np.fft.fft2(u)*k[None,:,None])).real
    t=np.arange(0,len(fluid.S),4)
    pick=(t>=PAD)&(t<PAD+270)
    target=weather.truth[0,t[pick]-PAD]
    res=dict(seed=seed,indices=(t[pick]-PAD).tolist(),port=((phase+[DRIFT*1.30,0])%DOMAIN/DOMAIN).tolist(),
        probes=[((phase+[0,d])%DOMAIN/DOMAIN).tolist() for d in [-.038,.038]],
        gust=target.round(6).tolist(),limits=diag,omega=omega[pick].round(5).tolist())
    write('wind.json',res)
    print('Fluid check and all 96 replays matched. Snapshots:',len(res['omega']),flush=True)
    return data

def fresh():
    # Fixed before collecting new results. Descriptive mechanism check only.
    model,_,_=get_inputs()
    cfg,src=pilots()
    assert src==3
    acts=cfg[[0,src,-1,-1,-1]].copy()
    acts[2,2]=10.0 # abs(y) never reaches 10 in the recorded sample
    acts[3,3]=0.
    records={}
    tags=[]
    for block in range(64):
        w,_=histories(3745000+block,64,1,model)
        for name in ('normal','reversal'):
            if name=='reversal':change(w,np.ones(64,bool))
            g,c,s,h,o,_=perform(w,acts,reuse=False)
            assert np.max(abs(o[:,-1,1]))<10
            for j in range(2,5):
                # Only mode 9 logs a gate. Pulse (mode 7) reports its outcome only.
                np.testing.assert_array_equal(o[:,j,:3],o[:,4,:3])
                choose=(o[:,j,3]==1).astype(int)
                for x in [g,c,s,h]:
                    np.testing.assert_array_equal(x[:,j],x[np.arange(len(choose)),choose])
            records.setdefault(name,[]).append(flags(*metric(g,c[:,:,0],s)))
            records.setdefault(name+'_reading',[]).append(o[:,-1])
            tags.extend(scenario_hash(w).tolist())
        if (block+1)%8==0:print('Block',block+1,'/64',flush=True)
    d={k:np.concatenate(v) for k,v in records.items()}
    d['tag']=np.array(tags)
    assert len(set(tags))==len(tags)
    target=HERE/'paired.npz'
    if target.exists():
        with np.load(target) as archive:
            for k,x in d.items():np.testing.assert_array_equal(archive[k],x)
    else:np.savez_compressed(target,**d)
    r={k:count(d[k],d[k+'_reading']) for k in ['normal','reversal']}
    write('new-check.json',r)
    print(r)
if __name__=='__main__':
    assert __debug__
    print('Starting fixed comparison',flush=True)
    archival()
    if '--fresh' in sys.argv:fresh()
