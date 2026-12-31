"""Factorial synthetic test. No privileged packet from this module is deployable."""
import numpy as np
from engine import *
from weather import LEADS, K, vector

WARN=(-100,0,100,250,500,1000)
ERROR=(-500,-250,-100,0,100,250,500)
PHASES=(1200,2300,3000)
BANDS=((2.5,4.0),(4.5,6.7))
CELLS=[(a,b) for a in WARN for b in ERROR]

def signal(times,onset,width,u):
    r=(times-onset[:,None])/width[:,None]
    env=np.where((r>=0)&(r<=1),np.sin(np.pi*r)**2,0.)
    return env[:,:,None]*u[:,None,:]

def controlled(seed,n,phase,band,cells=CELLS):
    rng=np.random.default_rng(seed)
    c,wiring=inputs(n,seed+10000000,2.27)
    onset=PHASES[phase]+20*rng.integers(-6,7,n)
    width=rng.uniform(610,1040,n)
    a=rng.uniform(*BANDS[band],n)
    u=vector(rng.uniform(-np.pi,np.pi,n))*a[:,None]
    field=signal(K[None,:]*20,onset,width,u)
    streams=empty_stream(n,len(cells))
    curve={e:signal(np.arange(T+60)[None,:]*20,onset+e,width,u) for e in ERROR}
    for j,(warn,err) in enumerate(cells):
        # Earliest effect is at the end of one complete 20 ms game tick.
        # Round release up to a control boundary (250 ms requested -> 240 usable).
        release=(onset-warn-20+19)//20
        p=streams[:,j]
        p[:,:,0]=release[:,None]-1
        p[:,:,1:3]=release[:,None,None]
        p[:,:,3]=3
        for i,d in enumerate(LEADS):p[:,:,4+2*i:6+2*i]=curve[err][:,d:d+T]
        # One immutable packet released once, projected as its clock advances.
        p[K<release[:,None]]=0
        p[:,:,0][K<release[:,None]]=-1000
    return World(c,wiring,field,np.ones(n),streams),dict(onset=onset,width=width,amplitude=a,ux=u[:,0],uy=u[:,1])

def grid_rules(p,cells=CELLS):
    return [spec(1,p)]+[spec(4,p,stream=j) for j in range(len(cells))]

def check_first(m,meta,cells=CELLS):
    for i,(w,e) in enumerate(cells):
        first=m[:,i+1,COL['first']]
        expect=(meta['onset']-w-20+19)//20
        used=m[:,i+1,COL['span']]>expect
        actual=np.where(used,expect,-1)
        np.testing.assert_array_equal(first,actual)
        np.testing.assert_array_equal(meta['onset']-(expect+1)*20,(w//20)*20)

if __name__=='__main__':
    p=json.loads((OUT/'Training'/'preview-3001.json').read_text())['params']
    for phase in range(3):
        for band in range(2):
            rows=[]
            for j in range(3):
                world,meta=controlled(415010+j,32,phase,band)
                m=world.fly(grid_rules(p),workers=8)
                check_first(m,meta)
                rows.append(m[:,:,0])
            v=np.vstack(rows)
            gains=(v[:,1:]-v[:,:1]).sum(0).reshape(6,7)
            print(PHASES[phase],band,int(v[:,0].sum()),gains.min(),gains.max(),gains[-1],flush=True)
