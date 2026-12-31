"""Reconstruct courses and log rail motion for the offline browser parity test."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'research'))
from cradle_panel import *

def dump():
    cfg=make_rules()
    model,p,g=get_inputs()
    seal()
    records=[]
    for key in ('ordinary','hard'):
        with np.load(CAPTURE/(key+'.npz')) as f:
            scores=f['contact']
            game=f['game']
            hand=f['hand']
        # Include successes, collisions, entry failures and every non-arrival.
        hard=key=='hard'
        ids=set(range(10))
        ids.update(np.flatnonzero(scores[:,0,:,0,1].min(1)==0).tolist())
        ids.update(np.flatnonzero(scores[:,0,:,0,22].min(1)==0)[:2].tolist())
        n=POP['n']
        cache={}
        for i in sorted(ids):
            block,j=divmod(i,n)
            if block not in cache:
                cache[block]=histories(POP[key]+block,n,int(hard),model)
            allw,z=cache[block]
            w=allw.take([j])
            s=z.sensors
            case=dict(name=key,id=i+1,c=w.cases[0].tolist(),kind=int(w.kinds[0]),switches=w.swaps[0].tolist(),
                wind=w.field[0].ravel().tolist(),probes=s.probes[j].mean(1).ravel().tolist(),ages=s.age[j].tolist(),
                health=int(s.status[j]),available=s.present[j].tolist())
            samples={}
            for flip in (0,1):
                if flip:w.streams[:,:,:,4:]*=-1
                r,x,h,frames=batch(w,list(cfg.values()),5,True)
                for a,b in ((r,game),(x,scores),(h,hand)):
                    np.testing.assert_array_equal(a[0],b[i,flip])
                samples[flip]=dict(stats=r[0].tolist(),score=x[0].tolist(),hand=h[0].tolist(),poses=frames[0].tolist())
            records.append(dict(course=case,expected=samples))
    raw=dict(courses=records,pilots={k:v.tolist() for k,v in cfg.items()},genes=GENES.tolist(),fields=DETAILS,track=TRACK)
    path=TEMP/'cradle-proof.json'
    path.write_text(json.dumps(raw,separators=(',',':'),allow_nan=False))
    print(len(records),'courses',path.stat().st_size,'bytes')
if __name__=='__main__':dump()
