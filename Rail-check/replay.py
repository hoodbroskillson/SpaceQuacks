"""Verify every saved handoff under the five original contact settings.
Use in a separate Rail-check folder next to research/ and Evidence/.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,sys,time,hashlib,os,argparse
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
PLAN=json.loads((HERE/'plan.json').read_text())
SOURCE=ROOT/PLAN['base']
D=HERE/'results'
D.mkdir(exist_ok=True)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def encoded(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def write_once(p,v):
    if p.exists():assert p.read_bytes()==v,p
    else:
        with p.open('xb') as f:f.write(v)
def fingerprint():
    sources={SOURCE/(name+'.npz') for key,name,*_ in PLAN['rows']}
    sources.add(SOURCE/'Approach/hard.npz')
    sources.update(ROOT/'research'/k for k in ('cradle.hpp','cradle.xml','cradle_engine.py','cradle_build.py'))
    sources.update(HERE/k for k in ('plan.json','replay.py'))
    return {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(sources)}
def run(row,pool,recheck,smoke=False):
    from cradle_engine import pose,MODES,DETAILS
    name,src,wind,base,test,n,subset,film=row
    path=SOURCE/(src+'.npz')
    assert list(MODES)==PLAN['settings']
    with np.load(path,allow_pickle=False) as f:
        arms=f['arms'].tolist()
        cols=[arms.index(base),arms.index(test)]
        assert f['fields'].tolist()==DETAILS
        r=f['hand']
        if wind is not None:
            with np.load(SOURCE/'Approach/hard.npz',allow_pickle=False) as app:
                assert app['sourceHash'].item()==sha(path)
                assert f['arms'].tolist()==app['arms'].tolist()
                sweep=app['sweep'][:,wind][:,cols,0]
            hand=r[:,wind][:,cols]
            recorded=f['contact'][:,wind][:,cols]
            reference=recorded[:,:,0]
            failed=f['game'][:,wind][:,cols,17]
        else:
            hand=r[:,cols]
            recorded=f['variants'][:,cols]
            reference=f['contact'][:,cols]
            sweep=f['sweep'][:,cols,0]
            failed=f['game'][:,cols,17]
        ids=f['digest']
    assert hand.shape==(n,2,11) and len(set(ids))==n
    assert recorded.shape==(subset,2,5,26) and reference.shape==(n,2,26)
    assert np.isfinite(hand).all() and np.isin(sweep,[0,1,2,3,4]).all()
    missing=reference[:,:,1]==0
    np.testing.assert_array_equal(missing,failed!=0)
    np.testing.assert_array_equal(missing,hand[:,:,0]==0)
    assert not np.any(hand[missing]) and not np.any(reference[missing])
    assert np.all(np.abs(hand)<10000)
    body=np.zeros((n,2,5,26))
    def solve(k):
        for j in (0,1):
            if missing[k,j]:continue
            for s in range(5):
                body[k,j,s]=pose(hand[k,j],s)[0]
        np.testing.assert_array_equal(body[k,:,0],reference[k])
        if k<subset:np.testing.assert_array_equal(body[k],recorded[k])
    print(name,'reading',n,'paired handoffs',flush=True)
    if smoke:
        for k in set([0,subset-1,n-1,film-1 if film else 0]):solve(k)
        return
    for start in range(0,n,512):
        list(pool.map(solve,range(start,start+512)))
        print(name,start+512,'of',n,round(time.monotonic()-begun,1),'seconds',flush=True)
    assert np.isfinite(body).all() and not np.any(body[...,25])
    v=dict(contacts=body,arms=np.array([base,test]),modes=np.array(MODES),sweep=sweep.astype(np.int8),
           missing=missing,digest=ids)
    file=D/(name+'.npz')
    if recheck or file.exists():
        with np.load(file,allow_pickle=False) as ref:
            assert set(ref.files)==set(v)
            for key,vv in v.items():np.testing.assert_array_equal(ref[key],vv)
    else:
        with file.open('xb') as out:np.savez_compressed(out,**v)
    summary=dict(pairs=n,reportedEarlier=subset,missing=int(missing.sum()),evaluated=int(body[...,1].sum()),
        integrated=int(body[...,10].sum()),sha256=sha(file))
    assert summary['evaluated']==(2*n-summary['missing'])*5
    print('Verified',name,summary,flush=True)
    return summary
def main():
    global begun
    if not __debug__:raise ValueError('Use normal Python with assertions')
    cli=argparse.ArgumentParser()
    cli.add_argument('--workers',type=int,default=5)
    action=cli.add_mutually_exclusive_group()
    action.add_argument('--smoke',action='store_true');action.add_argument('--record',action='store_true')
    args=cli.parse_args()
    if not 1<=args.workers<=32:raise ValueError('Choose 1 to 32 workers')
    sys.path.insert(0,str(ROOT/'research'))
    import cradle_engine
    marker=fingerprint()
    stamp=D/'lock.json'
    if args.record:write_once(stamp,encoded(marker))
    if not args.smoke:assert stamp.read_bytes()==encoded(marker)
    begun=time.monotonic()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        report={r[0]:run(r,pool,not args.record,args.smoke) for r in PLAN['rows']}
    assert marker==fingerprint()
    if args.smoke:
        print('PASS all panel shapes and boundary replays')
        return
    assert sum(v['pairs'] for v in report.values())==38912
    manifest=D/'integration.json'
    if args.record:write_once(manifest,encoded(report))
    else:assert manifest.read_bytes()==encoded(report)
    print('PASS five contact settings, 38,912 paired starts')
if __name__=='__main__':main()
