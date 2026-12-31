"""Matched local retraining to test the cost of a surprise wind change.
Train with the locked early trim. All 12 local coefficients are eligible.
"""
from level_study import *
from train import SCALE
GUST=CAPTURE/'Gust'
GUST.mkdir(exist_ok=True)
SEARCH_SEED=960100
CHOOSE=960400
STEPS=72
POPULATION=16
WEATHER=40

def change(w,mask):
    w.field[mask]-=2*w.cases[mask,None,8:10]*[.70,.76]
    return w

def starting():
    cfg,q,late=lineup()
    assert (cfg[2,:4]==[1,1,0,0]).all() and late[2]==0
    # Mode one does not read these slots. Remove dormant forecast weights.
    policy=cfg[2].copy();policy[16:]=0.
    return policy,q[2]

def population(w,pilots,trim):
    g,c,s,h,_=fly(w,pilots,np.tile(trim,(len(pilots),1)))
    assert not g[...,21].any()
    c=c[:,:,0]
    cost,ok=objective(g,c,s)
    return cost,ok,s[...,0],c[...,7]

def retrain(mixed,record=False):
    stamp=lock()
    tag='Mixed' if mixed else 'Standard'
    dest=GUST/(tag+'.json')
    model,_,_=get_inputs()
    base,trim=starting()
    dim=12;pop=POPULATION;steps=STEPS
    scale=SCALE[:dim]*np.array([.64,.54,.63,1.4,1.5,1.6,1.,.67,.64,.64,.65,.75])
    rng=np.random.default_rng(SEARCH_SEED)
    mean=np.zeros(dim);cov=np.eye(dim);moment=np.zeros(dim)
    elite=np.log(pop//3+.5)-np.log(np.arange(1,pop//3+1));elite/=elite.sum()
    def policy(x):
        p=base.copy();p[4:16]+=scale*x
        return p
    choices=[base.copy()];history=[]
    start=time.perf_counter()
    for j in range(steps):
        noise=(np.linalg.cholesky(cov)@rng.normal(size=(dim,pop//2))).T
        direction=np.vstack([noise,-noise])
        size=.09+.91*(1-j/steps)**1.45
        v=mean+size*direction
        policies=np.stack([policy(x) for x in v])
        seed=SEARCH_SEED+j
        w,_=histories(seed,WEATHER,1,model)
        mask=np.arange(WEATHER)%2==0
        if mixed:change(w,mask)
        cost,hit,status,gap=population(w,policies,trim)
        merit=cost.mean(0)+.00008*(v*v).sum(1)
        best=np.argsort(merit,kind='stable')[:len(elite)]
        step=elite@direction[best]
        mean+=size*step
        moment=.79*moment+np.sqrt((1-.79**2)/(elite@elite))*step
        cov=.8*cov+.135*((direction[best].T*elite)@direction[best])+.06*np.outer(moment,moment)+.005*np.eye(dim)
        row=dict(generation=j+1,seed=seed,flights=int(hit.size),held=int(hit.sum()),evenHeld=int(hit[mask].sum()),
            oddHeld=int(hit[~mask].sum()),cost=float(cost.mean()),blocked=int(np.count_nonzero(status)),
            split=float(np.median(gap)),weights=policy(mean)[4:16].tolist())
        history.append(row)
        if (j+1)%6==0:
            choices.append(policy(mean))
            print(tag,j+1,'of',steps,'holds',row['held'],'even',row['evenHeld'],'odd',row['oddHeld'],
                  'cost',round(row['cost'],4),'elapsed',round(time.perf_counter()-start,1),'s',flush=True)
    # Both studies select once using the exact same mixture and statistic.
    costs=[];hits=[]
    for k in range(8):
        w,_=histories(CHOOSE+k,64,1,model)
        change(w,np.arange(64)%2==0)
        c,h,_,_=population(w,choices,trim)
        costs.append(c);hits.append(h)
    hit=np.vstack(hits);loss=np.vstack(costs).mean(0)
    best=int(np.argmin(loss))
    out=dict(freeze=stamp,tag=tag,seed=SEARCH_SEED,validation=CHOOSE,initial=base.tolist(),history=history,
             rewardEpisodes=pop*steps*WEATHER,selectionEpisodes=int(hit.size),selectionHits=hit.sum(0).astype(int).tolist(),
             selectionEven=hit[::2].sum(0).astype(int).tolist(),selectionOdd=hit[1::2].sum(0).astype(int).tolist(),
             selectionCosts=loss.tolist(),chosenStep=6*best,policy=choices[best].tolist(),level=trim.tolist())
    assert lock()==stamp
    if dest.exists():
        if out!=json.loads(dest.read_text()):raise ValueError('Changed search or checkpoint')
    elif record:write_json(dest,out)
    else:raise FileNotFoundError('Original training record is required')
    print(tag,'development only. Selected',best*6,'of',steps,'even (reversal)',out['selectionEven'],
          'odd (normal)',out['selectionOdd'],flush=True)
    return out
if __name__=='__main__':
    for mixed in [True,False]:retrain(mixed,'--record' in sys.argv)
