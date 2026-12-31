"""Train a population of MuJoCo duck pilots using covariance-adapting elite selection.
No demonstrations, trajectory targets, simulator gradients or remote services.
"""
import argparse,json,time,sys,os
import numpy as np
from flight import *
# Only feature scales. At birth all signs are random.
SCALE=np.array([.75,.48,1.,.65,1.,.70,.86,.48,.32, .55,.70,.87,.88,.60,.55,.62,.27,.43,.35,.22, 1.,1.,1.,1.,1.,1.])
def write(path,obj):
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(obj,indent=2))
    temp.replace(path)

def run(opt):
    start=time.monotonic()
    dest=ROOT/'runs'/opt.run
    dest.mkdir(exist_ok=False,parents=True)
    rng=np.random.default_rng(opt.seed)
    mean=np.zeros(NGENES);cov=np.eye(NGENES);path=np.zeros(NGENES)
    if opt.warm:
        mean=np.array(json.loads(Path(opt.warm).read_text())['weights'])/SCALE
        cov*=opt.sigma**2
    valid=np.concatenate([skies(32,24),skies(32,25,True)])
    np.save(dest/'validation.npy',valid)
    write(dest/'options.json',vars(opt))
    best=-1e6
    history=[]
    pilots=0; sorties=0
    for gen in range(opt.generations):
        n=opt.founders if gen==0 else opt.pop
        T=opt.tests if gen<opt.generations*.6 else opt.tests+2
        raw=rng.multivariate_normal(mean,cov,n)
        if gen: raw[0]=mean
        genes=raw*SCALE
        tests=skies(T,opt.seed+gen+1,True)
        tests[:max(1,T//2),13]=0
        if gen==0:tests[:,13]=0
        if gen>50 and gen%4==1:
            tests[-1]=skies(1,gen+779,True,1.25)[0]
        stats=batch(genes,tests,jobs=opt.jobs)
        pilots+=n;sorties+=T*n
        scores=stats[:,:,1]
        fitness=.78*scores.mean(1)+.22*scores.min(1)
        order=np.argsort(-fitness)
        k=max(10,int(n*(.015 if gen==0 and n>2000 else .12)))
        elite=raw[order[:k]]
        ranks=np.log(k+.5)-np.log(1+np.arange(k))
        ranks/=ranks.sum()
        newmean=ranks@elite
        centered=elite-mean
        step=newmean-mean
        path=.72*path+step
        # Rank-mu update, a persistent direction and independent exploration.
        spread=.085 if gen<35 else (.044 if gen<75 else .018)
        if opt.warm: spread*=.5
        cov=.64*cov+.28*(centered.T*ranks)@centered+.077*np.outer(path,path)
        cov+=np.diag(np.maximum(np.diag(cov)*.015,spread**2*.18))
        ev,U=np.linalg.eigh(cov)
        cov=(U*np.clip(ev,spread**2,1.35))@U.T
        mean=newmean
        pool=np.vstack([genes[order[:3]],mean*SCALE])
        val=batch(pool,valid,jobs=opt.jobs)
        quality=.75*val[:,:,1].mean(1)+.25*np.quantile(val[:,:,1],.1,axis=1)+val[:,:,0].mean(1)*1.6
        j=quality.argmax()
        win=pool[j]
        progress=val[j]
        q=quality[j]
        data=dict(generation=gen,candidates=n,tests=T,attempts=int(n*T),catches=int(stats[:,:,0].sum()),
              candidates_to_date=pilots,training_flights=sorties,validation_hits=int(progress[:,0].sum()),
              validation_count=len(valid),normal=int(progress[:32,0].sum()),rewired=int(progress[32:,0].sum()),
              median_miss=round(np.median(progress[:,3]),5),median_down=round(np.median(progress[:,5]),5),
              mean_score=round(np.mean(scores),5),quality=round(q,5),weights=win.tolist(),
              elapsed=round(time.monotonic()-start,2))
        history.append(data)
        if q>best:
            best=q;write(dest/'pilot.json',data)
        np.savez_compressed(dest/('gen%03d.npz'%gen),weights=genes,cases=tests,stats=stats,fitness=fitness,
                            valid=val,finalists=pool,mean=mean,cov=cov)
        write(dest/'progress.json',history)
        print(f"G{gen:03d} | {pilots:6} candidates | training {data['catches']:5}/{n*T} | validation {data['normal']:2}+{data['rewired']:2}/64 | miss {data['median_miss']:7.3f} | down {data['median_down']:7.3f} | q={q:.3f} best={best:.3f} | {data['elapsed']} s",flush=True)
    print('Done',dest,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--run',default='flightline')
    p.add_argument('--seed',default=17047,type=int)
    p.add_argument('--founders',default=10000,type=int)
    p.add_argument('--pop',default=224,type=int)
    p.add_argument('--generations',default=161,type=int)
    p.add_argument('--tests',default=4,type=int)
    p.add_argument('--jobs',default=12,type=int)
    p.add_argument('--warm')
    p.add_argument('--sigma',default=.16,type=float)
    run(p.parse_args())
