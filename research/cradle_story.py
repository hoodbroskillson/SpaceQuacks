"""A selected illustration reproduced from the old fault test on a new bench."""
from cradle_train import *
from curate import from_id,export_one
HERO=1698
def story():
    model,p,g=get_inputs()
    with np.load(CAPTURE/'screen.npz') as f:
        sub=f['stats'];ids=f['id']
    robust=(sub[:,0,:,0].max(1)==0)&(sub[:,1,:,0].min(1)==1)
    assert len(ids)==625 and robust.sum()==79 and HERO in ids[robust]
    i=int(np.where(ids==HERO)[0][0])
    w,_,_,_,_=from_id('monitor',HERO,model)
    w.streams=np.ascontiguousarray(w.streams[:,:1])
    w.streams[:,:,:,4:]*=-1
    spec0={'F':spec(3,p,mask=1),'Watch':armed(p,1)}
    game,bench,hand,samples=batch(w,list(spec0.values()),5,True)
    np.testing.assert_array_equal(bench[0],sub[i])
    course=export_one('monitor',HERO,'Two-rail catch','Same wind. Only one duck holds both rails in the contact test.','F','Watch',True,model,p,g)
    data={'story':course,'trials':{}}
    for j,(name,cfg) in enumerate(spec0.items()):
        frames,stats=run(w,[cfg],True)
        np.testing.assert_array_equal(stats,game[0,j])
        x=bench[0,j,0];r=samples[0,j,0]
        data['trials'][name]=dict(frames=frames.tolist(),stats=dict(zip(FIELDS,stats.tolist())),
            hand=hand[0,j].tolist(),support=dict(zip(DETAILS,x.tolist())),poses=r.tolist())
    assert data['trials']['Watch']['stats']['enabled']==0 and data['trials']['Watch']['stats']['caught']==1
    assert data['trials']['F']['stats']['caught']==0
    write_json(TEMP/'contact-film.json',data)
    proof={k:{'game':v['stats'],'bench':v['support']} for k,v in data['trials'].items()}
    write_json(CAPTURE/'story.json',dict(id=HERO,screen=int(len(ids)),robustExamples=int(robust.sum()),
       selection='Highest F game offset + 0.14 × F tilt in degrees among the five-setting contrasts',outcomes=proof))
if __name__=='__main__':story()
