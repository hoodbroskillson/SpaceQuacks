"""Integer projection of the decision and both alternative outcomes."""
from pathlib import Path
import hashlib,json,numpy as np
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Evidence/Storm'
R=OUT/'Cradle/Reflex'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write():
    report=json.loads((R/'result.json').read_text())
    spec=json.loads((ROOT/'research/reflex-plan.json').read_text())
    a=report['choice']
    scale=10**9
    cap,weak=round(scale*a['cap']),round(scale*a['weak'])
    rows=[f'{cap} {weak}'];used=0
    sources={}
    for panel,key in enumerate(spec['populations'],1):
        path=R/(key+'.npz')
        sources[key]=sha(path)
        with np.load(path) as z:
            names=z['arms'].tolist()
            columns=[names.index(k) for k in ['Level',a['source'],'Reflex']]
            eye=z['signal']
            g,c,s=(z[k][:,columns] for k in ['game','contact','sweep'])
        ok=(c[:,:,0]==1)&(s[:,:,0]==0)
        hit=np.isin(s[:,:,0],[1,2])|(c[:,:,21]>0)
        lost=(c[:,:,1]==0)|(g[:,:,17]>0)
        assert not np.any(ok&(hit|lost))
        status=ok*1+hit*2+lost*4
        n=len(status)
        accepted=0
        for j,((x,y,complete,use),(base,raw,final)) in enumerate(zip(eye,status),1):
            # Round to 1e-9. Check both comparisons against the original
            # binary64 thresholds before passing any row to the Lean program.
            xx,yy=round(abs(float(x))*scale),round(abs(float(y))*scale)
            if complete:
                assert (yy<=cap)==(abs(y)<=a['cap'])
                assert (xx*xx+yy*yy>=weak*weak)==(x*x+y*y>=a['weak']**2)
                assert bool(use)==(yy<=cap and xx*xx+yy*yy>=weak*weak)
            else:assert not use
            accepted+=int(use)
            assert final==(raw if use else base)
            rows.append(f'{panel} {j} {int(complete)*6} {xx} {yy} {int(use)} {base} {raw} {final}')
        q=report['groups'][key]
        assert accepted==q['admissions']
        used+=accepted
        score=q['pairs']['Reflex-Level']
        record=[panel,n,accepted,score['gain'],score['loss'],score['addedContacts'],score['addedMissing'],int(score['passRisk'])]
        rows.append(' '.join(map(str,record)))
    assert len(rows)==23559
    dest=OUT/'Lean/reflex.txt'
    dest.write_bytes(('\n'.join(rows)+'\n').encode('ascii'))
    details=dict(freeze=report['freeze'],inputs=sources,table=sha(dest),scale=scale,rows=23552,accepted=used,
         declined=23552-used,source=a['source'],cap=cap,minimum=weak)
    archive=OUT/'Lean/reflex-check.json'
    if archive.exists():assert details==json.loads(archive.read_text())
    else:archive.write_bytes((json.dumps(details,indent=2)+'\n').encode())
    return dest
if __name__=='__main__':print(write())
