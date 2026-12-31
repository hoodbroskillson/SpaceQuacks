"""Evolutionary trim experiment for the full-path game. Test sets are never selection panels."""
from level_engine import *
from pathlib import Path
from hashlib import sha256
import os
TARGET=CAPTURE/'Level'
TARGET.mkdir(exist_ok=True)
BASE=TEMP/'level-dev'
BASE.mkdir(exist_ok=True)
SEARCH=940500
VALID=941200
def objective(game,c,s):
    t=lambda name:c[...,KIND[name]]
    u=np.stack([t('offset')/1.3,t('speed')/1.8,t('vertical')/3.2,t('split')/.42,
                t('tilt')/.07,t('spin')/.13,t('swing')/1.85],-1)
    ok=(s[...,0]==0)
    win=ok*t('held')
    cost=(1.05*(1-win)+.30*(1-t('entry'))+.4*(1-t('retained'))+1.6*np.maximum(t('collision'),~ok)
       +.35*np.log1p(np.sum(u*u,axis=-1))+.57*np.log1p(u.max(-1)**3)+.2*(1-t('paired'))
       +.22*np.maximum(.5-t('dwell'),0)+.017*np.maximum(t('peakPort'),t('peakStar'))
       +.001*game[...,13]+.001*game[...,18]+3*(1-t('simulated'))+8*(1-t('reached'))
       +8*game[...,COL['strike']]+6*game[...,COL['abort']])
    return cost,win

def test(w,level,cfg,late):
    g,c,s,h,_=fly(w,cfg,level,late=late)
    q=c[:,:,0]
    cost,hit=objective(g,q,s)
    return cost,hit,q,s,g

def evolve(steps=60,pop=16,n=40,seed=SEARCH,valid=VALID,target=BASE/'level.json',late=0):
    model,_,_=get_inputs()
    policy=test_profiles()['RigLocal']
    scale=np.array([.2,.24,.24,.29,.27,.25,.21,.22,.26,.23,.22,.23,.22,.20])
    d=len(scale)
    rnd=np.random.default_rng(seed)
    x=np.zeros(d);cov=np.eye(d);path=np.zeros(d)
    elite=np.log(pop//3+.5)-np.log(np.arange(1,pop//3+1))
    elite/=elite.sum()
    history=[];choices=[x.copy()]
    started=time.monotonic()
    for i in range(steps):
        noise=(np.linalg.cholesky(cov)@rnd.normal(size=(d,pop//2))).T
        dz=np.vstack([noise,-noise])
        gain=.08+.92*(1-i/steps)**1.5
        y=x+gain*dz
        profile=scale*y
        w,_=histories(seed+i,n,(rnd.random(n)<.82).astype(int),model)
        costs,hits,q,s,g=test(w,profile,[policy]*pop,late)
        loss=costs.mean(0)+.00012*(y*y).sum(1)
        best=np.argsort(loss,kind='stable')[:len(elite)]
        shift=elite@dz[best]
        x=x+gain*shift
        path=.79*path+np.sqrt((1-.79**2)/(elite@elite))*shift
        cov=.80*cov+.135*((dz[best].T*elite)@dz[best])+.06*np.outer(path,path)+.005*np.eye(d)
        summary=dict(generation=i+1,seed=seed+i,flights=n*pop,held=int(hits.sum()),cost=float(costs.mean()),contacts=int(q[...,21].sum()),
            failedPath=int(np.count_nonzero(s[...,0])),split=float(np.median(q[...,7])),weights=(x*scale).tolist())
        history.append(summary)
        if (i+1)%6==0:
            choices.append(x*scale)
            print('Trim',i+1,'/',steps,'holds',int(hits.sum()),'/',n*pop,'split',round(summary['split'],3),
               'cost',round(costs.mean(),4),'elapsed',round(time.monotonic()-started,1),'s',flush=True)
    m=len(choices);cost=[];hit=[]
    for k in range(8):
        w,_=histories(valid+k,64,(np.arange(64)%5!=0).astype(int),model)
        loss,held,_,_,_=test(w,choices,[policy]*m,late)
        cost.append(loss);hit.append(held)
    averages=np.vstack(cost).mean(0);best=int(np.argmin(averages))
    selected=choices[best]
    result=dict(seed=seed,validation=valid,policy=policy.tolist(),history=history,rewardEpisodes=n*pop*steps,
          selectionEpisodes=m*512,selectionHits=np.vstack(hit).sum(0).astype(int).tolist(),selectionCosts=averages.tolist(),
          chosenStep=best*6,level=selected.tolist())
    if target.exists():
        assert result==json.loads(target.read_text()),'Diverged from previous training history'
    else:write_json(target,result)
    print('Chosen generation',best*6,'validation',result['selectionHits'],flush=True)
    return result
if __name__=='__main__':
    for late,out in enumerate(['trim.json','late.json']):
        if '--late' in sys.argv and not late:continue
        if '--early' in sys.argv and late:continue
        evolve(target=(TARGET if '--record' in sys.argv else BASE)/out,late=late)
