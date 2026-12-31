"""Independently integrate the film case at every step and project for Lean.
Read the sealed initial poses from the scored panel. The film is not an input.
"""
from pathlib import Path
import json,math,hashlib
import numpy as np
import mujoco as mj
from scipy.spatial.transform import Rotation

ROOT=Path(__file__).resolve().parents[1]
MODEL=ROOT/'research/cradle.xml'
OUT=ROOT/'Evidence/Storm'
SOURCE=OUT/'Cradle/hard.npz'
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def compare(v,limit,inclusive=False):
    # All distances and speeds below are nonnegative. For < use floor, for
    # <= or > use ceil. Check every comparison against the unrounded value.
    v=max(0,float(v))
    z=int((math.ceil if inclusive else math.floor)(1_000_000*v))
    if inclusive:assert (z<=limit)==(v<=limit/1_000_000),(v,z,limit)
    else:assert (z<limit)==(v<limit/1_000_000),(v,z,limit)
    return z

def log(file,case,mode,start,ref,rendered=None):
    stride=[4,8,16,4,4][mode]
    model=mj.MjModel.from_xml_path(str(MODEL))
    if mode in (1,2):model.opt.timestep/=2**mode
    if mode==3:model.geom_friction[:,0]=.23
    if mode==4:model.jnt_stiffness[1:]=30.
    data=mj.MjData(model)
    step=model.opt.timestep
    t,x,y,z,vx,vy,vz,u,v,du,dv=start
    ori=Rotation.from_rotvec([-v,u,0])
    later=Rotation.from_rotvec([-v-dv*1e-5,u+du*1e-5,0])
    data.qpos[:3]=[x,y,z+83]
    data.qpos[3:7]=ori.as_quat(scalar_first=True)
    data.qvel[:3]=[vx,vy,vz]
    data.qvel[3:6]=(ori.inv()*later).as_rotvec()/1e-5
    point=np.array([[0,-6.06,29],[0,6.06,29]])
    pos=ori.apply(point)
    offset=np.linalg.norm((pos-point)[:,:2]+[x,y],axis=1)
    pinVel=(later.apply(point)-pos)*1e5+np.array([vx,vy,vz])
    entry=[offset.max(),np.max(np.linalg.norm(pinVel[:,:2],axis=1)),np.max(abs(pinVel[:,2])),abs(pos[1,2]-pos[0,2]),
       math.hypot(u,v),math.hypot(du,dv)]
    np.testing.assert_allclose(entry,ref[4:10],atol=1e-8,rtol=0)
    values=[compare(x,n) for x,n in zip(entry,[1300000,1800000,3200000,420000,70000,130000])]
    encoded=lambda t:round(t/step)+1 if t>=0 else 0
    target=[encoded(ref[11]),encoded(ref[12]),round(ref[16]/step),*map(int,ref[[3,22,23,0]])]
    print(case,mode,*values,*target,file=file)
    forces=[];worst=np.zeros(2);q=np.empty(6);minLoad=1e10;end=0;collision=False;maxError=0
    mapping={frozenset((s+'_pin',s+'_rail')):(j,s+'_pin') for j,s in enumerate(['port','starboard'])}
    for tick in range(180*stride):
        before=data.qpos[:9].copy()
        mj.mj_step(model,data)
        f=np.zeros(2);n=np.zeros(2);hit=False;depth=0.
        for j,c in enumerate(data.contact):
            if c.efc_address<0:continue
            mj.mj_contactForce(model,data,j,q)
            if q[0]<=0:continue
            names=[model.geom(k).name for k in c.geom]
            depth=max(depth,-c.dist)
            pair=mapping.get(frozenset(names))
            if pair is None:hit=True;continue
            side,pin=pair
            # Convert frame-local force to its upward component on the pin.
            f[side]+=(c.frame.reshape(3,3).T@q[:3])[2]*(1 if names[1]==pin else -1)/9.81
            n[side]+=q[0]/9.81
        p=data.qpos
        travel=max(abs(p[7:9]))
        pincenter=Rotation.from_quat(p[3:7],scalar_first=True).apply([0,0,29])+p[:3]
        swing=math.hypot(*pincenter[:2])
        collision|=hit
        flags=int(hit)+2*int(p[2]<76)+4*int(any(s.number for s in data.warning))
        worst=np.maximum(worst,n)
        loads=[compare(val,50000,True) for val in f]
        if tick>=130*stride:minLoad=min(minLoad,min(f))
        forces.append(f)
        end=end+1 if min(loads)>50000 else 0
        if rendered is not None and tick%stride==0:
            pose=[tick*step,*before,*f,end*step,float(collision),*worst]
            np.testing.assert_allclose(rendered[tick//stride],pose,atol=1.e-8,rtol=0)
        peak=compare(max(n),4000000,True)
        print(tick,*loads,peak,compare(travel,1100000,True),compare(depth,100000,True),
              compare(data.qvel[2],1600000,True),compare(swing,1850000,True),flags,file=file)
    fs=np.array(forces)
    engaged=(fs>.05)
    first=[int(np.flatnonzero(h)[0])+1 if h.any() else 0 for h in engaged.T]
    assert first==target[:2] and end==target[2] and collision==bool(ref[21])
    assert fs.min()>=-0.0000001 and first[0] and first[1] or mode==4
    maxError=max(abs(np.array([*worst,minLoad])-ref[13:16]))
    assert maxError<1e-7,maxError
    return int(len(fs)),float(maxError)

def project():
    folder=OUT/'Lean'
    folder.mkdir(exist_ok=True)
    target=folder/'support.txt'
    with np.load(SOURCE) as f:
        index=[f['arms'].tolist().index(name) for name in ['RigForecast','RigCheck']]
        results=f['contact'][1961][:,index]
        hand=f['hand'][1961][:,index]
    movie=json.loads((ROOT/'.staging/late-film.json').read_text())
    count=0;err=0
    with target.open('w',encoding='ascii',newline='\n') as file:
        for case in range(4):
            sensor,pilot=divmod(case,2)
            for mode in range(5):
                ref=results[sensor,pilot,mode]
                assert ref[1]==ref[10]==1 and ref[0]==int(case!=2)
                clip=movie[['honest','trials'][sensor]][['RigForecast','RigCheck'][pilot]]
                n,e=log(file,case,mode,hand[sensor,pilot],ref,clip['poses'] if mode==0 else None)
                count+=n;err=max(err,e)
    report=dict(course=1962,runs=20,integrationSteps=count,peakAndMinimumLoadMaxError=err,
        projections=digest(target),input=digest(SOURCE),model=digest(MODEL))
    (folder/'support-check.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report,flush=True)
    return target
def project_trim():
    folder=OUT/'Lean'
    target=folder/'trim-support.txt'
    source=OUT/'Cradle/Level/hard.npz'
    movie=json.loads((ROOT/'.staging/trim-film.json').read_text())
    assert movie['story']['id']==142
    count=0;err=0
    with np.load(source) as file:
        ids=[file['arms'].tolist().index(k) for k in ['LateTrim','Level']]
        data=file['variants'][141,ids]
        start=file['hand'][141,ids]
        assert not file['sweep'][141,ids,0].any()
    with target.open('w',encoding='ascii',newline='\n') as handle:
        for i,name in enumerate(['LateTrim','Level']):
            clip=movie['trials'][name]
            np.testing.assert_array_equal(start[i],clip['hand'])
            for mode in range(5):
                ref=data[i,mode]
                assert ref[0]==i and ref[1]==ref[10]==1
                n,e=log(handle,i,mode,start[i],ref,clip['poses'] if mode==0 else None)
                count+=n;err=max(err,e)
    report=dict(course=142,runs=10,integrationSteps=count,peakAndMinimumLoadMaxError=err,comparedRenderPoses=360,
        projections=digest(target),input=digest(source),model=digest(MODEL))
    (folder/'trim-support-check.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report,flush=True)
    return target
def project_reflex():
    """Verify all four nominal clips and the sensitivity settings from the sealed handoffs."""
    folder=OUT/'Lean'
    target=folder/'reflex-support.txt'
    path=OUT/'Cradle/Reflex'
    record=json.loads((path/'story.json').read_text())
    movie=json.loads((ROOT/'.staging/reflex-film.json').read_text())
    assert record==movie['details'] and record['id']==movie['story']['id']==2017
    count=0;err=0.;references={}
    with target.open('w',encoding='ascii',newline='\n') as handle:
        for j,source in enumerate(['normal','reversal']):
            archive=path/(source+'.npz')
            references[source]=digest(archive)
            with np.load(archive) as raw:
                ids=[raw['arms'].tolist().index(k) for k in ['Level','Reflex']]
                starts=raw['hand'][2016,ids]
                data=raw['contact'][2016,ids]
                fields=raw['fields'].tolist()
                assert not raw['sweep'][2016,ids,0].any()
                np.testing.assert_array_equal(raw['signal'][2016],record['winds'][source]['signal'])
            for i,name in enumerate(['Level','Reflex']):
                clip=movie['trials' if j else 'honest'][name]
                np.testing.assert_array_equal(starts[i],clip['hand'])
                np.testing.assert_array_equal([clip['support'][k] for k in fields],data[i])
                for mode,setting in enumerate(['nominal','half','quarter','lowFriction','stiff']):
                    ref=np.array([clip['settings'][setting][k] for k in fields])
                    assert ref[0]==(not j or i==1 and mode!=4)
                    if not mode:np.testing.assert_array_equal(ref,data[i])
                    n,e=log(handle,2*j+i,mode,starts[i],ref,clip['poses'] if mode==0 else None)
                    count+=n;err=max(err,e)
    assert count==25920
    report=dict(course=2017,runs=20,integrationSteps=count,peakAndMinimumLoadMaxError=err,comparedRenderPoses=720,
                projections=digest(target),inputs=references,selected=digest(path/'story.json'),model=digest(MODEL))
    out=folder/'reflex-support-check.json'
    if out.exists():assert json.loads(out.read_text())==report
    else:out.write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print('Reflex film checked.',count,'steps. Largest discrepancy',err,flush=True)
    return target
if __name__=='__main__':project();project_trim();project_reflex()
