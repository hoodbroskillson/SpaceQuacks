"""Project the nominal 8,192 pairs into integer rows. Check every boundary."""
from pathlib import Path
import json,hashlib,base64
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Evidence/Storm'
SOURCE=OUT/'Cradle/Level'
same=np.testing.assert_array_equal

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def project():
    with np.load(SOURCE/'hard.npz') as f:
        idx=[3,2]
        same(f['arms'][idx],['LateTrim','Level'])
        c,s,g=(f[k][:,idx].reshape(-1,f[k].shape[-1]) for k in ('contact','sweep','game'))
    n=8192
    assert c.shape==(2*n,26) and s.shape==(2*n,9) and not c[:,25].any()
    # Strict < uses floor. Inclusive <= and strict > use ceil.
    raw=c[:,4:10]
    lim=np.array([1300000,1800000,3200000,420000,70000,130000])
    entry=np.floor(1e6*raw)
    same(entry<lim,raw<lim/1e6)
    raw=np.column_stack([c[:,13:15].max(1),c[:,17:21]])
    lim=np.array([4000000,1100000,100000,1600000,1850000])
    peak=np.ceil(1e6*raw)
    same(peak<=lim,raw<=lim/1e6)
    load=np.ceil(1e6*c[:,15])
    same(load>50000,c[:,15]>.05)
    # Status 0 requires a strictly positive lower bound, reported in nm.
    floor=np.floor(1e9*s[:,5])
    same(floor>0,s[:,0]==0)
    tx=c[:,11:13]
    first=np.where((tx<0)|(c[:,10:11]==0),0,1+np.rint(tx*400))
    same(first>0,(tx>=0)&(c[:,10:11]==1))
    same(first<=301,tx<=.75)
    paired=(first.min(1)>0)&(first.max(1)<=301)&(np.ptp(first,axis=1)<=200)
    same(paired,c[:,22])
    dwell=np.rint(400*c[:,16])
    same(dwell>=200,c[:,16]>=.5)
    same(c[:,1]==0,s[:,0]==3)
    same(g[:,17],1-c[:,1])
    log=json.loads((SOURCE/'bank.json').read_text())
    codes=np.frombuffer(base64.b64decode(log['outcomes'],validate=True),np.uint8)
    assert len(codes)==n
    rows=np.column_stack([np.arange(2*n)//2+1,np.arange(2*n)%2,s[:,0],floor,c[:,1],c[:,10],
                          entry,first,peak,load,dwell,c[:,[21,24,3,22,23,0]],codes.repeat(2)])
    out=rows.astype(np.int64)
    assert out.shape==(16384,28) and out.min()==0
    same(out,rows)
    dest=OUT/'Lean/trim.txt'
    with dest.open('w',encoding='ascii',newline='\n') as file:np.savetxt(file,out,fmt='%d')
    result=dict(source=digest(SOURCE/'hard.npz'),bank=digest(SOURCE/'bank.json'),projection=digest(dest),pairs=n,columns=out.shape[1],
        units='microunits for loads, speeds, offsets and angles, nanometres for gap, 400 ticks/s, first tick is numbered one, zero if absent')
    (dest.parent/'trim-check.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    return dest
if __name__=='__main__':print(project())
