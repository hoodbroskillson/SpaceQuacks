"""Two-rail post-approach game. Strict input shapes, no feedback into flight."""
from watch import *
MODES=('nominal','half','quarter','lowFriction','stiff')
DETAILS='held reached time entry offset speed vertical split tilt spin simulated firstPort firstStar peakPort peakStar minLoad dwell travel depth rebound swing collision paired retained escape warning'.split()
KIND={key:i for i,key in enumerate(DETAILS)}
TRACK='time x y z qw qx qy qz port star loadPort loadStar dwell collision peakPort peakStar'.split()
assert len(TRACK)==16 and len(DETAILS)==26
CAP=ct.CDLL(str(TEMP/('cradle.dll' if os.name=='nt' else 'cradle.so')))
for name in ('init','cradle_init'):
    fn=getattr(CAP,name)
    fn.argtypes=[ct.c_char_p];fn.restype=I
    target=SIM/'cockpit.xml' if name=='init' else HERE/'cradle.xml'
    if fn(str(target).encode())!=1:raise RuntimeError('Load failed '+name)
CAP.cradle_pose.argtypes=[I,D,D,D]
CAP.cradle_pose.restype=I
CAP.cradle_batch.argtypes=[I,I,I,D,D,IA,D,IA,D,D,I,D,D,D,ct.c_void_p]
CAP.cradle_batch.restype=None

def pose(f,variant=0):
    state=np.ascontiguousarray(f,dtype=float)
    if state.shape!=(11,) or not np.isfinite(state).all() or np.max(abs(state))>=10000:raise ValueError('Malformed handoff')
    result=np.zeros(len(DETAILS));frames=np.zeros((180,16))
    if not CAP.cradle_pose(variant,state,result,frames):raise ValueError('Variant')
    if not np.isfinite(result).all() or not np.isfinite(frames).all() or result[-1]:raise ValueError('Contact integrator warning')
    return result,frames

def batch(w,cfg,modes=1,record=False,jobs=JOBS):
    n=len(w);a=len(cfg)
    if not 1<=n<=2048 or not 1<=a<=20 or not 1<=modes<=5 or not 1<=jobs<=128:raise ValueError('Bad batch')
    if record and n*a*modes>128:raise ValueError('Too many traces')
    def arr(x,shape,kind=float):
        if np.shape(x)!=shape or not np.isfinite(x).all() or np.max(np.abs(x))>=100000:raise ValueError('Shape or range')
        return np.ascontiguousarray(x,dtype=kind)
    rules=arr(cfg,(a,NC))
    if (rules[:,:4]<0).any() or (rules[:,:4]>[5,1,7,1]).any() or (rules[:,:4]!=np.floor(rules[:,:4])).any():raise ValueError('Bad policy')
    if (w.swaps<0).any() or (w.swaps>4).any() or np.any(w.swaps!=np.rint(w.swaps)) or not np.isin(w.kinds,[0,1,2]).all():raise ValueError('Bad course')
    game=np.zeros((n,a,len(FIELDS)))
    captures=np.zeros((n,a,modes,len(DETAILS)))
    poses=np.zeros((n,a,11))
    log=np.zeros((n,a,modes,180,len(TRACK))) if record else None
    CAP.cradle_batch(n,a,jobs,GENES,arr(w.cases,(n,14)),arr(w.swaps,(n,1050),np.int32),arr(w.field,(n,T,2)),
         arr(w.kinds,(n,),np.int32),arr(w.streams,(n,1,T,NP)),rules,modes,game,captures,poses,log.ctypes.data if record else None)
    if not all(np.isfinite(t).all() for t in (game,captures,poses)) or np.any(captures[...,-1]):raise ValueError('Bad integrator result')
    if record and not np.isfinite(log).all():raise ValueError('Bad log')
    return game,captures,poses,log

if __name__=='__main__':
    for mode in range(5):
        r,z=pose([0,0,0,.04,0,0,-.1,0,0,0,0],mode)
        print('On center',MODES[mode],r.round(5),z[-1,1:12].round(5))
    model,p,g=get_inputs()
    w,_=histories(460610,48,1,model)
    rules=[spec(1,p),spec(3,p,mask=1),armed(p,1)]
    game,x,h,_=batch(w,rules,5)
    np.testing.assert_array_equal(game,run(w,rules))
    for tag in ('entry','held','reached','collision','paired','retained','escape','simulated'):
        print(tag,x[...,KIND[tag]].sum(0).astype(int))
    print('Game success',game[:,:,0].sum(0))
    print('Handoff',h[0])
