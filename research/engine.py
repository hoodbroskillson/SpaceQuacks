"""Checked Python boundary for the batched fork-and-replay game."""
import ctypes as ct
import csv, json, os, sys
from pathlib import Path
from dataclasses import dataclass
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
SIM=ROOT/'sim'
OUT=ROOT/'Evidence'/'Storm'
OUT.mkdir(parents=True,exist_ok=True)
TEMP=ROOT/'.staging'
sys.path.insert(0,str(SIM))
import flight as base

T, L, NP, NC, PARAMS = 270, 7, 18, 26, 22
GENES=np.array(json.loads((ROOT/'runs'/'flightline'/'pilot.json').read_text())['weights'])
FIELDS=base.STAT+'''spin tiltMargin strike abort saturated span branch enabled used first maxRate peakUtil gap fitError fitSpeed fitDown split fitOK cross late utilization trimX trimY group'''.split()
COL={key:i for i,key in enumerate(FIELDS)}
FRAME=base.FRAME+'''tick wx wy instantX instantY estX estY trimX trimY enabled fresh previewX previewY sampleAge memoryX memoryY meanX meanY'''.split()
FC={k:i for i,k in enumerate(FRAME)}
assert len(FIELDS)==38 and len(FRAME)==59
JOBS=int(os.getenv('STORM_WORKERS',min(18,os.cpu_count() or 1)))
D=base.D
I=ct.c_int
IA=np.ctypeslib.ndpointer(dtype=np.int32,flags='C_CONTIGUOUS')
STORM=ct.CDLL(str(TEMP/('storm-v2.dll' if os.name=='nt' else 'storm-v2.so')))
STORM.init.argtypes=[ct.c_char_p]
STORM.init.restype=I
if STORM.init(str(SIM/'cockpit.xml').encode())!=1:raise RuntimeError('Cockpit rejected')
STORM.experiment.argtypes=[I,I,I,I,I,D,D,IA,D,IA,D,D,D,ct.c_void_p]
STORM.experiment.restype=None

def write_json(path,data):
    Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')

def spec(mode,p=None,stream=0,mask=0,domain=0):
    v=np.zeros(NC)
    v[:4]=mode,stream,mask,domain
    if p is not None:v[4:4+len(p)]=p
    return v

def empty_stream(n,s=1):
    a=np.zeros((n,s,T,NP))
    a[:,:,:,:3]=-1000
    return a

def inputs(n,seed,difficulty,changes=8):
    c=base.skies(n,seed,False,difficulty)
    swaps=np.zeros((n,1050),np.int32)
    rng=np.random.default_rng(seed+930019)
    # The schedule belongs to the scenario, independent of the controller.
    for j in range(changes):
        frames=rng.integers(86+int(585*j/changes),86+int(585*(j+1)/changes),n)
        turn=rng.integers(1,4,n)
        current=((current if j else 0)+turn)%4
        swaps[np.arange(n),frames]=np.where(current,current,4)
    return c,swaps

@dataclass
class World:
    cases: np.ndarray
    swaps: np.ndarray
    field: np.ndarray
    kinds: np.ndarray
    streams: np.ndarray

    def __len__(self):return len(self.cases)
    def take(self,idx):
        return World(*(x[idx] for x in (self.cases,self.swaps,self.field,self.kinds,self.streams)))

    def fly(self,cfg,trace=False,sub=1,workers=JOBS):
        n=len(self)
        cfg=np.asarray(cfg,float)
        if cfg.ndim<3:cfg=np.broadcast_to(np.atleast_2d(cfg),(n,*np.atleast_2d(cfg).shape))
        arms=cfg.shape[1]
        s=self.streams.shape[1]
        if not n or not arms or (trace and n*arms!=1) or sub not in (1,2,4) or workers<1:
            raise ValueError('Invalid experiment size, trace request or time step')
        def checked(x,shape,dtype=np.float64):
            if x.shape!=shape or not np.isfinite(x).all() or (dtype==np.int32 and (x!=np.rint(x)).any()):
                raise ValueError(f'Malformed {x.shape}, expected {shape}')
            return np.ascontiguousarray(x,dtype)
        c=checked(self.cases,(n,14))
        sw=checked(self.swaps,(n,1050),np.int32)
        weather=checked(self.field,(n,T,2))
        env=checked(self.kinds,(n,),np.int32)
        pre=checked(self.streams,(n,s,T,NP))
        rules=checked(cfg,(n,arms,NC))
        if (np.abs(pre)>1e6).any() or (np.abs(weather)>1e4).any() or (np.abs(c)>1e6).any():raise ValueError('Unbounded input')
        if sw.min()<0 or sw.max()>4 or env.min()<0 or env.max()>2: raise ValueError('Invalid environment')
        limits=np.array([4,s-1,7,1])
        if (rules[:,:,:4]<0).any() or (rules[:,:,:4]>limits).any() or (rules[:,:,:4]!=np.rint(rules[:,:,:4])).any():
            raise ValueError('Bad policy flags or missing stream')
        res=np.empty((n,arms,len(FIELDS)))
        log=np.empty((1051,len(FRAME))) if trace else None
        STORM.experiment(n,arms,s,workers,sub,GENES,c,sw,weather,env,pre,rules,res,None if log is None else log.ctypes.data)
        if not np.isfinite(res).all():raise FloatingPointError('Nonfinite game result')
        if trace:
            z=res[0,0]
            log=log[:int(round(z[2]*50))+1].copy()
            if not np.isfinite(log).all():raise FloatingPointError('Nonfinite game trace')
            return log,z
        return res

def archive():
    with np.load(ROOT/'runs'/'flightline'/'verification.npz') as a:
        courses=[a['extreme'][820]]; prefs=[a['stress'][820,:14].copy()]
    programs=[[]]
    with (ROOT/'Evidence'/'Browser-wind.csv').open(encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            if row['correction']!='on': continue
            courses.append(np.fromstring(row['course'],sep=' '))
            prefs.append(np.array(list(row.values())[8:22],float))
            programs.append([list(map(int,p.split('.'))) for p in row['switches_tick_map'].split()])
    n=len(courses)
    swaps=np.zeros((n,1050),np.int32)
    for i,p in enumerate(programs):
        for j,k in p:swaps[i,j]=k
    return World(np.array(courses),swaps,np.zeros((n,T,2)),np.zeros(n),empty_stream(n)),np.array(prefs)

if __name__=='__main__':
    import time
    env,ref=archive()
    s=time.perf_counter()
    m=env.fly([spec(0),spec(1),spec(3,mask=7),spec(0)])
    print('archive elapsed',time.perf_counter()-s,'max archive diff',abs(m[:,0,:14]-ref).max())
    np.testing.assert_allclose(m[:,0,:14],ref,rtol=1e-10,atol=1e-11)
    np.testing.assert_array_equal(m[:,0],m[:,3])
    np.testing.assert_array_equal(m[:,1],m[:,2])
    np.testing.assert_array_equal(m[:,0],m[:,1])
    print('Identical results. Misses',np.flatnonzero(m[:,0,0]==0))
