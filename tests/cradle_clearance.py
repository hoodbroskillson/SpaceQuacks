"""Independently locate initial overlap and load on every nominal handoff."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'research'))
from cradle_physics import mj, np, HERE, OUT, Rotation, expected, write_json

class Clearance:
    def __init__(self):
        self.m=mj.MjModel.from_xml_path(str(HERE/'cradle.xml'))
        self.d=mj.MjData(self.m)
        self.load=np.empty(6)
    def inspect(self,states,x):
        m=self.m;d=self.d
        active=np.flatnonzero(x[:,10])
        state=states[active]
        rot=lambda dt:Rotation.from_rotvec(np.column_stack([-(state[:,8]+dt*state[:,10]),
             state[:,7]+dt*state[:,9],np.zeros(len(state))]))
        rot0=rot(0)
        q=np.column_stack([state[:,1:4]+[0,0,83],rot0.as_quat(scalar_first=True),np.zeros((len(state),2))])
        w=np.column_stack([state[:,4:7],(rot0.inv()*rot(1e-5)).as_rotvec()/1e-5,np.zeros((len(state),2))])
        overlap=np.zeros(len(x));loaded=np.zeros(len(x),bool)
        for i,row in enumerate(active):
            mj.mj_resetData(m,d);d.qpos[:]=q[i];d.qvel[:]=w[i]
            mj.mj_forward(m,d)
            for j,c in enumerate(d.contact):
                assert set(c.geom) not in ({2,4},{3,6})
                overlap[row]=max(overlap[row],-c.dist)
                mj.mj_contactForce(m,d,j,self.load)
                if self.load[0]>0:loaded[row]=True
        bad=x[:,21]>0
        assert not (loaded&~bad).any()
        return dict(integrated=len(active),overlap=int((overlap>0).sum()),activeAtStart=int(loaded.sum()),
           activeLaterOnly=int((bad&~loaded).sum()),maxPenetrationAtStart=float(overlap.max()),heldWithOverlap=int(((overlap>0)&(x[:,0]>0)).sum()),
           strictNoOverlapHolds=int(((overlap==0)&(x[:,0]>0)).sum()))

def main():
    base=OUT/'Cradle'
    audit=Clearance()
    summary={}
    for label in ('ordinary','hard','Control/hard'):
        file=base/(label+'.npz')
        with np.load(file) as f:
            c=f['contact'];h=f['hand']
            names=f['arms'].tolist()
            expected(c)
            if c.ndim==5:c=c[:,:,:,0,:]
        rows={}
        for k,key in enumerate(('normal','reversed')):
            rows[key]={n:audit.inspect(h[:,k,j],c[:,k,j]) for j,n in enumerate(names)}
        print('PASS',label,rows['normal']['RigCheck'],flush=True)
        summary[label]=rows
    write_json(base/'clearance.json',summary)
if __name__=='__main__':main()
