"""Independent checks for the interpolated moving-arm diagnostic."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'research'))
from sweep import *
from flip_story import make_source
import mujoco as mj
from scipy.spatial.transform import Rotation

def segments(rng):
    # Unrelated minimizer. Monotone derivative of squared distance,
    # bisection instead of face-order enumeration. Include point segments.
    n=20000
    a,b=rng.normal(0,13,(2,n,3));e=rng.uniform(.01,8,(n,3))
    b[:1000]=a[:1000];b[1000:2000,0]=a[1000:2000,0]
    a[2000:3000]=e[2000:3000]
    b[2000:3000]=a[2000:3000]+rng.random((1000,3))
    low=np.zeros(n);high=np.ones(n);v=b-a
    for _ in range(58):
        mid=.5*(low+high)
        p=a+v*mid[:,None]
        sign=np.sum(v*(p-np.clip(p,-e,e)),axis=1)>0
        high=np.where(sign,mid,high);low=np.where(sign,low,mid)
    p=a+v*mid[:,None]
    target=np.linalg.norm(p-np.clip(p,-e,e),axis=1)
    native=np.zeros(n)
    SW.sweep_segment(np.column_stack([a,b,e]),native,n)
    err=float(np.max(abs(native-target)))
    assert err<1.e-10,err
    return dict(segments=n,maxDistanceError=err)

def native(f,old=False):
    out=np.zeros((len(f),5))
    SW.sweep_frame(np.ascontiguousarray(f[:,:11],float),out,len(f),int(old))
    return out
class Geometry:
    def __init__(self):
        self.m=mj.MjModel.from_xml_path(str(HERE/'cradle.xml'))
        self.d=mj.MjData(self.m)
        self.poses=self.active=0
    def measure(self,f,old=False):
        # Rotate the actual MuJoCo rail bodies around the hinge.
        m,d=self.m,self.d
        rot=Rotation.from_rotvec(np.column_stack([-f[:,8],f[:,7],np.zeros(len(f))]))
        Q=rot.as_matrix()
        gap=f[:,3]+29*(Q[:,2,2]-1)-6.3*abs(Q[:,2,1])
        q=np.clip((f[:,3]-2.8)/33.2 if old else (gap-.04)/4.96,0,1)
        yaw=.35*q*q*(3-2*q)
        p=np.column_stack([f[:,1:4]+[0,0,83],rot.as_quat(scalar_first=True),np.zeros((len(f),2))])
        result=native(f,old)
        np.testing.assert_allclose(result[:,3],gap,atol=1e-12,rtol=0)
        np.testing.assert_allclose(result[:,4],yaw,atol=1e-12,rtol=0)
        for i,qi in enumerate(p):
            th=yaw[i];si=np.sin(th);co=np.cos(th)
            for j,s in [(2,-1),(3,1)]:
                m.body_quat[j]=[np.cos(th/2),0.,0.,s*np.sin(th/2)]
                m.body_pos[j,:2]=[-22+15*co,s*(6.06+15*si)]
            d.qpos[:]=qi
            mj.mj_fwdPosition(m,d)
            self.poses+=1
            live=[c.dist for c in d.contact if c.dist<-1e-8]
            self.active+=bool(live)
            if abs(result[i,0])>1e-6:
                assert bool(live)==bool(result[i,0]<0),(i,qi,result[i],live)
        return result
def synthetic():
    def fake(y,h,xx=0):
        a=np.zeros(59);a[3]=h;a[2]=y;a[1]=xx;return a
    def case(rows):
        f=np.vstack(rows);f[:,0]=.02*np.arange(len(f))
        return f,sweep(f)
    # Both logged endpoints clear, the fast lateral segment crosses an arm.
    f,r=case([fake(-22,.35),fake(0,.35),fake(0,-.1)])
    assert min(native(f[:2])[:,0])>0 and r['status']==1 and 0<r['witnessS']<.02
    assert case([fake(0,72),fake(0,22),fake(0,.7),fake(0,-.1)])[1]['status']==0
    assert case([fake(0,15),fake(0,2)])[1]['status']==3
    assert case([fake(0,.04),fake(0,0)])[1]['status']==3
    assert case([fake(0,70,-27),fake(0,30,-27),fake(0,.01,-27)])[1]['obstacle']==0
    return 5

def compare():
    rng=np.random.default_rng(836022)
    res=segments(rng);res['edgeCases']=synthetic()
    geom=Geometry()
    a=np.zeros((5000,11));a[:,1]=rng.uniform(-39,20,len(a))
    a[:,2]=rng.uniform(-23,23,len(a));a[:,3]=rng.uniform(-2,60,len(a))
    a[:,7:9]=rng.normal(0,.16,(len(a),2))
    geom.measure(a)
    model,_,_=get_inputs();examples=[];pilots=test_profiles()
    baseline=json.loads((TARGET/'result.json').read_text())
    worst=1.
    for origin,idx in [('rail',1962),('vote',3967),('rail',58)]:
        w,story=make_source(idx,origin,model)
        if idx==58:story.update(left='A',right='RigLocal')
        check=[]
        for j,pol in enumerate(['normal','reversed']):
            if j:w.streams[:,:,:,4:]*=-1
            sides={}
            for k in [story['left'],story['right']]:
                f,_=trace(w,pilots[k])
                row=sweep(f)
                t=row['handoffS']
                if idx==58 and k=='A':assert row['status']==1
                else:assert row['status']==0
                if str(idx) in baseline['film']:
                    assert row==baseline['film'][str(idx)][pol+' '+k]['approach']
                # Check the flight ticks and a 1 ms mesh over the last 6 s.
                times=np.unique(np.r_[f[f[:,0]<t,0],np.arange(t-6.,t,.001),t,row['witnessS']])
                frames=np.column_stack([np.interp(times,f[:,0],x) for x in f.T[:11]])
                gaps=geom.measure(frames)
                if row['status']==0:
                    worst=min(worst,float(gaps[:,0].min()))
                    assert gaps[:,0].min()>=row['lowerBound']>0
                else:assert gaps[:,0].min()<0
                if idx==1962:
                    prev=geom.measure(frames[::10],True)
                    assert bool(prev[:,0].min()<0)==bool(sweep(f,True)['status'])
                sides[k]=dict(result=row,minSampledGap=float(gaps[:,0].min()))
            check.append(sides)
        examples.append(dict(story=story,checks=check))
    # Regression for the first interval classifier. It used to stop at
    # an undecided sliver just before a definite intersection.
    borderline=0
    for name,ids in [('hard',[(1423,1,'C'),(1656,1,'C'),(1806,0,'RigForecast'),(2020,0,'C')]),
                     ('control',[(i,q,k) for i,k in [(2114,'Earlier'),(3609,'A'),(5779,'A'),(6379,'A'),(6626,'Earlier')] for q in (0,1)])]:
        seed=POP['hard'] if name=='hard' else PLAN2['seed']
        cfg=make_rules() if name=='hard' else roster()
        with np.load(TARGET/(name+'.npz')) as arc:
            saved=arc['sweep'];arms=arc['arms'].tolist()
        for idx,q,k in ids:
            block,j=divmod(idx-1,64)
            w,z=histories(seed+block,64,1,model)
            if q:w.streams[:,:,:,4:]*=-1
            f,_=trace(w.take([j]),cfg[k]);v=sweep(f)
            np.testing.assert_array_equal(list(v.values()),saved[idx-1,q,arms.index(k)])
            assert v['status']==1 and v['gap']<-1e-6
            p=np.array([[np.interp(v['witnessS'],f[:,0],c) for c in f.T[:11]]])
            before=geom.active
            measured=geom.measure(p)
            assert geom.active==before+1 and abs(measured[0,0]-v['gap'])<1e-11
            borderline+=1
    res.update(mujocoPoses=geom.poses,overlapping=geom.active,trajectories=12,minSampledClearGap=worst,
               confirmedBorderlineIntersections=borderline)
    # Additional replays cover both difficulty levels, all policies, and non-arrivals.
    for name in ('hard','ordinary'):
        with np.load(TARGET/(name+'.npz')) as arc:
            data=arc['sweep'];arms=arc['arms'].tolist()
        with np.load(CAPTURE/(name+'.npz')) as raw:
            g=raw['game']
        ids=sorted(set(range(10))|set(np.flatnonzero((data[:,:,:,0]==3).any(axis=(1,2))).tolist()))
        hist={}
        for i in ids:
            b,j=divmod(i,64)
            if b not in hist:hist[b]=histories(POP[name]+b,64,int(name=='hard'),model)
            w,z=hist[b];s=z.sensors
            story=dict(name=name,id=i+1,c=w.cases[j].tolist(),kind=int(w.kinds[j]),switches=w.swaps[j].tolist(),wind=w.field[j].ravel().tolist(),
                probes=s.probes[j].mean(1).ravel().tolist(),ages=s.age[j].tolist(),health=int(s.status[j]),available=s.present[j].tolist())
            examples.append(dict(story=story,checks=[{k:dict(result=dict(zip(LABELS,data[i,pol,arm].tolist())),verdict=float(g[i,pol,arm,0]))
               for arm,k in enumerate(arms)} for pol in range(2)]))
    write_json(TEMP/'sweep-test.json',dict(cases=examples,rules={k:q.tolist() for k,q in pilots.items()}))
    write_json(TARGET/'geometry.json',res)
    print(res)
if __name__=='__main__':compare()
