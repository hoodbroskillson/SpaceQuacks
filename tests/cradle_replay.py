"""Reproduce the three contact searches and all fourteen paired arms with fresh dynamics."""
from pathlib import Path
import sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'research'))
import cradle_train as tr
import cradle_panel as panel
from cradle_panel import CAPTURE, TEMP, digest, write_json, np, json, KIND, JOBS

def replay():
    record=dict(freeze=panel.seal(),workers=JOBS,training={},replay={})
    print('Checking',record['freeze'],'using',JOBS,'workers',flush=True)
    with tempfile.TemporaryDirectory(dir=TEMP) as temp:
        tr.CAPTURE=Path(temp)
        try:
            tr.train()
            for name,seed in tr.SEARCHES:
                target=tr.CAPTURE/(name+'.json')
                h=digest(target)
                if h!=digest(CAPTURE/target.name):raise AssertionError('Search diverged '+name)
                obj=json.loads(target.read_text())
                record['training'][name]=dict(seed=seed,candidates=obj['flights'],selection=obj['selectionN']*len(obj['loss']),sha256=h)
        finally:tr.CAPTURE=CAPTURE
    print('Training histories, losses and weights identical',flush=True)
    for key in ('ordinary','hard'):
        panel.test(key,repeat=True)
        with np.load(CAPTURE/(key+'.npz')) as f:
            x=f['contact']
            record['replay'][key]=dict(approaches=len(x),flights=int(np.prod(x.shape[:3])),
                settings=int(np.prod(x.shape[:4])),integrated=int(x[...,KIND['simulated']].sum()),
                identical=list(f.files))
        print('PASS',key,record['replay'][key],flush=True)
    if panel.seal()!=record['freeze']:raise RuntimeError('Protocol changed')
    write_json(CAPTURE/'reproduction.json',record)
    print('PASS complete contact replay',flush=True)
if __name__=='__main__':replay()
