"""Recount every earlier-trim and clearance trial without the simulator or its analysis routines."""
import base64,csv,json,math
from storm_audit import OUT,ROOT,read,check,digest,upper,lower,np
from pathlib import Path
HERE=OUT/'Cradle'
LEVEL=HERE/'Level'
def get(s):return read('Cradle/Level/'+s)
same=np.testing.assert_array_equal

def pins(x):
    assert x.shape[-1]==26 and np.isfinite(x).all() and not x[...,25].any()
    assert (x[...,4:10]>=0).all() and (x[...,13:21]>=0).all()
    active=(x[...,10]==1)
    entry=(x[...,1]==1)&(x[...,4:10]<[1.3,1.8,3.2,.42,.07,.13]).all(-1)
    arrivals=x[...,11:13]
    both=active&(arrivals.min(-1)>=0)&(arrivals.max(-1)<=.75)&(np.ptp(arrivals,axis=-1)<=.50)
    dwell=(x[...,16]>=.5)&(x[...,15]>.05)
    held=both&dwell&(x[...,13:15].max(-1)<=4)&(x[...,17:21]<=[1.1,.1,1.6,1.85]).all(-1)&(x[...,21]==0)&(x[...,24]==0)
    for i,v in ((3,entry),(22,both),(23,held),(0,entry&held)):same(v,x[...,i])
    return entry&held

def path(s,c,h):
    assert s.shape[-1]==9 and np.isfinite(s).all() and np.isfinite(h).all()
    same(s[...,8],h[...,0])
    st=s[...,0]
    same(st==3,c[...,1]==0)
    assert np.isin(st,[0,1,2,3]).all()
    assert np.all(s[...,5][st==0]>0)
    hits=(st==1)
    assert (s[...,4][hits]<=0).all()
    assert (s[...,1][hits]>=0).all() and (s[...,1][hits]<=s[...,8][hits]+1e-10).all()
    return st==0

def previous():
    r=read('Cradle/Approach/result')
    for k,v in r['source'].items():assert digest(ROOT/'research'/k)==v
    n=0
    for k in ['hard','ordinary','control']:
        src=HERE/('Control/hard.npz' if k=='control' else k+'.npz')
        with np.load(HERE/'Approach'/(k+'.npz')) as arc,np.load(src) as ref:
            assert arc['sourceHash'].item()==digest(src)
            same(arc['arms'],ref['arms'])
            same(arc['labels'],r['labels'])
            s,c,h=arc['sweep'],ref['contact'],ref['hand']
            if k!='control':c=c[:,:,:,0]
            clear=path(s,c,h)
            verdict=pins(c)
            n+=clear.size
            for i,arm in enumerate(arc['arms']):
                for j,pol in enumerate(('normal','reversed')):
                    ok=clear[:,j,i];st=s[:,j,i,0];v=verdict[:,j,i];bad=np.flatnonzero(v&~ok)
                    check(r['panels'][k][arm][pol],n=len(v),clear=int(ok.sum()),overlap=int((st==1).sum()),
                          unresolved=int((st==2).sum()),noHandoff=int((st==3).sum()),held=int(v.sum()),
                          heldAndClear=int((ok&v).sum()),excludedHolds=len(bad),firstExcluded=int(bad[0])+1 if len(bad) else None,
                          minBoundAmongClearHolds=s[:,j,i,5][ok&v].min() if (ok&v).any() else None)
    assert n==155648
    return n

def warm():
    f=get('freeze')
    assert digest(HERE/'Control/freeze.json')==f['parent']
    for file,want in f['files'].items():assert digest(ROOT/file)==want,file
    stamp=digest(LEVEL/'freeze.json')
    for name in ('result','absolute','bank'):assert get(name)['freeze']==stamp
    for k in ['late','trim']:
        t=get(k)
        check(t,seed=940500,validation=941200,rewardEpisodes=60*16*40,selectionEpisodes=512*11)
        assert len(t['history'])==60 and len(t['selectionHits'])==len(t['selectionCosts'])==11
        for i,row in enumerate(t['history']):
            check(row,generation=i+1,seed=940500+i,flights=640)
            assert len(row['weights'])==14 and np.isfinite(row['weights']).all()
        chosen=int(np.argmin(t['selectionCosts']))*6
        assert chosen>0 and chosen==t['chosenStep']
        same(t['level'],t['history'][chosen-1]['weights'])
    same(get('trim')['policy'],get('late')['policy'])
    return stamp

def counts(data):
    g,c,s,h=(data[key] for key in ('game','contact','sweep','hand'))
    assert np.isfinite(g).all() and g.shape[-1]==38
    holds=pins(c)&path(s,c,h)
    touch=np.isin(s[...,0],[1,2])|(c[...,21]>0)
    missing=(g[...,17]>0)|(c[...,1]==0)
    assert not (holds&(touch|missing)).any()
    return holds,touch,missing

def common(f):
    r=get('absolute')
    with np.load(LEVEL/'absolute.npz') as arc:
        same(arc['digest'],f['digest'])
        idx=[0,2,3]
        same(arc['arms'],f['arms'][idx])
        g=f['game']
        diff=g[:,2,20]-g[:,0,20]
        check(r,num=8192,offsetHistogram={str(int(k)):int((diff==k).sum()) for k in np.unique(diff)})
        for key in ('game','contact','sweep','hand'):
            nominal=f[key][:,idx]
            same(nominal[:,::2],arc[key][:,::2])
            same(nominal[diff==0,1],arc[key][diff==0,1])
        reference=counts(f)[0][:,idx]
        result=counts(arc)[0]
        for i,name in enumerate(arc['arms']):
            check(r['arms'][name],normal=int(reference[:,i].sum()),absolute=int(result[:,i].sum()),changed=int((result[:,i]!=reference[:,i]).sum()))
        check(r,gained=int((result[:,1]&~result[:,2]).sum()),lost=int((result[:,2]&~result[:,1]).sum()))
        return result.size

def score():
    stamp=warm()
    approach=previous()
    r=get('result')
    plan=json.loads((ROOT/'research/level-plan.json').read_text())
    arms=plan['pilots'];margin=plan['margin']
    check(plan,alpha=.05,margin=.005)
    assert len(arms)==len(plan['comparisons'])==7 and len(plan['groups'])==5
    tails=210
    tracked=set();nrows=0;extra=0;total=0
    with (LEVEL/'contrasts.csv').open(encoding='utf-8-sig',newline='') as file:table=list(csv.DictReader(file))
    assert len(table)==35
    for group,(_,blocks,length) in plan['groups'].items():
        n=blocks*length;rep=r['groups'][group]
        with np.load(LEVEL/(group+'.npz')) as f:
            assert f['game'].shape==(n,7,38)
            same(f['arms'],arms)
            ids=f['digest']
            assert len(set(ids))==n
            # Steady and reversal reuse the first 1,024 hard starting points.
            # Removing a gust and its packet can leave a calm case unchanged.
            if group=='steady':
                with np.load(LEVEL/'hard.npz') as original:
                    unchanged=np.flatnonzero(ids==original['digest'][:n])
                    same(unchanged+1,[20,43,420,554,716,769])
                    assert set(ids)&tracked==set(ids[unchanged])
                    bank=np.fromfile(ROOT/'.staging/flight-bank.bin',dtype='<f8').reshape(8192,582)
                    assert not bank[unchanged,14:554].any()
                    for key in ('game','contact','sweep','hand'):same(f[key][unchanged],original[key][unchanged])
            else:assert tracked.isdisjoint(ids)
            tracked.update(ids)
            hold,touch,missing=counts(f)
            total+=hold.size
            g,c,s,h=(f[key] for key in ('game','contact','sweep','hand'))
            same(g[:,0,20],g[:,3,20]);same(g[:,2,20],g[:,4,20])
            for j,i in ((1,0),(6,2)):
                off=g[:,j,21]==0
                for x in (g,c,s,h):same(x[off,j],x[off,i])
            if group=='hard':
                modes=['nominal','half','quarter','lowFriction','stiff']
                v=f['variants']
                assert v.shape==(512,7,5,26)
                same(c[:512],v[:,:,0])
                wins=pins(v)&(s[:512,:,0:1]==0)
                extra=wins.size-512*7
                for i,k in enumerate(arms):check(r['settings'][k],**dict(zip(modes,wins[:,i].sum(0).tolist())))
                log=get('bank')
                codes=hold[:,3].astype(np.uint8)+2*hold[:,2].astype(np.uint8)
                check(log,count=n,order=['LateTrim','Level'],stride=4656,sums=np.bincount(codes,minlength=4).tolist())
                assert base64.b64decode(log['outcomes'],validate=True)==codes.tobytes()
                assert digest(ROOT/'.staging/flight-bank.bin')==log['scenarios']
                absolute=common(f)
            for i,k in enumerate(arms):
                st=s[:,i,0];present=c[:,i,1]==1;delta=g[:,i,20]-g[:,0,20]
                check(rep['pilots'][k],n=n,held=int(hold[:,i].sum()),railOnly=int(c[:,i,0].sum()),contacts=int(touch[:,i].sum()),
                      overlaps=int((st==1).sum()),uncertain=int((st==2).sum()),missing=int(missing[:,i].sum()),
                      highSplit=int((c[:,i,7]>=.42).sum()),highTilt=int((c[:,i,8]>=.07).sum()),
                      medianSplit=float(np.median(c[present,i,7])),timingShiftTicks=float(np.median(delta)),
                      maxTimingShiftTicks=int(abs(delta).max()),enabled=int(g[:,i,21].sum()))
            for a,b in plan['comparisons']:
                i,j=arms.index(a),arms.index(b)
                p,q,x,y=[int(np.count_nonzero(matrix[:,u]&~matrix[:,v])) for matrix,u,v in
                         [(hold,i,j),(hold,j,i),(touch,i,j),(missing,i,j)]]
                lo=lower(p,n,tails)-upper(q,n,tails)
                hi=upper(p,n,tails)-lower(q,n,tails)
                u=upper(x,n,tails);v=upper(y,n,tails);risk=max(u,v)<=margin
                row=rep['pairs'][a+'-'+b]
                check(row,n=n,gain=p,loss=q,net=(p-q)/n,low=lo,high=hi,addedContacts=x,addedMissing=y,
                      contactUpper=u,missingUpper=v,passRisk=bool(risk),passes=bool(risk and lo>margin))
                check(table[nrows],group=group,primary=a,baseline=b,**{k:str(val) for k,val in row.items()})
                nrows+=1
    assert total==93184 and extra==14336 and absolute==24576 and nrows*6==tails
    result=dict(freeze=stamp,approach=approach,nominal=total,additionalSettings=extra,absolute=absolute,comparisons=nrows,
                tails=tails,totalDecisions=approach+total+extra+absolute,logPairs=8192)
    (LEVEL/'audit.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('PASS independent path, entry, support, paired limits, controls, summary, log and selection audit',result)
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Checks require assertions')
    score()
