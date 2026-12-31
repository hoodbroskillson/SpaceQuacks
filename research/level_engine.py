"""Independent test profile for the moving-arm game."""
from trace_rail import *
LEVEL=ct.CDLL(str(TEMP/('level15.dll' if os.name=='nt' else 'level15.so')))
for key,target in [('init',SIM/'cockpit.xml'),('cradle_init',HERE/'cradle.xml')]:
    f=getattr(LEVEL,key);f.argtypes=[ct.c_char_p];f.restype=I
    if not f(str(target).encode()):raise ValueError('Extension failed to load')
LEVEL.level_batch.argtypes=[I,I,I,D,D,IA,D,IA,D,D,D,I,I,D,D,D,D,ct.c_void_p]
LEVEL.level_batch.restype=None
def fly(w,cfg,a,settings=1,check=True,record=False,late=0):
    n=len(w);m=len(cfg)
    if not (1<=n<=1024 and 1<=m<=128 and 1<=JOBS<=64 and 0<=settings<=5):raise ValueError('Bad batch')
    if record and n*m>32:raise ValueError('Too many traces')
    if not (np.isin(w.kinds,[0,1,2]).all() and np.isin(w.swaps,[0,1,2,3,4]).all()):raise ValueError('Weather')
    def arr(x,shape,dtype=float):
        if np.shape(x)!=shape or not np.isfinite(x).all() or np.max(np.abs(x))>1e5:raise ValueError('Input range')
        return np.ascontiguousarray(x,dtype=dtype)
    cfg=arr(cfg,(m,NC))
    if not np.isin(cfg[:,0],[1,2,3,5,6]).all() or not np.isin(cfg[:,1],[0,1]).all():raise ValueError('Unsupported policy')
    g=np.zeros((n,m,len(FIELDS)));s=np.zeros((n,m,9));h=np.zeros((n,m,11));c=np.zeros((n,m,settings,len(DETAILS)))
    f=np.zeros((n,m,1051,len(FRAME))) if record else None
    if not np.isin(late,[0,1]).all():raise ValueError('Policy clock')
    profile=np.column_stack([arr(a,(m,14)),np.broadcast_to(late,(m,))])
    LEVEL.level_batch(n,m,JOBS,GENES,arr(w.cases,(n,14)),arr(w.swaps,(n,1050),np.int32),arr(w.field,(n,T,2)),arr(w.kinds,(n,),np.int32),
        arr(w.streams,(n,1,T,NP)),cfg,arr(profile,(m,15)),settings,int(check),g,c,s,h,f.ctypes.data if record else None)
    if any(not np.isfinite(x).all() for x in (g,c,s,h)) or c[...,25].any():raise ValueError('Invalid physics')
    return g,c,s,h,f
if __name__=='__main__':
    model,p,g=get_inputs();w,z=histories(460708,64,1,model)
    cfg=list(test_profiles().values())
    g,c,s,h,_=fly(w,cfg,np.zeros((len(cfg),14)))
    a,b,x,_=paired(w,cfg)
    for u,v in ((g,a),(c,b),(h,x)):np.testing.assert_array_equal(u,v)
    print('Null extension identical',g.shape,c.shape)
