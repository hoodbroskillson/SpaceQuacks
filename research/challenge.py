"""Prelisted independent diagnostics. None of these panels tune or certify the gate."""
from experiment import *
from calibrate import rng_mix
from weather import make_packets,Sensors,oracle
from fluid import fluid_panel,validate
from bounds import G

PANELS=('fluid','shift','jitter','resolution','replication')
def normal_rules(p,gate):
    return dict(A=spec(1,p),C=spec(2,p),F=spec(3,p,mask=gate['mask']),
        D=spec(2,p,1),E=spec(2,p,2))

def paired_runs(w,rules,sub=1):
    keys=list(rules)
    m=w.fly(list(rules.values()),sub=sub)
    if 'F' in rules:check_off(m,keys.index('F'),keys.index('A'))
    return m

def one(name,seed,n,model,p,gate):
    rules=normal_rules(p,gate)
    other=None
    if name=='fluid':
        w,z,diag,_=fluid_panel(seed,n,model,32,1)
        ref,z1,diag1,_=fluid_panel(seed,n,model,48,2)
        out=paired_runs(w,rules)
        other=paired_runs(ref,rules)
        diff=np.sqrt(np.mean((z.truth-z1.truth)**2,axis=(1,2)))
        if seed==P['partitions']['fluid']['base']:print('Coarse',diag,'fine',diag1,flush=True)
        extra=dict(planeRMS=diff,maxCFL=np.full(n,diag1['cfl']),maxDiv=np.full(n,diag1['divergence']))
    else:
        hard=rng_mix(seed,n) if name=='replication' else 1
        w,z=histories(seed,n,hard,model,('C','D','E'))
        x=z.sensors
        extra={}
        if name=='shift':
            # Unannounced reversed sign in the probe wiring. Status and clocks
            # still report healthy service. This is deliberately out of distribution.
            changed=Sensors(-x.probes,x.age,x.status,x.present)
            w.streams[:,0]=make_packets(changed,model)
            w.streams[:,1]=make_packets(changed,model,'D')
        if name=='jitter':
            # An exogenous queue and dropout process before computation.
            # Compare with the same weather, normal queue. B never has to wait.
            other=paired_runs(w,rules)
            rng=np.random.default_rng(seed+40000000)
            delays=rng.integers(0,9,(n,1))+rng.integers(0,7,x.age.shape)
            delivered=x.present&(rng.random(x.age.shape)>.18)
            x=Sensors(x.probes,x.age+delays,x.status,delivered)
            w.streams[:,0]=make_packets(x,model)
            w.streams[:,1]=make_packets(x,model,'D')
            extra=dict(addedTicks=delays.mean(axis=1))
        if name=='resolution':
            # Re-integrate the vehicle, not the 50 Hz policy or 200 Hz seat.
            other=paired_runs(w,rules,sub=4)
            mid=paired_runs(w,rules,sub=2)
            extra=dict(half=mid)
        if name=='replication':
            rules={}
            for i in (0,1,2):
                code=3000+10*i
                voter=weights(f'preview-{code+1}')
                np.testing.assert_array_equal(voter[:12],weights(f'local-{code}')[:12])
                rules['A'+str(i)]=spec(1,voter)
                rules['C'+str(i)]=spec(2,voter)
                rules['localExtra'+str(i)]=spec(1,weights(f'retune-{code+2}'))
                # Candidate mask held fixed. Only A0 / C0 own the gate evidence.
                rules['mask'+str(i)]=spec(3,voter,mask=gate['mask'])
            extra=dict(hard=hard)
        out=paired_runs(w,rules)
    err,rms,num=error_metrics(z,w.streams[:,0])
    meta=dict(error=err,rmse=rms,valid=num,seed=np.full(n,seed),trial=np.arange(n),**extra)
    if other is not None:meta['reference']=other
    return out,list(rules),meta

def describe_test(name):
    with np.load(DATA/(name+'.npz')) as f:
        data=f['stats'];arms=f['arms'].tolist()
        s={k:data[:,i] for i,k in enumerate(arms)}
        d=dict(arms={k:describe(v) for k,v in s.items()})
        d['contrasts']={}
        if name=='replication':
            for i in range(3):
                for a,b in [('C','A'),('mask','A'),('C','localExtra')]:
                    d['contrasts'][a+str(i)+'-'+b+str(i)]=paired(s[a+str(i)],s[b+str(i)],9)
        else:
            for key in ('C','F','D','E'):d['contrasts'][key+'-A']=paired(s[key],s['A'],4)
            eligible=s['F'][:,COL['enabled']]>0
            radius=json.loads((OUT/'gate.json').read_text())['groups']['1']['radius_milli']
            d['gate']=dict(on=int(eligible.sum()),covered=int((f['error'][eligible]*1000<=radius).sum()),
                meanRMSE=float(np.mean(f['rmse'][eligible])) if eligible.any() else None)
        if 'reference' in f:
            d['reference']={}
            ref=f['reference']
            for k in ('A','F','C','D','E'):
                j=arms.index(k)
                d['reference'][k]=dict(caught=int(ref[:,j,0].sum()),changed=int((ref[:,j,0]!=data[:,j,0]).sum()),
                      strike=int(ref[:,j,COL['strike']].sum()),fitChanged=int((ref[:,j,COL['fitOK']]!=data[:,j,COL['fitOK']]).sum()),
                      degreesMedianAbs=float(np.median(abs(ref[:,j,6]-data[:,j,6]))),
                      pinMedianAbs=float(np.median(abs(ref[:,j,3]-data[:,j,3]))))
            x,y=arms.index('F'),arms.index('A')
            diff=(data[:,x,0]-data[:,y,0])-(ref[:,x,0]-ref[:,y,0])
            d['deltaDifference']=float(diff.mean())
            d['deltaSE']=float(diff.std(ddof=1)/np.sqrt(len(diff)))
            d['differences']={str(int(k)):int(v) for k,v in zip(*np.unique(diff,return_counts=True))}
            if 'half' in f:d['halfCatches']=dict(zip(arms,f['half'][:,:,0].sum(axis=0).astype(int).tolist()))
            if 'planeRMS' in f:d['flow']=dict(cfl=float(f['maxCFL'].max()),div=float(f['maxDiv'].max()),meanChange=float(f['planeRMS'].mean()))
        return d

def go(names):
    pinned=verify_freeze()
    model,p,gate=get_inputs()
    for name in names:
        output=DATA/(name+'.npz')
        info=P['partitions'][name]
        if not output.exists():
            if name=='fluid':validate()
            n=info['n'];vals=[];meta=[]
            start=time.perf_counter()
            for i in range(info['blocks']):
                m,arms,aux=one(name,info['base']+i,n,model,p,gate)
                vals.append(m);meta.append(aux)
                if i%4==3:print(name,i+1,'elapsed',round(time.perf_counter()-start,1),flush=True)
            save(output,stats=np.vstack(vals),arms=np.array(arms),fields=np.array(FIELDS),**cols(meta))
        report=describe_test(name)
        print(name,{k:q['catch'] for k,q in report['arms'].items()},flush=True)
        write_json(OUT/(name+'.json'),dict(freeze=pinned,**report))

if __name__=='__main__':go(sys.argv[1:] or PANELS)
