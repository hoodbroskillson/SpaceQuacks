"""Archive the 220 ms pose of every founding pilot for the interactive roster."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import gzip, sys
from flight import ROOT,np,trace
dest=ROOT/'runs/flightline'
def save(a):
    assert a.shape==(10000,41)
    # Only engine, foot and the eight joint positions are needed to draw this frame.
    raw=a[:,[11,14,*range(28,36)]].astype('<f4').tobytes()
    target=dest/'class.bin.gz'
    target.write_bytes(gzip.compress(raw,mtime=0))
    print('Saved',target.name,target.stat().st_size)
if __name__=='__main__':
    if '--from-film' in sys.argv:
        save(np.fromfile(ROOT/'.staging/album.bin',dtype='<f4').reshape(-1,41))
    else:
        with np.load(dest/'gen000.npz') as z:g,c,results=z['weights'],z['cases'][0],z['stats']
        def run(i):
            a,s=trace(g[i],c)
            assert np.array_equal(list(s.values()),results[i,0])
            return a[11]
        with ThreadPoolExecutor(10) as p:save(np.array(list(p.map(run,range(len(g))))))
