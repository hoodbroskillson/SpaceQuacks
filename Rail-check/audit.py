"""Independently recount the five-setting rail check, including all failed starts."""
import sys,io,csv,struct,json,base64,gzip,hashlib,math
from pathlib import Path
import numpy as np
from replay import D,PLAN,ROOT,HERE,SOURCE,sha,encoded,fingerprint
TEMP=ROOT/'.staging'/'rail'
REASONS=['Held','Missing handoff','Closing arm','Blocked contact','Entry limits','Pin heights','One rail missing',
         'Rail too late','Loads too far apart','Support lost','Excess force','Rail travel','Penetration','Rebound','Swing','Escape']
TITLES={'trim':'Early vs late trim','gust':'Mixed · normal wind','flip':'Mixed · reversal',
        'normal':'Reflex · normal wind','reversal':'Reflex · reversal','honest':'Honest sensor',
        'sensor':'Reversed sensor','forecast':'Forecast vs local'}
LABELS={'LateTrim':'Late trim','Level':'Early trim','RigForecast':'Rail forecast','RigCheck':'Rail check',
        'Reflex':'Reflex','Mixed':'Mixed','A':'Local A','F':'Forecast F'}
def percentile(row):
    return f"{100*row['net']/row['n']:.3f}"
def metrics(arr,s,missing):
    c=arr
    assert c.shape[1:]==(2,5,26)
    assert np.isfinite(c).all()
    assert np.isin(s,[0,1,2,3]).all()
    m=np.broadcast_to(missing[:,:,None],c.shape[:3])
    np.testing.assert_array_equal(m,c[...,1]==0)
    np.testing.assert_array_equal(s==3,missing)
    assert not np.any(c[m]) and not np.any(c[...,25])
    for j in range(1,5):
        np.testing.assert_array_equal(c[:,:,j,1:11],c[:,:,0,1:11])
    hit=np.broadcast_to(np.isin(s,[1,2])[:,:,None],m.shape)
    present=c[...,1]>0
    sim=c[...,10]>0
    assert not np.any(sim&m)
    entry=present&np.all(c[...,4:10]<[1.30,1.80,3.20,.42,.070,.13],axis=3)
    np.testing.assert_array_equal(entry,c[...,3]>0)
    first,last=c[...,11:13].min(3),c[...,11:13].max(3)
    both=sim&(first>=0)&(last<=.75)&(last-first<=.5)
    np.testing.assert_array_equal(both,c[...,22]==1)
    support=both&(c[...,16]>=.50)&(c[...,21]==0)&(c[...,24]==0)&(c[...,13:15].max(3)<=4)&(
       c[...,17]<=1.10)&(c[...,18]<=.10)&(c[...,19]<=1.60)&(c[...,20]<=1.85)
    np.testing.assert_array_equal(support,c[...,23]==1)
    assert not np.any(entry&~sim)
    np.testing.assert_array_equal(entry&support,c[...,0]==1)
    held=entry&support&~hit&~m
    touch=hit|(c[...,21]==1)
    assert not np.any(held&(touch|m))
    flags=held.astype(np.uint8)+2*touch.astype(np.uint8)+4*m.astype(np.uint8)
    reason=np.select([m,hit,c[...,21]>0,c[...,7]>=.42,~entry,first<0,last>.75,last-first>.5,
             c[...,16]<.5,c[...,13:15].max(3)>4,c[...,17]>1.10,c[...,18]>.10,c[...,19]>1.60,c[...,20]>1.85,c[...,24]>0],
             [1,2,3,5,4,6,7,8,9,10,11,12,13,14,15],default=0)
    np.testing.assert_array_equal(reason==0,held)
    # Times use the exact common clock for all three step sizes. A negative
    # first load denotes no measured engagement within the 1.8 s window.
    dt=np.rint(c[...,[11,12,16]]*1600)
    assert np.max(np.abs(c[...,[11,12,16]]*1600-dt))<1e-8
    dt=np.where(sim[...,None],dt,-1)
    dt[dt<0]=-1
    assert np.all(dt<=2880)
    gap=np.rint(c[...,7]*1000)
    assert np.min(gap)>=0 and np.max(gap)<65535
    gap[m]=65535
    data=np.zeros(held.shape,dtype=[('status','u1'),('reason','u1'),('times','<i2',(3,)),('gap','<u2')])
    data['status']=flags;data['reason']=reason;data['times']=dt;data['gap']=gap
    assert data.itemsize==10
    return flags,data
def counts(u):
    h=u==1
    n=len(u)
    baseline=h[:,0];pilot=h[:,1]
    gains=pilot&~baseline;losses=baseline&~pilot
    extra=(((u[:,1]&2)>0)&((u[:,0]&2)==0))
    gone=(((u[:,1]&4)>0)&((u[:,0]&4)==0))
    d=pilot.astype(np.int8)-baseline.astype(np.int8)
    early=pilot[:,0]&~pilot.all(1)
    late=~baseline[:,0]&baseline.any(1)
    independent=pilot.min(1).astype(np.int8)-baseline.max(1).astype(np.int8)
    floor=d.min(1)
    debit=d[:,0]-early.astype(np.int8)-late.astype(np.int8)
    np.testing.assert_array_equal(independent,debit)
    assert np.all(debit<=floor) and np.all(floor[:,None]<=d)
    rows=[]
    for j,mode in enumerate(PLAN['settings']):
        row=dict(mode=mode,n=n,baseline=int(baseline[:,j].sum()),pilot=int(pilot[:,j].sum()),
          gain=int(gains[:,j].sum()),loss=int(losses[:,j].sum()),net=int(d[:,j].sum()),
          newContacts=int(extra[:,j].sum()),newMissing=int(gone[:,j].sum()),
          statusChanges=int(np.sum(np.any(h[:,:,j]!=h[:,:,0],axis=1))))
        assert row['pilot']-row['baseline']==row['net']==row['gain']-row['loss']
        rows.append(row)
    worst=min(r['net'] for r in rows)
    summary=dict(n=n,nominal=rows[0]['net'],common=worst,pair=int(floor.sum()),independent=int(debit.sum()),
        pilotExposed=int(early.sum()),baselineExposed=int(late.sum()),additionalContacts=int(extra.any(1).sum()),
        additionalMissing=int(gone.any(1).sum()),stableGains=int(gains.all(1).sum()),possibleLosses=int(losses.any(1).sum()),
        baselineChanged=int((baseline.min(1)!=baseline.max(1)).sum()),pilotChanged=int((pilot.min(1)!=pilot.max(1)).sum()),
        affectedPairs=int(np.sum(np.any(h!=h[:,:,0,None],axis=(1,2)))))
    q=summary
    assert q['independent']==q['nominal']-q['pilotExposed']-q['baselineExposed']
    assert q['independent']<=q['pair']<=worst<=q['nominal']
    assert q['pair']==q['stableGains']-q['possibleLosses']
    return summary,rows,floor,debit
def project(quiet=False,partial=False):
    TEMP.mkdir(exist_ok=True,parents=True)
    marker=fingerprint()
    assert encoded(marker)==(D/'lock.json').read_bytes()
    log=None if partial else json.loads((D/'integration.json').read_text())
    panels={}
    projection=io.StringIO()
    scores=io.StringIO(newline='')
    rows=csv.writer(scores)
    rows.writerow(['panel','setting','pairs','baseline','candidate','baselineHolds','candidateHolds','gains','losses',
                   'netHolds','netPercentagePoints','additionalContacts','additionalMissing','pairsChanged'])
    for i,(name,src,wind,base,test,n,subset,film) in enumerate(PLAN['rows']):
        f=D/(name+'.npz')
        if not f.exists() and partial:continue
        if log:
            z=log[name]
            assert z['sha256']==sha(f) and z['pairs']==n and z['reportedEarlier']==subset
        with np.load(f,allow_pickle=False) as a:
            assert a['arms'].tolist()==[base,test] and a['modes'].tolist()==PLAN['settings']
            c=a['contacts'];s=a['sweep'];missing=a['missing']
            with np.load(SOURCE/(src+'.npz'),allow_pickle=False) as original:
                np.testing.assert_array_equal(a['digest'],original['digest'])
                idx=[original['arms'].tolist().index(k) for k in [base,test]]
                if wind is None:
                    prior=original['contact'][:,idx]
                    np.testing.assert_array_equal(s,original['sweep'][:,idx,0])
                else:
                    prior=original['contact'][:,wind][:,idx,0]
                    with np.load(SOURCE/'Approach/hard.npz') as approach:
                        np.testing.assert_array_equal(s,approach['sweep'][:,wind][:,idx,0])
                np.testing.assert_array_equal(c[:,:,0],prior)
        if log:
            assert z['missing']==int(missing.sum()) and z['integrated']==int(c[...,10].sum())
        flags,raw=metrics(c,s,missing)
        q,table,lo,ind=counts(flags)
        assert q['n']==n
        if wind is None:
            p=json.loads((SOURCE/(src.split('/')[0]+'/result.json')).read_text())['groups'][src.split('/')[1]]
            ref=p['pairs'][test+'-'+base]
            assert table[0]['gain']==ref['gain'] and table[0]['loss']==ref['loss']
            assert table[0]['newContacts']==ref['addedContacts'] and table[0]['newMissing']==ref['addedMissing']
        for v in table:
            rows.writerow([name,v['mode'],n,base,test,v['baseline'],v['pilot'],v['gain'],v['loss'],v['net'],percentile(v),
                 v['newContacts'],v['newMissing'],v['statusChanges']])
        print(i+1,n,q['nominal'],q['common'],q['pair'],q['independent'],q['pilotExposed'],q['baselineExposed'],
              q['additionalContacts'],q['additionalMissing'],*[v['net'] for v in table],file=projection)
        encodedPair=flags[:,0]*8+flags[:,1]
        for k in range(n):print(k+1,*encodedPair[k],lo[k],ind[k],file=projection)
        panels[name]=dict(title=TITLES[name],base=LABELS[base],candidate=LABELS[test],film=film,counts=q,modes=table,
            compressed=base64.b64encode(gzip.compress(raw.tobytes(),compresslevel=6,mtime=0)).decode(),
            sha256=hashlib.sha256(raw.tobytes()).hexdigest())
        if not quiet:print(name,[v['net'] for v in table],q['pair'],q['independent'],q['additionalContacts'],q['additionalMissing'],flush=True)
    if partial:return panels
    assert sum(v['counts']['n'] for v in panels.values())==38912
    assert len(projection.getvalue().splitlines())==38920
    (TEMP/'ledger.txt').write_bytes(projection.getvalue().encode())
    (TEMP/'panels.json').write_bytes(json.dumps(dict(panels=panels,reasons=REASONS,settings=PLAN['definition']),separators=(',',':')).encode())
    (HERE/'conditions.csv').write_bytes(scores.getvalue().encode())
    summary={k:{a:b for a,b in v.items() if a!='compressed'} for k,v in panels.items()}
    (HERE/'summary.json').write_bytes(encoded(summary))
    return panels
if __name__=='__main__':
    if not __debug__:raise ValueError('Run with assertions')
    project(partial='--partial' in sys.argv)
