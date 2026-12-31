"""Control for the film. Require both pilots to hold under the honest sensor.
The original 625-case screening set and the scoring study are never changed.
"""
from cradle_train import *
def screen():
    with np.load(CAPTURE/'screen.npz') as f:
        inv=f['stats']; ids=f['id']
    with np.load(DATA/'monitor.npz') as f:panel=f['stats'][ids-1]
    robust=(inv[:,0,:,0].max(1)==0)&(inv[:,1,:,0].min(1)==1)
    assert len(ids)==625 and robust.sum()==79
    model,p,g=get_inputs()
    cfg=[spec(3,p,mask=1),armed(p,1)]
    n=PLAN['n']
    rows=[];trial=[];agreement=[]
    for j in range(PLAN['blocks']):
        where=np.flatnonzero(robust&((ids-1)//n==j))
        if not len(where):continue
        w,z=histories(PLAN['seed']+j,n,1,model)
        w=w.take((ids[where]-1)%n)
        game,cap,h,_=batch(w,cfg,5)
        np.testing.assert_array_equal(game,panel[where,0][:,[1,2]])
        rows.append(cap)
        for i in range(len(where)):
            x=w.take([i])
            a,metrics=run(x,[cfg[1]],True)
            p0=int(metrics[20])
            sense=x.streams[0,0,:20,:]
            take=(sense[:,0]>=-90)&(np.arange(20)-sense[:,0]<=12)
            u=sense[take,4:6];v=(a[p0+1:p0+21,44:46]-a[p0+1:p0+21,48:50])[take]
            agreement.append([len(u),(u*v).sum()/np.sqrt((u*u).sum()*(v*v).sum())])
            trial.append(where[i])
    ok=np.vstack(rows)
    agreement=np.asarray(agreement)
    idx=np.asarray(trial)
    np.testing.assert_array_equal(idx,np.flatnonzero(robust))
    flipped=inv[idx]
    x=panel[idx]
    passes=(ok[...,0].min(axis=(1,2))==1)&(x[:,0,2,21]==1)&(x[:,1,2,21]==0)
    collision=flipped[:,0,:,21].min(1)==1
    order=np.flatnonzero(passes&collision)
    order=order[np.argsort(-flipped[order,0,0,5])]
    print('79 stable contrasts. Clean controls',passes.sum(),'of which',len(order),'also had a collision at all five settings')
    for j in order[:15]:
        u=flipped[j,0,0];v=flipped[j,1,0]
        print(ids[idx[j]],agreement[j].round(3), 'offset & tilt',x[j,1,1,[3,6]].round(2),'speed',round(u[5],2),'time from trigger',round(u[2]-x[j,1,1,20]/50,2),'dwell',v[16],'honest',ok[j,:,0,16].round(3))
    save(CAPTURE/'honest.npz',id=ids[idx],stats=ok,agreement=agreement,passes=passes,collides=collision,ranked=ids[idx[order]])
if __name__=='__main__':screen()
