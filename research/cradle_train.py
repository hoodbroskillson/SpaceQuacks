"""New training scores come from simulated contact. Original pilots are fixed."""
from cradle_engine import *
from train import SCALE as STEP
from calibrate import rng_mix
CAPTURE=OUT/'Cradle'
CAPTURE.mkdir(exist_ok=True)
# Seed ranges used for development only. Test seeds are in cradle-plan.json.
SEARCHES=[('Local',810000),('Crosscheck',811000),('Forecast',812000)]
def objective(game,d):
    t=lambda tag:d[...,KIND[tag]]
    u=np.stack([t('offset')/1.3,t('speed')/1.8,t('vertical')/3.2,t('split')/.42,
                t('tilt')/.07,t('spin')/.13,t('swing')/1.85],-1)
    return (1.8*(1-t('held'))+.7*(1-t('entry'))+.65*(1-t('retained'))+1.25*t('collision')
            +.55*np.log1p((u*u).sum(-1))+.36*np.log1p(u.max(-1)**3)+.34*(1-t('paired'))
            +.4*np.maximum(.5-t('dwell'),0)+.015*np.maximum(t('peakPort'),t('peakStar'))
            +.0008*game[...,13]+.001*game[...,18]+3*(1-t('simulated'))+10*(1-t('reached'))
            +8*game[...,COL['strike']]+6*game[...,COL['abort']])

def rule(name,x):
    mode=dict(Local=1,Crosscheck=5,Forecast=2)[name]
    return spec(mode,x,stream=1,mask=int(mode==5))

def search(tag,seed,ini,pred,generations=48,pop=16,n=40):
    target=CAPTURE/(tag+'.json')
    if target.exists():
        prev=json.loads(target.read_text())
        if prev['seed']!=seed or prev['initial']!=ini.tolist():raise ValueError('Conflicting previous training')
        return np.asarray(prev['weights'])
    rng=np.random.default_rng(seed)
    idx=np.arange(12) if tag=='Local' else np.arange(12,22)
    size=len(idx)
    spread=STEP[idx]*(1.15 if tag=='Local' else .96)
    mean=np.zeros(size);cov=np.eye(size);path=np.zeros(size)
    elite=np.log(pop//3+.5)-np.log(np.arange(1,pop//3+1))
    elite/=elite.sum()
    choices=[ini.copy()]
    log=[];start=time.perf_counter()
    for k in range(generations):
        noise=(np.linalg.cholesky(cov)@rng.standard_normal((size,pop//2))).T
        d=np.vstack([noise,-noise])
        gain=.11+.89*(1-k/generations)**1.4
        y=mean+d*gain
        x=np.tile(ini,(pop,1));x[:,idx]+=y*spread
        profiles=[rule(tag,row) for row in x]
        w,z=histories(seed+k,n,(rng.random(n)<.75).astype(int),pred)
        game,data,_,_=batch(w,profiles)
        dock=data[:,:,0]
        merit=objective(game,dock).mean(0)+.00016*(y*y).sum(1)
        best=np.argsort(merit,kind='stable')[:len(elite)]
        inc=elite@d[best]
        mean+=gain*inc
        path=.8*path+np.sqrt(.36/(elite@elite))*inc
        cov=.802*cov+.133*((d[best].T*elite)@d[best])+.06*np.outer(path,path)+.005*np.eye(size)
        evolved=ini.copy();evolved[idx]+=mean*spread
        log.append(dict(generation=k+1,seed=seed+k,n=n*pop,held=int(dock[...,0].sum()),
                 legacy=int(game[...,0].sum()),collision=int(dock[...,KIND['collision']].sum()),
                 meanLoss=float(merit.mean()),weights=evolved.tolist()))
        if k%6==5:
            choices.append(evolved)
            print(tag,'Generation',k+1,'of',generations,'held',log[-1]['held'],'of',n*pop,
                  'loss',round(merit.mean(),4),'elapsed',round(time.perf_counter()-start,1),'s',flush=True)
    scores=[];hits=[]
    for j in range(8):
        w,_=histories(820000+j,64,(np.arange(64)%4!=0).astype(int),pred)
        game,data,_,_=batch(w,[rule(tag,row) for row in choices])
        scores.append(objective(game,data[:,:,0]));hits.append(data[:,:,0,0])
    costs=np.vstack(scores).mean(0)
    nbest=int(np.argmin(costs))
    record=dict(tag=tag,seed=seed,initial=ini.tolist(),flights=n*pop*generations,history=log,
        selectionN=512,selectionHits=np.vstack(hits).sum(0).astype(int).tolist(),loss=costs.tolist(),
        selectedGeneration=nbest*6,weights=choices[nbest].tolist())
    write_json(target,record)
    print(tag,'validation',record['selectionHits'],'selected',nbest*6,flush=True)
    return choices[nbest]

def train():
    verify_freeze()
    model,p,g=get_inputs()
    base=search(*SEARCHES[0],p,model)
    for tag,seed in SEARCHES[1:]:
        search(tag,seed,base,model)
if __name__=='__main__':train()
