"""Take the film entirely from the archived run and a reproducible paired replay."""
from pathlib import Path
import sys, json, gzip
from concurrent.futures import ThreadPoolExecutor

OUT=Path(__file__).resolve().parents[1]/'.staging'
OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(OUT.parent/'sim'))
from serve import RUNS,DEFAULT,read,flight,jsonbytes
from flight import trace, np

folder=RUNS/DEFAULT
winner=read(folder/'pilot.json')
progress=read(folder/'progress.json')
report=read(folder/'report.json')
for row in progress:row.pop('weights')
gen0=np.load(folder/'gen000.npz')
genes,cases,stats=gen0['weights'],gen0['cases'],gen0['stats']
def first(i):
    tr,s=trace(genes[i],cases[0])
    assert np.array_equal(np.array(list(s.values())),stats[i,0]),i
    return tr,s
def hero(mode):
    return flight(dict(seed=906,gen=-1,mode=mode,turn=2))
data=dict(hero=hero(0),twin=hero(1),off=hero(2),history=progress,report=report,founders={})
data['gauntlet']=read(folder/'gauntlet.json')['tests']['forty']
data['forty']=flight(dict(seed=906,gen=-1,mode=0,suite='forty',trial=46))
assert data['forty']['stats']['caught'] and data['forty']['stats']['seconds']==14.66
for i in (0,13,94,105,166,9631,4021,6522,6864):
    tr,s=first(i)
    data['founders'][i]=dict(frames=tr.round(8).tolist(),stats=s)
assert data['hero']['stats']['caught'] and not data['twin']['stats']['caught']
assert data['hero']['stats']['swapped']==2.72 and data['hero']['stats']['seconds']==14.82
print('Featured approach',data['hero']['stats'],flush=True)
(OUT/'flightData.json').write_bytes(jsonbytes(data))
(OUT/'first.bin').write_bytes(gzip.decompress((folder/'swarm.bin.gz').read_bytes()))
if '--grid' in sys.argv:
    # A unique picture of every one of the 10,000 founders, 220 ms into its first attempt.
    def photo(i):return first(i)[0][11]
    with ThreadPoolExecutor(10) as pool:poses=np.asarray(list(pool.map(photo,range(len(genes)))))
    assert poses.shape==(10000,41)
    poses.astype('<f4').tofile(OUT/'album.bin')
    print('Verified all 10,000 poses against stored runs.',flush=True)
