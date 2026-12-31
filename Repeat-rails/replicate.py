"""Replay the fixed larger test under the five rail settings, preserving the original nominal hashes."""
from pathlib import Path
import argparse, sys, time, json, hashlib, os
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'research'))
PLAN=json.loads((HERE/'design.json').read_text())
PARENT=ROOT/'Evidence/Storm/Cradle/Reflex/Replication'
RESULTS=HERE/'outcomes.npz'
def fingerprint(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def encode(o):
    return (json.dumps(o,indent=2,sort_keys=True)+'\n').encode()
def insist(path,data,record):
    if record and not path.exists():
        with path.open('xb') as fh:fh.write(data)
    assert path.read_bytes()==data,path
def mask(c,s,g):
    """Compact violations derived directly from measurements. Low three bits: hold, collision, no handoff."""
    n=len(g)
    assert c.shape==(n,3,5,26)
    s=s[:,:,0,None]
    assert np.isin(s,[0,1,2,3]).all() and np.isfinite(c).all() and not c[...,25].any()
    assert np.all(c[:,:,:1,1:11]==c[...,1:11])
    missing=c[...,1]==0
    assert ((g[:,:,17,None]!=0)==missing).all() and ((s==3)==missing).all() and not c[missing].any()
    active=c[...,10]!=0
    gap=c[...,7]
    a,b=c[...,11],c[...,12]
    block=(s==1)|(s==2)
    collision=block|(c[...,21]!=0)
    entry=(c[...,4]>=1.30,c[...,5]>=1.80,c[...,6]>=3.20,gap>=.42,c[...,8]>=.070,c[...,9]>=.13)
    first=(~active,np.minimum(a,b)<0,np.maximum(a,b)>.75,np.abs(a-b)>.5)
    last=(c[...,16]<.50,c[...,21]!=0,c[...,24]!=0,c[...,13]>4,c[...,14]>4,c[...,17]>1.10,
          c[...,18]>.10,c[...,19]>1.60,c[...,20]>1.85)
    accepted=~missing & ~np.logical_or.reduce(entry)
    engaged=~np.logical_or.reduce(first)
    retained=engaged & ~np.logical_or.reduce(last)
    assert np.all(accepted==(c[...,3]==1)) and np.all(engaged==(c[...,22]==1))
    assert np.all(retained==(c[...,23]==1)) and np.all((accepted&retained)==(c[...,0]==1))
    good=accepted&retained&~block
    code=good.astype('<u4')+collision.astype('<u4')*2+missing.astype('<u4')*4
    for k,test in enumerate([block,*entry,*first,*last],start=3):
        code|=test.astype('<u4')<<k
    assert np.all(good==((code>>3==0)&~missing))
    assert np.all(~good|~(missing|collision))
    return code

def go():
    if not __debug__:raise ValueError('Run with Python assertions enabled.')
    parser=argparse.ArgumentParser()
    action=parser.add_mutually_exclusive_group()
    action.add_argument('--record',action='store_true')
    action.add_argument('--smoke',action='store_true')
    args=parser.parse_args()
    import replication as repo
    from cradle_engine import MODES
    from reflex_engine import JOBS
    assert 1<=JOBS<=64
    assert list(MODES)==PLAN['settings']
    for key in ['batch','blocks','starts','margin','seed','pilots','weather','alphaDenominator']:
        assert PLAN[key]==repo.PLAN[key]
    assert ['-'.join(z) for z in repo.PLAN['comparisons']]==PLAN['comparisons']
    assert PLAN['batch']*PLAN['blocks']==PLAN['starts']==65536
    def stamp():
        return encode(dict(lock=repo.lock(),plan=fingerprint(HERE/'design.json'),script=fingerprint(Path(__file__)),
             parent={p:fingerprint(PARENT/p) for p in ['outcomes.npz','result.json','verification.json']},
             inputs={p:fingerprint(ROOT/'research'/p) for p in ['cradle_engine.py','level_study.py','cradle.xml','cradle.hpp']}))
    key=stamp()
    if args.record and RESULTS.exists():raise ValueError('To verify an existing copy, omit --record.')
    if not args.smoke:insist(HERE/'lock.json',key,args.record)
    if not args.record and not args.smoke:assert RESULTS.exists()
    model,_,_=repo.get_inputs()
    array,source=repo.pilots()
    assert source==3
    policies=array[[0,source,-1]].copy()
    n=PLAN['batch']
    with np.load(PARENT/'outcomes.npz',allow_pickle=False) as archive:
        original={k:archive[k] for k in archive}
    assert len(set(original['hash']))==1024 and original['starts'].shape==(65536,4)
    assert len(set(map(bytes,original['starts'])))==65536
    print('Locked 1,024 blocks of 64 starts. Workers',JOBS,flush=True)
    print('Plan',fingerprint(HERE/'design.json'),'nominal outcomes',fingerprint(PARENT/'outcomes.npz'),flush=True)
    boot=time.monotonic()
    rows=[]
    indices=(0,511,1023) if args.smoke else range(PLAN['blocks'])
    for k in indices:
        select=slice(k*n,(k+1)*n)
        w,_=repo.histories(PLAN['seed']+k,n,1,model)
        np.testing.assert_array_equal(original['starts'][select],w.cases[:,[6,7,10,11]])
        digest=hashlib.sha256()
        allmodes=hashlib.sha256()
        batch={}
        for name in PLAN['weather']:
            if name=='reversal':repo.change(w,np.ones(n,bool))
            ids=repo.scenario_hash(w).astype('S64').tobytes()
            digest.update(ids);allmodes.update(ids)
            z=repo.perform(w,policies,settings=5,reuse=False)
            g,c,s,h,o,_=z
            for value in [g,c[:,:,:1],s,h,o]:digest.update(value.astype('<f8',copy=False).tobytes())
            for value in z[:5]:allmodes.update(value.astype('<f8',copy=False).tobytes())
            admitted=repo.equality(z,1)
            np.testing.assert_array_equal(o[:,-1],original[name+'_reading'][select])
            if name=='normal':trigger=g[:,0,20].copy()
            else:np.testing.assert_array_equal(trigger,g[:,0,20])
            word=mask(c,s,g)
            assert np.all(word[:,2]==np.where(admitted[:,None],word[:,1],word[:,0]))
            for q in range(5):
                for i,indicator in enumerate(repo.metric(g,c[:,:,q],s)):
                    np.testing.assert_array_equal((word[:,:,q]&(1<<i))!=0,indicator)
            np.testing.assert_array_equal(original[name][select],word[:,:,0]&7)
            batch[name]=word
        assert digest.hexdigest()==original['hash'][k],('Nominal block changed',k)
        batch['raw']=np.array([allmodes.digest().hex()],dtype='S64')
        rows.append(batch)
        if (k+1)%16==0 or args.smoke or k==0:print(k+1,'of',PLAN['blocks'],'blocks verified,',round(time.monotonic()-boot,2),'s',flush=True)
    assert key==stamp()
    if args.smoke:
        print('PASS boundary and interior blocks, including original digests and all five settings')
        return
    final={k:np.concatenate([r[k] for r in rows]) for k in rows[0]}
    assert len(set(final['raw']))==1024 and all(final[k].shape==(65536,3,5) for k in PLAN['weather'])
    if args.record:
        with RESULTS.open('xb') as f:np.savez_compressed(f,**final)
    with np.load(RESULTS,allow_pickle=False) as data:
        assert set(data.files)==set(final)
        for field in final:np.testing.assert_array_equal(final[field],data[field])
    print('PASS 393,216 approaches from reset, 1,966,080 rail records, 1,024 original block digests.',flush=True)
    print('Verified',fingerprint(RESULTS),flush=True)

if __name__=='__main__':go()
