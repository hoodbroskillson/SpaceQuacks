"""New held-out courses for early and late trim. No retroactive changes."""
from level_train import *
from decision import freeze
from sweep import LABELS
from fluid import fluid_panel
from calibrate import files
PLAN=json.loads((HERE/'level-plan.json').read_text())
def lock(create=False):
    record=dict(parent=freeze(),files=files(['research/'+p for p in (
         'level.hpp','level.cpp','level_engine.py','level_build.py','level_train.py',
         'level_study.py','level-plan.json','sweep.hpp','fluid.py','anchor_build.py')]+
         ['tests/level_anchor.py']+
         ['Evidence/Storm/Cradle/Level/'+p+'.json' for p in ('trim','late')]))
    path=TARGET/'freeze.json'
    if create and not path.exists():write_json(path,record)
    if record!=json.loads(path.read_text()):raise ValueError('Trim inputs changed')
    return digest(path)
def lineup():
    rules=test_profiles()
    def profile(name):
        r=json.loads((TARGET/(name+'.json')).read_text())
        np.testing.assert_array_equal(r['policy'],rules['RigLocal'])
        return np.array(r['level'])
    early,late=map(profile,['trim','late'])
    cfg=np.stack([rules['RigCheck' if k in ('RigCheck','LevelCheck') else 'RigLocal'] for k in PLAN['pilots']])
    z=np.zeros(14)
    pre=early.copy();pre[8:]=0
    post=early.copy();post[:8]=0
    extras=np.stack([z,z,early,late,pre,post,early])
    return cfg,extras,np.array([0,0,0,1,0,0,0])
def environment(model,key,block):
    seed,blocks,n=PLAN['groups'][key]
    if not 0<=block<blocks:raise ValueError('Outside panel')
    if key=='fluid':
        w,s,_,_=fluid_panel(seed+block,n,model,32,1)
        w.streams=w.streams[:,:1].copy()
        return w,s
    w,z=histories(seed+block,n,int(key!='ordinary'),model)
    if key=='steady':
        w.field[:]=0
        w.streams[:,:,:,4:]=0
    if key=='reversal':
        w.field=w.field-2*w.cases[:,None,8:10]*[.70,.76]
    return w,z
def run_group(model,key,repeat):
    path=TARGET/(key+'.npz')
    if path.exists() and not repeat:raise ValueError('Use --repeat instead of replacing a panel')
    seed,blocks,n=PLAN['groups'][key]
    cfg,a,late=lineup()
    t=time.monotonic();saved=[];variants=[]
    for k in range(blocks):
        w,_=environment(model,key,k)
        ids=scenario_hash(w)
        v=5 if key=='hard' and k*n<512 else 1
        g,c,r,h,_=fly(w,cfg,a,settings=v,late=late)
        if k==0:
            base,x,y,_=paired(w,cfg[:2],variants=v)
            for m,d in [(base,g),(x,c),(y,h)]:np.testing.assert_array_equal(m,d[:,:2])
        # Every off decision must have the same complete approach and outcome.
        for j,local in [(1,0),(6,2)]:
            off=(g[:,j,COL['enabled']]==0)
            for x in (g,c,r,h):np.testing.assert_array_equal(x[off,j],x[off,local])
        assert np.array_equal(r[...,0]==3,c[:,:,0,1]==0)
        assert np.array_equal(r[...,8],h[...,0])
        assert np.array_equal(g[:,0,20],g[:,3,20]) and np.array_equal(g[:,2,20],g[:,4,20])
        if v==5:variants.append(c)
        saved.append(dict(game=g,contact=c[:,:,0],sweep=r,hand=h,digest=ids))
        if (k+1)%8==0:print('Replay' if repeat else 'Scoring',key,k+1,'/',blocks,round(time.monotonic()-t,1),'s',flush=True)
    arrays={k:np.concatenate([row[k] for row in saved]) for k in saved[0]}
    arrays.update(arms=np.array(PLAN['pilots']),labels=np.array(LABELS),fields=np.array(DETAILS))
    if variants:arrays['variants']=np.concatenate(variants)
    assert len(set(arrays['digest']))==n*blocks
    if repeat:
        with np.load(path) as reference:
            assert set(reference.files)==set(arrays)
            for k,v in arrays.items():np.testing.assert_array_equal(reference[k],v)
    else:save(path,**arrays)
def metric(g,c,s):
    hold=(s[:,:,0]==0)&(c[:,:,0]==1)
    contact=np.isin(s[:,:,0],[1,2])|(c[:,:,21]>0)
    missing=(g[:,:,17]>0)|(c[:,:,1]==0)
    assert not (hold&(contact|missing)).any()
    return hold,contact,missing
def report(repeat):
    result=dict(freeze=lock(),groups={},settings={})
    pairlist=PLAN['comparisons'];names=PLAN['pilots'];margin=PLAN['margin']
    alpha=PLAN['alpha']/(6*len(PLAN['groups'])*len(pairlist))
    seen=set();table=[]
    for key in PLAN['groups']:
        with np.load(TARGET/(key+'.npz')) as data:
            g,c,s,h,ids=[data[k] for k in ('game','contact','sweep','hand','digest')]
            n=len(g);hold,touch,missing=metric(g,c,s)
            if key in ('hard','ordinary','fluid'):
                assert seen.isdisjoint(ids);seen.update(ids.tolist())
            if 'variants' in data:
                all5=data['variants']
                np.testing.assert_array_equal(c[:512],all5[:,:,0])
                for j,k in enumerate(names):
                    result['settings'][k]=dict(zip(MODES,((all5[:,j,:,0]>0)&(s[:512,j,0:1]==0)).sum(0).tolist()))
        pilots={};pairs={}
        for j,k in enumerate(names):
            present=c[:,j,1]>0
            pilots[k]=dict(n=n,held=int(hold[:,j].sum()),railOnly=int(c[:,j,0].sum()),contacts=int(touch[:,j].sum()),
                overlaps=int((s[:,j,0]==1).sum()),uncertain=int((s[:,j,0]==2).sum()),missing=int(missing[:,j].sum()),
                highSplit=int((c[:,j,7]>=.42).sum()),highTilt=int((c[:,j,8]>=.07).sum()),
                medianSplit=float(np.median(c[present,j,7])),timingShiftTicks=float(np.median(g[:,j,20]-g[:,0,20])),
                maxTimingShiftTicks=int(abs(g[:,j,20]-g[:,0,20]).max()),enabled=int(g[:,j,COL['enabled']].sum()))
        for a,b in pairlist:
            i,j=names.index(a),names.index(b)
            def extra(x,i=i,j=j):return int((x[:,i]&~x[:,j]).sum())
            p=extra(hold);q=extra(hold,j,i);x=extra(touch);y=extra(missing)
            lower=lo(p,n,alpha)-hi(q,n,alpha);upper=hi(p,n,alpha)-lo(q,n,alpha)
            r=hi(x,n,alpha);z=hi(y,n,alpha)
            v=dict(n=n,gain=p,loss=q,net=(p-q)/n,low=lower,high=upper,addedContacts=x,addedMissing=y,
                contactUpper=r,missingUpper=z,passRisk=bool(max(r,z)<=margin),passes=bool(lower>margin and max(r,z)<=margin))
            pairs[a+'-'+b]=v;table.append(dict(group=key,primary=a,baseline=b,**v))
        result['groups'][key]=dict(pilots=pilots,pairs=pairs)
        print(key,{name:v['held'] for name,v in pilots.items()},flush=True)
    if repeat:
        if json.loads((TARGET/'result.json').read_text())!=result:raise ValueError('Summary mismatch')
    else:
        write_json(TARGET/'result.json',result)
        dump_csv(TARGET/'contrasts.csv',table)
def main():
    repeat='--repeat' in sys.argv
    stamp=lock('--freeze' in sys.argv)
    print('Trim study',stamp,flush=True)
    if '--lock-only' in sys.argv:return
    model,_,_=get_inputs()
    for name in PLAN['groups']:run_group(model,name,repeat)
    if lock()!=stamp:raise ValueError('Inputs changed while scoring')
    report(repeat)
if __name__=='__main__':main()
