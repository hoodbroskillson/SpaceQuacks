"""Read only the fixed replication, with an independent integer tail certificate.

Scale the mass of a binomial mode to 2^160. Walk both tails, rounding each
rational recurrence outward. The unnormalized total and partial sums also
sandwich the true masses. Normalize by opposite endpoints, using integers.
"""
import math,json,hashlib
from functools import lru_cache
from pathlib import Path
import numpy as np
from storm_audit import lower,upper
ROOT=Path(__file__).resolve().parents[1]
STORM=ROOT/'Evidence/Storm'
REF=STORM/'Cradle/Reflex'
DEST=REF/'Replication'
DEN=4320
D=10**8
def load(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

@lru_cache(None)
def sign(k,n,x,target):
    """Decide whether CDF(k, n, x/D) exceeds target/DEN."""
    if k<0:return -1
    if k>=n:return 1
    assert 0<=x<=D and 0<target<DEN
    if x==0:return 1
    if x==D:return -1
    m=(n+1)*x//D
    scale=1<<160
    total_lo=total_hi=scale
    part_lo=part_hi=scale if m<=k else 0
    for step in [-1,1]:
        lo=hi=scale
        end=-1 if step<0 else n+1
        for j in range(m+step,end,step):
            if step<0:
                a=(j+1)*(D-x);b=(n-j)*x
            else:
                a=(n-j+1)*x;b=j*(D-x)
            assert 0<a<=b
            lo=(lo*a)//b
            hi=(hi*a+b-1)//b
            total_lo+=lo;total_hi+=hi
            if j<=k:part_lo+=lo;part_hi+=hi
    if DEN*part_lo>target*total_hi:return 1
    if DEN*part_hi<target*total_lo:return -1
    raise ValueError('Increase precision before a claim')

def limits(k,n,upper_only=False):
    # Floating evaluation merely proposes a pair of adjacent rationals.
    high=math.ceil(D*upper(k,n,216))
    assert high==D if k==n else sign(k,n,high,1)<0<sign(k,n,high-1,1)
    if upper_only:return high
    low=math.floor(D*lower(k,n,216))
    assert low==0 if k==0 else sign(k-1,n,low,DEN-1)>0>sign(k-1,n,low+1,DEN-1)
    return low,high
def synthetic():
    for n in [1,3,6,11,24,57]:
        for x in [0,1,20000,7000000,50000000,96432100,D-1,D]:
            total=D**n
            for k in {0,n//4,n//2,n-1,n}:
                cdf=sum(math.comb(n,j)*x**j*(D-x)**(n-j) for j in range(k+1))
                for target in [1,DEN-1]:
                    v=cdf*DEN-target*total
                    assert sign(k,n,x,target)==(1 if v>0 else -1)

def main():
    synthetic()
    plan=load(ROOT/'research/replication-plan.json')
    assert plan['pilots']==['Level','Pulse','Reflex'] and plan['alphaDenominator']==DEN and plan['margin']==.005
    n=plan['starts']
    assert n==65536
    marker=load(DEST/'lock.json')
    assert marker['parent']==sha(REF/'freeze.json')
    for name,h in marker['files'].items():assert sha(ROOT/name)==h
    paper=load(DEST/'result.json')
    assert paper['lock']==sha(DEST/'lock.json') and paper['archive']==sha(DEST/'outcomes.npz')
    rules=load(REF/'choice.json')['selected']
    assert rules['source']=='Pulse'
    records={}
    with np.load(DEST/'outcomes.npz',allow_pickle=False) as archive:
        hashes=archive['hash']
        assert len(set(hashes.tolist()))==len(hashes)==1024
        starts=archive['starts']
        assert starts.shape==(n,4) and len(set(map(bytes,starts)))==n
        assert hashlib.sha256(starts.tobytes()).hexdigest()==load(STORM/'population-check.json')['replicationDraws']
        for wind in ('normal','reversal'):
            states=archive[wind]
            signal=archive[wind+'_reading']
            assert states.shape==(n,3) and signal.shape==(n,4)
            assert np.isin(states,[0,1,2,4,6]).all() and np.isfinite(signal).all()
            a,b,seen,use=signal.T
            accepted=(seen==1)&(a*a+b*b>=rules['weak']**2)&(abs(b)<=rules['cap'])
            np.testing.assert_array_equal(accepted,use)
            np.testing.assert_array_equal(states[:,2],np.where(accepted,states[:,1],states[:,0]))
            s=paper['groups'][wind]
            assert s['used']==int(accepted.sum())
            for j,k in enumerate(plan['pilots']):
                scores=[int(((states[:,j]&mask)>0).sum()) for mask in [1,2,4]]
                assert s['pilots'][k]==dict(n=n,held=scores[0],contacts=scores[1],missing=scores[2])
            records[wind]={}
            for j,k in enumerate(['Level','Pulse']):
                key='Reflex-'+k
                p=s['pairs'][key]
                a,b=states[:,2],states[:,j]
                gained=int(np.sum((a==1)&(b!=1)))
                lost=int(np.sum((a!=1)&(b==1)))
                extra,gone=[int(np.sum(((a&m)!=0)&((b&m)==0))) for m in [2,4]]
                assert [gained,lost,extra,gone]==[p[i] for i in ['gain','loss','addedContacts','addedMissing']]
                l1,h1=limits(gained,n);l2,h2=limits(lost,n)
                x=limits(extra,n,True);y=limits(gone,n,True)
                assert p['n']==n and p['net']==(gained-lost)/n
                assert l1-h2<=p['low']*D<=l1-h2+2 and h1-l2-2<=p['high']*D<=h1-l2
                assert x-1<=p['contactUpper']*D<=x and y-1<=p['missingUpper']*D<=y
                ok=max(x,y)*200<=D
                assert ok==p['passRisk']
                assert p['noninferior']==(ok and (l1-h2)*200>-D)
                assert p['passes']==(ok and (l1-h2)*200>D)
                records[wind][key]=dict(net=[l1-h2,h1-l2],risk=[x,y],counts=[gained,lost,extra,gone],
                                       limits=[l1,h1,l2,h2,x,y])
    assert paper['bothCriteria']==(paper['groups']['normal']['pairs']['Reflex-Level']['noninferior']
                                   and paper['groups']['reversal']['pairs']['Reflex-Level']['passes'])
    assert len(paper['mixtures'])==101
    first=None
    mixture=[]
    for i,q in enumerate(paper['mixtures']):
        assert q['flipPercent']==i
        def endpoints(w):
            v=records[w]['Reflex-Level']
            return v['net']+v['risk']
        low,high,x,y=[a*(100-i)+b*i for a,b in zip(endpoints('normal'),endpoints('reversal'))]
        ok=low*200>100*D and max(x,y)*200<=100*D
        assert q['passes']==ok
        assert low<=q['low']*100*D+1e-6<=low+200.0001
        assert high-200.0001<=q['high']*100*D-1e-6<=high
        for field,target in [('contactUpper',x),('missingUpper',y)]:assert target-100.0001<=q[field]*100*D<=target+.0001
        estimate=0
        for wind,weigh in [('normal',100-i),('reversal',i)]:
            gains,losses=records[wind]['Reflex-Level']['counts'][:2]
            estimate+=(gains-losses)*weigh
        assert abs(q['net']-estimate/(100*n))<1e-14
        mixture.append([i,low,high,x,y,int(ok)])
        if first is None and ok:first=i
    assert first==paper['first']
    result=dict(starts=n*2,simulations=n*6,source=sha(DEST/'result.json'),first=first,
        checks=24,probabilityDenominator=D,tailDenominator=DEN,groups=records,mixtureDenominator=D*100,mixtures=mixture,
        columns=['flipPercent','lowerNet','upperNet','interferenceUpper','missingUpper','passes'],
        calculation='Integer intervals enclose the binomial CDF from a mode using outward rounding of both tails. Adjacent 1e-8 endpoints bracket each interior limit.')
    path=DEST/'verification.json'
    if path.is_file():assert result==load(path)
    else:path.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('PASS all replication decisions, 24 endpoint brackets and 101 mixtures',first)
if __name__=='__main__':
    if not __debug__:raise ValueError('Checks require enabled assertions')
    main()
