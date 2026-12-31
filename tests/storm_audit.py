"""Independent audit of scores and simultaneous limits. Does not import experiment code.
Rebuild confidence endpoints by solving binomial tail equations, not beta quantiles.
All checks run on complete trials, including misses and aborted approaches.
"""
import hashlib, math, json
from pathlib import Path
from collections import Counter
from functools import lru_cache
import numpy as np
from scipy.stats import binom
from scipy.optimize import brentq
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Evidence/Storm'
RAW=OUT/'Flights'
def read(name):return json.loads((OUT/(name+'.json')).read_text(encoding='utf-8-sig'))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(row,**values):
    for key,value in values.items():
        if isinstance(value,(float,np.floating)):
            if abs(value-row[key])>2e-10 or not math.isfinite(value+row[key]):raise AssertionError((key,value,row[key]))
        elif row[key]!=value:raise AssertionError((key,value,row[key]))
def integrity():
    sums={}
    for file,parent in [('precert',None),('freeze',None),('watch-freeze','freeze'),('Cradle/freeze','freeze'),('Cradle/Control/freeze','Cradle/freeze')]:
        obj=read(file)
        if parent:check(obj,parent=digest(OUT/(parent+'.json')))
        for path,v in obj.items():
            if path=='parent':continue
            if digest(ROOT/path)!=v:raise AssertionError('Source or checkpoint changed: '+path)
            sums[path]=v
    record=read('reproduction')
    for path,v in record['evidence'].items():
        if digest(OUT/path)!=v:raise AssertionError('Replay input changed '+path)
    assert record['all'] and record['predictorExact'] and len(record['stages'])==16
    assert sum(v['flights'] for v in record['stages'].values())==record['flights']==2724096
    assert len(record['evidence'])==len(list(RAW.glob('*.npz')))==14
    return len(sums)
@lru_cache(None)
def upper(k,n,tails):
    if n==0 or k==n:return 1.
    alpha=.05/tails
    # P_p[X <= k] strictly decreases in p on the open interval.
    value=brentq(lambda p:binom.cdf(k,n,p)-alpha,0.,1.,xtol=1e-15,rtol=1e-15)
    assert abs(binom.cdf(k,n,value)-alpha)<1.e-11
    return value
def lower(k,n,tails):return 1-upper(n-k,n,tails)
def integer(k,n,tails,up=True):
    x=(upper if up else lower)(k,n,tails)*1.e6
    return math.ceil(x) if up else math.floor(x)
def gate():
    calibration=np.load(OUT/'calibration.npy')
    certificate=np.load(OUT/'certification.npy')
    assert calibration.shape==(8192,7) and certificate.shape==(24576,11)
    assert set(calibration[:,0]).isdisjoint(certificate[:,0])
    expected=read('gate');mask=0;radii={}
    for group in (1,2,3):
        x=calibration[calibration[:,3]==group,4]
        y=certificate[certificate[:,3]==group]
        rank=((len(x)+1)*39+39)//40
        radius=math.ceil(sorted(x)[rank-1]*1000) if len(x)>=256 and rank<=len(x) else None
        radii[group]=radius
        inside=y[:,4]*1000<=(radius if radius!=None else -1)
        local,test,strike,abort=y[:,7:].T
        n=len(y);ni=int(inside.sum());no=n-ni
        r=int((inside&(test>local)).sum());s=int((inside&(test<local)).sum());o=int((~inside&(test<local)).sum())
        g=integer(r,ni,18,False)-integer(s,ni,18)
        c=integer(o,no,18);a=integer(no,n,18)
        su=integer(int(strike.sum()),n,18);ab=integer(int(abort.sum()),n,18)
        raw=(1000000-a)*g-a*c
        passed=(radius is not None and radius<=4500 and n>=1024 and a<=50000 and max(su,ab)<=5000 and g>0 and raw>5000*1000000)
        check(expected['groups'][str(group)],calibration_n=len(x),rank=rank,radius_milli=radius,n=n,inside=ni,outside=no,
              in_rescue=r,in_spoil=s,out_spoil=o,strikes=int(strike.sum()),aborts=int(abort.sum()),g=g,c=c,
              alpha=a,strike_upper=su,abort_upper=ab,gain_lower_ppm=raw//1000000,accept=passed)
        if passed:mask+=1<<(group-1)
    assert mask==expected['mask']==1
    return radii
def decision(l,u,st,ab):
    if l>.005 and max(st,ab)<=.005:return 'benefit'
    if u<-.005:return 'harm'
    if l>=-.005 and u<=.005:return 'equivalent'
    return 'unresolved'
def compare(row,a,b,family,rail=False):
    n=len(a)
    assert n==len(b)
    k=int((a[:,0]>b[:,0]).sum());l=int((a[:,0]<b[:,0]).sum())
    assert k-l==a[:,0].sum()-b[:,0].sum()
    if rail:
        extra=int((a[:,21]>b[:,21]).sum());missing=int((a[:,1]<b[:,1]).sum())
    else:
        extra=int((a[:,16]>b[:,16]).sum());missing=int((a[:,17]>b[:,17]).sum())
    tails=6*family
    L=lower(k,n,tails)-upper(l,n,tails);H=upper(k,n,tails)-lower(l,n,tails)
    U=upper(extra,n,tails);V=upper(missing,n,tails)
    check(row,n=n,net=(k-l)/n,low=L,high=H)
    if rail:
        check(row,gain=k,loss=l,addedContacts=extra,addedNonArrivals=missing,contactUpper=U,missingUpper=V,passesExtraLimits=max(U,V)<=.005)
        if 'passes' in row:check(row,passes=L>.005 and max(U,V)<=.005)
        if 'advantage' in row:check(row,advantage=L>.005)
        return
    both=int(np.sum((a[:,0]==1)&(b[:,0]==1)))
    check(row,rescue=k,spoil=l,arm=k+both,base=l+both,both=both,neither=n-both-k-l,strikes=extra,aborts=missing,
        strikeUB=U,abortUB=V,fitRescued=int((a[:,31]>b[:,31]).sum()),fitSpoiled=int((a[:,31]<b[:,31]).sum()),
        decision=decision(L,H,U,V),riskPass=max(U,V)<=.005)
def summarize(x,names,ref,family):
    assert x.shape[1:]==(len(names),38) and np.isfinite(x).all()
    pilots={name:x[:,i] for i,name in enumerate(names)}
    for name,a in pilots.items():
        p=ref['arms'][name]
        check(p,n=len(a),catch=int(a[:,0].sum()),miss=int(len(a)-a[:,0].sum()),abort=int(a[:,17].sum()),strike=int(a[:,16].sum()),
              neverCrossed=int((a[:,32]<0).sum()),fitOK=int(a[:,31].sum()),enabled=int(a[:,21].sum()))
        for i,tag in [(3,'pin'),(4,'drift'),(5,'descent'),(6,'degrees'),(9,'socket_error'),(12,'fuel'),(13,'twitch'),(14,'spin'),
                      (15,'tiltMargin'),(18,'saturated'),(25,'peakUtil'),(27,'fitError'),(28,'fitSpeed'),(29,'fitDown'),(30,'split'),(34,'utilization')]:
            col=a[:,i] if i not in (27,28,29,30) else a[a[:,32]>=0,i]
            if i==5:col=abs(col)
            order=np.sort(col)*1.
            if i!=15:order=order[::-1]
            check(p[tag],mean=float(col.mean()),median=float(np.median(col)),tail5=order[:math.ceil(.05*len(order))].mean(),worst=order[0])
    for name,v in ref['contrasts'].items():
        a,b=name.split('-')
        compare(v,pilots[a],pilots[b],family)
    return len(ref['contrasts'])
def arrivals(radii):
    raw=read('results')
    counts=Counter();ids=set()
    for key in ('hard','ordinary'):
        with np.load(RAW/(key+'.npz')) as f:
            x=f['stats'];names=f['arms'].tolist();n=len(x)
            assert n==len(set(f['digest']))==12288 and not ids.intersection(f['digest'])
            ids.update(f['digest'])
            counts['arrival']+=summarize(x,names,raw[key],36)
            np.testing.assert_array_equal(x[:,1],x[:,2])
            off=x[:,6,21]==0
            np.testing.assert_array_equal(x[off,6],x[off,1])
            np.testing.assert_array_equal(~off,f['group']==1)
            for i,row in enumerate(raw[key]['coverage']):
                ok=f['group']==i
                radius=radii.get(i)
                inside=int((1000*f['error'][ok]<=radius).sum()) if radius else None
                check(row,n=int(ok.sum()),group=i,covered=inside,enabled=int((ok&~off).sum()),local=int(x[ok,1,0].sum()),
                       forecast=int(x[ok,3,0].sum()),gated=int(x[ok,6,0].sum()))
    for name,v in raw['balanced'].items():
        a,b=[raw[key]['contrasts'][name] for key in ('hard','ordinary')]
        for k in ('arm','base','rescue','spoil','both','neither','n','fitRescued','fitSpoiled','strikes','aborts'):check(v,**{k:a[k]+b[k]})
        for k in ('net','low','high','strikeUB','abortUB'):check(v,**{k:(a[k]+b[k])*.5})
        check(v,decision=decision(v['low'],v['high'],v['strikeUB'],v['abortUB']))
        counts['balanced']+=1
    for name in ('monitor','fluid','replication','jitter','shift','resolution'):
        ref=read(name)
        with np.load(RAW/(name+'.npz')) as f:
            data=f['stats'];names=f['arms'].tolist()
            if name=='monitor':
                for i,status in enumerate(['normal','inverted']):
                    counts['monitor']+=summarize(data[:,i],names,ref[status],14)
            else:
                counts['challenges']+=summarize(data,names,ref,9 if name=='replication' else 4)
                if 'reference' in f:
                    old=f['reference']
                    for k,v in ref['reference'].items():
                        j=names.index(k)
                        check(v,changed=int(np.sum(data[:,j,0]!=old[:,j,0])),caught=int(old[:,j,0].sum()))
    return counts,ids

def timing():
    records=read('timing')['cells']
    grid={(v['phase'],v['level'],v['requested'],v['error']):v for v in records}
    assert len(records)==len(grid)==252
    counts=Counter()
    for phase,onset in enumerate((1200,2300,3000)):
        for strength in (0,1):
            with np.load(RAW/f'grid-{phase}-{strength}.npz') as f:
                m=f['stats']
                assert m.shape==(4096,43,38) and np.isfinite(m).all()
                assert np.max(abs(f['onset']-onset))<=120
                assert len(set(map(tuple,f['cells'])))==42
                for j,(lead,error) in enumerate(f['cells']):
                    key=(phase,strength,int(lead),int(error))
                    row=grid[key]
                    a=m[:,j+1];b=m[:,0]
                    check(row,onset=onset,usable=int(lead//20)*20,noEffect=int((a[:,23]<0).sum()))
                    compare(row,a,b,len(grid));counts[row['decision']]+=1
    assert counts==dict(benefit=92,harm=25,equivalent=22,unresolved=113)
    return counts
def contacts(ids):
    count=Counter();meta=Counter()
    for study,conditions in [('Cradle',['ordinary','hard']),('Cradle/Control',['hard'])]:
        data=read(study+'/result')
        assert data['freeze']==digest(OUT/(study+'/freeze.json'))
        for pop in conditions:
            rail=study=='Cradle'
            with np.load(OUT/study/(pop+'.npz')) as f:
                pilots=list(f['arms'])
                game=f['game'];x=f['contact']
                n=len(x)
                assert len(set(f['digest']))==n and not ids.intersection(f['digest'])
                ids.update(f['digest'])
                assert np.isfinite(game).all() and np.isfinite(x).all() and not x[...,25].any()
                assert np.array_equal(game[:,0,0],game[:,1,0])
                assert np.array_equal(x[:,0,0],x[:,1,0])
                assert n==(2048 if rail else 8192)
                if rail:assert x.shape==(n,2,7,5,26)
                else:assert x.shape==(n,2,6,26)
                # Independent scalar thresholds reconstructed directly from the plans.
                both=(x[...,11]>=0)&(x[...,12]>=0)&(x[...,11]<=.75)&(x[...,12]<=.75)&(abs(x[...,11]-x[...,12])<=.5)&(x[...,10]==1)
                entry=(x[...,1]==1)&np.all(x[...,4:10]<[1.3,1.8,3.2,.42,.07,.13],axis=-1)
                dwell=(x[...,16]>=.5)&(x[...,15]>.05)
                support=both&dwell&np.all(x[...,13:15]<=4,axis=-1)&np.all(x[...,17:21]<=[1.1,.1,1.6,1.85],axis=-1)&(x[...,21]==0)&(x[...,24]==0)
                for index,v in [(3,entry),(22,both),(23,support),(0,entry&support)]:np.testing.assert_array_equal(v,x[...,index])
                meta[study+' records']+=int(np.prod(x.shape[:-1]))
                meta[study+' integrated']+=int(x[...,10].sum())
            for j,mode in enumerate(('normal','reversed')):
                panel=data['populations'][pop][mode] if rail else data['panels'][mode]
                c=x[:,j,:,0,:] if rail else x[:,j]
                b=game[:,j]
                for i,name in enumerate(pilots):
                    r=panel['pilots'][name]
                    v=c[:,i];u=b[:,i]
                    check(r,n=n,held=int(v[:,0].sum()),collision=int(v[:,21].sum()))
                    if rail:
                        check(r,game=int(u[:,0].sum()),entry=int(v[:,3].sum()),noArrival=int(n-v[:,1].sum()),gameOnly=int((u[:,0]>v[:,0]).sum()),
                           benchOnly=int((v[:,0]>u[:,0]).sum()),simulated=int(v[:,10].sum()),lostAfterEntry=int(v[:,3].sum()-v[:,0].sum()),
                           bothRails=int(v[:,22].sum()),retained=int(v[:,23].sum()))
                        for rank,profile in enumerate(data['modes'][1:],1):
                            q=x[:,j,i,rank]
                            check(r['sensitivity'][profile],held=int(q[:,0].sum()),changed=int((q[:,0]!=v[:,0]).sum()),collision=int(q[:,21].sum()))
                    else:check(r,entered=int(v[:,3].sum()),enabled=int(u[:,21].sum()),failedApproach=int(n-v[:,1].sum()))
                family=len(panel['pairs'])*len(conditions)*2
                for name,row in panel['pairs'].items():
                    f,a=[pilots.index(s) for s in name.split('-')]
                    compare(row,c[:,f],c[:,a],family,True)
                    count[study]+=1
                    if rail:
                        # adverse unmatched flips bound the exact overstatement
                        d1=int((b[:,f,0]>c[:,f,0]).sum());d2=int((b[:,a,0]<c[:,a,0]).sum())
                        helpful=int((b[:,f,0]<c[:,f,0]).sum()+(b[:,a,0]>c[:,a,0]).sum())
                        delta=float((b[:,f,0]-b[:,a,0]).mean())
                        check(row,adverseF=d1,adverseA=d2,advantageousChanges=helpful,gameAdvantage=delta,
                            overstatement=(d1+d2-helpful)/n,finiteCap=(d1+d2)/n,populationCap=upper(d1,n,2*family)+upper(d2,n,2*family))
                        assert abs(delta-row['net']-row['overstatement'])<1e-12 and row['overstatement']<=row['finiteCap']
    return count,meta
def main():
    if not __debug__:raise RuntimeError('Do not disable assertions')
    total=integrity()
    radii=gate()
    metrics,ids=arrivals(radii)
    grid=timing()
    rail,meta=contacts(ids)
    counts={**metrics,**rail,'timing':sum(grid.values())}
    assert counts==dict(arrival=36,balanced=18,monitor=14,challenges=25,timing=252,**{'Cradle':32,'Cradle/Control':14})
    result=dict(frozenInputs=total,comparisons=counts,totalComparisons=sum(counts.values()),gridDecisions=grid,
        distinctWeatherDigests=len(ids),exactGateRadiiMilli=radii,clopperPearsonRoots=upper.cache_info().currsize,
        contactRecords=meta,verification='Independent counts, binomial CDF root finding and adverse transfer identity')
    print(result,flush=True)
    (OUT/'independent-audit.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
