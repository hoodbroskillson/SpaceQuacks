"""Matched sensor decision and clock swaps on new hard flights."""
import trace_rail as tr
from cradle_panel import *
PLAN2=json.loads((HERE/'decision.json').read_text(encoding='utf-8-sig'))
DEST=CAPTURE/'Control'
DEST.mkdir(exist_ok=True)
def freeze(create=False):
    record=dict(parent=seal(),**files(['research/'+path for path in ('decision.json','decision.py','trace_build.py','trace_rail.py')]))
    f=DEST/'freeze.json'
    if create and not f.exists():write_json(f,record)
    if json.loads(f.read_text())!=record:raise ValueError('Control changed')
    return digest(f)
def roster():
    source=tr.test_profiles()
    fast=source['A'].copy();fast[1]=1
    slow=source['RigLocal'].copy();slow[1]=0
    source.update(Earlier=fast,Late=slow)
    return {k:source[k] for k in PLAN2['pilots']}
def rollout(repeat=False):
    dest=DEST/'hard.npz'
    if not repeat and dest.exists():return
    cfg=list(roster().values())
    model,p,g=get_inputs()
    result=[];physical=[];points=[];digests=[]
    start=time.perf_counter()
    for block in range(PLAN2['blocks']):
        w,z=histories(PLAN2['seed']+block,PLAN2['n'],1,model)
        digests.append(scenario_hash(w))
        a,x,h,_=tr.paired(w,cfg)
        if block<2:
            base=[*cfg[:4],cfg[-1]]
            b,y,l,_=batch(w,base)
            for v,u in ((a,b),(x,y),(h,l)):np.testing.assert_array_equal(v[:,[0,1,2,3,5]],u)
        w.streams[:,:,:,4:]*=-1
        b,y,l,_=tr.paired(w,cfg[-2:])
        game=np.stack([a,np.concatenate([a[:,:4],b],1)],1)
        contact=np.stack([x,np.concatenate([x[:,:4],y],1)],1)[...,0,:]
        hand=np.stack([h,np.concatenate([h[:,:4],l],1)],1)
        enabled=game[...,COL['enabled']]
        assert np.all(enabled[...,5]<=enabled[...,4])
        for j in (4,5):
            same=enabled[...,j]==0
            for data in (game,contact,hand):
                np.testing.assert_array_equal(data[:,:,j][same],data[:,:,3][same])
        same=enabled[...,4]==enabled[...,5]
        for data in (game,contact,hand):
            np.testing.assert_array_equal(data[:,:,4][same],data[:,:,5][same])
        result.append(game);physical.append(contact);points.append(hand)
        if (block+1)%8==0:print(block+1,'/',PLAN2['blocks'],round(time.perf_counter()-start,2),'s',flush=True)
    data=dict(game=np.vstack(result),contact=np.vstack(physical),hand=np.vstack(points),digest=np.concatenate(digests),
        arms=np.asarray(PLAN2['pilots']),fields=np.array(DETAILS))
    assert len(set(data['digest']))==PLAN2['n']*PLAN2['blocks']
    if repeat:
        with np.load(dest) as f:
            for key,v in data.items():np.testing.assert_array_equal(v,f[key])
        print('PASS matched controls',flush=True)
    else:save(dest,**data)
def report():
    out=dict(freeze=freeze(),panels={})
    names=PLAN2['pilots']
    d=PLAN2['alpha']/(2*len(PLAN2['comparisons'])*6)
    rows=[]
    with np.load(DEST/'hard.npz') as f:
        game=f['game'];support=f['contact']
    for j,label in enumerate(['normal','reversed']):
        g=game[:,j];x=support[:,j]
        n=len(x)
        pilots={key:dict(n=n,held=int(x[:,i,0].sum()),entered=int(x[:,i,3].sum()),collision=int(x[:,i,21].sum()),
              failedApproach=int(n-x[:,i,1].sum()),enabled=int(g[:,i,21].sum())) for i,key in enumerate(names)}
        pairs={}
        for k,l in PLAN2['comparisons']:
            a=x[:,names.index(k)];b=x[:,names.index(l)]
            up=int((a[:,0]>b[:,0]).sum());down=int((b[:,0]>a[:,0]).sum())
            strike=int((a[:,21]>b[:,21]).sum());ab=int((a[:,1]<b[:,1]).sum())
            lwr=lo(up,n,d)-hi(down,n,d);upr=hi(up,n,d)-lo(down,n,d)
            good=hi(strike,n,d)<=.005 and hi(ab,n,d)<=.005
            pairs[k+'-'+l]=dict(n=n,gain=up,loss=down,net=(up-down)/n,low=lwr,high=upr,
               addedContacts=strike,addedNonArrivals=ab,contactUpper=hi(strike,n,d),missingUpper=hi(ab,n,d),
               passesExtraLimits=good,passes=bool(lwr>.005 and good))
            rows.append(dict(polarity=label,primary=k,baseline=l,**pairs[k+'-'+l]))
        out['panels'][label]=dict(pilots=pilots,pairs=pairs)
        print(label,pilots,flush=True)
    write_json(DEST/'result.json',out)
    dump_csv(DEST/'contrasts.csv',rows)
if __name__=='__main__':
    print('One-vote control',freeze('--freeze' in sys.argv),flush=True)
    rollout('--repeat' in sys.argv)
    if '--repeat' not in sys.argv:report()
