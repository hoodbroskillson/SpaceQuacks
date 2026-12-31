"""Independent checks of the bridge, dynamics, dwell rule and negative cases."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'research'))
from cradle_engine import *
import mujoco as mj
from scipy.spatial.transform import Rotation

def independent(f,variant=0):
    m=mj.MjModel.from_xml_path(str(HERE/'cradle.xml'))
    if variant in (1,2):m.opt.timestep/=2**variant
    if variant==3:m.geom_friction[:,0]=.23
    if variant==4:m.jnt_stiffness[1:]=30
    d=mj.MjData(m)
    d.qpos[:3]=f[1:4]+[0,0,83]
    d.qvel[:3]=f[4:7]
    rot=lambda t:Rotation.from_rotvec([-(f[8]+t*f[10]),f[7]+t*f[9],0])
    d.qpos[3:7]=rot(0).as_quat(scalar_first=True)
    d.qvel[3:6]=(rot(0).inv()*rot(1.e-5)).as_rotvec()/1.e-5
    dt=m.opt.timestep
    recording=[];elapsed=0
    forces=[];active=[];peaks=[];collision=0
    dist=0;rebound=0;travel=0;swing=0
    for i in range(round(1.8/dt)):
        q=d.qpos.copy()
        mj.mj_step(m,d)
        force=np.zeros(2);peak=np.zeros(2)
        for j,con in enumerate(d.contact):
            f6=np.zeros(6)
            mj.mj_contactForce(m,d,j,f6)
            if f6[0]<=0:continue
            dist=max(dist,-con.dist)
            labels=[m.geom(id).name for id in con.geom]
            which=next((k for k,s in enumerate(['port','starboard']) if set(labels)=={s+'_pin',s+'_rail'}),None)
            if which is None:collision=1;continue
            z=(con.frame.reshape(3,3).T@f6[:3])[2]
            force[which]+=z/9.81*(1 if labels[1].endswith('_pin') else -1)
            peak[which]+=f6[0]/9.81
        peaks.append(peak)
        forces.append(force)
        active.append(force>.05)
        elapsed=elapsed+1 if active[-1].all() else 0
        travel=max(travel,abs(d.qpos[7:]).max())
        if active[-1].any() or rebound>0:rebound=max(rebound,d.qvel[2])
        up=Rotation.from_quat(d.qpos[3:7],scalar_first=True).apply([0,0,29])
        swing=max(swing,np.linalg.norm(d.qpos[:2]+up[:2]))
        if not i%round(.01/dt):
            recording.append([i*dt,*q,*force,elapsed*dt,collision,*np.max(np.array(peaks),axis=0)])
    return np.array(recording),np.array([*(np.max(peaks,axis=0)),np.min(forces[-round(.5/dt):]),
                                       elapsed*dt,travel,dist,rebound,swing,collision])

def expected(x):
    f=lambda k:x[...,KIND[k]]
    at=f('reached')==1
    entry=at&(f('offset')<1.3)&(f('speed')<1.8)&(f('vertical')<3.2)&(f('split')<.42)&(f('tilt')<.07)&(f('spin')<.13)
    port,star=f('firstPort'),f('firstStar')
    sim=f('simulated')==1
    pair=sim&(port>=0)&(star>=0)&(np.maximum(port,star)<=.75)&(abs(port-star)<=.5)
    hold=pair&(f('dwell')>=.5)&(f('collision')==0)&(f('escape')==0)&(f('peakPort')<=4)&(f('peakStar')<=4)&(f('travel')<=1.10)&(f('depth')<=.1)&(f('rebound')<=1.6)&(f('swing')<=1.85)&(f('warning')==0)
    for name,y in [('entry',entry),('paired',pair),('retained',hold),('held',hold&entry)]:
        np.testing.assert_array_equal(f(name),y)
    np.testing.assert_array_equal(f('minLoad')>.05,f('dwell')>=.5)
    return entry&hold

def test():
    centered=np.array([0.,0,0,.04,0,0,-.1,0,0,0,0])
    differences=[];symmetry=[];frames=0;failures=0
    for i in range(5):
        nominal,tr=pose(centered,i)
        np.testing.assert_array_equal(nominal[[0,3,10,22,23]],[1]*5)
        np.testing.assert_allclose(tr[-1,10:12],.5,atol=.001,rtol=0)
        np.testing.assert_allclose(tr[-1,8:10],-9.81/(60 if i==4 else 30),atol=.0003,rtol=0)
        analytic=(np.sqrt(.1**2+2*9.81*.04)-.1)/9.81
        assert abs(nominal[11]-analytic)<.0025 and nominal[11]==nominal[12]
        expected(nominal)
        for k,v in [(1,2.),(2,.8),(6,-5),(9,.16),(2,7)]:
            b=centered.copy();b[k]=v
            res,_=pose(b,i);expected(res)
            assert not res[0]
            if k==2 and v==.8:assert res[21]
            failures+=1
        for scale in (0.,1.):
            start=np.array([0.,.09,.15*scale,.095,-.19,.08*scale,-.42,.012,.007*scale,-.014,.016*scale])
            a,q=pose(start,i)
            rev=start.copy();rev[[2,5,8,10]]*=-1
            b,r=pose(rev,i)
            np.testing.assert_allclose(q[:,[1,2,3,8,9,10,11]],r[:,[1,2,3,9,8,11,10]]*[1,-1,1,1,1,1,1],atol=2.e-6,rtol=0)
            symmetry.append(float(np.max(np.abs(q[:,10]-r[:,11]))))
            rec,s=independent(start,i)
            np.testing.assert_allclose(rec,q,atol=3e-6,rtol=0.)
            np.testing.assert_allclose(s,a[13:22],atol=3e-6,rtol=0.)
            differences.append(float(np.max(abs(q-rec))))
            frames+=len(q)
    model,p,g=get_inputs()
    w,z=histories(460627,16,1,model)
    cfg=[spec(1,p),spec(3,p,mask=1),armed(p,1)]
    game,capture,hand,frames0=batch(w,cfg,1,True)
    np.testing.assert_array_equal(run(w,cfg),game)
    game2,capture2,hand2,_=batch(w,cfg,1,False,1)
    for a,b in zip([game,capture,hand],[game2,capture2,hand2]):np.testing.assert_array_equal(a,b)
    expected(capture)
    for i,j in np.ndindex(hand.shape[:2]):
        v=hand[i,j]
        if not capture[i,j,0,1]:continue
        R=Rotation.from_rotvec([-v[8],v[7],0]).as_matrix()
        low=min(v[3]-29+(R@[0,side,29])[2] for side in [-6.3,6.3])
        assert abs(low-.04)<1e-11
        flight,_=run(w.take([i]),[cfg[j]],True)
        k=int(v[0]*50)
        expectedRow=flight[k,:11]*(1-(v[0]*50-k))+flight[k+1,:11]*(v[0]*50-k)
        np.testing.assert_allclose(v,expectedRow,rtol=0,atol=1.e-10)
        x,t=pose(v)
        np.testing.assert_array_equal(x,capture[i,j,0])
        np.testing.assert_array_equal(t,frames0[i,j,0])
    report=dict(equilibriumVariants=5,mirroredDrops=len(symmetry),independentFrames=frames,
            maxSymmetryError=max(symmetry),maxPoseError=max(differences),failureExamples=failures,
            bridgeReplays=int(capture[:,:,:,1].sum()),workerAgreement=True)
    write_json(OUT/'cradle-check.json',report)
    print(report)
if __name__=='__main__':test()
