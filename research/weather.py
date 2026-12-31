"""Synthetic, disjoint weather histories. Offline labels never enter make_packets.
One tick is 20 ms. Upstream acquisition begins 3 s before the branch.
"""
from dataclasses import dataclass
import numpy as np
from engine import World, T, NP, L, empty_stream, inputs, OUT, write_json

PAD=150
EXTRA=70
LEADS=np.arange(L)*10
K=np.arange(T)
S=np.arange(-PAD,T+EXTRA)
# Offsets from retarded time. Positive offsets are right-censored at acquisition.
TAPS=np.array([-20,-8,-3,0,3,8,20])
DIRECTIONS=['x','y']
CHANNELS=['C','D','E','shift','shuffle','Dfast']

@dataclass
class Sensors:
    probes: np.ndarray    # two upstream probes in their own acquisition clock
    age: np.ndarray       # effective acquisition age at each decision (ticks)
    status: np.ndarray    # hardware mode code supplied by the sensor
    present: np.ndarray   # available or dropped at this tick
    def take(self,idx):
        return Sensors(*(x[idx] for x in (self.probes,self.age,self.status,self.present)))

@dataclass
class Weather:
    sensors: Sensors
    truth: np.ndarray
    scenario: dict

def profile(rng,n):
    # Hardware operating mode (paired mast, side mast, single mast, offline).
    code=rng.choice([3,2,1,0],n,p=[.53,.23,.18,.06])
    age0=np.choose(code,[41,14,7,3])+rng.integers(0,3,n)
    age=age0[:,None]+rng.integers(0,2,(n,T))
    outage=rng.random((n,T))<np.choose(code,[1.,.12,.055,.012])[:,None]
    block=rng.integers(0,240,n)
    outage|=(rng.random(n)<.09)[:,None]&((K>=block[:,None])&(K<block[:,None]+rng.integers(5,34,n)[:,None]))
    return code,age,~outage

def vector(a):
    return np.stack((np.cos(a),np.sin(a)),axis=-1)

def pulse(t,center,span):
    # Raised cosine starting at center; zero outside the finite support.
    r=(t-center[:,None])/span[:,None]
    return np.where((r>0)&(r<1),np.sin(np.pi*r)**2,0.)

def make(seed,n,hard):
    rng=np.random.default_rng(seed)
    h=np.broadcast_to(np.asarray(hard,int),(n,))
    code,age,present=profile(rng,n)
    u=lambda lo,hi:rng.uniform(lo,hi,n)
    t=np.broadcast_to(S*.02,(n,len(S)))
    phase=u(.90,3.34)
    duration=u(.51,1.13)
    amp=u(.45,2.85)+h*u(.95,2.9)
    direction=u(0,2*np.pi)
    reverse=u(.1,1.05)*(u(0,1)<.69)
    other=u(-.8,.8)
    gap=u(.38,.93)*duration
    ambient=u(.04,.38)*(1+h*.45)
    modes=[(u(1.4,6.6),u(0,6.28),vector(u(0,6.28))) for _ in range(4)]
    lottery=u(0,1)
    calm=lottery<.06
    miss=(lottery>=.06)&(lottery<.12)  # gust seen aloft, passes outside the corridor
    blind=(lottery>=.12)&(lottery<.17) # gust forms after upstream station
    def latent(t,local):
        y=sum(np.sin(t*f[:,None]+ph[:,None])[:,:,None]*v[:,None,:] for f,ph,v in modes)
        y*=ambient[:,None,None]*.55
        s=pulse(t,phase,duration)[:,:,None]*vector(direction)[:,None,:]
        s-=pulse(t,phase+gap,duration*.88)[:,:,None]*(reverse[:,None]*vector(direction+other))[:,None,:]
        ok=~(calm|(miss if local else blind))
        y+=s*(amp*ok)[:,None,None]
        y[calm]=0.
        return y
    truth=latent(t,True)
    # Perturb timing and direction before sampling the two masts. No future
    # observer ever receives the latent curve, true time of flight or the seed.
    lag=1.30+rng.normal(size=n)*np.choose(code,[.6,.47,.19,.052])
    lag=np.clip(lag,.22,2.55)
    skew=rng.normal(size=n)*np.choose(code,[.9,.92,.35,.065])
    scale=np.clip(1+rng.normal(size=n)*np.choose(code,[.7,.46,.21,.062]),.25,2)
    sigma=np.choose(code,[.5,.34,.15,.064])
    def sample(j):
        tt=t+lag[:,None]+(.045*j*np.sin(3.*t+direction[:,None]))
        data=latent(tt,False)*scale[:,None,None]
        rot=(skew+j*.03)[:,None]
        a,b=data[:,:,0],data[:,:,1]
        y=np.stack((a*np.cos(rot)-b*np.sin(rot),a*np.sin(rot)+b*np.cos(rot)),axis=2)
        y+=rng.normal(size=y.shape)*sigma[:,None,None]
        return y
    x,y=sample(-1),sample(1)
    y[code<2]=x[code<2]
    src=Sensors(np.stack((x,y),axis=2),age,code,present)
    scenario=dict(onset=phase,width=duration,amplitude=amp,lag=lag,angle=skew,mode=code,calm=calm,miss=miss,blind=blind,hard=h)
    return Weather(src,truth[:,PAD:].copy(),scenario)

def fit_transport(samples):
    # Find a single fixed transport time with paired past records in training.
    def risk(d):
        return sum(np.square(s.probes[:,PAD-d:PAD-d+T].mean(axis=2)-y[:,:T]).mean()
                   for s,y in samples)
    return int(min(range(36,88),key=risk))

def taps(probes,age,lag,lead,shift=0,idx=K):
    # Every feature is a function of probes with index <= k - age[k].
    # The source window is clamped on both ends, never wrapped around.
    raw=idx[None,:,None]+lead-lag+TAPS-shift
    times=np.maximum(-PAD,np.minimum(raw,(idx-age[:,idx])[:,:,None]))
    v=probes[np.arange(len(probes))[:,None,None],PAD+times]
    return v.mean(axis=3)

def fit_predictor(blocks=10,n=80):
    samples=[]
    for j in range(blocks):
        z=make(230100+j,n,np.arange(n)%2)
        samples.append((z.sensors,z.truth))
    lag=fit_transport([(s.take(slice(None,None,6)),y[::6]) for s,y in samples])
    # Tied x and y coefficients; one impulse response per lead and mast mode.
    w=np.zeros((4,L,len(TAPS)))
    for g in (1,2,3):
        for i,d in enumerate(LEADS):
            gram=np.eye(len(TAPS))*.2
            rhs=np.zeros(len(TAPS))
            for s,y in samples:
                subset=s.status==g
                if not subset.any():continue
                a=s.take(subset)
                x=taps(a.probes,a.age,lag,d).transpose(0,1,3,2).reshape(-1,len(TAPS))
                v=y[subset,d:d+T].reshape(-1)
                keep=np.repeat(a.present.reshape(-1),2)
                x=x[keep];v=v[keep]
                gram+=x.T@x
                rhs+=x.T@v
            w[g,i]=np.linalg.solve(gram,rhs)
    return dict(lag=lag,taps=TAPS.tolist(),coeff=w.tolist(),blocks=blocks,n=n,seed=230100,
                tick_ms=20,lead_ms=(LEADS*20).tolist())

def make_packets(s,model,method='C'):
    # Pure causal feature pipeline. There is no field, aircraft or outcome
    # argument. Aligned outputs stop at the latest input that finished in time.
    n=len(s.status)
    age=s.age if method!='Dfast' else np.maximum(1,s.age-1)
    lag=model['lag']
    out=empty_stream(n)[:,0]
    out[:,:,0]=K-age
    out[:,:,1]=K-1 if method!='Dfast' else K
    out[:,:,2]=K
    out[:,:,3]=s.status[:,None]
    coeff=np.asarray(model['coeff'])
    for i,d in enumerate(LEADS):
        if method in ('D','Dfast'):
            r=np.minimum(K+d-lag,K-age)
            x=s.probes[np.arange(n)[:,None],np.clip(PAD+r,0,None)].mean(axis=2)
        else:
            u=taps(s.probes,age,lag,d,25 if method=='shift' else 0)
            x=np.einsum('ntdc,nd->ntc',u,coeff[s.status,i])
        out[:,:,4+2*i:6+2*i]=x
    out[~s.present]=0
    out[~s.present,0]=-1000
    return out

def oracle(truth):
    # Only E may call this function. It gets an external plane, never a state.
    n=len(truth)
    q=empty_stream(n)[:,0]
    q[:,:,:3]=K[None,:,None]
    q[:,:,3]=3
    for i,d in enumerate(LEADS):q[:,:,4+2*i:6+2*i]=truth[:,d:d+T]
    return q

def groups(s):
    age=s.age[:,0]
    a=np.where((s.status>=3)&(age<=6),1,np.where((s.status>=2)&(age<=10),2,3))
    return np.where((s.status>=1)&s.present[:,0]&(age<=12),a,0)

def histories(seed,n,hard,model,names=('C',),kind=2):
    z=make(seed,n,hard)
    c,sw=inputs(n,seed+10000000,1.0)
    h=np.broadcast_to(np.asarray(hard,int),(n,))
    # Hard starts scale lateral initial conditions and the steady push, only.
    c[:,[0,1,2,3,4,5,8,9]]*=1.+1.27*h[:,None]
    z.scenario['caseSeed']=np.full(n,seed)
    src=[]
    for name in names:
        if name=='E':q=oracle(z.truth)
        elif name=='shuffle':
            other=make(seed+20000000,n,hard)
            # Independent probe histories, same packet clock and health.
            b=z.sensors
            q=make_packets(Sensors(other.sensors.probes,b.age,b.status,b.present),model)
        else:q=make_packets(z.sensors,model,name)
        src.append(q)
    return World(c,sw,z.truth[:,:T],np.full(n,kind),np.stack(src,axis=1)),z

def error_metrics(z,packet):
    # Complete, fixed terminal window, independent of either pilot's stopping time.
    # Missing packets trigger local-only steps. Bounds concern visible previews.
    k=np.arange(T)
    target=z.truth[:,k[:,None]+LEADS]
    predicted=packet[:,k,4:].reshape(target.shape)
    valid=(packet[:,k,0]>=-90)&(packet[:,k,3]>0)&(k-packet[:,k,0]<=12)
    err=np.linalg.norm(target-predicted,axis=-1)
    maximum=np.where(valid,err.max(axis=2),0).max(axis=1)
    rms=np.sqrt(np.where(valid[:,:,None],err**2,0.).sum(axis=(1,2))/np.maximum(1,valid.sum(1)*L))
    return maximum,rms,valid.sum(1)

if __name__=='__main__':
    model=fit_predictor()
    print('Transport fit',model['lag']*20,'ms')
    write_json(OUT/'predictor.json',model)
    w,z=histories(230218,128,np.arange(128)%2,model,CHANNELS)
    print('groups',np.bincount(groups(z.sensors)))
    print('Mean valid-packet flight RMSE by method',[(a,round(float(error_metrics(z,q)[1].mean()),3)) for a,q in zip(CHANNELS,w.streams.transpose(1,0,2,3))])
