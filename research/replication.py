"""Single fixed-size replication of the existing Reflex rule. No parameter fitting."""
import hashlib, json, time, sys
from pathlib import Path
import numpy as np
from reflex_study import (REFLEX,ROOT,fingerprint,pilots,get_inputs,histories,change,perform,
    equality,metric,contrast,digest,files,scenario_hash)
FOLDER=REFLEX/'Replication'
PLAN=json.loads((ROOT/'research/replication-plan.json').read_text())
def put(path,value,repeat):
    if repeat:
        assert json.loads(path.read_text())==value,path
    else:
        with path.open('xb') as f:f.write((json.dumps(value,indent=2)+'\n').encode())
def lock(freeze=False):
    entries=['research/replication-plan.json','research/replication.py']
    state=dict(parent=fingerprint(),files=files(entries))
    marker=FOLDER/'lock.json'
    if freeze:
        FOLDER.mkdir(exist_ok=True)
        if not marker.exists():put(marker,state,False)
    assert state==json.loads(marker.read_text())
    return digest(marker)

def sample(k,model,cfg):
    n=PLAN['batch']
    w,_=histories(PLAN['seed']+k,n,1,model)
    out={ 'starts':w.cases[:,[6,7,10,11]].copy() }
    a=hashlib.sha256()
    for name in PLAN['weather']:
        if name=='reversal':change(w,np.ones(n,bool))
        a.update(scenario_hash(w).astype('S64').tobytes())
        z=perform(w,cfg)
        for field in z[:5]:
            a.update(field.astype('<f8',copy=False).tobytes())
        opened=equality(z,1)
        g,c,s,h,o,_=z
        if name=='normal':timing=g[:,0,20].copy()
        else:np.testing.assert_array_equal(timing,g[:,0,20])
        good,impact,missing=metric(g,c[:,:,0],s)
        code=good.astype('uint8')+impact.astype('uint8')*2+missing.astype('uint8')*4
        assert np.all((code&1)==good)
        out[name]=code
        out[name+'_reading']=o[:,-1]
    out['hash']=np.array([a.hexdigest()])
    return out

def score(data,stamp):
    out=dict(lock=stamp,groups={},tests=PLAN['starts'])
    primary=[]
    for key in PLAN['weather']:
        flag=data[key]
        holds,impact,missing=((flag&v)!=0 for v in (1,2,4))
        active=int(data[key+'_reading'][:,3].sum())
        q=dict(used=active,pilots={},pairs={})
        for j,name in enumerate(PLAN['pilots']):
            q['pilots'][name]=dict(n=len(flag),held=int(holds[:,j].sum()),contacts=int(impact[:,j].sum()),
                                  missing=int(missing[:,j].sum()))
        for name,other in PLAN['comparisons']:
            i,j=map(PLAN['pilots'].index,[name,other])
            r=contrast(len(flag),holds,impact,missing,i,j,1./PLAN['alphaDenominator'])
            q['pairs'][name+'-'+other]=r
        out['groups'][key]=q
        primary.append(q['pairs']['Reflex-Level'])
    normal,flip=primary
    out['bothCriteria']=normal['noninferior'] and flip['passes']
    out['mixtures']=[]
    for p in range(101):
        x={k:(normal[k]*(100-p)+flip[k]*p)/100 for k in ['net','low','high','contactUpper','missingUpper']}
        x['flipPercent']=p
        x['passes']=x['low']>PLAN['margin'] and max(x['contactUpper'],x['missingUpper'])<=PLAN['margin']
        out['mixtures'].append(x)
    out['first']=next((row['flipPercent'] for row in out['mixtures'] if row['passes']),None)
    return out
def main():
    if not __debug__:raise ValueError('Enable assertions')
    repeat='--repeat' in sys.argv
    assert repeat!=('--freeze' in sys.argv)
    key=lock(not repeat)
    path=FOLDER/'outcomes.npz'
    if not repeat and path.exists():raise ValueError('Use --repeat')
    print('Locked fixed-size replication',key,flush=True)
    model,_,_=get_inputs()
    array,src=pilots()
    assert src==3 and PLAN['starts']==PLAN['blocks']*PLAN['batch']==65536
    cfg=array[[0,src,-1]]
    t=time.monotonic()
    results=[]
    for k in range(PLAN['blocks']):
        results.append(sample(k,model,cfg))
        if (k+1)%32==0:print('Replication',k+1,'of',PLAN['blocks'],'blocks',round(time.monotonic()-t,1),'seconds',flush=True)
    assert key==lock()
    data={name:np.concatenate([r[name] for r in results]) for name in results[0]}
    if repeat:
        with np.load(path,allow_pickle=False) as ref:
            assert set(ref.files)==set(data)
            for name,value in data.items():np.testing.assert_array_equal(ref[name],value)
    else:
        with path.open('xb') as f:np.savez_compressed(f,**data)
    r=score(data,key)
    r['archive']=digest(path)
    put(FOLDER/'result.json',r,repeat)
    for name,q in r['groups'].items():print(name,q['pairs']['Reflex-Level'])
    print('Replication completed. Both criteria met?',r['bothCriteria'],'First percent:',r['first'])
if __name__=='__main__':main()
