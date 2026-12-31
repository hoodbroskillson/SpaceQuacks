"""Independent reader for the expanded fixed-start study. Never adjust the pilots from these results."""
import argparse, hashlib, io, csv, json, sys, itertools
from pathlib import Path
from functools import lru_cache

import numpy as np
from scipy.special import betaincinv

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
PARENT=ROOT/'Evidence/Storm/Cradle/Reflex/Replication'
sys.path.insert(0,str(ROOT/'tests'))
from replication_audit import limits,synthetic,D,DEN

def load(f):return json.loads(f.read_bytes())
def sha(path):
    with path.open('rb') as fh:return hashlib.file_digest(fh,'sha256').hexdigest()
def write(f,b,first):
    if first and not f.exists():
        with f.open('xb') as stream:stream.write(b)
    assert f.read_bytes()==b,f
design=load(HERE/'design.json')
modes=design['settings']+design['bounds']
assert modes==['nominal','half','quarter','lowFriction','stiff','shared','separate']
n=design['starts']
assert n==65536 and DEN==design['alphaDenominator']==4320 and design['margin']==1/200

def validate(words):
    # Read the compact violation masks without calling the simulator.
    assert words.dtype==np.dtype('<u4') and words.shape[-1]==5
    assert not np.any(words>>23)
    hold=(words&1)!=0
    new=(words&2)!=0
    absent=(words&4)!=0
    assert np.array_equal(hold,(words>>2)==0)
    assert np.array_equal(new,(words&((1<<3)|(1<<15)))!=0)
    assert np.all((words&1020)==(words[...,:1]&1020))
    assert np.all((words&(1<<10))==(words[...,:1]&(1<<10)))
    assert not (absent&new).any()
    assert np.all(words[absent]==(4|(1<<10)|(1<<14)))
    return (words&7).astype('u1')

def extremes(base,pilot):
    h=(pilot==1).astype('i1')
    b=(base==1).astype('i1')
    difference=h-b
    pair=difference.min(1)
    separated=h.min(1)-b.max(1)
    assert np.all(separated<=pair) and np.all(pair[:,None]<=difference)
    assert np.array_equal(pair==1,(difference==1).all(1))
    assert np.array_equal(pair==-1,(difference==-1).any(1))
    assert np.array_equal(separated,difference[:,0]-(h[:,0]>h.min(1)).astype('i1')-(b[:,0]<b.max(1)).astype('i1'))
    outcomes=[(difference==1),(difference==-1)]
    shared=[pair==1,pair==-1]
    independent=[separated==1,separated==-1]
    for bit in [2,4]:
        a=(pilot&bit)>0
        c=(base&bit)==0
        outcomes.append(a&c)
        shared.append((a&c).any(1))
        independent.append(a.any(1)&c.any(1))
    return np.concatenate([np.stack(outcomes,axis=-1),np.stack(shared,axis=-1)[:,None],
                           np.stack(independent,axis=-1)[:,None]],axis=1)

def boundaries():
    synthetic()
    truth=np.array(list(itertools.product([0,1],repeat=10)),dtype='u1')
    a,b=truth[:,:5],truth[:,5:]
    v=extremes(a,b)
    for i in range(1024):
        p,q=map(list,(map(int,a[i]),map(int,b[i])))
        cases=[q[j]-p[j] for j in range(5)]
        cases.extend([min(cases),min(x-y for x in q for y in p)])
        for j,x in enumerate(cases):
            assert v[i,j].tolist()==[x==1,x==-1,False,False]
    # All binary patterns for each typed risk, plus their combinations on two settings.
    for flag in [2,4]:
        rows=extremes(a*flag,b*flag)
        for i in range(1024):
            event=[bool(b[i,j]) and not bool(a[i,j]) for j in range(5)]
            expect=event+[any(event),any(b[i]) and not all(a[i])]
            assert list(rows[i,:,2 if flag==2 else 3])==expect
    codes=[0,1,2,4,6]
    rows=np.array(list(itertools.product(codes,repeat=4)),dtype='u1')
    a,b=[rows[:,order] for order in ([0,1,0,0,1],[2,3,2,2,3])]
    v=extremes(a,b)
    for i in range(625):
        for j,bits in enumerate((2,4)):
            f=lambda x,y:bool(y&bits) and not bool(x&bits)
            assert bool(v[i,5,2+j])==any(f(x,y) for x,y in zip(a[i],b[i]))
            assert bool(v[i,6,2+j])==any(f(x,y) for x in a[i] for y in b[i])
    matrix=np.array([[1]*5,[8+2]*5,[4+(1<<10)+(1<<14)]*5,[1<<13]*5,[2+(1<<15)]*5],dtype='<u4')
    assert validate(matrix).tolist()==[[x]*5 for x in (1,2,4,0,2)]
    for i,corrupt in enumerate([0,1<<3,4,1|(1<<12),1<<15,1<<24,2|(1<<9),1<<10]):
        q=matrix.copy()
        q[i%5,2]=corrupt
        try:validate(q)
        except AssertionError:continue
        raise ValueError('Damaged mask was accepted')
    print('PASS 1,024 vote patterns, 2,048 single risk patterns, 625 combined patterns, exact tails and damaged records')

@lru_cache(None)
def bracket(k,upper_only=False):
    # The main project brackets each endpoint between adjacent /100,000,000
    # values using integer CDF inequalities. Cross-check with beta quantiles.
    u=limits(k,n,upper_only)
    top=u if upper_only else u[1]
    x=1. if k==n else float(betaincinv(k+1,n-k,1-1/DEN))
    assert top-1-1e-6<=x*D<=top+1e-6
    if not upper_only:
        y=0. if k==0 else float(betaincinv(k,n-k+1,1/DEN))
        assert u[0]-1e-6<=y*D<=u[0]+1+1e-6
    return u

def interval(row):
    g,l,c,m=map(int,row)
    a,b=bracket(g)
    d,e=bracket(l)
    x=bracket(c,True)
    y=bracket(m,True)
    return dict(net=[a-e,b-d],risk=[x,y],counts=[g,l,c,m],limits=[a,b,d,e,x,y])

def grade(group):
    z,q=group['net'][0],max(group['risk'])
    return (z*200>D and q*200<=D,z*200>-D and q*200<=D)

def mixes(left,right):
    data=[]
    for fraction in range(101):
        arr=[(100-fraction)*a+fraction*b for a,b in zip(left['net']+left['risk'],right['net']+right['risk'],strict=True)]
        ok=arr[0]*2>D and max(arr[2:])*2<=D
        data.append([fraction,*arr,int(ok)])
    return data

def collect():
    lock=load(HERE/'lock.json')
    assert lock['plan']==sha(HERE/'design.json') and lock['script']==sha(HERE/'replicate.py')
    assert lock['lock']==sha(PARENT/'lock.json')
    for k,v in lock['parent'].items():assert v==sha(PARENT/k)
    for k,v in lock['inputs'].items():assert v==sha(ROOT/'research'/k)
    original=load(PARENT/'verification.json')
    assert original['source']==sha(PARENT/'result.json')
    result=dict(design=lock['plan'],sha256=sha(HERE/'outcomes.npz'),reader=sha(Path(__file__)),parent=lock['parent'],
        originalAudit=sha(ROOT/'tests/replication_audit.py'),starts=n,approaches=n*6,records=n*30,
        probabilityDenominator=D,tailDenominator=DEN,checks=len(modes)*2*2*6,groups={},summary={})
    assert result['checks']==168 and result['checks']*20<DEN
    with np.load(HERE/'outcomes.npz',allow_pickle=False) as archive,np.load(PARENT/'outcomes.npz',allow_pickle=False) as original_data:
        assert set(archive.files)=={'normal','reversal','raw'}
        assert archive['raw'].shape==(1024,) and len(set(archive['raw']))==1024
        for weather in design['weather']:
            word=archive[weather]
            assert word.shape==(n,3,5)
            codes=validate(word)
            old=original_data[weather]
            np.testing.assert_array_equal(old,codes[:,:,0])
            chosen=original_data[weather+'_reading'][:,3]==1
            np.testing.assert_array_equal(word[:,2],np.where(chosen[:,None],word[:,1],word[:,0]))
            summary=dict(holds=(codes==1).sum(0).tolist(),contacts=((codes&2)!=0).sum(0).tolist(),
                         missing=((codes&4)!=0).sum(0).tolist(),simulated=int(((word&(1<<10))==0).sum()))
            result['summary'][weather]=summary
            panels=result['groups'][weather]={}
            for idx,key in enumerate(design['comparisons']):
                exam=extremes(codes[:,idx],codes[:,2])
                assert exam.shape==(n,7,4)
                assert not np.any(exam[:,:,0]&exam[:,:,1])
                tally=exam.sum(axis=0)
                trials={k:interval(z) for k,z in zip(modes,tally,strict=True)}
                assert trials['nominal']==original['groups'][weather][key]
                pilots=summary['holds']
                for j in range(5):
                    assert pilots[2][j]-pilots[idx][j]==tally[j,0]-tally[j,1]
                panels[key]=trials
            print('PASS nominal agreement and integer bounds for',weather,flush=True)
    tests=result['tests']={}
    for k in design['comparisons']:
        tests[k]={}
        for mode in modes:
            left,right=[result['groups'][name][k][mode] for name in design['weather']]
            target=mixes(left,right)
            first=next((v[0] for v in target if v[-1]),None)
            if mode=='nominal' and k=='Reflex-Level':
                assert first==original['first']==6 and target==original['mixtures']
            a,b=grade(left)[1],grade(right)[0]
            tests[k][mode]=dict(normal=a,reversal=b,both=a and b,firstPercent=first)
    return result

def csv_bytes(r):
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(['weather','comparison','setting','pairs','gained','lost','addedContact','addedMissing','net',
                'netLow_pp','netHigh_pp','additionalContactUpper_pct','additionalMissingUpper_pct','passesEndpoint','firstMix_pct'])
    for weather in design['weather']:
        for k in design['comparisons']:
            for m in modes:
                z=r['groups'][weather][k][m];s=r['tests'][k][m]
                fmt=[f'{v*100/D:.6f}' for v in z['net']+z['risk']]
                w.writerow([weather,k,m,n,*z['counts'],z['counts'][0]-z['counts'][1],*fmt,int(s[weather]),
                            '' if s['firstPercent'] is None else s['firstPercent']])
    return buf.getvalue().encode()

if __name__=='__main__':
    if not __debug__:raise ValueError('Run without optimization.')
    parser=argparse.ArgumentParser()
    parser.add_argument('--self-test',action='store_true')
    parser.add_argument('--record',action='store_true')
    args=parser.parse_args()
    boundaries()
    if not args.self_test:
        report=collect()
        data=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode()
        write(HERE/'results.json',data,args.record)
        write(HERE/'settings.csv',csv_bytes(report),args.record)
        print('PASS counters, every nominal interval, 168 tail checks and 1,414 mixture calculations')
        for k,z in report['tests']['Reflex-Level'].items():print(k,z['normal'],z['reversal'],z['firstPercent'])
