"""Independent logging for the earlier clock. Use two identical packet banks.
The old code uses the packet bank index for the change of clock. Mode 6 tests
an additional matched control, bypassing only the final consistency decision.
"""
from cradle_panel import *
AUX=ct.CDLL(str(TEMP/('trace.dll' if os.name=='nt' else 'trace.so')))
for key,target in [('init',SIM/'cockpit.xml'),('cradle_init',HERE/'cradle.xml')]:
    f=getattr(AUX,key);f.argtypes=[ct.c_char_p];f.restype=I
    if f(str(target).encode())!=1:raise RuntimeError('Trace model failed to load')
AUX.experiment.argtypes=NEW.experiment.argtypes
AUX.experiment.restype=None
AUX.cradle_batch.argtypes=CAP.cradle_batch.argtypes
AUX.cradle_batch.restype=None
def test_profiles():
    c=make_rules()
    alt=c['RigCheck'].copy();alt[0]=6
    c['Bypass']=alt
    return c
def trace(w,cfg):
    if len(w)!=1 or w.streams.shape!=(1,1,T,NP):raise ValueError('One flight required')
    rules=np.ascontiguousarray(cfg,dtype=float)
    if rules.shape!=(NC,) or not np.isfinite(rules).all() or rules[1] not in [0,1]:raise ValueError('Rule error')
    stats=np.zeros(len(FIELDS));frames=np.zeros((1051,len(FRAME)))
    deliveries=np.repeat(w.streams,2,axis=1)
    AUX.experiment(1,1,2,1,1,GENES,np.ascontiguousarray(w.cases,float),np.ascontiguousarray(w.swaps,np.int32),np.ascontiguousarray(w.field,float),np.ascontiguousarray(w.kinds,np.int32),deliveries,rules,stats,frames.ctypes.data)
    used=int(stats[2]*50+.5)+1
    if not 1<used<=1051 or not np.isfinite(frames).all():raise ValueError('Invalid trajectory')
    return frames[:used],stats

def paired(w,cfg,variants=1,record=False):
    n=len(w);a=len(cfg)
    if not 1<=n<=256 or not 1<=a<=20 or not 1<=variants<=5 or w.streams.shape!=(n,1,T,NP):
        raise ValueError('Bad inputs')
    if record and n*a*variants>100:raise ValueError('Too many logs')
    rules=np.ascontiguousarray(cfg,dtype=float)
    if rules.shape!=(a,NC) or not np.isfinite(rules).all() or not np.isin(rules[:,1],[0,1]).all():raise ValueError('Invalid rules')
    result=np.zeros((n,a,len(FIELDS)));support=np.zeros((n,a,variants,len(DETAILS)))
    points=np.zeros((n,a,11));frames=np.zeros((n,a,variants,180,len(TRACK))) if record else None
    if any(v.shape!=shape or not np.isfinite(v).all() for v,shape in [
        (w.cases,(n,14)),(w.swaps,(n,1050)),(w.field,(n,T,2)),(w.kinds,(n,)),(w.streams,(n,1,T,NP))]):
        raise ValueError('Invalid weather')
    AUX.cradle_batch(n,a,JOBS,GENES,np.ascontiguousarray(w.cases,float),np.ascontiguousarray(w.swaps,np.int32),np.ascontiguousarray(w.field,float),np.ascontiguousarray(w.kinds,np.int32),np.ascontiguousarray(w.streams,float),rules,variants,result,support,points,
        frames.ctypes.data if record else None)
    if not np.isfinite(support).all() or support[...,-1].any():raise RuntimeError('Unstable solve')
    return result,support,points,frames

def source(index,key='hard',inverted=False):
    block,j=divmod(index-1,POP['n'])
    if block>=POP['blocks'] or index<=0:raise ValueError('Invalid index')
    model,p,g=get_inputs()
    w,z=histories(POP[key]+block,POP['n'],int(key=='hard'),model,('C','D','E'))
    v=w.take([j]);ideal=v.streams[0,2].copy()
    v.streams=v.streams[:,:1].copy()
    if inverted:v.streams[:,:,:,4:]*=-1
    return v,z.sensors.take([j]),ideal
if __name__=='__main__':
    for flip in [0,1]:
        w,_,_=source(1962,'hard',flip)
        rules=test_profiles()
        game,x,h,r=paired(w,list(rules.values()),5,True)
        for j,(k,cfg) in enumerate(rules.items()):
            frames,score=trace(w,cfg)
            np.testing.assert_array_equal(score,game[0,j])
            print(k,flip,score[21],x[0,j,:,0],x[0,j,0,[7,11,12,16,21]])
