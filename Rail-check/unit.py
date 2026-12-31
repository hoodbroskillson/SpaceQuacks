"""Small fixtures and explicit enumeration, independent of the score tables."""
import itertools,sys,math,json
import numpy as np
from replay import D,HERE,encoded,sha
from audit import metrics,counts
def binary():
    # 4^5 ordered patterns per pair, including both successes and both misses.
    choices=list(itertools.product(range(4),repeat=5))
    bits=np.array([[[x>>1 for x in v],[x&1 for x in v]] for v in choices],dtype=np.int16)
    q,rows,small,sep=counts(bits)
    g=l=u=w=0
    for ix,pattern in enumerate(choices):
        a=[v>>1 for v in pattern]
        b=[v&1 for v in pattern]
        best=min(y-x for x,y in zip(a,b))
        lower=min(y-x for x in a for y in b)
        g+=int(all(y>x for x,y in zip(a,b)))
        l+=int(any(x>y for x,y in zip(a,b)))
        u+=int(b[0] and any(y==0 for y in b))
        w+=int(not a[0] and any(x==1 for x in a))
        assert best==small[ix] and lower==sep[ix]
        assert lower==(b[0]-a[0])-int(b[0] and not all(b))-int(not a[0] and any(a))
    assert (g,l,u,w)==(q['stableGains'],q['possibleLosses'],q['pilotExposed'],q['baselineExposed'])
    assert all(r['pilot']==r['baseline']==512 and r['gain']==r['loss']==256 for r in rows)
    return len(choices)
def risks():
    # Every one-mode code combination, including missing and collision together.
    codes=(0,1,2,4,6)
    pairs=list(itertools.product(codes,codes))
    count=0
    for i in range(5):
        for j in range(5):
            arr=np.zeros((len(pairs),2,5),dtype=np.uint8)
            for k,(a,b) in enumerate(pairs):
                arr[k,0,i]=a
                arr[k,1,j]=b
            q,*_=counts(arr)
            want=lambda mask:sum(bool(b&mask) and (i!=j or not a&mask) for a,b in pairs)
            assert q['additionalContacts']==want(2)
            assert q['additionalMissing']==want(4)
            count+=len(pairs)
    return count
def cases():
    # Exact boundaries. Test entry strictness, support inclusivity and look for
    # disagreement between independent reconstruction and the saved verdicts.
    z=np.zeros((1,2,5,26))
    v=z[0]
    v[..., [0,1,3,10,22,23]]=1
    v[...,2]=1
    v[...,11]=.25;v[...,12]=.75
    v[...,13:15]=4;v[...,15]=.051;v[...,16]=.5
    v[...,17:21]=[1.1,.1,1.6,1.85]
    empty=np.zeros((1,2),dtype=bool);blocked=np.zeros((1,2),dtype=int)
    assert np.all(metrics(z,blocked,empty)[0]==1)
    probes=0
    for idx,threshold in enumerate((1.3,1.8,3.2,.42,.07,.13),4):
        a=z.copy()
        a[...,idx]=np.nextafter(threshold,0.)
        assert np.all(metrics(a,blocked,empty)[0]==1)
        a[...,idx]=threshold;a[...,[0,3]]=0
        assert np.all(metrics(a,blocked,empty)[0]==0)
        probes+=2
    for idx,t in [(13,4.),(14,4.),(17,1.1),(18,.1),(19,1.6),(20,1.85)]:
        a=z.copy();a[...,idx]=np.nextafter(t,np.inf)
        a[...,[0,23]]=0
        assert np.all(metrics(a,blocked,empty)[0]==0)
        probes+=1
    for idx,t in [(16,.5-1/1600),(11,.25-1/1600),(12,.75+1/1600)]:
        a=z.copy();a[...,idx]=t;a[...,[0,23]]=0
        if idx!=16:a[...,22]=0
        assert np.all(metrics(a,blocked,empty)[0]==0)
        probes+=1
    for hit in (1,2):
        assert np.all(metrics(z,blocked+hit,empty)[0]==2)
        probes+=1
    assert np.all(metrics(np.zeros_like(z),blocked+3,~empty)[0]==4)
    a=z.copy();a[...,21]=1.;a[...,[0,23]]=0
    assert np.all(metrics(a,blocked,empty)[0]==2)
    probes+=2
    rejected=0
    for i,t in ((0,0.),(1,0.),(3,0.),(8,np.nan),(12,.99),(16,.499),(21,1.),(22,0.),(23,0.),(24,1.),(25,1.)):
        a=z.copy();a[0,1,0,i]=t
        try:metrics(a,blocked,empty)
        except AssertionError:rejected+=1
        else:raise ValueError('Undetected change at '+str(i))
    return probes,rejected
def run():
    n=binary();r=risks();e,k=cases()
    report=dict(patterns=n,contactPatterns=r,thresholdTests=e,alteredSamples=k,source=sha(HERE/'audit.py'),test=sha(HERE/'unit.py'))
    assert [n,r,e,k]==[1024,625,25,11]
    print('PASS',report)
    (HERE/'unit.json').write_bytes(encoded(report))
if __name__=='__main__':
    if not __debug__:raise ValueError('Assertions required')
    run()
