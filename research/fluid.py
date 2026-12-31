"""A separate, dimensionless 2-D incompressible Navier-Stokes perturbation test.

The spectral box is periodic. It represents neither vehicle aerodynamics nor an
instrumented tower. Synthetic mast readings are made BEFORE world integration.
"""
import numpy as np
from scipy.fft import rfft2,irfft2
from engine import T,World,inputs,OUT,write_json
from weather import PAD,S,Weather,Sensors,profile,make_packets,oracle

NU=.0025
DRIFT=.58
DOMAIN=2*np.pi
# All resolutions start with exactly the same Fourier coefficients.
def seed_modes(seed,b):
    rng=np.random.default_rng(seed)
    raw=rng.standard_normal((b,24,24))
    w=rfft2(raw,norm='forward')
    def freq(n):return np.fft.fftfreq(n)*n
    r2=freq(24)[:,None]**2+np.arange(13)[None,:]**2
    band=(r2>=4)&(r2<=64)
    w*=np.where(band,r2*np.exp(-r2/42),0.)
    return w

class Box:
    def __init__(self,n,seed,b,dt=.02):
        if n%2 or n<30:raise ValueError('Box must resolve the starting modes')
        self.n=n
        self.dt=dt
        self.b=b
        self.x=1j*np.arange(n//2+1)[None,:]
        self.y=1j*np.rint(np.fft.fftfreq(n)*n)[:,None]
        self.k2=-(self.x**2+self.y**2).real
        self.proj=(abs(self.x)<n/3)&(abs(self.y)<n/3)&(self.k2>0)
        self.inverse=self.proj/np.maximum(1,self.k2)
        self.op=np.stack([self.y*self.inverse,-self.x*self.inverse,self.x+0*self.y,self.y+0*self.x],axis=0)[:,None]
        self.w=np.zeros((b,n,n//2+1),complex)
        a=seed_modes(seed,b)
        self.w[:,:9,:9]=a[:,:9,:9]
        self.w[:,-8:,:9]=a[:,-8:,:9]
        vel=self.velocity()
        self.w*=.105/np.sqrt((vel**2).sum(0).mean((1,2)))[:,None,None]
        self.max_cfl=0.
        self.max_div=0.
    def velocity(self):
        return irfft2(self.op[:2]*self.w,norm='forward')
    def rhs(self,w):
        # omega = -Laplacian(psi), u = (psi_y, -psi_x)
        # omega_t + (U + u) · grad(omega) = nu Laplacian(omega)
        u,v,wx,wy=irfft2(self.op*w,norm='forward')
        adv=rfft2((DRIFT+u)*wx+v*wy,norm='forward')
        return -(adv*self.proj+NU*self.k2*w),u,v
    def advance(self):
        # Explicit midpoint with a de-aliased quadratic term at BOTH stages.
        k1,u,v=self.rhs(self.w)
        k2,_,_=self.rhs(self.w+.5*self.dt*k1)
        self.w+=self.dt*k2
        return u,v
    def inspect(self,u,v):
        cfl=np.max(abs(u+DRIFT)+abs(v))*self.dt*self.n/DOMAIN
        self.max_cfl=max(self.max_cfl,float(cfl))
        ux,uy=self.op[:2]*self.w
        self.max_div=max(self.max_div,float(abs(irfft2(self.x*ux+self.y*uy,norm='forward')).max()))
        return (u**2+v**2).mean(axis=(1,2))/2

def probe_weights(n,x,y):
    # Fourier interpolation at exact sensor coordinates. Independent of controls.
    px=np.arange(n)*DOMAIN/n
    def one(pos):
        a=pos[:,:,None]-px
        return (1+2*np.cos(a[:,:,:,None]*np.arange(1,n//2)).sum(-1)+np.cos(n/2*a))/n
    return one(y)[:,:,:,None]*one(x)[:,:,None,:]

def velocity_history(seed,n,b,refine=1,record=False):
    box=Box(n,seed,b,.02/refine)
    rng=np.random.default_rng(seed+100)
    phase=rng.uniform(0,DOMAIN,(b,2))
    x=phase[:,0,None]+np.array([0.,0.,DRIFT*1.30])
    y=phase[:,1,None]+np.array([-.038,.038,0.])
    W=probe_weights(n,x,y)
    y=np.empty((b,len(S),3,2));energy=[];frames=[]
    for t in range(len(S)):
        u,v=box.advance()
        for _ in range(refine-1):box.advance()
        if t%25==0 or t==len(S)-1:energy.append(box.inspect(u,v))
        for j,c in enumerate((u,v)):y[:,t,:,j]=np.einsum('bkyx,byx->bk',W,c)
        if record and t%4==0:frames.append(np.stack([u[0],v[0]]).astype(np.float32))
    E=np.asarray(energy)
    diag=dict(cfl=box.max_cfl,divergence=box.max_div,energyRatio=float((E[-1]/E[0]).mean()),
              worstEnergyGrowth=float(np.diff(E,axis=0).max()))
    if box.max_cfl>=.6 or box.max_div>1e-10 or diag['worstEnergyGrowth']>1e-7:
        raise FloatingPointError('Unstable flow '+str(diag))
    return y,diag,frames

def fluid_panel(seed,n,model,resolution=32,sub=1,record=False):
    rng=np.random.default_rng(seed+700000)
    raw,diag,frames=velocity_history(seed,resolution,n,sub,record)
    code,age,present=profile(rng,n)
    # Fixed nondimensional load scale. It never uses a future sample mean.
    drivers=raw*22.
    measurements=drivers[:,:,:2].copy()
    measurements+=rng.normal(size=measurements.shape)*np.choose(code,[.6,.4,.15,.07])[:,None,None,None]
    measurements[code<2,:,1]=measurements[code<2,:,0]
    sensor=Sensors(measurements,age,code,present)
    y=drivers[:,PAD:,2,:]
    c,sw=inputs(n,seed+10000000,2.27)
    qs=np.stack([make_packets(sensor,model),make_packets(sensor,model,'D'),oracle(y)],axis=1)
    w=World(c,sw,y[:,:T],np.full(n,2),qs)
    return w,Weather(sensor,y,{}),diag,frames

def validate():
    # Exact 2-D Taylor-Green vortex under the same translating background.
    errors=[]
    for h in (.02,.01,.005):
        n=32;box=Box(n,46511,1,h);x,y=np.meshgrid(np.arange(n)*DOMAIN/n,np.arange(n)*DOMAIN/n)
        def exact(t):return .3*np.cos(x-t*DRIFT)*np.cos(y)*np.exp(-2*NU*t)
        box.w[0]=rfft2(exact(0),norm='forward')*box.proj
        for _ in range(round(2/h)):box.advance()
        errors.append(float(np.max(abs(irfft2(box.w[0],norm='forward')-exact(2.)))))
    ratios=[errors[0]/errors[1],errors[1]/errors[2]]
    if min(ratios)<3.85 or max(ratios)>4.15:raise ValueError('Temporal order did not converge')
    vals=[]
    for n,k in [(32,1),(48,2),(64,4)]:
        y,d,_=velocity_history(460201,n,4,k)
        vals.append((y,d))
    change=[float(np.sqrt(np.mean((a[0]-b[0])**2))) for a,b in zip(vals,vals[1:])]
    if change[1]>=change[0]:raise ValueError('Spatial refinement failed')
    result=dict(taylorGreenMax=errors,temporalRatio=ratios,grids=[32,48,64],timesteps=[.02,.01,.005],
                probeChanges=change,diagnostics=[d for _,d in vals])
    write_json(OUT/'fluid-check.json',result)
    return result
if __name__=='__main__':print(validate())
