"""All uncertainty is per complete arrival. No time step is an independent draw."""
import numpy as np
from scipy.stats import beta
import json
from pathlib import Path
P=json.loads((Path(__file__).parent/'protocol.json').read_text())
G=P['gate']
M=P['test']
S=G['scale']

def hi(k,n,delta):
    if n<0 or not 0<=k<=n or not 0<delta<1:raise ValueError('Invalid binomial count')
    return 1. if n==k else float(beta.isf(delta,k+1,n-k))

def lo(k,n,delta):
    if n<0 or not 0<=k<=n or not 0<delta<1:raise ValueError('Invalid binomial count')
    return 0. if k==0 else float(beta.ppf(delta,k,n-k+1))

def outward(x,up):
    if not 0<=x<=1:raise ValueError('Bad probability')
    if x in (0.,1.):return int(x*S)
    return int(np.ceil(x*S) if up else np.floor(x*S))

def interval(rescue,spoil,ns,addedStrike,addedAbort,family):
    # Simultaneous exact marginal intervals. The union bound holds even
    # across reused scenarios, arms, dependent counts and timing cells.
    d=M['confidence_loss']/(6*family)
    return (lo(rescue,ns,d)-hi(spoil,ns,d),hi(rescue,ns,d)-lo(spoil,ns,d),
            hi(addedStrike,ns,d),hi(addedAbort,ns,d))

def classify(lower,upper,strike,abort):
    ok=strike<=M['strike_limit'] and abort<=M['abort_limit']
    m=M['margin']
    if lower>m and ok:return 'benefit'
    if upper< -m:return 'harm'
    if lower>=-m and upper<=m:return 'equivalent'
    return 'unresolved'

def rank(n):
    return ((n+1)*G['rank_numerator']+G['rank_denominator']-1)//G['rank_denominator']

def band(error):
    n=len(error);r=rank(n)
    return int(np.ceil(1000*np.sort(error)[r-1])) if r<=n and n>=G['minimum_calibration'] else None

def certificate(calibration_n,radius,inside,base,preview,strike,abort):
    n=len(base);ni=int(inside.sum());no=n-ni
    gain=preview-base
    r=int((gain[inside]>0).sum());b=int((gain[inside]<0).sum());o=int((gain[~inside]<0).sum())
    st=int(strike.sum());ab=int(abort.sum())
    d=G['confidence_loss']/G['tails']
    lower=lambda k,n:outward(lo(k,n,d),False)
    upper=lambda k,n:outward(hi(k,n,d),True)
    g=lower(r,ni)-upper(b,ni)
    c=upper(o,no)
    alpha=upper(no,n)
    su=upper(st,n); au=upper(ab,n)
    floor=(S-alpha)*g-alpha*c-S*G['penalty']
    accept=(radius is not None and radius<=G['error_ceiling_milli']
        and calibration_n>=G['minimum_calibration'] and n>=G['minimum_certification']
        and alpha<=G['alpha_max'] and su<=G['conditional_strike_cap']
        and au<=G['conditional_abort_cap'] and g>0 and floor>S*G['margin'])
    return dict(calibration_n=calibration_n,rank=rank(calibration_n),radius_milli=radius,n=n,
        inside=ni,outside=no,in_rescue=r,in_spoil=b,out_spoil=o,strikes=st,aborts=ab,
        g=g,c=c,alpha=alpha,strike_upper=su,abort_upper=au,
        gain_lower_ppm=floor//S,accept=bool(accept))
