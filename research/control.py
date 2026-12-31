"""Fixed linear-quadratic comparison and controller registry."""
from functools import lru_cache
from engine import *
from calibrate import weights
from weather import CHANNELS

@lru_cache(maxsize=2)
def lq_kernels(p):
    """First command from a receding-horizon linear-quadratic gust regulator.

    Approximate each horizontal plane by a damped local closed loop around
    zero tilt and a 10-unit vertical thrust. Use the nominal, never actual,
    arrival time. Seven observed forecast knots drive the linear model.
    """
    a=np.array(p)
    h=.02
    g=GENES
    B=h*np.array([0.,-.47,0.,1.48])
    E=h*np.array([0.,1.,0.,.014])
    A=np.eye(4)+h*np.array([[0,1,0,0],[0,-.034,10,0],[0,0,0,1],[0,0,-1.05,-1.7]])
    # Local feedback linearization (attenuation from stick feedback).
    def closed(tick):
        end=np.clip((1.05-(3.5-h*tick))/.85,0,1)
        pos=(g[0]+g[1])/20+a[9]+end*a[10]
        K=np.array([pos,(g[2]+g[3])/6+a[7]+end*a[8],
           (g[4]+g[5])/.20+29*(a[9]+end*a[10]),(g[6]+g[7])/.33+end*a[11]])/(1-g[8])
        return A+np.outer(B,K)
    Q=np.diag([.01,.01,2.,.4])
    final=np.diag([0,1/1.8**2,1/.07**2,1/.13**2])
    pin=np.array([1.,0.,29.,0.])/1.3
    final+=np.outer(pin,pin)
    effort=.065
    out=np.zeros((T,L))
    As=[closed(tick) for tick in range(T+60)]
    knots=np.eye(L)
    for tick in range(175):
        horizon=min(60,175-tick)
        P=final.copy() if horizon+tick==175 else Q*10
        q=np.zeros((4,L))
        for j in range(horizon-1,-1,-1):
            i,f=divmod(j,10)
            U=As[tick+j]
            d=(1-f*.1)*knots[i]+(f*.1)*knots[i+1]
            u=B@P
            z=effort+u@B
            linear=q+np.outer(P@E,d)
            FF=-(B@linear)/z
            q=U.T@(linear+np.outer(u,FF))
            P=Q+U.T@(P-np.outer(u,u)/z)@U
        out[tick]=FF
    return out

def linear_packets(q,p):
    y=q.copy()
    y[:,:,4:]=0
    y[:,:,4:6]=np.einsum('ntkc,tk->ntc',q[:,:,4:].reshape(len(q),T,L,2),lq_kernels(tuple(p)))
    return y

def pilots(p,mask):
    linear=p.copy();linear[12:]=0;linear[12]=1
    # Streams C, D, E, time-shift, independent shuffle, D-fast, linear projection.
    return dict(Legacy=spec(0),A=spec(1,p),B=spec(1,p),C=spec(2,p),D=spec(2,p,1),E=spec(2,p,2),
      F=spec(3,p,mask=mask),Shift=spec(2,p,3),Shuffle=spec(2,p,4),DFast=spec(2,p,5),
      TunedLocal=spec(1,weights('retune-3002')),Eplus=spec(2,weights('ideal-3003'),2),
      Dplus=spec(2,weights('transport-3004'),1),Joint=spec(2,weights('joint-3005')),
      Linear=spec(2,linear,6))

def suite(world,p):
    extra=linear_packets(world.streams[:,0],p)
    world.streams=np.concatenate((world.streams,extra[:,None]),axis=1)
    return world
