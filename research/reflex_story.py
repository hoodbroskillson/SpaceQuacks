"""An identified illustration of the six-step rule, with both wind histories."""
from reflex_study import *
import base64

def choose():
    with np.load(REFLEX/'reversal.npz') as a,np.load(REFLEX/'normal.npz') as b:
        rev,norm=a['contact'][:,[0,5]],b['contact'][:,[0,5]]
        flow=(a['sweep'][:,[0,5],0].max(1)==0)&(b['sweep'][:,[0,5],0].max(1)==0)
        win=(rev[:,1,0]==1)&(rev[:,0,0]==0)&(norm[:,:,0].min(1)==1)
        stable=(b['signal'][:,3]==0)&(rev[:,:,21].max(1)==0)&(rev[:,0,16]<.5)
        ids=np.flatnonzero(flow&win&stable)
        selected=ids[np.argmax(rev[ids,1,16])]
        return int(selected)+1,(ids+1).tolist()

def create():
    stamp=fingerprint()
    idx,pool=choose()
    assert idx==2017
    block,j=divmod(idx-1,64)
    model,_,_=get_inputs()
    cfg=pilots()[0][[0,5]]
    record=dict(freeze=stamp,id=idx,selectedFrom=pool,method='Among normal dual holds with no extra correction, require a full-path win for Reflex alone after reversal, clear paths and no forbidden loads, and under half a second of final support for Early trim. Choose the longest final support for Reflex. Use nominal contact settings for selection. This example was chosen after scoring.',
                scores={},winds={})
    output=dict(story=dict(id=idx,left='Level',right='Reflex'))
    traces=[]
    for name in ['normal','reversal']:
        w,_,_=sample(model,name,block)
        world=w.take([j])
        g,c,s,h,o,f=perform(world,cfg,settings=5,record=True)
        tick=int(g[0,0,20])
        assert int(g[0,1,20])==tick
        with np.load(REFLEX/(name+'.npz')) as file:
            assert file['digest'][idx-1]==scenario_hash(world)[0]
            for key,v in [('game',g),('contact',c[:,:,0]),('sweep',s),('hand',h)]:
                np.testing.assert_array_equal(v[0],file[key][idx-1,[0,5]])
            np.testing.assert_array_equal(o[0,1],file['signal'][idx-1])
            code=np.sum(((file['contact'][:,[0,5],0]==1)&(file['sweep'][:,[0,5],0]==0))*[1,2],axis=1)
            counts=np.bincount(code,minlength=4).tolist()
            record['scores'][name]=counts
            if name=='reversal':
                output['codes']=base64.b64encode(code.astype('uint8').tobytes()).decode()
                output['outcomes']=counts
        # At tick 6, a different command first changes the next sample.
        limit=tick+7 if name=='reversal' else f.shape[2]
        np.testing.assert_array_equal(f[0,0,:limit],f[0,1,:limit])
        assert not g[:,:,21:23].any() and (s[0,:,0]==0).all()
        assert bool(o[0,1,3])==(name=='reversal')
        traces.append(f[0,1,:tick+1])
        values=f[0,1,tick+1:tick+7]
        samples=values[:,44:46]-values[:,48:50]
        z=np.zeros(2)
        for k,x in enumerate(samples,1):
            step=1./k;z=z*(1.-step)+step*x
        np.testing.assert_allclose(o[0,1,:2],z,atol=1e-14,rtol=0.)
        summary=dict(trigger=tick,thresholds=cfg[1,2:4].tolist(),input=samples.tolist(),signal=o[0,1].tolist(),
                     windAtTrigger=values[0,42:44].tolist(),pilots={})
        trials={}
        for slot,key in enumerate(['Level','Reflex']):
            game=g[0,slot]
            trace=f[0,slot,:int(round(game[2]*50))+1]
            np.testing.assert_allclose(trace[:,0],np.arange(len(trace))/50,atol=1e-8,rtol=0)
            settings={}
            for m,mode in enumerate(MODES):
                score,poses=pose(h[0,slot],m)
                np.testing.assert_array_equal(score,c[0,slot,m])
                assert score[0]==int(name=='normal' or slot==1 and m<4)
                if not m:nominal=poses.copy()
                settings[mode]=dict(zip(DETAILS,score.tolist()))
            entry=dict(stats=dict(zip(FIELDS,game.tolist())),hand=h[0,slot].tolist(),support=settings['nominal'],
                       settings=settings,clearance=dict(zip(LABELS,s[0,slot].tolist())),startTick=tick)
            summary['pilots'][key]=entry
            trials[key]=dict(**entry,frames=trace.tolist(),poses=nominal.tolist())
        output['honest' if name=='normal' else 'trials']=trials
        record['winds'][name]=summary
        print('Case',idx,name,'5 m clock',tick/50,'readings',o[0,1],'rail 1',c[0,:,0,11],'dwell',c[0,:,0,16],flush=True)
    np.testing.assert_array_equal(*traces)
    assert fingerprint()==stamp
    output['details']=record
    write_json(TEMP/'reflex-film.json',output)
    path=REFLEX/'story.json'
    if path.exists():assert record==json.loads(path.read_text())
    else:write_json(path,record)
if __name__=='__main__':create()
