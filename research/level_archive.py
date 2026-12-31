"""Exact binary scenarios for the 8,192 local-only head-to-head replays."""
from level_study import *
import base64
# Fixed 4656-byte records, exactly 6208 base64 characters each. No rounding.
N=8192
STRIDE=4656
METRICS='held railOnly sweepStatus reached pinOffset pinSpeed split tilt dwell contact handoffS trigger'.split()

def build():
    stamp=lock()
    main=TARGET/'hard.npz'
    with np.load(main) as d:
        ids=d['digest'];arms=d['arms'].tolist()
        assert arms==PLAN['pilots']
        order=[arms.index(pilot) for pilot in ['LateTrim','Level']]
        g,c,s=[d[k][:,order].copy() for k in ['game','contact','sweep']]
    assert g.shape==(N,2,38)
    hold,_,_=metric(g,c,s)
    metrics=np.concatenate([hold[:,:,None],c[:,:,[0]],s[:,:,[0]],c[:,:,[1,4,5,7,8,16,21,2]],g[:,:,[20]]],axis=2)
    assert metrics.shape==(N,2,len(METRICS))
    raw=np.zeros((N,STRIDE),np.uint8)
    f=raw.view('<f8')
    u=raw.view('<u2')
    ii=raw.view('<i2')
    f[:,558:]=metrics.reshape(N,-1)
    model,_,_=get_inputs()
    for k in range(N//64):
        sl=slice(k*64,k*64+64)
        w,z=environment(model,'hard',k)
        np.testing.assert_array_equal(scenario_hash(w),ids[sl])
        assert np.all(w.kinds==2)
        f[sl,:14]=w.cases
        f[sl,14:554]=w.field.reshape(64,-1)
        r,j=np.nonzero(w.swaps)
        np.testing.assert_array_equal(r,np.repeat(np.arange(64),8))
        u[sl,2216:2224]=(8*j+w.swaps[r,j]).reshape(64,8)
        # Both pilots are local-only. Preserve the initial status stamp so
        # the metadata diagnostic is identical. No forecast values are used.
        stamp0=w.streams[:,0,0,:4]
        ii[sl,2224:2228]=stamp0
        np.testing.assert_array_equal(stamp0,ii[sl,2224:2228])
        u[sl,2228]=np.arange(sl.start+1,sl.stop+1)
        u[sl,2229]=w.kinds
        assert np.isfinite(f[sl,:554]).all() and np.isfinite(f[sl,558:]).all()
    book=TEMP/'flight-bank.bin'
    book.write_bytes(raw.tobytes())
    labels=(hold[:,0]*1+hold[:,1]*2).astype(np.uint8)
    result=dict(freeze=stamp,order=['LateTrim','Level'],count=N,stride=STRIDE,metrics=METRICS,
      scenarios=digest(book),outcomes=base64.b64encode(labels.tobytes()).decode('ascii'),
      sums=np.bincount(labels,minlength=4).tolist())
    cfg,profiles,late=lineup()
    fleet={name:dict(policy=cfg[i].tolist(),trim=[*profiles[i].tolist(),int(late[i])]) for i,name in enumerate(PLAN['pilots']) if i>=2}
    write_json(TEMP/'level-fleet.json',fleet)
    path=TARGET/'bank.json'
    if path.exists():assert result==json.loads(path.read_text())
    else:write_json(path,result)
    print('Flight log',result['sums'],'bytes',book.stat().st_size,flush=True)
if __name__=='__main__':build()
