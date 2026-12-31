"""Paired summaries for separate predeclared families of complete approaches."""
from engine import *
from bounds import P,interval,classify
import math

def describe(m):
    valid=m[:,COL['cross']]>=0
    out={'n':len(m),'catch':int(m[:,0].sum()),'miss':int(len(m)-m[:,0].sum()),
         'neverCrossed':int((~valid).sum())}
    for name in ('strike','abort','fitOK','enabled'):
        out[name]=int(m[:,COL[name]].sum())
    out['failures']={label:int(sel.sum()) for label,sel in [
        ('tilt',m[:,6]>=.07*57.29578),('pin',m[:,3]>=1.3),('drift',m[:,4]>=1.8),
        ('descent',abs(m[:,5])>=3.2),('spin',m[:,14]>=.13)]}
    for name in ('miss','drift','descent','degrees','spin','tiltMargin','fitError','fitSpeed',
         'fitDown','split','fuel','twitch','saturated','peakUtil','utilization','seconds','socket_error'):
        x=m[:,COL[name]]
        if name in ('fitError','fitSpeed','fitDown','split'):x=x[valid]
        if name=='descent':x=abs(x)
        ordered=np.sort(x)
        if name=='tiltMargin':ordered=ordered[::-1]
        out[name if name!='miss' else 'pin']=(dict(mean=float(x.mean()),median=float(np.median(x)),
             tail5=float(ordered[-math.ceil(.05*len(x)):].mean()),worst=float(ordered[-1])) if len(x) else None)
    out['saturationFraction']=float(m[:,COL['saturated']].sum()/max(1,m[:,COL['span']].sum()))
    return out

def paired(arm,base,family):
    n=len(base)
    f=arm[:,0];a=base[:,0]
    rescue=int(np.sum(f>a));spoil=int(np.sum(f<a))
    both=int(np.sum((f==1)&(a==1)));neither=int(np.sum((f==0)&(a==0)))
    if both+neither+rescue+spoil!=n or int(f.sum()-a.sum())!=rescue-spoil: raise ValueError('Invalid pair table')
    more=lambda k:int((arm[:,COL[k]]>base[:,COL[k]]).sum())
    st=more('strike');ab=more('abort')
    lower,upper,strike,abort=interval(rescue,spoil,n,st,ab,family)
    return dict(n=n,arm=int(f.sum()),base=int(a.sum()),rescue=rescue,spoil=spoil,both=both,neither=neither,
       net=(rescue-spoil)/n,low=lower,high=upper,strikes=st,aborts=ab,strikeUB=strike,abortUB=abort,
       fitRescued=more('fitOK'),fitSpoiled=int((arm[:,COL['fitOK']]<base[:,COL['fitOK']]).sum()),
       decision=classify(lower,upper,strike,abort),riskPass=strike<=P['test']['strike_limit'] and abort<=P['test']['abort_limit'])

def combine(x,y):
    if x['n']!=y['n']:raise ValueError('This estimate is for the balanced panel')
    t={k:x[k]+y[k] for k in ('n','arm','base','rescue','spoil','both','neither','strikes','aborts','fitRescued','fitSpoiled')}
    for k in ('net','low','high','strikeUB','abortUB'):t[k]=(x[k]+y[k])/2
    t['decision']=classify(t['low'],t['high'],t['strikeUB'],t['abortUB'])
    t['riskPass']=bool(x['riskPass'] and y['riskPass'])
    return t

def cols(rows):
    return {key:np.concatenate([a[key] for a in rows]) for key in rows[0]}

def dump_csv(path,rows):
    with open(path,'w',encoding='utf8',newline='') as f:
        stream=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        stream.writeheader()
        stream.writerows(rows)
