"""Validated bridge for the 120 ms local decision."""
from gust_study import *
LIB=ct.CDLL(str(TEMP/('reflex.dll' if os.name=='nt' else 'reflex.so')))
for key,target in [('init',SIM/'cockpit.xml'),('cradle_init',HERE/'cradle.xml')]:
    f=getattr(LIB,key);f.argtypes=[ct.c_char_p];f.restype=I
    if not f(str(target).encode()):raise ValueError('Cannot load game model')
LIB.reflex_batch.argtypes=[I,I,I,D,D,IA,D,IA,D,D,D,I,I,D,D,D,D,D,ct.c_void_p]
LIB.reflex_batch.restype=None
REFLEX=CAPTURE/'Reflex'
REFLEX.mkdir(exist_ok=True)
def rules(weights,cap=10.,weak=0.):
    a=np.atleast_2d(weights);n=len(a)
    if a.shape!=(n,10):raise ValueError('Weights')
    base,_=starting()
    policy=np.tile(base,(n,1))
    policy[:,0]=9;policy[:,2]=cap;policy[:,3]=weak;policy[:,16:]=a
    return policy

def perform(w,cfg,settings=1,*,reuse=False,record=False):
    n=len(w);m=len(cfg)
    if not (1<=n<=1024 and 1<=m<=128 and 1<=JOBS<=64 and type(settings)==int and 1<=settings<=5):
        raise ValueError('Invalid batch')
    if record and (reuse or n*m>64):raise ValueError('Use short, complete runs for recordings')
    if not (np.isin(w.kinds,[0,1,2]).all() and np.isin(w.swaps,[0,1,2,3,4]).all()):raise ValueError('Weather')
    def arr(x,shape,dtype=float):
        if np.shape(x)!=shape or not np.isfinite(x).all() or np.max(np.abs(x))>1e5:raise ValueError('Input range')
        return np.ascontiguousarray(x,dtype=dtype)
    cfg=arr(cfg,(m,NC))
    if not np.isin(cfg[:,0],[1,7,8,9]).all() or not (cfg[:,1]==1).all():raise ValueError('Controller')
    if not np.all((cfg[:,2:4]>=0)&(cfg[:,2:4]<=10)):raise ValueError('Thresholds')
    if np.any(cfg[cfg[:,0]!=9,2:4]):raise ValueError('Thresholds without decision')
    g=np.zeros((n,m,len(FIELDS)));s=np.zeros((n,m,9));h=np.zeros((n,m,11));c=np.zeros((n,m,settings,len(DETAILS)))
    o=np.zeros((n,m,4));frames=np.zeros((n,m,1051,len(FRAME))) if record else None
    _,trim=starting()
    profile=arr([*trim,0.],(15,))
    LIB.reflex_batch(n,m,JOBS,GENES,arr(w.cases,(n,14)),arr(w.swaps,(n,1050),np.int32),arr(w.field,(n,T,2)),
        arr(w.kinds,(n,),np.int32),arr(w.streams,(n,1,T,NP)),cfg,profile,settings,int(reuse),g,c,s,h,o,
        frames.ctypes.data if record else None)
    if any(not np.isfinite(x).all() for x in (g,c,s,h,o)) or c[...,25].any() or g[...,21:23].any():
        raise ValueError('Unexpected physics or preview use')
    return g,c,s,h,o,frames

def equivalence():
    model,_,_=get_inputs()
    base,trim=starting()
    rng=np.random.default_rng(982613)
    cfg=rules(rng.normal(size=(7,10))*.6,cap=[10.,0.,.67,.22,1.,.1,.3],weak=.12)
    cfg[0,3]=0.;cfg[1,3]=10.
    snapshot=cfg[0].copy()
    snapshot[:4]=7,1,0,0
    pilots=np.vstack([base,snapshot,cfg])
    rows=0
    for k in range(12):
        w,_=histories(982614+k,6,k%3!=1,model)
        if k%2:change(w,np.arange(len(w))%3!=0)
        full=perform(w,pilots,record=True)
        fast=perform(w,pilots,reuse=True)
        for x,y in zip(full[:5],fast[:5]):np.testing.assert_array_equal(x,y)
        for array in [*full[:4],full[-1]]:
            np.testing.assert_array_equal(array[:,0],array[:,3])
            np.testing.assert_array_equal(array[:,1],array[:,2])
        original=react(w,pilots[:2],np.tile(trim,(2,1)),record=True)
        for x,y in zip(original,[*full[:4],full[-1]]):np.testing.assert_array_equal(x,y[:,:2])
        rows+=len(w)*len(pilots)
    print('PASS common prefix optimization versus reset, closed and open limits versus original pilots',rows)
if __name__=='__main__':equivalence()
