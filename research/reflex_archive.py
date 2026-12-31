"""Both new wind conditions share the same 8,192 initial states."""
from reflex_study import *
from level_archive import METRICS
import base64
TOTAL,WIDTH=8192,5664
def pack():
    stamp=fingerprint()
    settings=['normal','reversal']
    heads=[];outcomes={};cfg,source=pilots()
    records=np.zeros((TOTAL,WIDTH),np.uint8)
    f=records.view('<f8');u=records.view('<u2');ii=records.view('<i2')
    for pos,key in enumerate(settings):
        with np.load(REFLEX/(key+'.npz')) as z:
            g,c,s=z['game'],z['contact'],z['sweep']
            signal=z['signal']
            assert z['arms'].tolist()==PILOTS and signal.shape==(TOTAL,4)
            heads.append(z['digest'])
        held,_,_=metric(g,c,s)
        summary=np.concatenate([held[:,:,None],c[:,:,[0]],s[:,:,[0]],c[:,:,[1,4,5,7,8,16,21,2]],g[:,:,[20]]],axis=2)
        assert summary.shape==(TOTAL,6,len(METRICS))
        f[:,558+72*pos:630+72*pos]=summary.reshape(TOTAL,-1)
        f[:,702+3*pos:705+3*pos]=signal[:,[0,1,3]]
        u[:,2231]|=signal[:,2].astype(np.uint16)<<pos
        mask=np.packbits(held,axis=1,bitorder='little')
        assert mask.shape==(TOTAL,1)
        outcomes[key]=base64.b64encode(mask.tobytes()).decode('ascii')
    model,_,_=get_inputs()
    for block in range(TOTAL//64):
        sl=slice(64*block,64*block+64)
        w,_,_=sample(model,'normal',block)
        np.testing.assert_array_equal(heads[0][sl],scenario_hash(w))
        assert np.all(w.kinds==2)
        f[sl,:14]=w.cases
        f[sl,14:554]=w.field.reshape(64,-1)
        a,j=np.nonzero(w.swaps)
        np.testing.assert_array_equal(a,np.repeat(np.arange(64),8))
        u[sl,2216:2224]=(8*j+w.swaps[a,j]).reshape(64,8)
        ii[sl,2224:2228]=w.streams[:,0,0,:4]
        np.testing.assert_array_equal(ii[sl,2224:2228],w.streams[:,0,0,:4])
        u[sl,2228]=np.arange(sl.start+1,sl.stop+1)
        u[sl,2229]=w.kinds
        u[sl,2230]=3
        change(w,np.ones(64,bool))
        np.testing.assert_array_equal(heads[1][sl],scenario_hash(w))
    assert np.isfinite(f[:,:554]).all() and np.isfinite(f[:,558:]).all()
    dest=TEMP/'reflex-bank.bin'
    dest.write_bytes(records.tobytes())
    _,trim=starting()
    write_json(TEMP/'reflex-fleet.json',{k:dict(policy=cfg[j].tolist(),trim=[*trim.tolist(),0]) for j,k in enumerate(PILOTS)})
    report=dict(freeze=stamp,arms=PILOTS,settings=settings,comparisons=SPEC['comparisons'],count=TOTAL,
         stride=WIDTH,metrics=METRICS,source=PILOTS[source],scenarios=digest(dest),masks=outcomes)
    path=REFLEX/'bank.json'
    if path.exists():assert json.loads(path.read_text())==report
    else:write_json(path,report)
    print('Reflex records',TOTAL,'starts x 2 winds x 6 pilots',dest.stat().st_size,'bytes',flush=True)
if __name__=='__main__':pack()
