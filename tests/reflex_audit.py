"""Independent recount from the raw arrays. No simulator or fitting code is imported."""
import base64,csv,json
from level_audit import OUT,HERE,ROOT,read,check,digest,np,same,counts,pins,lower,upper
R=HERE/'Reflex'
def load(k):return json.loads((R/(k+'.json')).read_text())
def verify_select():
    parent=digest(HERE/'Gust/freeze.json')
    pilots={'Snapshot':read('Cradle/Gust/Snapshot')}
    for name in ('Pulse','Careful'):
        train=load(name)
        check(train,parent=parent,tag=name,seed=981000,validation=981400,initial=pilots['Snapshot']['policy'],
              level=pilots['Snapshot']['level'],rewardEpisodes=92160,selectionEpisodes=17408)
        assert len(train['history'])==96 and len(train['selectionCosts'])==17
        assert len(train['selectionContacts'])==len(train['selectionHits'])==17
        for i,row in enumerate(train['history']):
            check(row,seed=981000+i,generation=i+1,flights=960)
            assert 0<=row['held']<=960-row['contacts']<=960 and len(row['weights'])==10
        j=int(np.argmin(train['selectionCosts']))*6
        coeff=train['history'][j-1]['weights'] if j else train['initial'][16:]
        policy=pilots['Snapshot']['policy'].copy()
        policy[:4]=[9.,1.,10.,0.]
        policy[16:]=coeff
        check(train,weights=coeff,chosenStep=j,policy=policy)
        pilots[name]=train
    with np.load(R/'development.npz') as f:
        z=f['view'];wins=f['held'];impacts=f['impact'];gone=f['miss'];ids=f['digest']
        assert z.shape==(2,4096,3) and wins.shape==(2,4096,4)
        assert ids.shape==(2,4096) and len(set(ids.ravel()))==8192
    # Independent cumulative histogram. Assign each observation to the first
    # eligible cap and the last eligible minimum signal, then sum rectangles.
    xs=np.r_[np.arange(4,65)/40.,10.]
    ys=np.arange(31)/20.
    cross=np.searchsorted(xs,np.abs(z[...,1]),side='left')
    power=np.searchsorted(ys*ys,z[...,0]**2+z[...,1]**2,side='right')-1
    def cube(events):
        result=np.zeros((2,len(xs),len(ys)),dtype=np.int64)
        a,k=np.nonzero(events&(z[...,2]==1))
        np.add.at(result,(a,cross[a,k],power[a,k]),1)
        return result.cumsum(1)[:,:,::-1].cumsum(2)[:,:,::-1].transpose(1,2,0).reshape(-1,2)
    entries=load('grid');choice=load('choice')
    assert len(entries)==5767
    check(entries[0],admitted=[0,0],gain=[0,0],loss=[0,0],eligible=True)
    index=1
    for i,name in enumerate(pilots,1):
        a=cube(np.ones_like(wins[...,0]))
        g=cube(wins[...,i]&~wins[...,0]);l=cube(wins[...,0]&~wins[...,i])
        b=cube(impacts[...,i]&~impacts[...,0]);m=cube(gone[...,i]&~gone[...,0])
        valid=(b<=3).all(-1)&(m==0).all(-1)&(l[:,0]-g[:,0]<=4)
        for j in range(len(a)):
            check(entries[index],source=name,admitted=a[j].tolist(),cap=xs[j//len(ys)],weak=ys[j%len(ys)],
                gain=g[j].tolist(),loss=l[j].tolist(),addedInterference=b[j].tolist(),addedMissing=m[j].tolist(),
                eligible=bool(valid[j]))
            index+=1
    accepted=[i for i,row in enumerate(entries) if row['eligible']]
    def rank(i):
        row=entries[i]
        return (row['loss'][1]-row['gain'][1],sum(row['addedInterference']),
                row['loss'][0]-row['gain'][0],sum(row['admitted']),i)
    best=min(accepted,key=rank);a=entries[best];assert best>0
    policy=pilots[a['source']]['policy'].copy();policy[:4]=9.,1.,a['cap'],a['weak']
    check(choice,parent=parent,selected=a,count=len(entries),index=best,feasible=len(accepted),policy=policy,
          seed=981650,settings=['normal','reversal'],courses=4096,candidates=list(pilots))
    print('PASS selection by cumulative counts',a)
    return a,ids
def main():
    spec=json.loads((ROOT/'research/reflex-plan.json').read_text())
    pilots=spec['pilots'];families=spec['populations']
    check(spec,margin=.005,alpha=.05)
    assert len(pilots)==6 and len(families)==6 and len(spec['comparisons'])==6
    base=load('freeze');stamp=digest(R/'freeze.json')
    assert base['parent']==digest(HERE/'Gust/freeze.json')
    for file,h in base['files'].items():assert digest(ROOT/file)==h,file
    choice,calibration=verify_select()
    seen=set(calibration.ravel())
    for directory in ['Level','Gust']:
        for name in (HERE/directory).glob('*.npz'):
            with np.load(name) as f:
                if 'digest' in f:seen.update(f['digest'].ravel())
    result=load('result')
    check(result,choice=choice,freeze=stamp)
    bank=load('bank')
    check(bank,count=8192,stride=5664,freeze=stamp,arms=pilots,source=choice['source'],comparisons=spec['comparisons'],
          scenarios=digest(ROOT/'.staging/reflex-bank.bin'))
    with (R/'contrasts.csv').open(newline='') as stream:rows=list(csv.DictReader(stream))
    assert len(rows)==36
    total=extras=k=starts=opened=0
    for name,(_,blocks,size) in families.items():
        n=blocks*size
        with np.load(R/(name+'.npz')) as f:
            assert len(set(f['digest']))==len(f['digest'])==n and seen.isdisjoint(f['digest'])
            seen.update(f['digest']);same(f['arms'],pilots)
            z,g,c,s,h=[f[x] for x in ['signal','game','contact','sweep','hand']]
            assert z.shape==(n,4) and g.shape==(n,6,38) and not g[...,21:23].any() and (g[:,:1,20]==g[:,:,20]).all()
            threshold=(np.abs(z[:,1])<=choice['cap'])&((z[:,0]**2+z[:,1]**2)>=choice['weak']**2)
            use=(z[:,2]==1)&threshold
            same(use,z[:,3]);same(use,f['admit'])
            branch=np.where(use,pilots.index(choice['source']),0)
            for d in [g,c,s,h]:same(d[:,-1],d[np.arange(n),branch])
            starts+=n;opened+=int(use.sum())
            holds,impact,missing=counts(f)
            total+=holds.size
            group=result['groups'][name]
            check(group,admissions=int(use.sum()),fallback=int((~use).sum()))
            if name in ('normal','reversal'):
                masks=np.frombuffer(base64.b64decode(bank['masks'][name],validate=True),np.uint8)
                same((masks[:,None]>>np.arange(6))&1,holds)
                q=f['variants']
                assert q.shape==(256,6,5,26)
                same(q[:,:,0],c[:256]);same(q[:,-1],q[np.arange(256),branch[:256]])
                v=pins(q)&(s[:256,:,0,None]==0)
                extras+=256*6*4
                for j,key in enumerate(pilots):
                    same(v[:,j].sum(0),[result['settings'][name][key][m] for m in ('nominal','half','quarter','lowFriction','stiff')])
                if name=='normal':common=g[:,:,20]
                else:same(common,g[:,:,20])
            if name=='late':
                assert f['tick'].min()==10 and f['tick'].max()==60 and np.all(f['turn']==2)
            elif name=='turned':
                assert set(f['turn'])=={-1,1} and not f['tick'].any()
            elif name=='reversal':assert not f['tick'].any() and (f['turn']==2).all()
            else:assert (f['tick']==-1).all() and not f['turn'].any()
            for j,key in enumerate(pilots):
                v=c[:,j];st=s[:,j,0]
                check(group['pilots'][key],n=n,held=int(holds[:,j].sum()),contacts=int(impact[:,j].sum()),
                      overlap=int((st==1).sum()),missing=int(missing[:,j].sum()),uncertain=int((st==2).sum()),
                      highSplit=int((v[:,7]>=.42).sum()),highTilt=int((v[:,8]>=.07).sum()),entry=int(v[:,3].sum()),
                      retained=int(v[:,23].sum()),heldRailOnly=int(v[:,0].sum()),medianSplit=float(np.median(v[v[:,1]==1,7])))
            for who,other in spec['comparisons']:
                i,j=pilots.index(who),pilots.index(other)
                gain,loss,new,miss=[int((v[:,x]&~v[:,y]).sum()) for v,x,y in
                    [(holds,i,j),(holds,j,i),(impact,i,j),(missing,i,j)]]
                low=lower(gain,n,216)-upper(loss,n,216);high=upper(gain,n,216)-lower(loss,n,216)
                u=upper(new,n,216);v=upper(miss,n,216);ok=max(u,v)<=.005
                q=group['pairs'][who+'-'+other]
                check(q,n=n,gain=gain,loss=loss,net=(gain-loss)/n,low=low,high=high,addedContacts=new,addedMissing=miss,
                   contactUpper=u,missingUpper=v,passRisk=bool(ok),passes=bool(ok and low>.005),noninferior=bool(ok and low>-.005))
                check(rows[k],group=name,primary=who,baseline=other,**{key:str(val) for key,val in q.items()})
                k+=1
    assert starts==23552 and total==141312 and extras==12288 and k==36
    record=dict(freeze=stamp,starts=starts,nominal=total,extraSettings=extras,records=total+extras,
                comparisons=k,limits=6*k,used=opened,declined=starts-opened,training=184320,selection=34816,
                calibrationApproaches=32768,rulesChecked=5767)
    path=R/'audit.json'
    if path.exists():assert json.loads(path.read_text())==record
    else:path.write_bytes((json.dumps(record,indent=2)+'\n').encode())
    print('PASS independent local decisions',record)
if __name__=='__main__':
    if not __debug__:raise ValueError('Enable checks')
    main()
