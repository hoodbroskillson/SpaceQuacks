"""Learn a time-varying pulse from the first six completed observations.
The second objective adds a cost for unsafe sideways approaches.
"""
from reflex_engine import *
SEARCH=981000
VALID=981400
CALIBRATE=981650
STEPS=96
N=48
POP=20

def mixture(model,seed,n):
    w,_=histories(seed,n,1,model)
    # Matched three-reversal, one-regular blocks. No label reaches the pilot.
    return change(w,np.arange(n)%4!=3)

def candidate_score(w,cfg,careful):
    g,a,s,h,o,_=perform(w,cfg,reuse=True)
    c=a[:,:,0]
    old,ok=objective(g,c,s)
    touch=np.isin(s[...,0],[1,2])|(c[...,21]>0)
    # Signed offset and tangent at the attachment midpoint in the simulator.
    # No discriminator receives these values during flight.
    y=h[...,2]+29*h[...,8]
    dy=h[...,5]+29*h[...,10]
    # Graded loss to distinguish close misses even when fewer than half hold.
    split=c[...,7]/.42
    tilt=c[...,8]/.07
    velocity=c[...,5]/1.8
    z=np.stack((split,tilt,velocity),axis=-1)
    soft=.12*np.minimum(z,2.8).sum(-1)+.22*np.clip(z-.8,0,1.5).sum(-1)
    joint=old+soft
    if careful:
        lateral=(np.abs(y)/.36)**2+np.square(dy/1.1)
        joint=joint+8*touch+.35*np.log1p(lateral)+.35*np.maximum(np.minimum(lateral,4.)-1.,0)
    return joint,ok.astype(bool),touch,o

def fit(careful,record):
    stamp=seal()
    tag='Careful' if careful else 'Pulse'
    path=REFLEX/(tag+'.json')
    parent=json.loads((GUST/'Snapshot.json').read_text())
    start=np.array(parent['policy'][16:])
    scale=np.array([.86,.76,.72,.65,.61,.54,.48,.38,.34,.24])
    dim=len(scale)
    rng=np.random.default_rng(SEARCH)
    mean=np.zeros(dim);cov=np.eye(dim);moment=np.zeros(dim)
    elite=np.log(POP//3+.5)-np.log(np.arange(1,POP//3+1));elite/=elite.sum()
    history=[];options=[start];model,_,_=get_inputs()
    t=time.monotonic()
    for j in range(STEPS):
        steps=(np.linalg.cholesky(cov)@rng.normal(size=(dim,POP//2))).T
        direction=np.vstack([steps,-steps])
        size=.055+.945*(1-j/STEPS)**1.42
        v=mean+size*direction
        cfg=rules(start+v*scale)
        w=mixture(model,SEARCH+j,N)
        cost,hits,impact,obs=candidate_score(w,cfg,careful)
        assert np.array_equal(obs,np.broadcast_to(obs[:,:1],obs.shape))
        merit=cost.mean(0)+.0001*(v*v).sum(1)
        order=np.argsort(merit,kind='stable')[:len(elite)]
        shift=elite@direction[order]
        mean+=size*shift
        moment=.79*moment+np.sqrt((1-.79**2)/(elite@elite))*shift
        cov=.80*cov+.135*((direction[order].T*elite)@direction[order])+.06*np.outer(moment,moment)+.005*np.eye(dim)
        row=dict(generation=j+1,seed=SEARCH+j,flights=N*POP,held=int(hits.sum()),contacts=int(impact.sum()),
                 cost=float(cost.mean()),weights=(start+scale*mean).tolist())
        history.append(row)
        if (j+1)%6==0:
            options.append(start+scale*mean)
            print(tag,j+1,'of',STEPS,'held',row['held'],'touch',row['contacts'],'loss',round(row['cost'],4),
                   'elapsed',round(time.monotonic()-t,1),'s',flush=True)
    loss=[];wins=[];unsafe=[];test=rules(options)
    for j in range(16):
        w=mixture(model,VALID+j,64)
        c,h,u,_=candidate_score(w,test,careful)
        loss.append(c);wins.append(h);unsafe.append(u)
    average=np.vstack(loss).mean(0)
    best=int(np.argmin(average))
    hit=np.vstack(wins);bad=np.vstack(unsafe)
    out=dict(parent=stamp,tag=tag,seed=SEARCH,validation=VALID,initial=parent['policy'],history=history,
         rewardEpisodes=STEPS*N*POP,selectionEpisodes=int(hit.size),selectionHits=hit.sum(0).tolist(),
         selectionContacts=bad.sum(0).tolist(),selectionCosts=average.tolist(),chosenStep=best*6,
         weights=options[best].tolist(),policy=test[best].tolist(),level=parent['level'])
    if path.exists():assert json.loads(path.read_text())==out,tag+' changed'
    elif record:write_json(path,out)
    else:raise ValueError('Missing training history')
    assert stamp==seal()
    print(tag,'development checkpoint',best*6,'hits',out['selectionHits'],'interference',out['selectionContacts'],flush=True)
    return out
if __name__=='__main__':
    for safety in (True,False):fit(safety,'--record' in sys.argv)
