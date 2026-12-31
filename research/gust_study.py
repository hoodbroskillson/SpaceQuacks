"""Test selected local policies on fresh, paired courses. No fitting in this file."""
import csv
from reaction_train import *
DESIGN=json.loads((HERE/'gust-plan.json').read_text())
NEW=('Standard','Mixed','Snapshot','Tracking')
ROSTER=DESIGN['pilots']
TESTS=DESIGN['populations']
def seal(create=False):
    entries=['research/'+p for p in ['gust_build.py','gust_engine.py','reaction.hpp','gust_train.py',
                                     'reaction_train.py','gust_study.py','gust-plan.json']]
    entries+=['Evidence/Storm/Cradle/Gust/'+p+'.json' for p in NEW]
    record=dict(parent=lock(),files=files(entries))
    path=GUST/'freeze.json'
    if create and not path.exists():write_json(path,record)
    if record!=json.loads(path.read_text()):raise ValueError('Wind change experiment changed')
    return digest(path)
def roster():
    ref,q,late=lineup()
    policy,_=starting()
    names=[ref[3],policy]
    for key in NEW:
        data=json.loads((GUST/(key+'.json')).read_text())
        np.testing.assert_array_equal(data['initial'],policy)
        np.testing.assert_array_equal(data['level'],q[2])
        names.append(np.array(data['policy']))
    update=names[4].copy();update[0]=8
    stop=names[5].copy();stop[0]=7
    cfg=np.stack(names+[update,stop])
    early=np.tile(q[2],(len(ROSTER),1));early[0]=q[3]
    switches=np.zeros(len(ROSTER));switches[0]=1
    assert list(cfg[:,0])==[1,1,1,1,7,8,8,7]
    return cfg,early,switches
def sample_group(model,key,block):
    seed,b,n=TESTS[key]
    if block<0 or block>=b:raise ValueError('Bad block')
    if key=='fluid':
        w,z,_,_=fluid_panel(seed+block,n,model,32,1)
        w.streams=w.streams[:,:1].copy()
    else:w,z=histories(seed+block,n,int(key!='ordinary'),model)
    when=np.full(n,-1,dtype=np.int32);turn=np.zeros(n,dtype=np.int32)
    base=w.cases[:,8:10]*[.70,.76]
    rand=np.random.default_rng(seed+block+2500000)
    if key=='reversal':
        when[:]=0;turn[:]=2
        change(w,np.ones(n,bool))
    if key=='late':
        when[:]=rand.integers(10,61,n);turn[:]=2
        w.field-=2*base[:,None,:]*(np.arange(T)[None,:,None]>=when[:,None,None])
    if key=='turned':
        when[:]=0;turn[:]=rand.choice([-1,1],size=n)
        adjusted=np.column_stack([-base[:,1],base[:,0]])*turn[:,None]
        w.field+=(adjusted-base)[:,None,:]
    return w,when,turn
def compute(model,key,repeat):
    dst=GUST/(key+'.npz')
    if dst.exists() and not repeat:raise ValueError('Scores already exist. Use --repeat.')
    cfg,q,late=roster()
    _,blocks,n=TESTS[key]
    saved=[];extra=[];start=time.monotonic()
    for k in range(blocks):
        w,when,turn=sample_group(model,key,k)
        settings=5 if key in ('normal','reversal') and k*n<256 else 1
        g,c,s,h,_=react(w,cfg,q,settings=settings,late=late)
        assert not g[...,21:23].any()
        assert (g[:,1:2,20]==g[:,1:,20]).all()
        assert np.array_equal(s[...,0]==3,c[:,:,0,1]==0)
        assert np.array_equal(s[...,8],h[...,0])
        if k==0:
            old=fly(w,cfg[:4],q[:4],settings=settings,late=late[:4])
            for m,v in zip(old[:4],[g,c,s,h]):np.testing.assert_array_equal(m,v[:,:4])
        if settings==5:extra.append(c)
        saved.append(dict(game=g,contact=c[:,:,0],sweep=s,hand=h,digest=scenario_hash(w),tick=when,turn=turn))
        if (k+1)%8==0:print('Replay' if repeat else 'Test',key,k+1,blocks,round(time.monotonic()-start,1),'s',flush=True)
    arr={k:np.concatenate([row[k] for row in saved]) for k in saved[0]}
    arr.update(arms=np.array(ROSTER),labels=np.array(LABELS),fields=np.array(DETAILS))
    if extra:arr['variants']=np.concatenate(extra)
    assert len(set(arr['digest']))==n*blocks
    if repeat:
        with np.load(dst) as arc:
            assert set(arc.files)==set(arr)
            for k,x in arr.items():np.testing.assert_array_equal(arc[k],x)
    else:save(dst,**arr)
def summary(repeat):
    r=dict(freeze=seal(),groups={},settings={})
    contrasts=DESIGN['comparisons'];threshold=DESIGN['margin']
    p=DESIGN['alpha']/(6*len(TESTS)*len(contrasts))
    table=[];unique=set()
    for key in TESTS:
        with np.load(GUST/(key+'.npz')) as f:
            g,c,s,ids=(f[x] for x in ('game','contact','sweep','digest'))
            n=len(g)
            assert unique.isdisjoint(ids);unique.update(ids.tolist())
            hold,touch,missing=metric(g,c,s)
            if 'variants' in f:
                expanded=f['variants']
                np.testing.assert_array_equal(c[:256],expanded[:,:,0])
                variants=(expanded[...,0]==1)&(s[:256,:,0,None]==0)
                r['settings'][key]={name:dict(zip(MODES,variants[:,j].sum(0).astype(int).tolist())) for j,name in enumerate(ROSTER)}
        pilots={};pairs={}
        for j,name in enumerate(ROSTER):
            before=c[:,j,1]>0
            pilots[name]=dict(n=n,held=int(hold[:,j].sum()),contacts=int(touch[:,j].sum()),overlap=int((s[:,j,0]==1).sum()),
                missing=int(missing[:,j].sum()),uncertain=int((s[:,j,0]==2).sum()),highSplit=int((c[:,j,7]>=.42).sum()),
                highTilt=int((c[:,j,8]>=.07).sum()),medianSplit=float(np.median(c[before,j,7])),entry=int(c[:,j,3].sum()),
                retained=int(c[:,j,23].sum()),heldRailOnly=int(c[:,j,0].sum()))
        for primary,baseline in contrasts:
            i=ROSTER.index(primary);j=ROSTER.index(baseline)
            def plus(x,i=i,j=j):return int((x[:,i]&~x[:,j]).sum())
            a,b,x,y=plus(hold),plus(hold,j,i),plus(touch),plus(missing)
            lower=lo(a,n,p)-hi(b,n,p);upper=hi(a,n,p)-lo(b,n,p)
            cu=hi(x,n,p);mu=hi(y,n,p)
            acceptable=max(cu,mu)<=threshold
            item=dict(n=n,gain=a,loss=b,net=(a-b)/n,low=lower,high=upper,addedContacts=x,
                addedMissing=y,contactUpper=cu,missingUpper=mu,passRisk=bool(acceptable),
                passes=bool(lower>threshold and acceptable),noninferior=bool(lower>-threshold and acceptable))
            pairs[primary+'-'+baseline]=item
            table.append(dict(group=key,primary=primary,baseline=baseline,**item))
        r['groups'][key]=dict(pilots=pilots,pairs=pairs)
        print(key,{name:scores['held'] for name,scores in pilots.items()},flush=True)
    if repeat:
        if r!=json.loads((GUST/'result.json').read_text()):raise ValueError('Changed study result')
    else:
        write_json(GUST/'result.json',r)
        dump_csv(GUST/'contrasts.csv',table)
    return r
def main():
    repeat='--repeat' in sys.argv
    stamp=seal('--freeze' in sys.argv)
    print('Frozen changing-wind test',stamp,flush=True)
    if '--lock-only' in sys.argv:return
    model,_,_=get_inputs()
    for key in TESTS:compute(model,key,repeat)
    assert seal()==stamp
    summary(repeat)
if __name__=='__main__':main()
