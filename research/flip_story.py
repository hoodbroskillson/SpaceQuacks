"""Paired demonstration, both polarities, all five contact settings."""
from decision import PLAN2, DEST, freeze, roster
from trace_rail import *

def candidates():
    with np.load(DEST/'hard.npz') as f:
        x=f['contact'];g=f['game']
    # Final two policies in the frozen control, no score changes here.
    assert PLAN2['pilots'][-2:]==['Bypass','RigCheck']
    passed=(x[:,0,-2:,0].min(1)==1)&(x[:,1,-1,0]==1)&(x[:,1,-2,0]==0)&(g[:,0,-1,21]==1)&(g[:,1,-1,21]==0)
    indices=np.flatnonzero(passed)
    y=x[indices,1,-2]
    print('Of',len(x),'positive controls + nominal contrast',len(y),
          'late',sum(y[:,22]==0),'sustained failure',sum(y[:,16]<.5),'unwanted contact',sum(y[:,21]),
          'insufficient entry',sum(y[:,3]==0),flush=True)
    return indices,x,g

def make_source(num,origin,model):
    if origin=='rail':
        block,index=divmod(num-1,POP['n'])
        seed=POP['hard']+block
    elif origin=='screen':
        from film_search import SEED,N
        block,index=divmod(num-1,N)
        seed=SEED+block
    else:
        block,index=divmod(num-1,PLAN2['n'])
        seed=PLAN2['seed']+block
    w,z=histories(seed,64,1,model,('C','D','E'))
    d=w.take([index]);s=z.sensors.take([index])
    course=dict(id=int(num),seed=seed,index=index,name=origin,c=d.cases[0].tolist(),switches=d.swaps[0].tolist(),
       kind=int(d.kinds[0]),wind=d.field[0].ravel().tolist(),ideal=d.streams[0,2].ravel().tolist(),
       probes=s.probes[0].mean(axis=1).ravel().tolist(),ages=s.age[0].tolist(),health=int(s.status[0]),available=s.present[0].tolist(),
       left='Bypass' if origin!='rail' else 'RigForecast',right='RigCheck',flipped=True,
       title='One decision' if origin!='rail' else 'Late second rail',
       subtitle=('Same weights. Turning off the check puts the pins outside their height limit.' if origin!='rail' else 'Both ducks pass with honest readings. Reverse the wind sensor and compare rail loads.'),expected={})
    d.streams=d.streams[:,:1].copy()
    return d,course

def gather():
    frozen=freeze()
    ids,x,g=candidates()
    cfg=roster()
    model,p,gate=get_inputs()
    chosen=[]
    for idx in ids:
        v,panel=make_source(int(idx)+1,'vote',model)
        branches=[];impact=[];both=[]
        for j in range(2):
            if j:v.streams[:,:,:,4:]*=-1
            game,cap,h,samples=paired(v,[cfg['Bypass'],cfg['RigCheck']],5,True)
            np.testing.assert_array_equal(cap[0,:,0],x[idx,j,-2:])
            np.testing.assert_array_equal(game[0],g[idx,j,-2:])
            branches.append(cap[0,:,:,0])
            impact.append(samples[0,:,:,0,13])
            both.append(cap[0,:,:,16])
        good=bool(np.min(branches[0])==1 and np.min(branches[1][1])==1 and np.max(branches[1][0])==0)
        s=x[idx,1,-2]
        hits=int(np.sum(impact))
        chosen.append(dict(id=int(idx)+1,robust=good,initial=hits,collision=int(s[21]),paired=int(s[22]),
            stagger=float(s[7]),speed=float(s[5]),offset=float(s[4]),spin=float(s[9]),tilt=float(s[8]),
            first=float(s[11]),second=float(s[12]),dwell=float(s[16]),maxDwell=float(max(both[1][0])),dwellCheck=float(x[idx,1,-1,16])))
    good=[v for v in chosen if v['robust'] and not v['initial']]
    result=dict(protocol=frozen,n=len(x),nominal=len(chosen),robust=sum(v['robust'] for v in chosen),clean=len(good),rows=chosen)
    print('stable & no immediate forbidden load',len(good))
    for r in sorted(good,key=lambda v:(v['dwell'],-v['speed']))[:5]:print(r)
    write_json(DEST/'screen.json',result)
    return result

def movie(num,origin):
    model,p,gate=get_inputs()
    w,d=make_source(num,origin,model)
    cfg=test_profiles()
    names=[d['left'],d['right']]
    output=dict(story=d)
    studies=DEST if origin!='rail' else CAPTURE
    if origin!='screen':
        with np.load(studies/'hard.npz') as f:
            raw=f['contact'][num-1]
            g=f['game'][num-1]
            arms=f['arms'].tolist()
    evidence=dict(course=num,source=origin,pilots=names)
    for j,tag in enumerate(['honest','trials']):
        if j:w.streams[:,:,:,4:]*=-1
        game,support,h,poses=paired(w,[cfg[name] for name in names],5,True)
        records={};checks={}
        for k,name in enumerate(names):
            frames,stats=trace(w,cfg[name])
            np.testing.assert_array_equal(stats,game[0,k])
            if origin!='screen':np.testing.assert_array_equal(stats,g[j,arms.index(name)])
            z=support[0,k]
            if origin!='screen':np.testing.assert_array_equal(z[0] if origin!='rail' else z,raw[j,arms.index(name)])
            assert (z[:,0]==int(not j or k)).all() and stats[21]==int(not j or not k)
            assert not poses[0,k,:,0,13].any()
            s=z[0]
            checks[name]=dict(stats=dict(zip(FIELDS,stats.tolist())),support=dict(zip(DETAILS,s.tolist())),
                         settings={key:dict(zip(DETAILS,case.tolist())) for key,case in zip(MODES,z)})
            records[name]=dict(**checks[name],frames=frames.tolist(),hand=h[0,k].tolist(),poses=poses[0,k,0].tolist())
            print(tag,name,'holds',z[:,0].astype(int),'loads',s[11:13],'dwell',s[16],'beam',np.flatnonzero(poses[0,k,0,:,13])[:1],
                  'branch',stats[20]/50,'start',h[0,k,0],flush=True)
        key='inv' if j else 'ok'
        d['expected'][key]={n:game[0,k].tolist() for k,n in enumerate(names)}
        output[tag]=records
        evidence[tag]=checks
        p0=int(game[0,-1,20])
        control=np.array(records[names[1]]['frames'])
        other=np.array(records[names[0]]['frames'])
        if origin!='rail':
            np.testing.assert_array_equal(other[:p0+21],control[:p0+21])
            if not j:np.testing.assert_array_equal(other,control)
        sig=w.streams[0,0,:20]
        keep=(sig[:,0]>=-90)&(np.arange(20)-sig[:,0]<=12)
        u=sig[keep,4:6];v=(control[p0+1:p0+21,44:46]-control[p0+1:p0+21,48:50])[keep]
        cos=float((u*v).sum()/np.sqrt((u*u).sum()*(v*v).sum()))
        evidence[tag]['vote']=dict(n=len(u),cosine=cos,signal=u.mean(0).tolist(),motion=v.mean(0).tolist())
        print(evidence[tag]['vote'])
        assert len(u)>=14 and abs(cos)>=.5 and (cos<0)==bool(j)
    write_json(TEMP/('vote-film.json' if origin!='rail' else 'late-film.json'),output)
    write_json(studies/('film-vote.json' if origin!='rail' else 'film-late.json'),evidence)

if __name__=='__main__':
    if '--screen' in sys.argv:gather()
    elif '--film' in sys.argv:
        movie(1962,'rail')
        movie(3967,'vote')
    else:
        movie(1962,'rail')
        if len(sys.argv)>1:movie(int(sys.argv[1]),'vote')
