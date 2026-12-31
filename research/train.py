"""Episode-reward search, matched weather within each generation. No trajectory targets."""
import argparse, time
from engine import *
from weather import histories

STAGE=OUT/'Training'
STAGE.mkdir(exist_ok=True)
PRED=json.loads((OUT/'predictor.json').read_text())
# Input-normalized perturbations. Pilot 58 is unchanged, including all memory.
SCALE=np.array([.12,.18,.23, .07,.09,.12,.09,.17,.23,.23,.25,1.35,
                .024,.023,.025,.025,.026,.027,.028,.017,.027,.018])

def risk(result):
    f=lambda q:result[...,COL[q]]
    u=np.stack([f('miss')/1.3,f('drift')/1.8,np.abs(f('descent'))/3.2,
                f('degrees')/(.070*57.29578),f('spin')/.13],-1)
    # Smooth threshold pressure gives near-misses credit when a whole
    # population fails. The game catch remains the main discrete reward.
    worst=u.max(-1)
    return (.85*(1-f('caught')) + .63*np.log1p(worst**3)
        + .64*np.log1p((u**2).sum(-1))+.34*np.log1p(np.maximum(0.,worst-1.)*9.)
        +.05*np.log1p(np.maximum(f('fitSpeed'),0.)**2)+.002*f('twitch')
        +.003*f('saturated')+2.*f('strike')+3.*f('abort'))

def populate(p,mode,n,dropped):
    arms=np.stack([spec(mode,v) for v in p])
    a=np.broadcast_to(arms,(n,*arms.shape)).copy()
    a[dropped,:,0]=1
    return a

def search(seed,tag,start,generations=52,n=64,pop=24):
    # Diagonal evolution strategy, mirrored draws, all siblings see all cases.
    rng=np.random.default_rng(seed)
    idx={'local':np.arange(12),'preview':np.arange(12,22),'retune':np.arange(12),
          'ideal':np.arange(12,22),'transport':np.arange(12,22),'joint':np.arange(22)}[tag]
    mode=1 if tag in ('local','retune') else 2
    channel={'ideal':'E','transport':'D'}.get(tag,'C')
    d=len(idx)
    mean=np.zeros(d)
    cov=np.eye(d)
    path=np.zeros(d)
    scale=SCALE[idx]*(.40 if tag in ('retune','joint') else .85)
    w=np.log((pop//3)+.5)-np.log(np.arange(1,pop//3+1))
    w/=w.sum()
    hist=[];saved=[];vs=[];test_idx=[]
    now=time.perf_counter()
    for generation in range(generations):
        rate=(.055+.945*(1.-generation/generations)**1.45)
        sample=np.linalg.cholesky(cov)@rng.standard_normal((d,pop//2))
        r=np.concatenate((sample,-sample),1).T
        candidates=mean+rate*r
        params=np.repeat(start[None,:],pop,0)
        params[:,idx]+=scale*candidates
        hard=rng.random(n)<.82
        world,z=histories(seed*100+generation,n,hard,PRED,(channel,))
        # Identical dropout schedule for all siblings. A dropped flight still
        # runs the local observer and the full physical control loop.
        drop=(rng.random(n)<.22) if tag in ('preview','joint','transport','ideal') else np.zeros(n,bool)
        res=world.fly(populate(params,mode,n,drop))
        cost=risk(res).mean(0)+.00012*np.sum(candidates**2,1)
        best=np.argsort(cost,kind='stable')[:len(w)]
        y=w@r[best]
        mean+=rate*y*.93
        path=.78*path+np.sqrt(.39/(w@w))*y
        cov=.80*cov+.13*((r[best].T*w)@r[best])+.065*np.outer(path,path)+.005*np.eye(d)
        v=start.copy()
        v[idx]+=scale*mean
        hist.append(dict(generation=generation,seed=seed*100+generation,
             attempts=n*pop,dropped=int(drop.sum()*pop),catches=int(res[:,:,0].sum()),
             loss=float(cost.mean()),winner=float(cost.min()),weights=v.tolist()))
        if generation==0 or (generation+1)%8==0 or generation==generations-1:
            saved.append(v);test_idx.append(generation)
            print(seed,tag,generation+1,'of',generations,'catches',round(100*res[:,:,0].mean(),2),
                  'loss',round(float(cost.mean()),4),'elapsed',round(time.perf_counter()-now,1),flush=True)
    # Checkpoints are chosen on separate development flights. Use a common
    # selection panel across stages, never a calibration or final flight.
    choices=np.vstack([start,*saved])
    for j in range(10):
        world,_=histories(170100+j,96,np.arange(96)%5!=0,PRED,(channel,))
        vs.append(world.fly([spec(mode,v) for v in choices]))
    val=np.vstack(vs)
    score=risk(val).mean(0)
    k=int(score.argmin())
    record=dict(seed=seed,tag=tag,history=hist,flights=n*pop*generations,selection_n=len(val),
        selection_arms=len(choices),checkpoints=[-1]+test_idx,validation=val[:,:,0].mean(0).tolist(),
        costs=score.tolist(),selected=([-1]+test_idx)[k],params=choices[k].tolist())
    write_json(STAGE/f'{tag}-{seed}.json',record)
    print('Selection',tag,seed,'chosen',record['selected'],'validation hits',val[:,:,0].sum(0),'of',len(val),flush=True)
    return choices[k]

def run(index):
    base=3000+index*10
    p=np.zeros(22)
    local=search(base,'local',p)
    preview=search(base+1,'preview',local)
    more=search(base+2,'retune',local)
    if not index:
        search(base+3,'ideal',local)
        search(base+4,'transport',local)
        search(base+5,'joint',local)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--index',type=int,nargs='+',default=[0,1,2])
    args=parser.parse_args()
    for index in args.index:run(index)
