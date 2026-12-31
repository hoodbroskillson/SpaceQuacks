"""Regression, noninterference, parity fixtures and leakage tests for executable code."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'research'))
from experiment import *
from weather import make_packets, Sensors, K, PAD
from engine import archive
from bounds import rank,band,hi,lo
from calibrate import decide

def check():
    model,p,gate=get_inputs()
    verify_freeze()
    assert gate==decide(np.load(OUT/'calibration.npy'),np.load(OUT/'certification.npy'))
    assert band([]) is None and band([1.]*255) is None and rank(4300)==4194
    assert hi(0,0,.01)==1 and lo(0,0,.01)==0 and band([.1221]*500)==123
    w,ref=archive()
    legacy=w.fly([spec(0),spec(1,p),spec(3,p,mask=gate['mask'])])
    np.testing.assert_allclose(legacy[:,0,:14],ref,rtol=1e-10,atol=1e-11)
    np.testing.assert_array_equal(legacy[:,1],legacy[:,2])
    assert np.flatnonzero(legacy[:,0,0]==0).tolist()==[0,11,14,18,22,28,30]
    assert round(legacy[0,0,6],4)==4.1615
    old=dict(stress821=dict(zip(FIELDS,legacy[0,0])),local821=dict(zip(FIELDS,legacy[0,1])),
        legacy=int(legacy[1:,0,0].sum()),local=int(legacy[1:,1,0].sum()),
        rows=legacy.tolist(),fields=FIELDS)
    write_json(OUT/'archive-diagnosis.json',old)
    # Reconstruct the forecast with every sample acquired later than a fixed
    # decision time corrupted. Check the raw latest-dependency boundary too.
    w,z=histories(460300,80,1,model,CHANNELS)
    x=z.sensors
    for k in (0,1,7,49,88,140,175,265):
        for name in ('C','D','Dfast','shift'):
            u=make_packets(x,model,name)
            changed=x.probes.copy()
            changed[:,PAD+k+1:]+=10000
            y=Sensors(changed,x.age,x.status,x.present)
            np.testing.assert_array_equal(make_packets(y,model,name)[:,:k+1],u[:,:k+1])
            changed=x.probes.copy()
            for i in range(len(x.age)):
                dep=k-x.age[i,k]+(1 if name=='Dfast' else 0)
                changed[i,PAD+dep+1:]+=10000
            np.testing.assert_array_equal(make_packets(Sensors(changed,x.age,x.status,x.present),model,name)[:,k],u[:,k])
    # A generated packet never advertises a future dependency or a future release.
    valid=w.streams[:,0,:,0]>=-90
    q=w.streams[:,0]
    assert np.all((q[:,:,0]<=q[:,:,1])&(q[:,:,1]<=q[:,:,2])&(q[:,:,2]<=K))
    assert np.all((q[:,:,0]==K-x.age)[valid])
    # Shared prefix, full independent runs, parallel order, repeated seeds.
    rules=pilots(p,gate['mask'])
    w=suite(w,p)
    m=w.fly(list(rules.values()),workers=8)
    perm=np.random.default_rng(72843).permutation(len(w))
    alt=w.take(perm).fly(list(rules.values())[::-1],workers=3)
    np.testing.assert_array_equal(m[perm],alt[:,::-1])
    multiple=np.array([0,2,2,2,18,5,5,0])
    np.testing.assert_array_equal(w.take(multiple).fly(list(rules.values())),m[multiple])
    off=check_off(m,6,1)
    np.testing.assert_array_equal(m[:,1],m[:,2])
    # Compare every saved observer, recurrent value, seat joint, command, time
    # and score through termination. This is stronger than matching verdicts.
    closed=0;prefix=0
    for i in range(len(w)):
        item=w.take([i])
        a,ra=item.fly(rules['A'],trace=True)
        b,rb=item.fly(rules['F'],trace=True)
        np.testing.assert_array_equal(ra,m[i,1]);np.testing.assert_array_equal(rb,m[i,6])
        t0=int(ra[COL['branch']])
        np.testing.assert_array_equal(a[:t0+1],b[:t0+1])
        prefix+=t0+1
        if not rb[COL['enabled']]:
            np.testing.assert_array_equal(a,b);closed+=len(a)
        else:
            z0=item.take([0])
            # A cannot observe any forecast payload or a different oracle.
            z0.streams[:,:,:,4:]=10000
            aa,_=z0.fly(rules['A'],trace=True)
            np.testing.assert_array_equal(a,aa)
            for k in [0,73]:
                v=item.take([0]);v.field[:,k:]+=2.55
                v.streams[:,:,k+1:,4:]+=.71
                bb,_=v.fly(rules['F'],trace=True)
                np.testing.assert_array_equal(b[:t0+k+1],bb[:t0+k+1])
                np.testing.assert_array_equal(b[t0+k+1,17:20],bb[t0+k+1,17:20])
    assert 0<off<len(w)
    live=np.flatnonzero(m[:,6,COL['enabled']])
    if len(live)==0:raise AssertionError('Vacant gate test')
    i=int(live[0]);v=w.take([i])
    a,_=v.fly(rules['A'],trace=True)
    for stamp in ([0,1,0,3],[-1,-2,0,3],[-3,-1,1,3],[-99,-1,0,3],[-1.5,-1,0,3],[-8,-1,0,3],[-1,-1,0,0],[-1,-1,0,2]):
        k=v.take([0]);k.streams[0,0,0,:4]=stamp
        b,rb=k.fly(rules['F'],trace=True)
        assert not rb[COL['enabled']]
        np.testing.assert_array_equal(a,b)
    for cfg in [spec(3,p,mask=7,domain=1),spec(3,p,mask=0)]:
        b,_=v.fly(cfg,trace=True)
        np.testing.assert_array_equal(a,b)
    # Later missing packets yield the local command on the *current* path.
    # Construct a common prefix with the gate on and only the first packet blank.
    v.streams[0,0,0,4:]=0
    v.streams[0,0,1:,0]=-1000
    b,_=v.fly(rules['F'],trace=True)
    np.testing.assert_array_equal(a[:,:41],b[:,:41])
    # Perturb a dropped payload after real preview has already changed history.
    v=w.take([i]);v.streams[0,0,80,0]=-1000
    b,_=v.fly(rules['F'],trace=True)
    v.streams[0,0,80,4:]=10000
    bb,_=v.fly(rules['F'],trace=True)
    np.testing.assert_array_equal(b,bb)
    x0=w.take([0])
    failed=0
    for fail in (lambda:x0.fly(spec(2,stream=91)),lambda:x0.fly(spec(5)),lambda:x0.fly(spec(1),sub=3),
                 lambda:w.fly(spec(1),trace=True),lambda:w.fly([spec(1),spec(2)],workers=0)):
        try:fail()
        except ValueError:failed+=1
    assert failed==5
    diag=dict(closedApproaches=off,closedFrames=closed,sharedPrefixFrames=prefix,
         legacyMaxDelta=float(abs(legacy[:,0,:14]-ref).max()),negativeInputTests=failed,
         stampRejects=8,causalPacketChecks=64,firstLocal=int(legacy[0,1,0]),local32=old['local'])
    write_json(OUT/'noninterference.json',diag)
    print('Executable checks',diag,flush=True)

def fixtures():
    model,p,gate=get_inputs()
    cfg=pilots(p,gate['mask'])
    fixture=TEMP/'port.f64'
    preds=[]
    with fixture.open('wb') as f:
        def emit(world,k,label,sub=1):
            single=world.take([k]);a=cfg[label] if isinstance(label,str) else label
            log,z=single.fly(a,trace=True,sub=sub)
            for item in ([len(log),single.kinds[0],sub],GENES,single.cases,single.swaps,single.field,single.streams[0,int(a[1])],a,z,log):
                np.asarray(item,dtype='<f8').tofile(f)
        w,z=histories(460002,128,1,model,CHANNELS)
        suite(w,p)
        g=groups(z.sensors)
        for i in range(4):
            k=int(np.where(g==i%3)[0][i])
            for name in cfg:emit(w,k,name)
        for i in (0,1,2,3,4,5,6,7,8,9):
            a=z.sensors
            q=dict(probes=a.probes[i].mean(1).ravel().tolist(),ages=a.age[i].tolist(),
                   health=int(a.status[i]),available=a.present[i].tolist())
            q['expected']={name:w.streams[i,CHANNELS.index(name)].ravel().tolist() for name in ('C','D','shift')}
            preds.append(q)
        wp,meta=controlled(460102,3,1,1)
        for i in range(3):
            for a in grid_rules(p)[::4]:emit(wp,i,a)
        ww,ref=archive()
        for i in (0,11,14,18,22,28,30):emit(ww,i,'Legacy');emit(ww,i,'A')
        for i in (0,1,2):
            for sub in (2,4):emit(w,i,'F',sub)
        zero=w.take([0]);zero.cases[0,6]=0
        emit(zero,0,'A')
        for k in (5285,3397,11484,11928):
            panel,_=histories(620000+(k-1)//128,128,1,model,CHANNELS)
            for label in ('A','F','C'):emit(panel,(k-1)%128,label)
        from watch import armed,run,PLAN
        for i in range(14):
            state=w.take([i])
            state.streams=np.ascontiguousarray(state.streams[:,:1])
            for sign in (1,-1):
                if sign<0:state.streams[:,:,:,4:]*=-1
                a=armed(p,gate['mask'])
                log,z=run(state,[a],True)
                for item in ([len(log),state.kinds[0],1],GENES,state.cases,state.swaps,state.field,state.streams,a,z,log):
                    np.asarray(item,dtype='<f8').tofile(f)
    demo=[]
    for phase in range(3):
        for level in range(2):
            with np.load(DATA/f'grid-{phase}-{level}.npz') as f:
                grid=f['stats'][0]
                np.testing.assert_array_equal(f['cells'],CELLS)
                demo.append(grid.tolist())
    write_json(TEMP/'sensor-qa.json',dict(model=model,preds=preds,grid=demo))
    print('Bridge fixture',fixture.stat().st_size,flush=True)
if __name__=='__main__':check();fixtures()
