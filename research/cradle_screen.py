"""Screen all 625 pre-existing F misses rescued by Watch under reversed sensors.
Selection is for a filmed example only, never an estimate of population gain.
"""
from cradle_train import *
def screen():
    with np.load(DATA/'monitor.npz') as f:panel=f['stats'][:,1]
    model,p,g=get_inputs()
    choose=(panel[:,1,0]==0)&(panel[:,2,0]==1)
    indices=np.flatnonzero(choose)
    assert len(indices)==625
    n=PLAN['n']
    rows=[]
    for j in range(PLAN['blocks']):
        start=j*n
        where=indices[(indices>=start)&(indices<start+n)]
        if not len(where):continue
        w,z=histories(PLAN['seed']+j,n,1,model)
        w=w.take(where-start)
        w.streams[:,:,:,4:]*=-1
        game,cap,h,_=batch(w,[spec(3,p,mask=1),armed(p,1)],5)
        np.testing.assert_array_equal(game,panel[where,:][:,[1,2]])
        rows.append(cap)
    allcases=np.vstack(rows)
    save(CAPTURE/'screen.npz',id=indices+1,stats=allcases,fields=np.array(DETAILS),modes=np.array(MODES))
    held=allcases[...,0]
    stable=held[:,1].min(1)*(1-held[:,0].max(1))
    candidates=np.flatnonzero(stable)
    strength=panel[indices,1,3]+.14*panel[indices,1,6]
    order=candidates[np.argsort(-strength[candidates])]
    print('All rescues, prior game only',len(indices),'contact passes',held.sum(0),'clear in every setting',len(order))
    for i in order[:12]:
        k=indices[i]
        print(k+1,panel[k,1:3,3].round(3),panel[k,1:3,6].round(2),allcases[i,1,0,[2,3,4,11,12,13,14,16]].round(3))
if __name__=='__main__':screen()
