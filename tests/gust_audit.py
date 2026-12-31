"""Rebuild six independent sets of wind comparisons and check their summary."""
import base64,csv,json
from level_audit import OUT,HERE,ROOT,read,check,digest,np,same,counts,pins,lower,upper
DEST=HERE/'Gust'
def load(name):return json.loads((DEST/(name+'.json')).read_text())
def main():
    definition=json.loads((ROOT/'research/gust-plan.json').read_text())
    arms=definition['pilots'];conditions=definition['populations']
    check(definition,alpha=.05,margin=.005)
    assert len(arms)==8 and len(conditions)==6 and len(definition['comparisons'])==10
    seal=load('freeze');stamp=digest(DEST/'freeze.json')
    assert seal['parent']==digest(HERE/'Level/freeze.json')
    for file,h in seal['files'].items():assert digest(ROOT/file)==h,file
    base=read('Cradle/Level/trim')
    initial=base['policy'][:16]+[0.]*10
    ntr=0;nvalid=0
    for i,k in enumerate(arms[2:6]):
        train=load(k)
        check(train,seed=960100,validation=960400,initial=initial,level=base['level'],tag=k,freeze=seal['parent'],
              rewardEpisodes=72*16*40,selectionEpisodes=512*13)
        assert len(train['history'])==72
        assert len(train['selectionCosts'])==13
        for j,q in enumerate(train['history']):
            check(q,generation=j+1,seed=960100+j,flights=640,held=q['evenHeld']+q['oddHeld'])
            assert len(q['weights'])==(12 if i<2 else 10)
            assert max(q['evenHeld'],q['oddHeld'])<=320
        same(np.array(train['selectionEven'])+train['selectionOdd'],train['selectionHits'])
        assert len(train['selectionHits'])==13
        ntr+=train['rewardEpisodes'];nvalid+=train['selectionEpisodes']
        best=int(np.argmin(train['selectionCosts']))*6
        assert best==train['chosenStep']
        policy=initial.copy()
        if i>=2:policy[0]=5+i
        if best:
            sl=slice(4,16) if i<2 else slice(16,26)
            policy[sl]=train['history'][best-1]['weights']
        same(policy,train['policy'])
    result=load('result')
    assert result['freeze']==stamp
    with (DEST/'contrasts.csv').open(encoding='utf8',newline='') as file:rows=list(csv.DictReader(file))
    assert len(rows)==60
    log=load('bank')
    check(log,arms=arms,count=4096,stride=6000,settings=['normal','reversal'],freeze=stamp)
    assert log['scenarios']==digest(ROOT/'.staging/gust-bank.bin')
    total=comps=extras=0
    seen=set()
    for key,(seed,blocks,batch) in conditions.items():
        n=blocks*batch
        with np.load(DEST/(key+'.npz')) as f:
            assert len(f['digest'])==len(set(f['digest']))==n
            assert seen.isdisjoint(f['digest']);seen.update(f['digest'])
            same(arms,f['arms'])
            g,c,s=f['game'],f['contact'],f['sweep']
            assert g.shape==(n,8,38) and not g[...,21:23].any() and (g[:,1:2,20]==g[:,1:,20]).all()
            held,touch,missing=counts(f)
            total+=held.size
            if key in ('normal','reversal'):
                masks=np.frombuffer(base64.b64decode(log['masks'][key],validate=True),np.uint8)
                same((masks[:,None]>>np.arange(8))&1,held)
                same(f['tick'],np.full(n,0 if key=='reversal' else -1))
                same(f['turn'],np.full(n,2 if key=='reversal' else 0))
                support=f['variants']
                assert support.shape==(256,8,5,26)
                same(support[:,:,0],c[:256])
                allwins=pins(support)&(s[:256,:,0,None]==0)
                extras+=256*8*4
                for i,k in enumerate(arms):
                    same(allwins[:,i].sum(0),[result['settings'][key][k][m] for m in ('nominal','half','quarter','lowFriction','stiff')])
                if key=='normal':trigger=g[:,:,20]
                else:same(trigger,g[:,:,20])
            elif key=='late':
                assert np.min(f['tick'])==10 and np.max(f['tick'])==60 and np.all(f['turn']==2)
            elif key=='turned':assert set(f['turn'])=={-1,1} and not f['tick'].any()
            else:assert not f['turn'].any() and np.all(f['tick']==-1)
            scores=result['groups'][key]
            for i,name in enumerate(arms):
                st=s[:,i,0];v=c[:,i]
                check(scores['pilots'][name],n=n,held=int(held[:,i].sum()),contacts=int(touch[:,i].sum()),
                      overlap=int((st==1).sum()),missing=int(missing[:,i].sum()),uncertain=int((st==2).sum()),
                      highSplit=int((v[:,7]>=.42).sum()),highTilt=int((v[:,8]>=.07).sum()),entry=int(v[:,3].sum()),
                      retained=int(v[:,23].sum()),heldRailOnly=int(v[:,0].sum()),medianSplit=float(np.median(v[v[:,1]==1,7])))
            for a,b in definition['comparisons']:
                i,j=arms.index(a),arms.index(b)
                gain,loss,added,miss=[int((v[:,x]&~v[:,y]).sum()) for v,x,y in
                        [(held,i,j),(held,j,i),(touch,i,j),(missing,i,j)]]
                left=lower(gain,n,360)-upper(loss,n,360)
                right=upper(gain,n,360)-lower(loss,n,360)
                u=upper(added,n,360);v=upper(miss,n,360);ok=max(u,v)<=.005
                r=scores['pairs'][a+'-'+b]
                check(r,n=n,gain=gain,loss=loss,net=(gain-loss)/n,low=left,high=right,addedContacts=added,
                      addedMissing=miss,contactUpper=u,missingUpper=v,passRisk=bool(ok),passes=bool(ok and left>.005),
                      noninferior=bool(ok and left>-.005))
                check(rows[comps],group=key,primary=a,baseline=b,**{k:str(value) for k,value in r.items()})
                comps+=1
    obj=dict(freeze=stamp,nominal=total,extraSettings=extras,records=total+extras,comparisons=comps,limits=6*comps,
             training=ntr,selection=nvalid)
    assert total==122880 and extras==16384 and comps==60 and ntr==184320 and nvalid==26624
    print('PASS independent wind audit',obj)
    path=DEST/'audit.json'
    if path.exists():assert json.loads(path.read_text())==obj
    else:path.write_bytes((json.dumps(obj,indent=2)+'\n').encode())
if __name__=='__main__':
    if not __debug__:raise ValueError('Checks require assertions')
    main()
