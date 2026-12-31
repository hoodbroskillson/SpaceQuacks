"""Two matched searches on the same changing wind as the local refit.
Only the observer memory update differs between Snapshot and Tracking.
"""
from gust_train import *
from gust_engine import react
MODES_REACTION={'Snapshot':7,'Tracking':8}

def fit(tag,record=False):
    stamp=lock()
    dest=GUST/(tag+'.json')
    model,_,_=get_inputs()
    base,trim=starting()
    mode=MODES_REACTION[tag]
    pop=POPULATION;steps=STEPS
    rng=np.random.default_rng(SEARCH_SEED)
    scale=np.array([.15,.16,.17,.18,.20,.19,.17,.17,.14,.13])
    dim=len(scale);mean=np.zeros(dim);cov=np.eye(dim);moment=np.zeros(dim)
    elite=np.log(pop//3+.5)-np.log(np.arange(1,pop//3+1));elite/=elite.sum()
    def evaluate(w,extra):
        p=np.tile(base,(len(extra),1))
        p[:,0]=mode;p[:,16:]=extra
        g,c,s,h,_=react(w,p,np.tile(trim,(len(extra),1)))
        assert not g[...,21:23].any()
        cost,hit=objective(g,c[:,:,0],s)
        return cost,hit,s[...,0],c[:,:,0,7]
    choices=[mean.copy()];history=[]
    start=time.perf_counter()
    for j in range(steps):
        z=(np.linalg.cholesky(cov)@rng.normal(size=(dim,pop//2))).T
        direction=np.vstack([z,-z])
        size=.09+.91*(1-j/steps)**1.45
        v=mean+size*direction
        seed=SEARCH_SEED+j
        w,_=histories(seed,WEATHER,1,model)
        mask=np.arange(WEATHER)%2==0
        cost,hit,status,gap=evaluate(change(w,mask),v*scale)
        merit=cost.mean(0)+.00008*(v*v).sum(1)
        best=np.argsort(merit,kind='stable')[:len(elite)]
        step=elite@direction[best]
        mean+=size*step
        moment=.79*moment+np.sqrt((1-.79**2)/(elite@elite))*step
        cov=.8*cov+.135*((direction[best].T*elite)@direction[best])+.06*np.outer(moment,moment)+.005*np.eye(dim)
        row=dict(generation=j+1,seed=seed,flights=int(hit.size),held=int(hit.sum()),evenHeld=int(hit[mask].sum()),
            oddHeld=int(hit[~mask].sum()),cost=float(cost.mean()),blocked=int(np.count_nonzero(status)),
            split=float(np.median(gap)),weights=(mean*scale).tolist())
        history.append(row)
        if (j+1)%6==0:
            choices.append(mean*scale)
            print(tag,j+1,'of',steps,'holds',row['held'],'even',row['evenHeld'],'odd',row['oddHeld'],
                  'cost',round(row['cost'],4),'elapsed',round(time.perf_counter()-start,1),'s',flush=True)
    costs=[];hits=[]
    for k in range(8):
        w,_=histories(CHOOSE+k,64,1,model)
        c,h,_,_=evaluate(change(w,np.arange(64)%2==0),choices)
        costs.append(c);hits.append(h)
    hit=np.vstack(hits);loss=np.vstack(costs).mean(0)
    best=int(np.argmin(loss));policy=base.copy()
    policy[0]=mode;policy[16:]=choices[best]
    out=dict(freeze=stamp,tag=tag,seed=SEARCH_SEED,validation=CHOOSE,initial=base.tolist(),history=history,
             rewardEpisodes=pop*steps*WEATHER,selectionEpisodes=int(hit.size),selectionHits=hit.sum(0).astype(int).tolist(),
             selectionEven=hit[::2].sum(0).astype(int).tolist(),selectionOdd=hit[1::2].sum(0).astype(int).tolist(),
             selectionCosts=loss.tolist(),chosenStep=6*best,policy=policy.tolist(),level=trim.tolist())
    assert lock()==stamp
    if dest.exists():
        if out!=json.loads(dest.read_text()):raise ValueError('Reaction search diverged')
    elif record:write_json(dest,out)
    else:raise FileNotFoundError('Original training record is required')
    print(tag,'development only. Selected',best*6,'of',steps,'even (reversal)',out['selectionEven'],
          'odd (normal)',out['selectionOdd'],flush=True)
    return out
if __name__=='__main__':
    for tag in MODES_REACTION:fit(tag,'--record' in sys.argv)
