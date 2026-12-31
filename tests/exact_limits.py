"""Certify paired weather intervals against rational one-sided binomial tails.
The published floats nominate brackets. All bracket comparisons use integers.
No assumptions about model adequacy are tested by this arithmetic.
"""
from functools import lru_cache
from math import gcd,ceil,floor
import sys
from pathlib import Path
import json
from storm_audit import lower,upper,OUT,digest
GUST='--gust' in sys.argv
REFLEX='--reflex' in sys.argv
if GUST and REFLEX:raise ValueError('Select one panel')
DIR=OUT/'Cradle'/('Reflex' if REFLEX else 'Gust' if GUST else 'Level')
D=100000000
TAILS=216 if REFLEX else 360 if GUST else 210
ALPHA_DEN=20*TAILS

@lru_cache(None)
def scaled_cdf(k,n,x):
    """Compare the exact CDF with alpha and with one minus alpha."""
    if k<0:return (-1,-1)
    if k>=n:return (1,1)
    assert 0<=x<=D
    if k>n//2:
        a,b=scaled_cdf(n-k-1,n,D-x)
        return -b,-a
    if x==0:return (1,1)
    if x==D:return (-1,-1)
    div=gcd(x,D)
    a=x//div;d=D//div;b=d-a
    term=b**n
    total=term
    for j in range(k):
        # term_j = C(n,j) a^j b^(n-j); integer recurrence with exact division.
        term,r=divmod(term*((n-j)*a),(j+1)*b)
        if r:raise ValueError('Binomial recursion was inexact')
        total+=term
    mass=d**n
    val=ALPHA_DEN*total
    def sign(w):return (w>0)-(w<0)
    return sign(val-mass),sign(val-(ALPHA_DEN-1)*mass)

@lru_cache(None)
def low(k,n):
    if k==0:return 0
    x=floor(lower(k,n,TAILS)*D)
    # Under x/D, a result at least as high as k has probability <= 1/ALPHA_DEN.
    assert scaled_cdf(k-1,n,x)[1]>=0 and scaled_cdf(k-1,n,x+1)[1]<0,(k,n,x)
    return x

@lru_cache(None)
def high(k,n):
    if k==n:return D
    x=ceil(upper(k,n,TAILS)*D)
    assert scaled_cdf(k,n,x)[0]<=0 and scaled_cdf(k,n,x-1)[0]>0,(k,n,x)
    return x

def run():
    rows=[]
    for group,q in json.loads((DIR/'result.json').read_text())['groups'].items():
        for pair,r in q['pairs'].items():
            p,l,c,m,n=[r[k] for k in ['gain','loss','addedContacts','addedMissing','n']]
            endpoints=[low(p,n),high(p,n),low(l,n),high(l,n),high(c,n),high(m,n)]
            a,b,lo,hi,u,v=endpoints
            start=a-hi;end=b-lo
            assert 0<=D*r['low']-start<=2 and 0<=end-D*r['high']<=2
            assert 0<=u-D*r['contactUpper']<=1 and 0<=v-D*r['missingUpper']<=1
            ok=max(u,v)*200<=D
            assert ok==r['passRisk'] and (ok and start*200>D)==r['passes']
            if GUST or REFLEX:assert r['noninferior']==(ok and start*200>-D)
            rows.append(dict(group=group,pair=pair,counts=[n,p,l,c,m],bounds=endpoints,net=[start,end],passes=r['passes']))
        print(group,len(rows),'comparisons checked',flush=True)
    assert len(rows)*6==TAILS
    obj=dict(source=digest(DIR/'result.json'),alphaDenominator=ALPHA_DEN,denominator=D,
       description='Outward integer endpoints for gain, loss, added interference, added missing. Each nontrivial marginal tail bracketed with exact integer arithmetic at adjacent numerators. Net subtracts opposing endpoints.',
       counts=['n','gain','loss','addedContacts','addedMissing'],bounds=['gainLo','gainHi','lossLo','lossHi','contactHi','missingHi'],
       checks=6*len(rows),distinctEvaluations=scaled_cdf.cache_info().misses,comparisons=rows)
    path=DIR/'exact.json'
    if path.exists():assert json.loads(path.read_text())==obj
    else:path.write_bytes((json.dumps(obj,indent=2)+'\n').encode())
    print('PASS',TAILS,'exact binomial tail checks',rows[0],flush=True)
if __name__=='__main__':
    if not __debug__:raise ValueError('Run with assertions')
    run()
