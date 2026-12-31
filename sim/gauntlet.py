"""Untuned generalization check, separate from the original evaluation.
Every training flight had at most one wiring event. Here we switch to an
unannounced, different map on three, eight, or forty occasions per approach.
"""
import argparse, json, hashlib
from concurrent.futures import ThreadPoolExecutor
from flight import ROOT,DIR,trace,Live,skies,np
SEED=510982114

def timeline(r,n,which):
    if which=='three':
        events=np.column_stack([r.integers(a,b,n) for a,b in [(130,190),(265,343),(420,520)]])
    elif which=='eight':
        events=104+np.arange(8)[None,:]*60+r.integers(-12,13,(n,8))
    elif which=='forty':
        events=112+np.arange(40)[None,:]*11+r.integers(-2,3,(n,40))
    else:raise KeyError(which)
    directions=np.cumsum(r.integers(1,4,size=events.shape),axis=1)%4
    directions[directions==0]=4
    return np.stack([events,directions],axis=2)
def play(o):
    dest=ROOT/'runs'/o.run
    r=np.random.default_rng(o.seed)
    g=json.loads((dest/'pilot.json').read_text())['weights']
    cases=skies(o.count,o.seed+1)
    table={}
    archive={'starts':cases}
    for name in ['three','eight','forty']:
        programs=timeline(r,o.count,name)
        def run(i):
            c,pg=cases[i],programs[i]
            frames,stats=trace(g,c,program=pg)
            assert np.all(np.isfinite(frames))
            if i<2:
                seat=Live(g,c);events=dict(pg)
                for k in range(len(frames)-1):
                    assert np.array_equal(frames[k+1],seat.step(swap=int(events.get(k,0))))
                seat.close()
            times=[]
            for j,(tick,rot) in enumerate(pg):
                stop=pg[j+1,0] if j+1<len(pg) else len(frames)
                if tick+1>=len(frames):continue
                assert int(frames[tick+1,40])==rot%4
                matches=np.where(frames[tick+1:stop+1,20]==rot%4)[0]
                times.append(int(matches[0])+1 if len(matches) else -1)
            base,control=trace(g,c,mode=1,program=pg)
            # The featured pilot uses the neutral map before a switch. Other
            # classes can evolve reversed steering weights and a reversed
            # memory state together. Compare the same adaptive controller on
            # two schedules to test for advance knowledge in those classes.
            k=int(pg[0,0])+1
            if not np.array_equal(frames[:k],base[:k]):
                untouched,_=trace(g,c)
                assert np.array_equal(frames[:k],untouched[:k])
            return list(stats.values())+[len(times),sum(t!=-1 for t in times)],times,list(control.values())
        with ThreadPoolExecutor(o.jobs) as pool:
            rows=list(pool.map(run,range(o.count)))
        scores=np.array([v[0] for v in rows])
        measured=np.array([j for v in rows for j in v[1] if j>0])
        fixed=np.array([v[2] for v in rows])
        archive[name+'_frozen']=fixed
        archive[name]=programs
        archive[name+'_stats']=scores
        table[name]=dict(n=o.count,fixed_caught=int(fixed[:,0].sum()),planned=len(programs[0]),caught=int(scores[:,0].sum()),events=int(scores[:,-2].sum()),
              inferred=int(scores[:,-1].sum()),median_seconds=round(float(.02*np.median(measured)),4),
              median_miss_m=round(float(np.median(scores[:,3])),6))
        print(name,table[name],flush=True)
    result=dict(seed=o.seed,pilot_sha256=hashlib.sha256((dest/'pilot.json').read_bytes()).hexdigest(),tests=table)
    (dest/'gauntlet.json').write_text(json.dumps(result,indent=2))
    np.savez_compressed(dest/'gauntlet.npz',**archive)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',default='flightline')
    p.add_argument('--count',type=int,default=1024);p.add_argument('--seed',type=int,default=SEED)
    p.add_argument('--jobs',type=int,default=10)
    play(p.parse_args())
