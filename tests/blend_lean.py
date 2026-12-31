"""Write the independently bracketed effects and every slider value for Lean."""
from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/'Evidence/Storm'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def project():
    p=DIR/'Cradle/Reflex/Replication/verification.json'
    data=json.loads(p.read_bytes())
    assert data['starts']==2*65536
    assert data['source']==digest(p.with_name('result.json'))
    table=DIR/'Lean/mixture.txt'
    first=data['first']
    rows=[[65536,data['tailDenominator'],data['probabilityDenominator'],500000,first if first is not None else 101]]
    for name in ['normal','reversal']:
        f=data['groups'][name]['Reflex-Level']
        rows.append(f['net']+f['risk'])
    rows.extend(data['mixtures'])
    assert len(rows)==104
    value=''.join(' '.join(map(str,row))+'\n' for row in rows).encode('ascii')
    if table.is_file():assert table.read_bytes()==value
    else:table.write_bytes(value)
    stats=dict(calculation=digest(p),source=data['source'],file=digest(table),choices=101,first=first)
    out=DIR/'Lean/mixture-check.json'
    if out.exists():assert json.loads(out.read_bytes())==stats
    else:out.write_bytes((json.dumps(stats,indent=2)+'\n').encode())
    return table
if __name__=='__main__':print(project())
