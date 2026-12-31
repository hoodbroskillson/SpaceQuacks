"""Separate, deliberately selected film material. Never an evaluation set.
Find the clearest visual demonstration of the one-bit change. Do not alter
or refit any pilot. Courses not eligible for any divergence can be skipped.
"""
from decision import DEST,roster,freeze
from trace_rail import *
SEED=903000
BLOCKS=512
N=64
def screened():
    model,p,g=get_inputs()
    rules=roster()
    cfg=[rules['Bypass'],rules['RigCheck']]
    destination=DEST/'filming.json'
    start=time.perf_counter()
    record=dict(freeze=freeze(),source=SEED,blocks=BLOCKS,n=N,eligible=0,nominal=0,
       method='Illustration only. Rank by the worst gap between loaded rails across all five settings. Same weights and time, require clean starts, both hold and accept honestly. Require one policy to lose sustained support under inversion.',good=[])
    for k in range(BLOCKS):
        w,z=histories(SEED+k,N,1,model)
        first=w.streams[:,0,0,:]
        ids=np.flatnonzero((first[:,3]==3)&(first[:,0]>=-6))
        record['eligible']+=len(ids)
        if not len(ids):continue
        v=w.take(ids)
        v.streams[:,:,:,4:]*=-1
        game,x,_,_=paired(v,cfg)
        a,b=x[:,0,0],x[:,1,0]
        late=(a[:,22]==0)|(a[:,16]<.5)
        sel=np.flatnonzero((game[:,0,21]==1)&(game[:,1,21]==0)&(a[:,0]==0)&(b[:,0]==1)&late&(a[:,21]==0)&(a[:,10]==1))
        record['nominal']+=len(sel)
        for i in sel:
            r=v.take([int(i)])
            inv,f,h,logs=paired(r,cfg,5,True)
            if not (np.all(f[0,0,:,0]==0) and np.all(f[0,1,:,0]==1) and not f[...,21].any()):continue
            r.streams[:,:,:,4:]*=-1
            normal,t,points,tracks=paired(r,cfg,5,True)
            if not t[...,0].all() or not normal[:,:,21].all():continue
            for value in (normal,t,points,tracks):np.testing.assert_array_equal(value[0,0],value[0,1])
            gaps=f[0,0,:,11:13].copy()
            gaps[gaps<0]=1.8
            score=np.min(gaps.max(axis=-1)-gaps.min(axis=-1))
            entry=bool(f[0,0,:,3].all())
            data=dict(id=int(k*N+ids[i]+1),passEntry=entry,minGap=float(score),nominalPort=float(f[0,0,0,11]),
                       nominalStar=float(f[0,0,0,12]),dwell=float(f[0,0,0,16]),checked=float(f[0,1,0,16]),
                       late=int((f[0,0,:,22]==0).sum()),maxDwell=float(f[0,0,:,16].max()))
            print('CANDIDATE',data,flush=True)
            record['good'].append(data)
        if k%32==31:print('Screen',k+1,'eligible',record['eligible'],'late misses',record['nominal'],'time',round(time.perf_counter()-start,1),flush=True)
    record['good'].sort(key=lambda a:(a['late']==5,a['passEntry'],a['minGap'],-a['id']),reverse=True)
    record['selected']=record['good'][0]['id'] if record['good'] else None
    print('Story',record['selected'],'from',len(record['good']),'candidates')
    if destination.exists():
        if json.loads(destination.read_text())!=record:raise ValueError('Film controls changed')
    else:write_json(destination,record)
if __name__=='__main__':screened()
