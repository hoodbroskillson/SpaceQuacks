"""Recover the trajectories of all 10,000 founders from their first actual test.
Every trace must match its stored flight summary exactly before it can be rendered.
"""
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from flight import *
import gzip
def build(folder=ROOT/'runs/flightline'):
    with np.load(folder/'gen000.npz') as z:
        w,cases,stats=z['weights'],z['cases'],z['stats']
    n=len(w)
    assert n==10000
    # 10 Hz plus exact endpoint. Signed cm for x/y, 2 cm for altitude, mrad
    # for tilt. Last value is engine * 1000. Frame counts stored in header.
    def one(i):
        frames,s=trace(w[i],cases[0])
        assert np.array_equal(np.array(list(s.values())),stats[i,0]),i
        a=frames[::5][:,[1,2,3,7,8,11]]
        if (len(frames)-1)%5:a=np.vstack([a,frames[-1,[1,2,3,7,8,11]]])
        return np.rint(a*[100,100,50,1000,1000,1000]).astype('<i2')
    with ThreadPoolExecutor(12) as pool:tr=list(pool.map(one,range(n)))
    heads=np.column_stack([[len(x) for x in tr],np.rint(stats[:,0,2]*50),stats[:,0,7]]).astype('<u2')
    payload=np.asarray([n],'<u4').tobytes()+heads.tobytes()+np.vstack(tr).tobytes()
    (folder/'swarm.bin.gz').write_bytes(gzip.compress(payload,4,mtime=0))
    print('Replayed',n,'traces. Recorded catch count:',int(stats[:,0,0].sum()))
    print('Outcome counts:', np.unique(stats[:,0,7],return_counts=True),'total bytes',len(payload))
if __name__=='__main__':build()
