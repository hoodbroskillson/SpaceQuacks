"""Prospective two-rail game study. No reuse of the original test cases."""
from cradle_train import *
from calibrate import digest
from bounds import hi,lo
from collections import Counter
SETTINGS=json.loads((HERE/'cradle-plan.json').read_text(encoding='utf-8-sig'))
POP=SETTINGS['population']

def make_rules():
    model,p,g=get_inputs()
    policies=dict(A=spec(1,p),C=spec(2,p),F=spec(3,p,mask=g['mask']),Watch=armed(p,g['mask']))
    for name,tag in [('RigLocal','Local'),('RigForecast','Forecast'),('RigCheck','Crosscheck')]:
        src=json.loads((CAPTURE/(tag+'.json')).read_text())
        policies[name]=rule(tag,src['weights'])
    assert list(policies)==SETTINGS['pilots']
    for tag in ('RigCheck','RigForecast'):
        np.testing.assert_array_equal(policies['RigLocal'][4:16],policies[tag][4:16])
    return policies

def seal(create=False):
    frozen=verify_freeze()
    extra=['research/'+item for item in ('cradle.xml','cradle_build.py','cradle.hpp','cradle_engine.py',
              'cradle_train.py','cradle_panel.py','cradle-plan.json','monitor.hpp','watch_build.py','watch.py')]
    extra+=['Evidence/Storm/Cradle/'+tag+'.json' for tag,_ in SEARCHES]
    pinned=dict(parent=frozen,**files(extra))
    f=CAPTURE/'freeze.json'
    if create and not f.exists():write_json(f,pinned)
    if pinned!=json.loads(f.read_text()):raise ValueError('Changed contact protocol')
    return digest(f)
def test(key,repeat=False):
    tag=CAPTURE/(key+'.npz')
    if tag.exists() and not repeat:return
    model,p,g=get_inputs()
    order=make_rules()
    n=POP['n'];count=POP['blocks']
    outcomes=[];details=[];locations=[];digests=[]
    t0=time.perf_counter()
    for k in range(count):
        w,z=histories(POP[key]+k,n,int(key=='hard'),model)
        digests.append(scenario_hash(w))
        deck=[];data=[];points=[]
        for s in range(2):
            if s:w.streams[:,:,:,4:]*=-1
            game,x,hand,_=batch(w,list(order.values()),len(MODES))
            if k in (0,1):
                np.testing.assert_array_equal(game[:,:4],run(w,list(order.values())[:4]))
            if s:
                for j in (0,4):
                    for a,b in ((game,deck[0]),(x,data[0]),(hand,points[0])):np.testing.assert_array_equal(a[:,j],b[:,j])
            for j,i in ((2,0),(3,0),(6,4)):
                off=game[:,j,COL['enabled']]==0
                for arr in (game,x,hand):np.testing.assert_array_equal(arr[off,j],arr[off,i])
            np.testing.assert_array_equal(x[:,:,:,1:11],np.repeat(x[:,:,:1,1:11],len(MODES),axis=2))
            if game[:,:,COL['strike']].sum():raise RuntimeError('Inspect pre-handoff tower contact')
            assert not x[...,KIND['warning']].any()
            deck.append(game);data.append(x);points.append(hand)
        outcomes.append(np.stack(deck,axis=1));details.append(np.stack(data,axis=1));locations.append(np.stack(points,axis=1))
        if (k+1)%4==0:print('Bench',key,k+1,'/',count,'elapsed',round(time.perf_counter()-t0,1),'s',flush=True)
    assembled=dict(game=np.vstack(outcomes),contact=np.vstack(details),hand=np.vstack(locations),
            digest=np.concatenate(digests),arms=np.asarray(list(order)),modes=np.array(MODES),fields=np.array(DETAILS),
            polarity=np.array(POP['polarity']))
    if repeat:
        with np.load(tag) as f:
            for name,v in assembled.items():np.testing.assert_array_equal(f[name],v)
    else:save(tag,**assembled)

def pair(x,y,a,b):
    # Exact marginal intervals for gains/losses and added safety failures.
    n=len(x)
    gain=int((x[:,0]>y[:,0]).sum());loss=int((x[:,0]<y[:,0]).sum())
    extra=int((x[:,21]>y[:,21]).sum());missing=int((x[:,1]<y[:,1]).sum())
    scopes=len(SETTINGS['comparisons'])*4
    d=SETTINGS['alpha']/(6*scopes)
    l=lo(gain,n,d)-hi(loss,n,d);u=hi(gain,n,d)-lo(loss,n,d)
    ex=hi(extra,n,d);ab=hi(missing,n,d)
    # Fixed-pair transfer diagnostic. A separate two-tail family estimates
    # an adverse-change cap; it is not a real-world error budget.
    adverse1=int((a[:,0]>x[:,0]).sum())
    adverse0=int((b[:,0]<y[:,0]).sum())
    improvements=int((a[:,0]<x[:,0]).sum()+(b[:,0]>y[:,0]).sum())
    original=int(a[:,0].sum()-b[:,0].sum())
    overstate=original-gain+loss
    assert overstate==adverse1+adverse0-improvements
    q=SETTINGS['alpha']/(2*scopes)
    return dict(n=n,gain=gain,loss=loss,net=(gain-loss)/n,low=l,high=u,addedContacts=extra,addedNonArrivals=missing,
        contactUpper=ex,missingUpper=ab,advantage=l>.005,passesExtraLimits=bool(ex<=.005 and ab<=.005),
        gameAdvantage=original/n,overstatement=overstate/n,adverseF=adverse1,adverseA=adverse0,
        advantageousChanges=improvements,finiteCap=(adverse1+adverse0)/n,populationCap=hi(adverse1,n,q)+hi(adverse0,n,q))
def summary():
    result=dict(freeze=seal(),modes=list(MODES),fields=DETAILS,populations={})
    flat=[];identities=set()
    for k in ('ordinary','hard'):
        with np.load(CAPTURE/(k+'.npz')) as a:
            game,contact=a['game'],a['contact']
            ids=set(a['digest']);names=list(a['arms'])
            assert names==SETTINGS['pilots'] and len(ids)==POP['blocks']*POP['n'] and not identities.intersection(ids)
            identities.update(ids)
        result['populations'][k]={}
        for f,label in enumerate(POP['polarity']):
            src=game[:,f];allm=contact[:,f]
            panel=dict(pilots={},pairs={})
            for j,name in enumerate(names):
                arr=allm[:,j];x=arr[:,0];g=src[:,j];ran=x[:,10]>0;valid=x[:,1]>0
                hit=x[:,0];passed=x[:,3]>0
                hold=hit.sum()
                rule=lambda i:int((hit!=arr[:,i,0]).sum())
                samples=np.maximum(x[ran,13],x[ran,14])
                resultrow=dict(n=len(hit),game=int(g[:,0].sum()),held=int(hold),entry=int(passed.sum()),lostAfterEntry=int(passed.sum()-hold),
                    retained=int(x[:,23].sum()),bothRails=int(x[:,22].sum()),collision=int(x[:,21].sum()),warnings=int(x[:,25].sum()),
                    noArrival=int((~valid).sum()),outside=int((valid&~ran).sum()),simulated=int(ran.sum()),
                    aborted=int(g[:,COL['abort']].sum()),strikes=int(g[:,COL['strike']].sum()),
                    gameOnly=int((g[:,0]>hit).sum()),benchOnly=int((g[:,0]<hit).sum()),
                    finalSupportFailures=int((ran&(x[:,16]<.5)).sum()),overload=int((samples>4).sum()),
                    peakMedian=float(np.median(samples)),peakWorst5=float(np.sort(samples)[-int(np.ceil(len(samples)*.05)):].mean()),
                    sensitivity={mode:dict(held=int(arr[:,i,0].sum()),changed=rule(i),collision=int(arr[:,i,21].sum())) for i,mode in enumerate(MODES[1:],1)})
                panel['pilots'][str(name)]=resultrow
            for main,base in SETTINGS['comparisons']:
                j=names.index(main);i=names.index(base)
                v=pair(allm[:,j,0],allm[:,i,0],src[:,j],src[:,i])
                panel['pairs'][main+'-'+base]=v
                flat.append(dict(panel=k,sensors=label,main=main,base=base,**v))
            result['populations'][k][label]=panel
            print(k,label,{a:b['held'] for a,b in panel['pilots'].items()},flush=True)
    write_json(CAPTURE/'result.json',result)
    dump_csv(CAPTURE/'contrasts.csv',flat)
if __name__=='__main__':
    print('Contact study',seal('--freeze' in sys.argv),flush=True)
    for key in ('ordinary','hard'):test(key,'--repeat' in sys.argv)
    summary()
