"""Recover the monitor decisions directly from 24,576 independent native traces.
Write integer sufficient statistics for a separate, non-floating Lean check.
"""
from concurrent.futures import ThreadPoolExecutor
from watch import *
from experiment import scenario_hash
from calibrate import files
import hashlib

SCALE=10**12
def components(local,start,stream):
    xx=yy=xy=0.
    m=0
    for i in range(min(20,len(local)-start-1)):
        q=stream[i]
        sample,done,sent,health=q[:4]
        assert all(v==int(v) for v in q[:4])
        if not (-90<=sample<=done<=sent<=i and i-sample<=12 and health in (1,2,3)):continue
        f=local[start+i+1]
        a,b=q[4],q[5]
        c,d=f[44]-f[48],f[45]-f[49]
        xx+=a*a+b*b;yy+=c*c+d*d;xy+=a*c+b*d
        m+=1
    return m,xx,yy,xy

def verify(job):
    key,case,truth,p,g=job
    local,baseline=case.fly(spec(1,p),trace=True)
    start=int(baseline[COL['branch']])
    prefix=min(start+21,len(local))
    x=case.streams[0,0]
    sig=x[0,:4]+[1000,1000,1000,0]
    n,xx,yy,xy=components(local,start,x)
    reached=int(len(local)>start+21)
    active=int(baseline[COL['group']]==1)
    normal=[];flipped=[]
    counts=[];fallback=[];samples=[]
    for sign,fit in enumerate([normal,flipped]):
        ref=truth[sign]
        np.testing.assert_array_equal(baseline,ref[0])
        if sign:case.streams[:,:,:,4:]*=-1
        log,stats=run(case,[armed(p,g['mask'])],True)
        np.testing.assert_array_equal(stats,ref[2])
        if not np.array_equal(log[:prefix],local[:prefix]):raise AssertionError('Divergence during check')
        same=np.array_equal(log,local)
        enabled=int(stats[COL['enabled']])
        if enabled and (stats[COL['first']]<20 or not active):raise AssertionError('Early or unauthorized use')
        if not enabled and not same:raise AssertionError('Rejected forecast leaked into trace')
        counts.append(enabled);fallback.append(int(same))
        samples.append(len(log) if not enabled else 0)
        fit.extend([ref[1,0],stats[0],ref[4,0]])
    # The sign reversal preserves exactly the same stamp and squared norms.
    row=[key,*sig,active,reached,n,round(SCALE*xx),round(SCALE*yy),round(SCALE*abs(xy)),int(xy>0),
         *counts,*fallback,baseline[0],*normal,*flipped]
    return ' '.join(map(str,map(int,row))),prefix*2,sum(samples),sum(counts)

def export_monitor(dest):
    stamped=verify_freeze()
    pins=json.loads((OUT/'watch-freeze.json').read_text())
    if pins.pop('parent')!=stamped or pins!=files(pins):raise ValueError('Changed monitor')
    model,p,g=get_inputs()
    dest.mkdir(parents=True,exist_ok=True)
    temp=TEMP/'inspection.partial'
    with np.load(DATA/'monitor.npz') as f:
        assert f['arms'].tolist()==['A','F','Watch','Wide','C']
        results=f['stats']
    assert results.shape==(8192,2,5,38)
    total=checked=declined=accepted=0
    ids=set()
    n=PLAN['n']
    now=time.perf_counter()
    with ThreadPoolExecutor(max_workers=min(5,JOBS)) as threads,temp.open('w',encoding='ascii',newline='\n') as fp:
        for block in range(PLAN['blocks']):
            world,z=histories(PLAN['seed']+block,n,1,model)
            ids.update(scenario_hash(world))
            jobs=((block*n+i,world.take([i]),results[block*n+i],p,g) for i in range(n))
            for row,pre,off,on in threads.map(verify,jobs):
                print(row,file=fp)
                total+=1;checked+=pre;declined+=off;accepted+=on
            if block%8==7:print('Sensor proof projections',block+1,'/',PLAN['blocks'],round(time.perf_counter()-now,1),'s',flush=True)
    if len(ids)!=total or total!=8192 or accepted!=3992:raise AssertionError('Monitor output mismatch')
    file=dest/'monitor.txt'
    temp.replace(file)
    report=dict(courses=total,pairedDecisions=2*total,fullFlights=total*3,accepted=accepted,rejected=2*total-accepted,
          prefixFrames=checked,closedFrames=declined,scale=SCALE,sourceHash=hashlib.sha256((DATA/'monitor.npz').read_bytes()).hexdigest(),
          projectionHash=hashlib.sha256(file.read_bytes()).hexdigest())
    write_json(dest/'monitor-check.json',report)
    print(report)
if __name__=='__main__':export_monitor(OUT/'Lean')
