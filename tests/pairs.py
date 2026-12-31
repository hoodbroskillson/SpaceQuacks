"""Replay any exported Results / Run a fresh test CSV using native MuJoCo."""
import csv,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'sim'))
from flight import np,trace,ROOT

NAMES='caught score time_s miss_m drift_m_s descent_m_s tilt_deg reason height_m max_socket_m first_switch_s first_match_s engine_integral control_variation'.split()

def verify(file):
    with open(file,encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    assert len(rows)>0 and len(rows)%2==0
    def run(row):
        c=list(map(float,row['course'].split()))
        g=list(map(float,row['weights'].split()))
        program=[tuple(map(int,x.split('.'))) for x in row['switches_tick_map'].split()]
        assert len(g)==26 and len(c)==14 and len(program)==int(row['switch_count'])
        assert row['correction'] in ('off','on')
        _,s=trace(g,c,int(row['correction']=='off'),program)
        expected=[float(row[k]) for k in NAMES]
        np.testing.assert_allclose(list(s.values()),expected,rtol=1e-8,atol=1e-9)
        return s['caught']
    for a,b in zip(rows[::2],rows[1::2]):
        for field in ['seed','trial','weights','course','switches_tick_map']:
            assert a[field]==b[field]
        assert (a['correction'],b['correction'])==('on','off')
    with ThreadPoolExecutor(10) as p:passed=np.array(list(p.map(run,rows)))
    print(Path(file).name,'matched',len(rows),'flights;',int(passed[::2].sum()),'adaptive catches,',int(passed[1::2].sum()),'fixed catches',flush=True)
if __name__=='__main__':
    for path in (sys.argv[1:] or [ROOT/'.staging'/f'check-{s}.csv' for s in ['forty','reverse','wind']]):verify(path)
