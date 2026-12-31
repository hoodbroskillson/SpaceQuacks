"""Show the first post-hoc Local vs Rail local before/after counterexample."""
from flip_story import make_source
from sweep import *
def build_story():
    with np.load(TARGET/'hard.npz') as f:s=f['sweep'][:,0]
    with np.load(CAPTURE/'hard.npz') as f:
        x=f['contact'][:,0,:,0,0];g=f['game']
        assert list(f['arms'][[0,4]])==['A','RigLocal']
    pick=np.flatnonzero((s[:,0,0]==1)&(s[:,4,0]==0)&(x[:,0]==1)&(x[:,4]==1))
    index=int(pick[0])
    model,_,_=get_inputs()
    w,story=make_source(index+1,'rail',model)
    story.update(name='sweep',title='Beam crossing',subtitle='Both hold if the test starts at contact. Check their paths before the drop.',
        left='A',right='RigLocal',flipped=False,expected={})
    for j,key in enumerate(['ok','inv']):
        if j:w.streams[:,:,:,4:]*=-1
        expected={}
        for i,k in enumerate(['A','C','F','Watch','RigLocal','RigForecast','RigCheck']):
            ff,out=trace(w,make_rules()[k])
            np.testing.assert_array_equal(out,g[index,j,i])
            if not j:np.testing.assert_array_equal(list(sweep(ff).values()),s[index,i])
            expected[k]=out.tolist()
        story['expected'][key]=expected
    write_json(TEMP/'approach-story.json',story)
    print(len(pick),'eligible flight pairs. Showing',index+1)
if __name__=='__main__':build_story()
