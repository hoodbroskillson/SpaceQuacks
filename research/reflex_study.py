"""One locked evaluation of the local reflex in six weather panels."""
from reflex_select import *
PILOTS=SPEC['pilots']
WEATHER_TESTS=SPEC['populations']

def fingerprint(record=False):
    entries=['research/'+filename for filename in
        ['reflex.hpp','reflex_batch.cpp','reflex_build.py','reflex_engine.py','reflex_train.py',
         'reflex_select.py','reflex_study.py','reflex-plan.json']]
    entries+=['Evidence/Storm/Cradle/Reflex/'+k for k in
              ['Pulse.json','Careful.json','choice.json','grid.json','development.npz']]
    lockfile=REFLEX/'freeze.json'
    payload=dict(parent=seal(),files=files(entries))
    if record and not lockfile.exists():write_json(lockfile,payload)
    if payload!=json.loads(lockfile.read_text()):raise ValueError('Reflex experiment changed')
    return digest(lockfile)
def pilots():
    base,_=starting()
    selected=json.loads((REFLEX/'choice.json').read_text())
    a=np.vstack([base,np.array(profile('Mixed')['policy']),*[free(k) for k in CANDIDATES],selected['policy']])
    src=PILOTS.index(selected['selected']['source'])
    if not selected['index']:raise ValueError('No eligible extra correction selected')
    np.testing.assert_array_equal(a[-1,4:],a[src,4:])
    assert a[:,0].tolist()==[1,1,7,7,7,9]
    return a,src

def sample(model,key,k):
    seed,blocks,n=WEATHER_TESTS[key]
    if k<0 or k>=blocks:raise ValueError('Invalid block')
    if key=='fluid':
        w,_,_,_=fluid_panel(seed+k,n,model,32,1)
        w.streams=w.streams[:,:1].copy()
    else:w,_=histories(seed+k,n,int(key!='ordinary'),model)
    when=np.full(n,-1,dtype=np.int32);turn=np.zeros(n,dtype=np.int32)
    xy=w.cases[:,8:10]*[.70,.76]
    rng=np.random.default_rng(seed+k+2500000)
    if key=='reversal':
        when[:]=0;turn[:]=2
        change(w,np.ones(n,bool))
    elif key=='late':
        when[:]=rng.integers(10,61,n);turn[:]=2
        w.field-=2*xy[:,None,:]*(np.arange(T)[None,:,None]>=when[:,None,None])
    elif key=='turned':
        when[:]=0;turn[:]=rng.choice([-1,1],size=n)
        vector=np.column_stack([-xy[:,1],xy[:,0]])*turn[:,None]
        w.field+=(vector-xy)[:,None,:]
    return w,when,turn

def equality(arrays,source):
    g,c,s,h,o=arrays[:5]
    admit=o[:,-1,3]==1
    assert (g[:,0:1,20]==g[:,:,20]).all()
    ix=np.where(admit,source,0)
    for v in (g,c,s,h):
        np.testing.assert_array_equal(v[:,-1],v[np.arange(len(v)),ix])
    return admit

def measure(model,key,again):
    dst=REFLEX/(key+'.npz')
    if dst.exists() and not again:raise ValueError('Results exist. Use --repeat')
    cfg,source=pilots()
    _,count,batch=WEATHER_TESTS[key]
    series=[];extras=[];t=time.monotonic()
    for k in range(count):
        w,tick,turn=sample(model,key,k)
        modes=5 if key in ('normal','reversal') and k*batch<256 else 1
        z=perform(w,cfg,settings=modes)
        g,c,s,h,o,_=z
        a=equality(z,source)
        if k==0:
            _,trim=starting()
            shared=react(w,cfg[:5],np.tile(trim,(5,1)),settings=modes)
            for u,v in zip(shared[:4],z[:4]):np.testing.assert_array_equal(u,v[:,:5])
        if modes==5:extras.append(c)
        series.append(dict(game=g,contact=c[:,:,0],hand=h,sweep=s,signal=o[:,-1],admit=a,
                           digest=scenario_hash(w),tick=tick,turn=turn))
        if (k+1)%8==0:print('Replay' if again else 'Test',key,k+1,count,'elapsed',round(time.monotonic()-t,1),'s',flush=True)
    d={k:np.concatenate([v[k] for v in series]) for k in series[0]}
    d.update(arms=np.array(PILOTS),labels=np.array(LABELS),fields=np.array(DETAILS))
    if extras:d['variants']=np.concatenate(extras)
    assert len(set(d['digest']))==count*batch
    if again:
        with np.load(dst) as f:
            assert set(d)==set(f.files)
            for k,v in d.items():np.testing.assert_array_equal(v,f[k])
    else:save(dst,**d)

def contrast(n,hold,touch,missing,i,j,alpha):
    gain,loss,new,skipped=[int((v[:,a]&~v[:,b]).sum()) for v,a,b in
                              [(hold,i,j),(hold,j,i),(touch,i,j),(missing,i,j)]]
    low=lo(gain,n,alpha)-hi(loss,n,alpha);high=hi(gain,n,alpha)-lo(loss,n,alpha)
    risk=hi(new,n,alpha);absent=hi(skipped,n,alpha)
    limit=SPEC['margin'];ok=max(risk,absent)<=limit
    return dict(n=n,gain=gain,loss=loss,net=(gain-loss)/n,low=low,high=high,addedContacts=new,
         addedMissing=skipped,contactUpper=risk,missingUpper=absent,passRisk=bool(ok),
         passes=bool(ok and low>limit),noninferior=bool(ok and low>-limit))

def collect(again):
    p=SPEC['alpha']/(6*len(WEATHER_TESTS)*len(SPEC['comparisons']))
    sel=json.loads((REFLEX/'choice.json').read_text())
    summary=dict(freeze=fingerprint(),choice=sel['selected'],groups={},settings={})
    with np.load(REFLEX/'development.npz') as dev:seen=set(dev['digest'].ravel())
    assert len(seen)==8192
    for folder in [GUST,TARGET]:
        for f in folder.glob('*.npz'):
            with np.load(f) as z:
                if 'digest' in z:seen.update(z['digest'].ravel())
    table=[]
    for key in WEATHER_TESTS:
        with np.load(REFLEX/(key+'.npz')) as f:
            g,c,s,accept,ids=[f[k] for k in ('game','contact','sweep','admit','digest')]
            assert seen.isdisjoint(ids)
            seen.update(ids)
            n=len(g)
            hold,touch,missing=metric(g,c,s)
            if 'variants' in f:
                v=(f['variants'][...,0]==1)&(s[:256,:,0,None]==0)
                summary['settings'][key]={name:dict(zip(MODES,v[:,j].sum(0).astype(int).tolist())) for j,name in enumerate(PILOTS)}
        scores={};pairs={}
        for j,name in enumerate(PILOTS):
            q=c[:,j,1]==1
            scores[name]=dict(n=n,held=int(hold[:,j].sum()),contacts=int(touch[:,j].sum()),overlap=int((s[:,j,0]==1).sum()),
                missing=int(missing[:,j].sum()),uncertain=int((s[:,j,0]==2).sum()),highSplit=int((c[:,j,7]>=.42).sum()),
                highTilt=int((c[:,j,8]>=.07).sum()),medianSplit=float(np.median(c[q,j,7])),entry=int(c[:,j,3].sum()),
                retained=int(c[:,j,23].sum()),heldRailOnly=int(c[:,j,0].sum()))
        for name,against in SPEC['comparisons']:
            i,j=map(PILOTS.index,(name,against))
            stat=contrast(n,hold,touch,missing,i,j,p)
            pairs[name+'-'+against]=stat
            table.append(dict(group=key,primary=name,baseline=against,**stat))
        assert not ((hold[:,-1]!=hold[:,0])&~accept).any()
        summary['groups'][key]=dict(pilots=scores,pairs=pairs,admissions=int(accept.sum()),fallback=int(n-accept.sum()))
        r=pairs['Reflex-Level']
        print(key,'uses',int(accept.sum()),'holds',{k:v['held'] for k,v in scores.items()},'extra interference',r['addedContacts'],flush=True)
    if again:assert summary==json.loads((REFLEX/'result.json').read_text())
    else:
        write_json(REFLEX/'result.json',summary)
        dump_csv(REFLEX/'contrasts.csv',table)
    return summary

def main():
    again='--repeat' in sys.argv
    h=fingerprint('--freeze' in sys.argv)
    print('Frozen local reflex test',h,flush=True)
    if '--lock-only' in sys.argv:return
    model,_,_=get_inputs()
    for key in WEATHER_TESTS:measure(model,key,again)
    assert h==fingerprint()
    collect(again)
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Run with checks enabled')
    main()
