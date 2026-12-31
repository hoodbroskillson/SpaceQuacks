"""Secondary retrospective WT1 forecast experiment. Does one more signal help?
These N m errors are never used in an aircraft policy or its certificate.
"""
from audit import *
import math

LEADS=[25,63,125,188,250]
WINDOW=25
LATENCY=5
STEP=25
def allocation():
    plan={}
    for (name,lo,hi) in GROUPS+[('Greedy',592,640)]:
        for j,key in enumerate([k for k in IDS if lo<=k<=hi]):
            if key in plan:raise ValueError('Double split')
            plan[key]=(name,('fit','test','fit','band')[j%4])
    require(set(plan)==set(IDS),'Missing operating case')
    return plan

def history(key):
    with h5py.File(CACHE/f'{key}.nc','r') as f:
        wt=f['WTsData/WT1']
        fast='FA' in wt['Tower']
        axes=('FA','SS') if fast else ('NS','EW')
        y=np.stack([wt['Tower/'+a][:15000] for a in axes],axis=1)
        x=f['WindTunnelData/PitotVelocity'][:15000]
        rotor=wt['RotorSpeed'][:15000]
        yaw=np.deg2rad(wt['Yaw'][:15000])
        phase=np.deg2rad(wt['Azimuth'][:150000:10])
        pitch=wt['Pitch/Blade1'][:15000]
        require(all(len(m)==15000 for m in [y,x,rotor,yaw,phase,pitch]),'Channel length')
    return x,y,rotor,yaw,phase,pitch,int(fast)

def lag_mean(v,index,width):
    return v[index[:,None]-np.arange(width)].mean(axis=1)

def design(raw,lead):
    x,y,r,yaw,az,theta,mode=raw
    # Command normally issued at k. Latest usable input k-5 (20 ms).
    k=np.arange(7500,15000-max(LEADS)-WINDOW+1,STEP)
    at=k-LATENCY
    features=[]
    for d in [0,5,10,20,40,80,125,200,300,500]:
        features.append(lag_mean(y,at-d,5))
    for d in [0,50,125,250]:
        features.append(lag_mean(y,at-d,50))
    features+=[r[at,None],np.sin(yaw[at,None]),np.cos(yaw[at,None]),theta[at,None],
        np.sin(az[at,None]),np.cos(az[at,None]),np.sin(3*az[at,None]),np.cos(3*az[at,None]),np.full((len(k),1),mode)]
    z=np.column_stack(features)
    # Project the 0.1 s target midpoint back by a fixed 0.70 s transit.
    # Later targets use the latest permitted trailing measurement.
    index=np.minimum(k+lead+WINDOW//2-175,at)
    u=lag_mean(x,index,25)
    u0=lag_mean(x,at,500)
    travel=np.column_stack([z,u,u-u0])
    fir=np.column_stack([travel]+[lag_mean(x,at-d,10) for d in range(0,376,10)])
    target=y[k[:,None]+lead+np.arange(WINDOW)].mean(axis=1)
    valid=np.isfinite(fir).all(axis=1)&np.isfinite(target).all(axis=1)
    return dict(local=z[valid],travel=travel[valid],preview=fir[valid],y=target[valid],tick=k[valid],dropped=int((~valid).sum()))

def model(records,keys,column):
    X=np.vstack([records[k][column] for k in keys])
    y=np.vstack([records[k]['y'] for k in keys])
    center=X.mean(0)
    unit=np.maximum(X.std(0),1.e-8)
    x=(X-center)/unit
    y0=y.mean(0)
    w=np.linalg.solve(x.T@x+len(x)*.003*np.eye(x.shape[1]),x.T@(y-y0))
    return lambda z:((z-center)/unit)@w+y0

def run():
    schedule=allocation()
    require((OUT/'audit.json').exists(),'Run complete archive audit first')
    raw={i:history(i) for i in IDS}
    rows=[];trial=[]
    splits={s:[k for k,v in schedule.items() if v[1]==s] for s in ('fit','band','test')}
    for lead in LEADS:
        records={i:design(raw[i],lead) for i in IDS}
        for col in ['local','travel','preview']:
            fn=model(records,splits['fit'],col)
            peaks=[];sq=[];signed=[];per=[];hold=[];drops=0
            for phase,keys in splits.items():
                if phase=='fit':continue
                for k in keys:
                    r=records[k]
                    if len(r['y'])<200:raise ValueError(f'Too few finite targets in {k}, {len(r["y"])}')
                    pred=fn(r[col])
                    err=pred-r['y']
                    require(np.isfinite(err).all(),'Nonfinite forecast')
                    e=np.sqrt(np.mean(err**2,0))
                    top=float(np.max(np.abs(err)))
                    peakerror=np.abs(r['tick'][np.argmax(abs(pred),axis=0)]-r['tick'][np.argmax(abs(r['y']),axis=0)])*.004
                    trial.append(dict(id=k,lead_ms=4*lead,arm=col,role=phase,sweep=schedule[k][0],
                            axes='FA/SS' if raw[k][-1] else 'NS/EW',targets=len(err),dropped=r['dropped'],
                            first_RMSE=e[0],second_RMSE=e[1],max_abs=top,
                            first_peak_time_error=peakerror[0],second_peak_time_error=peakerror[1]))
                    if phase=='band':peaks.append(top)
                    if phase=='test':
                        sq.append(err*err);signed.append(err);hold.append(top)
                        per.append(np.sqrt(np.mean(err**2)))
                        drops+=r['dropped']
            r=math.ceil(.9*(len(peaks)+1))
            rad=float(sorted(peaks)[r-1])
            xy=np.sqrt(np.vstack(sq).mean(0))
            report=dict(lead_ms=lead*4,arm=col,fit_records=len(splits['fit']),cal_records=len(peaks),
                test_records=len(hold),test_targets=sum(map(len,sq)),dropped=drops,
                first_RMSE=xy[0],second_RMSE=xy[1],mean_record_RMSE=float(np.mean(per)),
                median_record_RMSE=float(np.median(per)),maxAbsBand=rad,
                whole_records_covered=int((np.array(hold)<=rad).sum()))
            rows.append(report)
    csvfile('prediction.csv',rows)
    csvfile('prediction-details.csv',trial)
    (OUT/'split.json').write_text(json.dumps(splits,indent=2)+'\n')
    for r in rows:print(r['lead_ms'],r['arm'],round(r['mean_record_RMSE'],4),r['whole_records_covered'])
if __name__=='__main__':run()
