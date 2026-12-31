"""Select named, reproducible flight examples. The rates use ALL pairs."""
from watch import *
from diagnostic import signal
from fluid import fluid_panel
from scipy.ndimage import gaussian_filter

SHOW=[
 ('monitor',7758,'Reversed sensor','The cross-check stops a bad warning.','F','Watch',True),
 ('hard',5285,'Rescued catch','Both pilots fly through the same gust.','A','F',False),
 ('hard',7225,'Spoiled catch','Pilot F trusts a warning and loses an otherwise good catch.','A','F',False),
 ('hard',11484,'Gate closed','The slower sensor fails the error limit.','C','F',False),
 ('hard',11928,'Missed opportunity','A correct warning the gate declined.','C','F',False),
 ('hard',7291,'Spin recovery','Watch the difference in rotation at the arms.','A','F',False),
 ('hard',3397,'Moving too fast','The pins line up but the booster drifts too fast.','A','F',False),
 ('monitor',5464,'Wrong direction','A second hard approach with reversed sensors.','F','Watch',True),
 ('monitor',2881,'Late warning','The same test on another held-out course.','F','Watch',True),
 ('monitor',5701,'Fooled the check','This reversed signal slipped through. All pilots caught anyway.','A','Watch',True),
 ('monitor',1792,'False rejection','The check rejected a good sensor. Pilot F made the catch.','F','Watch',False),
 ('monitor',2503,'Costly delay','A good sensor passed, but the 400 ms wait still cost the catch.','F','Watch',False),
 ('monitor',2626,'Lucky reversal','Here trusting the reversed signal happened to help.','F','Watch',True),
 ('ordinary',542,'Quiet flight','The local pilot is already strong here.','A','F',False),
 ('fluid',17,'Fluid field','A separate 2D Navier–Stokes box drives the virtual probes.','A','F',False)]
# Include genuine examples of no gust, missed gust and undetected gust.
def examples():
    with np.load(DATA/'hard.npz') as f:
        extra=[]
        for name,title,sub in [('calm','No gust','A calm corridor with sensor noise.'),
                               ('miss','False alarm','The upstream gust misses the flight path.'),
                               ('blind','Blind spot','A gust forms downstream of the sensors.')]:
            j=np.flatnonzero(f[name]&(f['group']==1))
            a=f['stats'][j]
            k=int(j[np.argmax(a[:,6,COL['utilization']])])
            extra.append(('hard',k+1,title,sub,'A','F',False))
    return SHOW+extra

def configs(p,g):
    return dict(A=spec(1,p),C=spec(2,p),F=spec(3,p,mask=g['mask']),Watch=armed(p,g['mask']),
                D=spec(2,p),E=spec(2,p),Legacy=spec(0))

def from_id(name,num,model):
    source=PLAN if name=='monitor' else P['partitions'][name]
    block,j=divmod(num-1,source['n'])
    base=source['seed' if name=='monitor' else 'base']
    if not 1<=num<=source['n']*source['blocks']:raise IndexError(num)
    if name=='fluid':
        w,z,diag,_=fluid_panel(base+block,source['n'],model)
    else:
        w,z=histories(base+block,source['n'],int(name!='ordinary'),model,('C','D','E'))
    return w.take([j]),z.sensors.take([j]),z.truth[j],base+block,j

def test_trajectory(w,rule,stream,rev):
    v=w.take([0])
    v.streams=np.ascontiguousarray(v.streams[:,stream:stream+1])
    if rev and stream!=2:v.streams[:,:,:,4:]*=-1
    return run(v,[rule],log=True)

def export_one(name,num,title,description,left,right,inverted,model,p,g,film=None):
    w,s,truth,seed,index=from_id(name,num,model)
    cfg=configs(p,g)
    with np.load(DATA/(name+'.npz')) as f:
        ref=f['stats'][num-1]
        arms=f['arms'].tolist()
    results={}
    for rev in [False,True]:
        prefix='inv' if rev else 'ok'
        results[prefix]={}
        for tag,rule in cfg.items():
            idx=1 if tag=='D' else 2 if tag=='E' else 0
            frames,metrics=test_trajectory(w,rule,idx,rev)
            results[prefix][tag]=metrics.tolist()
            if tag in arms and (name=='monitor' or not rev):
                official=ref[int(rev),arms.index(tag)] if name=='monitor' else ref[arms.index(tag)]
                np.testing.assert_allclose(metrics,official,rtol=0.,atol=2e-10)
            if film is not None and ((name=='monitor' and num==7758 and tag in ('F','Watch','A')) or
                (name=='hard' and num==5285 and not rev and tag in ('A','C','F')) or
                (name=='fluid' and not rev and tag in ('A','F'))):
                film[name+'_'+prefix+'_'+tag]=dict(frames=frames.tolist(),stats=dict(zip(FIELDS,metrics.tolist())))
    return dict(name=name,id=num,seed=seed,index=index,title=title,subtitle=description,left=left,right=right,
           flipped=bool(inverted),c=w.cases[0].tolist(),kind=int(w.kinds[0]),switches=w.swaps[0].tolist(),
           wind=w.field[0].ravel().tolist(),probes=s.probes[0].mean(axis=1).ravel().tolist(),
           ages=s.age[0].tolist(),health=int(s.status[0]),available=s.present[0].tolist(),
           ideal=w.streams[0,2].ravel().tolist(),expected=results)

def samples():
    # An independent, fixed controlled case for every cell, held across cells.
    records=[]
    for phase in range(3):
        for band in range(2):
            w,m=controlled(P['partitions']['grid']['base'],32,phase,band,[CELLS[0]])
            j=0
            records.append(dict(c=w.cases[j].tolist(),switches=w.swaps[j].tolist(),
                **{k:float(v[j]) for k,v in m.items()}))
    return records

def run_pack():
    model,p,g=get_inputs()
    verify_freeze()
    cfg=configs(p,g)
    hero={}
    data=[export_one(*item,model,p,g,hero) for item in examples()]
    write_json(TEMP/'scenes.json',hero)
    report=json.loads((OUT/'results.json').read_text())
    key=lambda name:json.loads((OUT/(name+'.json')).read_text())
    extra={k:key(k) for k in ['timing','monitor','replication','shift','resolution','fluid','jitter']}
    bundle=dict(model=model,genes=GENES.tolist(),gate=g,pilots={k:a.tolist() for k,a in cfg.items()},
        deck=data,grid=samples(),report=report,**extra)
    (TEMP/'stories.json').write_text(json.dumps(bundle,ensure_ascii=False,separators=(',',':'),allow_nan=False),encoding='utf8')
    print('Bound to the recorded results:',len(data),'selected pairs and',len(hero),'film records')
if __name__=='__main__':run_pack()
