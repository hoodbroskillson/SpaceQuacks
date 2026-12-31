"""Canonical integer projections. The Lean replay never needs a floating-point value."""
from experiment import *
from calibrate import decide

def encode(row):
    keys=['caught','strike','abort','fitOK']
    return sum(int(row[COL[key]])<<i for i,key in enumerate(keys))

def export(dest):
    verify_freeze()
    dest.mkdir(parents=True,exist_ok=True)
    model,p,gate=get_inputs()
    policy=pilots(p,gate['mask'])
    assert policy['A'][0]==1 and policy['F'][0]==3 and policy['F'][1]==0
    assert gate['mask']==1
    with (dest/'pair.txt').open('w',encoding='ascii',newline='\n') as out:
        i=0
        for name in ('ordinary','hard'):
            with np.load(DATA/(name+'.npz')) as t:
                arms=t['arms'].tolist()
                r=t['stats']; gi=t['group']; ids=t['trial']; stamp=t['stamp']; keys=t['digest']
                a,f=arms.index('A'),arms.index('F')
                assert arms==list(policy)
                for j,k in enumerate(keys):
                    assert ids[j]==j and (np.rint(stamp[j])==stamp[j]).all()
                    first,second=r[j,a],r[j,f]
                    # The stored digest identifies immutable settings shared by all arms.
                    vals=[i,a,f,int(k,16),int(k,16),*(stamp[j,:3]+1000),stamp[j,3],gi[j],
                      second[COL['enabled']],encode(first),encode(second),int(np.array_equal(first,second)),policy['F'][1]]
                    print(*map(int,vals),file=out)
                    i+=1
        assert i==24576
    cal=np.load(OUT/'calibration.npy')
    cert=np.load(OUT/'certification.npy')
    assert gate==decide(cal,cert)
    with (dest/'bands.txt').open('w',encoding='ascii',newline='\n') as out:
        for i,row in enumerate(np.vstack((np.pad(cal,((0,0),(0,4))),cert))):
            seed=(510000 if i<len(cal) else 520000)+(i if i<len(cal) else i-len(cal))//128
            assert row[0]==seed and row[1]==i%128
            print(i,int(row[3]),int(np.ceil(row[4]*1000)),*map(int,row[7:]),file=out)

if __name__=='__main__':export(OUT/'Lean')
