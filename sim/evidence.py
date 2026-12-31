"""Export the scored trials and exact film telemetry as ordinary CSV files."""
import json, csv, shutil
from pathlib import Path
from serve import RUNS,DEFAULT,read,settings
from flight import ROOT,np,trace,FRAME
from concurrent.futures import ThreadPoolExecutor

folder=RUNS/DEFAULT
out=ROOT/'Evidence'
out.mkdir(exist_ok=True)
status=['flying','caught','off_target','hard_landing','unstable','tower_strike','lost_control','timed_out']

def write(name,header,rows):
    count=0
    with (out/name).open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f)
        w.writerow(header)
        for r in rows:
            assert len(r)==len(header)
            w.writerow(r)
            count+=1
    print(name,count,'rows')
    return count

def timeline(name,**opts):
    s=settings(opts)
    g,c=s['g'],s['c']
    log,m=trace(g,c,s['mode'],s['program'])
    data=log.copy().round(9).tolist()
    write(name+'.csv',FRAME,data)
    return log,m

def events(a):
    changes=np.flatnonzero(np.diff(a[:,40]))
    for j,k in enumerate(changes):
        stop=changes[j+1] if j+1<len(changes) else len(a)-1
        hidden=int(a[k+1,40])
        match=np.flatnonzero(a[k+1:stop+1,20]==hidden)
        tick=k+1+int(match[0]) if len(match) else None
        yield (j+1,k,k/50,90*hidden,90*int(a[k,20]),tick/50 if tick else '',(tick-k)/50 if tick else '',int(bool(tick)))

def table():
    for file,keys in [('verification',['normal','rewired','frozen','disconnected','stress']),
                      ('gauntlet',[f'{s}_{tag}' for s in ['three','eight','forty'] for tag in ['stats','frozen']])]:
        with np.load(folder/(file+'.npz')) as z:
            for condition in keys:
                for i,row in enumerate(z[condition],1):
                    caught,score,t,miss,drift,descent,tilt,reason,h,error,first,match,fuel,twitch=row[:14]
                    yield [condition,i,int(caught),status[int(reason)],round(t,2),round(miss,7),round(drift,7),
                        round(descent,7),round(tilt,7),round(first,2) if first>=0 else '',
                        round(match,2) if match>=0 else '',round(1000*error,6),
                        int(row[14]) if len(row)>14 else '',int(row[15]) if len(row)>14 else '']

def main():
    assert write('Test-results.csv',['condition','trial','caught','verdict','seconds','offset_m','horizontal_speed_m_s','descent_m_s','tilt_deg','first_change_s','first_match_s','peak_socket_residual_mm','changes_seen','intervals_matched'],table())==15360
    hist=read(folder/'progress.json')
    fields=[k for k in hist[0] if k!='weights']
    assert write('Training.csv',fields,([v[k] for k in fields] for v in hist))==161
    with np.load(folder/'gen000.npz') as z:
        pts=z['stats'][:,0]
    assert write('First-flights.csv',['pilot','end_s','verdict','pin_offset_m','tilt_deg'],
        ([i,round(s[2],2),status[int(s[7])],round(s[3],6),round(s[6],6)] for i,s in enumerate(pts,1)))==10000
    a,p=timeline('Flight-0906',seed=906,turn=2)
    b,q=timeline('Flight-0906-fixed',seed=906,turn=2,mode=1)
    assert np.array_equal(a[:137],b[:137])
    c,r=timeline('Trial-0046',suite='forty',trial=46)
    d,u=timeline('Trial-0046-fixed',suite='forty',trial=46,mode=1)
    assert p['caught'] and r['caught'] and not q['caught'] and not u['caught']
    assert round(p['identified']-p['swapped'],2)==.04 and round(r['miss']*100,1)==3.5
    ev=list(events(c))
    assert len(ev)==40 and sum(v[-1] for v in ev)==38
    write('Trial-0046-switches.csv',['switch','tick','time_s','actual_deg','previous_estimate_deg','first_match_s','latency_s','matched'],ev)
    _,m=timeline('Stress-0821',suite='stress',trial=821)
    assert m['reason']==4 and round(m['degrees'],2)==4.16
    for name in ['report.json','gauntlet.json']:
        shutil.copyfile(folder/name,out/name)
    for name in ['forty','wind','reverse']:
        p=ROOT/'.staging'/('check-'+name+'.csv')
        if p.exists():shutil.copyfile(p,out/('Browser-'+name+'.csv'))
    print('First switch at',pstr(a),'and 40-switch control lost at',u['seconds'])
def pstr(a):
    x=list(events(a))[0]
    return f"{x[2]} s, matched at {x[5]} s"
if __name__=='__main__':main()
