"""Find an illustrative honest/reversed counterfactual, not an effect size."""
from cradle_train import *
from curate import from_id,export_one

def story():
    model,p,g=get_inputs()
    with np.load(CAPTURE/'honest.npz') as f:
        ids=f['id'];eligible=f['passes']&f['collides'];ok=f['stats']
        cnt=int(f['passes'].sum())
        control=f['agreement']
    with np.load(CAPTURE/'screen.npz') as f:
        inv=f['stats'][np.searchsorted(f['id'],ids)]
    # Largest nominal delay between first two rail contacts among cases with
    # all positive controls, robust outcome contrast and forbidden contact.
    dt=abs(inv[:,0,0,11]-inv[:,0,0,12])
    i=int(np.argmax(np.where(eligible,dt,-1)))
    assert len(ids)==79 and cnt==14 and sum(eligible)==7
    hero=int(ids[i])
    assert hero==4483
    w,sensors,_,_,_=from_id('monitor',hero,model)
    w.streams=np.ascontiguousarray(w.streams[:,:1])
    spec0={'F':spec(3,p,mask=1),'Watch':armed(p,1)}
    course=export_one('monitor',hero,'Sensor reversal','Both pilots pass with honest sensors. Flip the signal and compare the second rail.','F','Watch',True,model,p,g)
    data={'story':course,'trials':{},'honest':{}}
    proof={'id':hero,'screen':625,'robust':79,'honestPass':cnt,'collisions':int(sum(eligible)),
       'selection':'Greatest absolute nominal first-contact delay among seven five-setting failure and control contrasts.',
       'observations':int(control[i,0]),'agreement':float(control[i,1])}
    for key,src in [('honest',ok),('trials',inv)]:
        if key=='trials':w.streams[:,:,:,4:]*=-1
        game,bench,hand,samples=batch(w,list(spec0.values()),5,True)
        np.testing.assert_array_equal(bench[0],src[i])
        proof[key]={}
        for j,(name,cfg) in enumerate(spec0.items()):
            frames,stats=run(w,[cfg],True)
            np.testing.assert_array_equal(stats,game[0,j])
            x=bench[0,j,0];r=samples[0,j,0]
            assert np.all(bench[0,j,:,0]==int(key=='honest' or j))
            assert int(stats[21])==int(key=='honest' or not j)
            row=dict(stats=dict(zip(FIELDS,stats.tolist())),support=dict(zip(DETAILS,x.tolist())),
                     holds=bench[0,j,:,0].astype(int).tolist(),impacts=bench[0,j,:,21].astype(int).tolist())
            proof[key][name]=row
            data[key][name]=dict(frames=frames.tolist(),hand=hand[0,j].tolist(),poses=r.tolist(),**row)
            print(hero,key,name,'first load',x[11:13],'hold',x[16],'collision',np.flatnonzero(r[:,13])[:1],'branch',stats[20]/50,'hand',hand[0,j,0])
    write_json(TEMP/'reversal-film.json',data)
    write_json(CAPTURE/'reversal.json',proof)
if __name__=='__main__':story()
