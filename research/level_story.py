"""A selected illustration, with the exact simulation frames from the locked pair."""
from level_study import *

def select():
    # High pin split plus actual loss of support in all five settings.
    # Strongest contrast by final minimum rail load then by early split.
    with np.load(TARGET/'hard.npz') as f:
        c=f['variants'];s=f['sweep'][:len(c)]
        both=c[:,2:4]
        mask=(c[:,2,:,0].min(1)==1)&(c[:,3,:,0].max(1)==0)
        mask&=(s[:,2:4,0].max(1)==0)&(both[:,:,:,21].max((1,2))==0)
        mask&=(c[:,3,:,16].max(1)==0)&(c[:,3,0,7]>.42)
        mask&=(c[:,2,:,16].min(1)>=.5)
        candidates=np.flatnonzero(mask).tolist()
        print('Selected from', [i+1 for i in candidates],flush=True)
        return min(candidates,key=lambda i:(c[i,3,0,15],c[i,2,0,7],i))+1

def create():
    stamp=lock()
    idx=select()
    block,k=divmod(idx-1,64)
    model,_,_=get_inputs()
    weather,_=environment(model,'hard',block)
    w=weather.take([k])
    with np.load(TARGET/'hard.npz') as f:
        assert f['digest'][idx-1]==scenario_hash(w)[0]
        order=[3,2]
        names=f['arms'][order].tolist()
        assert names==['LateTrim','Level']
        cfg,a,late=[v[order] for v in lineup()]
        g,c,s,h,frames=fly(w,cfg,a,settings=5,record=True,late=late)
        for field,x in [('game',g),('variants',c),('sweep',s),('hand',h)]:
            np.testing.assert_array_equal(x[0],f[field][idx-1,order])
    assert (s[0,:,0]==0).all() and not g[0,:,21].any()
    result=json.loads((TARGET/'result.json').read_text())
    codes=json.loads((TARGET/'bank.json').read_text())
    story=dict(id=idx,left=names[0],right=names[1])
    record=dict(freeze=stamp,story=story,method='Illustration selected from the first 512 hard cases after seeing the outcomes. Require clear approaches, clean contacts, no sustained support for late trim in all five settings, out-of-limit split at late entry and all five holds for early trim. Break ties by smallest final minimum load for late, then smallest early split.',
                checks={},scores=result['groups']['hard']['pairs']['Level-LateTrim'],outcomes=codes['sums'])
    output=dict(story=story,trials={},codes=codes['outcomes'],outcomes=codes['sums'])
    for j,name in enumerate(names):
        game=g[0,j]
        trace=frames[0,j,:int(round(game[2]*50))+1]
        assert np.isfinite(trace).all() and len(trace)>50
        np.testing.assert_allclose(trace[:,0],np.arange(len(trace))/50,atol=1e-8,rtol=0)
        limb=h[0,j]
        settings={}
        for m,label in enumerate(MODES):
            score,poses=pose(limb,m)
            np.testing.assert_array_equal(score,c[0,j,m])
            assert score[0]==j and score[21]==0
            settings[label]=dict(zip(DETAILS,score.tolist()))
            if m==0:reference=poses.copy()
        n=int(np.flatnonzero(trace[:,3]<91.)[0])
        entry=dict(stats=dict(zip(FIELDS,game.tolist())),hand=limb.tolist(),support=settings['nominal'],
                   settings=settings,clearance=dict(zip(LABELS,s[0,j].tolist())),startTick=int(game[20]) if j==0 else n)
        record['checks'][name]=entry
        output['trials'][name]=dict(**entry,frames=trace.tolist(),poses=reference.tolist())
        print(name,len(trace),'start',entry['startTick']/50,'5m',game[20]/50,'handoff',limb[0], 'pin split',entry['support']['split'],
              'loads at end',reference[-1,10:12],'dwell',entry['support']['dwell'],'bound',s[0,j,5])
    start=output['trials']['Level']['startTick']
    np.testing.assert_array_equal(frames[0,0,:start+1],frames[0,1,:start+1])
    assert lock()==stamp
    write_json(TEMP/'trim-film.json',output)
    target=TARGET/'story.json'
    if target.exists():assert json.loads(target.read_text())==record
    else:write_json(target,record)
if __name__=='__main__':create()
