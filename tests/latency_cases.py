"""Prepare the first 512 hard courses for the measured prediction clock."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'research'))
from experiment import *
def create():
    verify_freeze()
    model,p,gate=get_inputs()
    sysinfo=P['partitions']['hard']
    cases=[]
    with np.load(DATA/'hard.npz') as f:
        m=f['stats'][:512]
        names=f['arms'].tolist()
    for b in range(512//sysinfo['n']):
        w,z=histories(sysinfo['base']+b,sysinfo['n'],1,model)
        a=z.sensors
        for j in range(len(w)):
            i=len(cases)
            cases.append(dict(id=i+1,kind=int(w.kinds[j]),c=w.cases[j].tolist(),switches=w.swaps[j].tolist(),
               wind=w.field[j].ravel().tolist(),probes=a.probes[j].mean(1).ravel().tolist(),
               health=int(a.status[j]),ages=a.age[j].tolist(),available=a.present[j].tolist(),
               results={k:m[i,names.index(k)].tolist() for k in ('A','B','C','D','F')}))
    assert len(cases)==512
    (TEMP/'deadline-cases.json').write_text(json.dumps(cases,separators=(',',':')))
if __name__=='__main__':create()
