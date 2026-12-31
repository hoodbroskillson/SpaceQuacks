"""Independent Python construction and readout at every physics step on 64 pairs.
Uses the same MuJoCo solver as the native program. No archived trajectory samples
are passed to the integration, only the initial position and velocity.
"""
from pathlib import Path
from scipy.spatial.transform import Rotation
import numpy as np
import mujoco as mj
import json,math,sys
from replay import sha,encoded,PLAN,D,ROOT,SOURCE,HERE
def independent(model,state):
    data=mj.MjData(model)
    _,x,y,z,vx,vy,vz,a,b,u,v=state
    rot=Rotation.from_rotvec([-b,a,0])
    nxt=Rotation.from_rotvec([-b-v*1e-5,a+u*1e-5,0])
    data.qpos[:3]=[x,y,z+83]
    data.qpos[3:7]=rot.as_quat(scalar_first=True)
    data.qvel[:3]=[vx,vy,vz]
    data.qvel[3:6]=(rot.inv()*nxt).as_rotvec()*1e5
    pts=np.array([[0,-6.06,29],[0,6.06,29]])
    loc=rot.apply(pts)
    dif=loc[:,:2]-pts[:,:2]+[x,y]
    speed=(nxt.apply(pts)-loc)*1e5+[vx,vy,vz]
    entry=[np.linalg.norm(dif,axis=1).max(),np.linalg.norm(speed[:,:2],axis=1).max(),
           abs(speed[:,2]).max(),abs(loc[0,2]-loc[1,2]),math.hypot(a,b),math.hypot(u,v)]
    step=model.opt.timestep
    n=round(1.8/step)
    count=round(.5/step)
    f=np.zeros((n,2))
    peaks=np.zeros((n,2))
    pos=np.zeros((n,9))
    rates=np.zeros(n)
    maxDepth=0
    forbidden=False
    labels={frozenset({side+'_pin',side+'_rail'}):j for j,side in enumerate(['port','starboard'])}
    names=[model.geom(i).name for i in range(model.ngeom)]
    force=np.zeros(6)
    for k in range(n):
        mj.mj_step(model,data)
        for j,con in enumerate(data.contact):
            if con.efc_address<0:continue
            mj.mj_contactForce(model,data,j,force)
            if force[0]<=0:continue
            maxDepth=max(maxDepth,-con.dist)
            g,h=[names[m] for m in con.geom]
            ix=labels.get(frozenset([g,h]))
            if ix is None:forbidden=True;continue
            z_axis=con.frame.reshape(3,3)[:,2]
            f[k,ix]+=np.dot(force[:3],z_axis)*(1 if h.endswith('_pin') else -1)/9.81
            peaks[k,ix]+=force[0]/9.81
        pos[k]=data.qpos[:9]
        rates[k]=data.qvel[2]
    warning=any(x.number>0 for x in data.warning)
    xy=Rotation.from_quat(pos[:,3:7],scalar_first=True).apply([0,0,29])[:,:2]+pos[:,:2]
    threshold=f>.05
    start=[np.flatnonzero(h) for h in threshold.T]
    times=[t[0]*step if len(t) else -1. for t in start]
    disjoint=np.flatnonzero(~threshold.all(1))
    end=n-(disjoint[-1]+1 if len(disjoint) else 0)
    touches=np.flatnonzero(threshold.any(1))
    upward=max(0,rates[touches[0]:].max()) if len(touches) else 0
    late=times[0]<0 or times[1]<0 or max(times)>.75 or abs(times[0]-times[1])>.50
    travel=abs(pos[:,7:]).max()
    swing=np.linalg.norm(xy,axis=1).max()
    escape=bool((pos[:,2]<76).any())
    ok=all(z<t for z,t in zip(entry,[1.3,1.8,3.2,.42,.07,.13]))
    support=not(late or forbidden or escape or warning) and end>=count and peaks.max()<=4 and travel<=1.1 and maxDepth<=.1 and upward<=1.6 and swing<=1.85
    return np.array([ok and support,1,state[0],ok,*entry,1,*times,*peaks.max(0),f[-count:].min(),
         end*step,travel,maxDepth,upward,swing,forbidden,not late,support,escape,warning]),n
def setup():
    models=[mj.MjModel.from_xml_path(str(ROOT/'research/cradle.xml')) for _ in range(5)]
    models[1].opt.timestep=.00125
    models[2].opt.timestep=.000625
    models[3].geom_friction[:,0]=.23
    models[4].jnt_stiffness[1:]=30
    return models
def sample(arr,film):
    # Eight evenly spaced candidates from this panel. Include the film when
    # present and the first case whose verdict changes with a finer step.
    usable=np.flatnonzero((arr[...,10]==1).all(axis=(1,2)))
    moving=np.flatnonzero((arr[:,:,:1,0]!=arr[:,:,1:3,0]).any(axis=(1,2)))
    ids=[]
    for k in [film-1,*moving[:1],*usable[np.linspace(0,len(usable)-1,10,dtype=int)]]:
        if k in usable and k not in ids:ids.append(int(k))
        if len(ids)==8:break
    assert len(ids)==8
    return ids
def main():
    models=setup();partial='--partial' in sys.argv
    result=dict(cases={},integrations=0,steps=0,worstAbsoluteDifference=0.,
                model=sha(ROOT/'research/cradle.xml'),script=sha(Path(__file__)))
    for key,src,pol,left,right,n,_,film in PLAN['rows']:
        if partial and not (D/(key+'.npz')).exists():continue
        with np.load(D/(key+'.npz')) as f:arr=f['contacts']
        with np.load(SOURCE/(src+'.npz')) as f:
            arms=f['arms'].tolist()
            ix=[arms.index(k) for k in [left,right]]
            hand=f['hand'] if pol is None else f['hand'][:,pol]
            hand=hand[:,ix]
        ids=sample(arr,film)
        result['cases'][key]=[j+1 for j in ids]
        for idx in ids:
            for side in range(2):
                for m,model in enumerate(models):
                    simulated,steps=independent(model,hand[idx,side])
                    ref=arr[idx,side,m]
                    gap=float(abs(simulated-ref).max())
                    result['steps']+=steps;result['integrations']+=1
                    result['worstAbsoluteDifference']=max(gap,result['worstAbsoluteDifference'])
                    strict=[0,1,3,10,11,12,16,21,22,23,24,25]
                    np.testing.assert_array_equal(simulated[strict],ref[strict],err_msg=str((key,idx,side,m)))
                    np.testing.assert_allclose(simulated,ref,atol=3e-6,rtol=0,err_msg=str((key,idx,side,m)))
        print(key,len(ids)*10,'checks, worst gap so far',result['worstAbsoluteDifference'],flush=True)
    if partial:return
    assert result['integrations']==640 and result['steps']==829440
    (HERE/'independent.json').write_bytes(encoded(result))
    print('PASS',result['integrations'],'integrations,',result['steps'],'steps')
if __name__=='__main__':
    if not __debug__:raise ValueError('Assertions required')
    main()
