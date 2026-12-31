"""Learn two admission thresholds without peeking at the evaluation starts."""
from reflex_train import *
SPEC=json.loads((HERE/'reflex-plan.json').read_text())
CANDIDATES=('Snapshot','Pulse','Careful')
def profile(k):
    return json.loads(((GUST if k in NEW else REFLEX)/(k+'.json')).read_text())
def free(k):
    p=np.array(profile(k)['policy'])
    p[:4]=7,1,0,0
    return p
def calibration_data():
    model,_,_=get_inputs();base,_=starting()
    profiles=np.vstack([base,rules([free(k)[16:] for k in CANDIDATES])])
    groups=[]
    for flip in [False,True]:
        rows=[]
        for block in range(64):
            w,_=histories(CALIBRATE+block,64,1,model)
            if flip:change(w,np.ones(len(w),bool))
            g,c,s,h,o,_=perform(w,profiles,reuse=True)
            same=np.testing.assert_array_equal
            same(o[:,1:],np.broadcast_to(o[:,1:2],o[:,1:].shape))
            same(o[:,1,2],o[:,1,3])
            held,impact,miss=metric(g,c[:,:,0],s)
            rows.append(dict(view=o[:,1,:3],held=held,impact=impact,miss=miss,digest=scenario_hash(w)))
            if (block+1)%16==0:print('Gate development',int(flip),block+1,'/ 64',flush=True)
        groups.append({k:np.concatenate([r[k] for r in rows]) for k in rows[0]})
    return {k:np.stack([g[k] for g in groups]) for k in groups[0]}
def choose(records):
    x,y,ready=records['view'].transpose(2,0,1)
    strength=x*x+y*y
    # Shape [normal/reversal, course, possible extra response]
    stats=[]
    for k in ('held','impact','miss'):
        b=records[k]
        stats.append(b[:,:,1:]&~b[:,:,:1])
    lost=records['held'][:,:,:1]&~records['held'][:,:,1:]
    stats.insert(1,lost)
    table=[];winner=None
    def consider(i,cap,weak,mask):
        a=mask.sum(axis=1)
        g,l,b,m=[np.sum(mask&z[:,:,i],axis=1) for z in stats]
        ok=max(b)<=3 and max(m)==0 and g[0]-l[0]>=-4
        row=dict(source=CANDIDATES[i],cap=cap,weak=weak,admitted=a.tolist(),gain=g.tolist(),loss=l.tolist(),
                 addedInterference=b.tolist(),addedMissing=m.tolist(),eligible=bool(ok))
        table.append(row)
        rank=(int(g[1]-l[1]),-int(b.sum()),int(g[0]-l[0]),-int(a.sum()))
        nonlocal winner
        if ok and (winner is None or rank>winner[0]):winner=rank,len(table)-1
    consider(0,0.,10.,np.zeros_like(ready,bool))
    for i in range(len(CANDIDATES)):
        for cap in [x/40 for x in range(4,65)]+[10.]:
            valid=(ready==1)&(np.abs(y)<=cap)
            for weak in [q/20 for q in range(31)]:
                consider(i,cap,weak,valid&(strength>=weak*weak))
    k=winner[1];best=table[k]
    p=rules(free(best['source'])[16:],best['cap'],best['weak'])[0]
    if k==0:p=starting()[0]
    return dict(seed=CALIBRATE,settings=['normal','reversal'],courses=4096,candidates=list(CANDIDATES),
                count=len(table),feasible=sum(t['eligible'] for t in table),index=k,selected=best,policy=p.tolist(),
                parent=seal()),table
def main():
    records=calibration_data()
    model,table=choose(records)
    path=REFLEX/'development.npz'
    if path.exists():
        with np.load(path) as f:
            assert set(f.files)==set(records)
            for k in records:np.testing.assert_array_equal(f[k],records[k])
    elif '--record' in sys.argv:save(path,**records)
    else:raise ValueError('Missing original calibration')
    for name,payload in [('choice',model),('grid',table)]:
        path=REFLEX/(name+'.json')
        if path.exists():assert json.loads(path.read_text())==payload
        elif '--record' in sys.argv:write_json(path,payload)
        else:raise ValueError('Missing '+name)
    print('Development only',model['selected'],flush=True)
if __name__=='__main__':main()
