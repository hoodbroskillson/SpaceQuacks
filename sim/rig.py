"""Build the harnessed Microduck mechanism from Pollen's Apache-licensed MJCF."""
import xml.etree.ElementTree as E
from pathlib import Path
import json, math, sys
import mujoco as mj
import numpy as np

root=Path(__file__).resolve().parent

def model_tree():
    tree=E.parse(root/'robot/robot_groundcontact.xml').getroot()
    for block in list(tree):
        if block.tag in ('sensor','asset','contact','actuator','equality','tendon','keyframe'):
            tree.remove(block)
    tree.find('compiler').attrib.pop('meshdir',None)
    for body in tree.iter('body'):
        for child in list(body):
            if child.tag in ('geom','freejoint','camera','light'): body.remove(child)
    return tree

def compile_tree(tree):
    return mj.MjModel.from_xml_string(E.tostring(tree,encoding='unicode'))

def at(m,values):
    d=mj.MjData(m)
    for k,v in values.items():d.joint(k).qpos[0]=v
    mj.mj_forward(m,d)
    return d

if __name__=='__main__' and '--inspect' in sys.argv:
    m=compile_tree(model_tree())
    for n,h,a in [(0,0,0),(.35,.35,0),(.55,.55,.5),(.65,.4,-.3),(.15,.4,-.5)]:
        d=at(m,dict(neck_pitch=n,head_pitch=h,right_ankle=a))
        print(n,h,a)
        print('jaw, nose, foot',*(np.round(d.site(k).xpos*1000,1) for k in ('mouth_tip','head_camera','right_foot')))
        if n==.35:
            for i in range(1,m.nbody):
                print(m.body(i).name,d.body(i).xpos.round(4),d.body(i).xmat.reshape(3,3).round(3).tolist())
            print('axes',d.xaxis.round(3))
    sys.exit()

# Modified for SpaceQuacks in 2026. Source model and licenses are in sim/robot.
# The flight seat supports the torso. Fixed joints are baked at the seated
# position, preserving link identities and mass. The head and right pedal move.
seat=dict(left_hip_pitch=-.94,left_knee=.09,left_ankle=.93,
          right_hip_pitch=.94,right_knee=-.09,right_ankle=-.52,
          mouth=.068,neck_pitch=-.07,head_pitch=.08,head_yaw=0)
axes=['neck_pitch','head_pitch','head_yaw','right_ankle']
def fmt(x):return ' '.join(f'{v:.12g}' for v in x)

def build():
    t=model_tree()
    ref=compile_tree(t)
    atrest=at(ref,seat)
    tip=atrest.site('mouth_tip').xpos.copy()
    axle=atrest.body('ankle_right').xpos.copy()
    t.set('model','SpaceQuacks flight rig / Microduck')
    E.SubElement(t,'option',timestep='0.005',integrator='implicitfast',solver='Newton',
                 iterations='6',tolerance='1e-10', jacobian='dense')
    for body in t.iter('body'):
        j=body.find('joint')
        if j is None:continue
        name=j.get('name')
        if name in axes:
            # Equal DC centering on the yoke and a small return spring
            # on the pedal. Servos are a bounded PD approximation.
            j.set('frictionloss','0.001')
            body.set('gravcomp','1')
            continue
        rot=atrest.body(body.get('name')).xmat.reshape(3,3)
        parent=ref.body(body.get('name')).parentid[0]
        r=atrest.xmat[parent].reshape(3,3).T@rot
        q=np.empty(4)
        mj.mju_mat2Quat(q,r.ravel())
        body.set('quat',fmt(q))
        if name=='mouth':body.set('gravcomp','1')
        body.remove(j)
    world=t.find('worldbody')
    stick=E.SubElement(world,'body',name='stick',pos=fmt(tip),gravcomp='1')
    E.SubElement(stick,'inertial',pos='0 0 0',mass='.020',diaginertia='2e-6 2e-6 2e-6')
    for i,axis in enumerate('xyz'):
        E.SubElement(stick,'joint',type='slide',axis=fmt(np.eye(3)[i]),name='stick_'+axis,
                     damping='.48',stiffness='12' if i!=2 else '2')
    E.SubElement(stick,'site',name='grip',pos='0 0 0')
    pedal=E.SubElement(world,'body',name='pedal',pos=fmt(axle),gravcomp='1')
    E.SubElement(pedal,'joint',name='brass_pedal',type='hinge',axis='0 1 0',stiffness='.032',damping='.006')
    E.SubElement(pedal,'inertial',pos='.012 0 -.025',mass='.048',diaginertia='4e-5 6e-5 4e-5')
    eq=E.SubElement(t,'equality')
    # A captured ball at the mouth tip drives the three spring slides. A boot
    # clips the ankle to a separate sprung pedal. Neither has an actuator.
    E.SubElement(eq,'connect',name='beak_socket',site1='mouth_tip',site2='grip',solref='.011 1',solimp='.99 .999 .0005')
    E.SubElement(eq,'joint',name='foot_clip',joint1='brass_pedal',joint2='right_ankle',
                 polycoef='-0.52 -1 0 0 0',solref='.011 1',solimp='.99 .999 .0005')
    a=E.SubElement(t,'actuator')
    for k in axes:
        E.SubElement(a,'position',name=k,joint=k,kp='5.5',kv='.158',forcerange='-.65 .65')
    E.indent(t)
    E.ElementTree(t).write(root/'cockpit.xml',encoding='unicode')
    m=compile_tree(t)
    d=at(m,{k:seat[k] for k in axes})
    assert m.nq==8 and m.nu==4
    for idx,k in enumerate(axes): assert m.joint(k).id==idx
    for i in range(1,ref.nbody):assert np.linalg.norm(atrest.xpos[i]-d.xpos[i])<1e-7
    print('zero',d.qpos,tip,axle)
    meta=dict(centre=tip.tolist(), axle=axle.tolist(), bones={})
    for i in range(1,ref.nbody):
        b=ref.body(i).name
        meta['bones'][b]=dict(pos=d.xpos[i].tolist(),q=d.xquat[i].tolist())
    for k in ['mouth_tip','right_foot','head_camera','left_foot']:meta[k]=d.site(k).xpos.tolist()
    (root/'rig.json').write_text(json.dumps(meta,indent=2))
    for n,y,p in [(0,0,0),(0,0,1),(1,0,.5),(-1,0,.6),(0,1,.5),(0,-1,.5),(0,0,0)]:
        d.ctrl[:]=[-.07-.44*n,.08-.44*n,.44*y,-.52-.89*p]
        for j in range(100):mj.mj_step(m,d)
        print('inputs',n,y,p,'sensors',d.qpos.round(5),'constraint error mm',round(np.linalg.norm(d.site('grip').xpos-d.site('mouth_tip').xpos)*1000,5))

if __name__=='__main__':build()
