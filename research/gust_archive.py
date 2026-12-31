"""One copy of each fresh scenario, plus the native results for both wind settings."""
import base64
from gust_study import *
from level_archive import METRICS
N=4096
STRIDE=6000 # 4464 scenario bytes plus 2 wind settings x 8 pilots x 12 binary64 fields

def build():
    stamp=seal()
    fleet,profiles,late=roster()
    raw=np.zeros((N,STRIDE),np.uint8)
    f=raw.view('<f8');u=raw.view('<u2');ii=raw.view('<i2')
    masks={};keys=['normal','reversal'];fingerprints=[]
    for side,key in enumerate(keys):
        with np.load(GUST/(key+'.npz')) as d:
            assert d['arms'].tolist()==ROSTER
            g,c,s=[d[k] for k in ('game','contact','sweep')]
            fingerprints.append(d['digest'])
            assert g.shape==(N,8,38)
            held,_,_=metric(g,c,s)
            features=np.concatenate([held[:,:,None],c[:,:,[0]],s[:,:,[0]],c[:,:,[1,4,5,7,8,16,21,2]],g[:,:,[20]]],axis=2)
            assert features.shape==(N,8,len(METRICS))
            f[:,558+side*96:654+side*96]=features.reshape(N,-1)
            values=np.packbits(held,axis=1,bitorder='little')
            assert values.shape==(N,1)
            masks[key]=base64.b64encode(values.tobytes()).decode('ascii')
    model,_,_=get_inputs()
    for k in range(N//64):
        sl=slice(64*k,64*k+64)
        w,_,_=sample_group(model,'normal',k)
        np.testing.assert_array_equal(fingerprints[0][sl],scenario_hash(w))
        assert np.all(w.kinds==2)
        f[sl,:14]=w.cases
        f[sl,14:554]=w.field.reshape(64,-1)
        r,j=np.nonzero(w.swaps)
        np.testing.assert_array_equal(r,np.repeat(np.arange(64),8))
        u[sl,2216:2224]=(8*j+w.swaps[r,j]).reshape(64,8)
        status=w.streams[:,0,0,:4]
        ii[sl,2224:2228]=status
        np.testing.assert_array_equal(ii[sl,2224:2228],status)
        u[sl,2228]=np.arange(sl.start+1,sl.stop+1)
        u[sl,2229]=w.kinds
        u[sl,2230]=2
        assert np.isfinite(f[sl,:554]).all() and np.isfinite(f[sl,558:]).all()
        change(w,np.ones(64,bool))
        np.testing.assert_array_equal(fingerprints[1][sl],scenario_hash(w))
    output=TEMP/'gust-bank.bin'
    output.write_bytes(raw.tobytes())
    report=dict(freeze=stamp,arms=ROSTER,settings=keys,comparisons=DESIGN['comparisons'],count=N,
             stride=STRIDE,metrics=METRICS,scenarios=digest(output),masks=masks)
    cfg={name:dict(policy=fleet[i].tolist(),trim=[*profiles[i].tolist(),int(late[i])]) for i,name in enumerate(ROSTER)}
    write_json(TEMP/'gust-fleet.json',cfg)
    path=GUST/'bank.json'
    if path.exists():assert json.loads(path.read_text())==report
    else:write_json(path,report)
    print('Wind reversal archive',N,'starts x 2 winds x 8 pilots;',output.stat().st_size,'bytes')
if __name__=='__main__':build()
