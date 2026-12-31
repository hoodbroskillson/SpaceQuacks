"""Rebuild start identifiers without importing the simulator, any fitting code or its hashes.

The identifier uses only unscaled state. Altitude, initial
descent, phase and thrust factor identify the same draw even when weather,
lateral difficulty, steering schedule or available sensors were changed.
"""
import json, hashlib
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'Evidence/Storm'
D=BASE/'Cradle'
def read(p):
    return json.loads(p.read_bytes())
def stamp(arr):
    return hashlib.sha256(arr.tobytes()).hexdigest()

def block(seed,n):
    r=np.random.default_rng(10_000_000+seed)
    x=r.uniform(22,53,n)
    y=r.uniform(-36,36,n)
    z=r.uniform(245,340,n)
    u=-x/9+r.uniform(-3,3,n)
    v=-y/9+r.uniform(-3,3,n)
    p=r.uniform(-.12,.12,n)
    q=r.uniform(-.12,.12,n)
    vz=-np.sqrt(z)*r.uniform(2.65,3.30,n)
    a=r.uniform(-.44,.44,n)
    b=r.uniform(-.44,.44,n)
    angle=r.uniform(0,6.28,n)
    thrust=r.uniform(.962,1.038,n)
    marker=r.integers(125,319,n)
    initial=np.column_stack([x,y,u,v,p,q,z,vz,a,b,angle,thrust,marker,np.zeros(n)]).astype('<f8')
    keys=initial[:,[6,7,10,11]].copy(order='C')
    initial[:,[0,1,2,3,4,5,8,9]]*=2.27
    r=np.random.default_rng(10_930_019+seed)
    switch=np.empty((n,8),'<u2')
    prev=np.zeros(n,dtype=int)
    for j in range(8):
        tick=r.integers(86+585*j//8,86+585*(j+1)//8,n)
        prev=(prev+r.integers(1,4,n))%4
        switch[:,j]=tick*8+np.where(prev==0,4,prev)
    return keys,initial,switch

def main():
    sources=sorted((BASE/'Training').glob('*.json'))
    sources+= [D/(k+'.json') for k in ('Local','Forecast','Crosscheck')]
    sources+= [D/'Level'/(k+'.json') for k in ('trim','late')]
    sources+= [D/'Gust'/(k+'.json') for k in ('Mixed','Standard','Tracking','Snapshot')]
    sources+= [D/'Reflex'/(k+'.json') for k in ('Pulse','Careful')]
    seed_map={}
    work=confirm=0
    def train(key,seed,n):
        if seed in seed_map:
            assert seed_map[seed]==(key,n),seed
        seed_map[seed]=(key,n)
    for i,filename in enumerate(sources):
        p=read(filename)
        history=p['history']
        n=(64 if i<12 else 48 if i>=21 else 40)
        for row in history:train('training',row['seed'],n)
        work+=p.get('flights',p.get('rewardEpisodes'))
        if i<12:
            start,nb,length=170100,10,96
            assert len(p['validation'])==p['selection_arms'] and nb*length==p['selection_n']
            confirm+=p['selection_n']*p['selection_arms']
        elif i<15:
            start,nb,length=820000,8,64
            assert nb*length==p['selectionN']
            confirm+=p['selectionN']*len(p['selectionHits'])
        else:
            start,nb,length=p['validation'],16 if i>=21 else 8,64
            assert nb*length*len(p['selectionHits'])==p['selectionEpisodes']
            confirm+=p['selectionEpisodes']
        for j in range(nb):train('checkpoint',start+j,length)
    assert len(sources)==23 and work==1_496_064 and confirm==190_208,(len(sources),work,confirm)
    cand=read(D/'Reflex/choice.json')
    for j in range(64):train('threshold',cand['seed']+j,64)
    assert cand['courses']==4096
    ids=set()
    sizes={}
    def add(keys,category):
        incoming=set(map(bytes,keys))
        assert len(incoming)==len(keys) and ids.isdisjoint(incoming),category
        ids.update(incoming)
        sizes[category]=sizes.get(category,0)+len(keys)
    for seed,(purpose,n) in seed_map.items():
        add(block(seed,n)[0],purpose)
    banks={}
    for folder,stem,start,layout in [('Level','flight','hard','groups'),('Gust','gust','normal','populations'),('Reflex','reflex','normal','populations')]:
        plan=read(ROOT/'research'/(folder.lower()+'-plan.json'))[layout]
        main_seeds=None
        for panel,(seed,b,n) in plan.items():
            keys,hard,swaps=[np.vstack(parts) for parts in zip(*(block(k,n) for k in range(seed,seed+b)))]
            if panel==start:
                main_seeds=keys
                file=ROOT/'.staging'/(stem+'-bank.bin')
                if file.exists():
                    meta=read(D/folder/'bank.json')
                    raw=np.fromfile(file,'u1').reshape(meta['count'],meta['stride'])
                    assert stamp(raw)==meta['scenarios']
                    np.testing.assert_array_equal(raw.view('<f8')[:,:14],hard)
                    np.testing.assert_array_equal(raw.view('<u2')[:,2216:2224],swaps)
                    banks[folder]=dict(starts=len(hard),initialValues=hard.size,switchCodes=swaps.size,draws=stamp(keys))
                else:raise FileNotFoundError(file)
            elif panel in ['reversal','steady']:
                np.testing.assert_array_equal(keys,main_seeds[:len(keys)])
                continue
            assert set(range(seed,seed+b)).isdisjoint(seed_map)
            add(keys,folder)
    assert sizes['Level']==11264 and sizes['Gust']==11264 and sizes['Reflex']==15360
    assert sum(v['starts'] for v in banks.values())==20480
    study=read(ROOT/'research/replication-plan.json')
    verify=[]
    for k in range(study['blocks']):
        seed=study['seed']+k
        assert seed not in seed_map
        keys=block(seed,study['batch'])[0]
        verify.append(keys)
        add(keys,'replication')
    assert sizes['replication']==65536
    summary=dict(replicationDraws=stamp(np.vstack(verify)),searches=len(sources),rewardEvaluations=work,checkpointEvaluations=confirm,
        calibrationEvaluations=cand['courses']*len(cand['settings'])*(1+len(cand['candidates'])),
        distinctDraws=len(ids),counts=sizes,archives=banks,
        method='Recreate four unscaled starting variables from training and validation schedules, and from the three latest study plans. Normal and flip reuse starts by design. Compare the main archives with all 14 input fields and 8 steering codes per draw.')
    dst=BASE/'population-check.json'
    if dst.is_file():assert summary==read(dst)
    else:dst.write_bytes((json.dumps(summary,indent=2)+'\n').encode())
    print('PASS independent starting draws, full steering comparison',sizes,'in',len(banks),'banks')
if __name__=='__main__':
    if not __debug__:raise ValueError('Checks require enabled assertions')
    main()
