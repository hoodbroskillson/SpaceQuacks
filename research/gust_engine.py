"""Drop-in bridge for the local reaction policies."""
from trace_rail import *
REACTION=ct.CDLL(str(TEMP/('reaction.dll' if os.name=='nt' else 'reaction.so')))
for key,target in [('init',SIM/'cockpit.xml'),('cradle_init',HERE/'cradle.xml')]:
    f=getattr(REACTION,key);f.argtypes=[ct.c_char_p];f.restype=I
    if not f(str(target).encode()):raise ValueError('Extension failed to load')
REACTION.level_batch.argtypes=[I,I,I,D,D,IA,D,IA,D,D,D,I,I,D,D,D,D,ct.c_void_p]
REACTION.level_batch.restype=None
def react(w,cfg,a,settings=1,check=True,record=False,late=0):
    n=len(w);m=len(cfg)
    if not (1<=n<=1024 and 1<=m<=128 and 1<=JOBS<=64 and 0<=settings<=5):raise ValueError('Bad batch')
    if record and n*m>32:raise ValueError('Too many traces')
    if not (np.isin(w.kinds,[0,1,2]).all() and np.isin(w.swaps,[0,1,2,3,4]).all()):raise ValueError('Weather')
    def arr(x,shape,dtype=float):
        if np.shape(x)!=shape or not np.isfinite(x).all() or np.max(np.abs(x))>1e5:raise ValueError('Input range')
        return np.ascontiguousarray(x,dtype=dtype)
    cfg=arr(cfg,(m,NC))
    if not np.isin(cfg[:,0],[1,2,3,5,6,7,8]).all() or not np.isin(cfg[:,1],[0,1]).all():raise ValueError('Unsupported policy')
    g=np.zeros((n,m,len(FIELDS)));s=np.zeros((n,m,9));h=np.zeros((n,m,11));c=np.zeros((n,m,settings,len(DETAILS)))
    f=np.zeros((n,m,1051,len(FRAME))) if record else None
    if not np.isin(late,[0,1]).all():raise ValueError('Policy clock')
    profile=np.column_stack([arr(a,(m,14)),np.broadcast_to(late,(m,))])
    REACTION.level_batch(n,m,JOBS,GENES,arr(w.cases,(n,14)),arr(w.swaps,(n,1050),np.int32),arr(w.field,(n,T,2)),arr(w.kinds,(n,),np.int32),
        arr(w.streams,(n,1,T,NP)),cfg,arr(profile,(m,15)),settings,int(check),g,c,s,h,f.ctypes.data if record else None)
    if any(not np.isfinite(x).all() for x in (g,c,s,h)) or c[...,25].any():raise ValueError('Invalid physics')
    return g,c,s,h,f
