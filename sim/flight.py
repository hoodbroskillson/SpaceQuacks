"""Python interface to the shared MuJoCo simulator used in learning and live flight."""
from pathlib import Path
import ctypes as C
import os, time
import mujoco, numpy as np
DIR=Path(__file__).resolve().parent
ROOT=DIR.parent
STAT='caught score seconds miss drift descent degrees reason height socket_error swapped identified fuel twitch'.split()
FRAME='t x y h vx vy vz pitch bank dp db engine stickX stickY pedal steerX steerY neck yaw foot estimate swapped reason pinX pinY used votes error qneck qpitch qyaw qfoot slideX slideY slideZ pedalAngle tauN tauP tauY tauF hiddenMap'.split()
MODES=['adaptive','frozen','unplugged','manual']
NGENES=26
LIB=C.CDLL(str(DIR/('flight.dll' if os.name=='nt' else 'flight.so')))
D=np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS')
I=C.c_int
P=C.c_void_p
for name,restype,args in [('init',I,[C.c_char_p]),('batch',None,[I,I,I,D,D,I,D]),('trace',I,[D,D,I,D,D]),
                         ('trace_sequence',I,[D,D,I,D,I,D,D]),('start_live',P,[D,D,I]),('close_live',None,[P]),('step_sequence',I,[P,C.c_double,C.c_double,C.c_double,I,I,D])]:
    f=getattr(LIB,name)
    f.argtypes=args
    f.restype=restype
if LIB.init(str(DIR/'cockpit.xml').encode())!=1:raise RuntimeError('Invalid cockpit')
def check(x,n):
    x=np.ascontiguousarray(x,dtype='float64').reshape(-1,n)
    assert len(x) and np.isfinite(x).all()
    return x
def batch(genes,cases,mode=0,jobs=12):
    genes,cases=check(genes,NGENES),check(cases,14)
    out=np.empty((len(genes),len(cases),len(STAT)))
    LIB.batch(len(genes),len(cases),jobs,genes,cases,mode,out)
    assert np.isfinite(out).all()
    return out
def trace(g,c,mode=0,program=()):
    out=np.empty((1051,len(FRAME)));stats=np.zeros(len(STAT))
    if len(program):
        pg=check(program,2)
        if (len(pg)>1050 or (pg!=np.round(pg)).any() or (np.diff(pg[:,0])<=0).any()
            or pg[0,0]<0 or pg[-1,0]>=1050 or pg[:,1].min()<1 or pg[:,1].max()>4):
            raise ValueError('Invalid sequence')
        n=LIB.trace_sequence(check(g,NGENES),check(c,14),mode,pg,len(pg),out,stats)
    else:n=LIB.trace(check(g,NGENES),check(c,14),mode,out,stats)
    return out[:n].copy(),dict(zip(STAT,stats.tolist()))
class Live:
    def __init__(self,g,c,mode=0):
        self.obj=LIB.start_live(check(g,NGENES),check(c,14),mode)
    def step(self,a=0,b=0,p=0,swap=0,ticks=1):
        out=np.empty(len(FRAME))
        if self.obj is None:raise RuntimeError('flight closed')
        LIB.step_sequence(self.obj,a,b,p,swap,ticks,out)
        return out
    def close(self):
        if self.obj:LIB.close_live(self.obj); self.obj=None
    def __del__(self):
        if getattr(self,'obj',None):self.close()
def skies(n,seed,rewire=False,hard=1.):
    rng=np.random.default_rng(seed)
    u=lambda a,b:rng.uniform(a,b,n)
    x=u(22,53)*hard
    y=u(-36,36)*hard
    h=u(245,340)
    return np.column_stack([x,y,-x/9+u(-3,3)*hard,-y/9+u(-3,3)*hard,
            u(-.12,.12)*hard,u(-.12,.12)*hard,h,-np.sqrt(h)*u(2.65,3.30),
            u(-.44,.44)*hard,u(-.44,.44)*hard,u(0,6.28),u(.962,1.038),rng.integers(125,319,n),
            rng.integers(1,4,n) if rewire else np.zeros(n)])
if __name__=='__main__':
    c=skies(2,17)
    g=np.zeros(NGENES)
    a,s=trace(g,c[0])
    print(s,a[-1])
    start=time.time()
    m=batch(np.zeros((60,NGENES)),c)
    print('seconds/120',time.time()-start)
    print(m[0])
