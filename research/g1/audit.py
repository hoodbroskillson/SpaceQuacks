"""Recompute every G1 cost using complete CRC-checked members. No network."""
import os
os.environ['HDF5_PLUGIN_PRELOAD']='::'
import h5py
import numpy as np
from pathlib import Path
import csv, io, json, struct, hashlib, sys, zipfile, zlib, itertools
from fetch import CACHE, IDS, HERE

OUT=HERE.parents[1]/'Evidence'/'Storm'/'G1'
OUT.mkdir(parents=True,exist_ok=True)
EXPECTED={int(r[0]):list(map(int,r[1:])) for r in list(csv.reader((HERE/'reference.csv').open()))[1:]}
GROUPS=[('Yaw 2016',129,141),('Yaw 100%',646,652),('Yaw 70%',667,673),('Yaw 50%',681,687),
        ('Pulse',922,929),('Helix 0',988,991),('Helix -20',1034,1037),('Dynamic yaw',1069,1141)]
def require(ok,label):
    if not ok:raise ValueError(label)
def block_cost(x,width):
    b=x.reshape(-1,width,2).mean(1)
    require(b.shape==(300,2) and np.isfinite(b).all(),'Invalid blocks')
    cent=b-b.mean(0)
    return float(np.sqrt(np.sum(cent**2)/len(b)))

def read_sim(b):
    f=io.BytesIO(b)
    def read(fmt):
        return struct.unpack('<'+fmt,f.read(struct.calcsize('<'+fmt)))
    typ,width,n,N,t0,dt=read('hhiidd')
    require((typ,n,t0,dt)==(4,19,0.,.0004) and N in (150001,172826),'Unexpected OpenFAST grid')
    slope,bias=np.frombuffer(f.read(8*n),'<f4').reshape(2,n).astype(float)
    f.read(read('i')[0])
    names,units=([f.read(width).decode('ascii').strip() for _ in range(n+1)] for _ in range(2))
    data=np.frombuffer(f.read(),'<i2').reshape(N,n)
    def ch(name,unit):
        i=names.index(name)
        require(i>0 and units[i]==unit and names.count(name)==1,'Channel '+name)
        y=(data[75000:150000,i-1].astype(float)-bias[i-1])/slope[i-1]
        require(np.isfinite(y).all() and len(y)==75000,name)
        return y
    q=(ch('TwHt1MLxt','(kN-m)')+1j*ch('TwHt1MLyt','(kN-m)'))*1000
    return q,ch('YawPzn','(deg)'),ch('RotSpeed','(rpm)'),ch('Wind1VelX','(m/s)')

def read_tunnel(data):
    with h5py.File(io.BytesIO(data),'r') as f:
        wt=f['WTsData/WT1']
        # Root Time is a separate 2500 Hz clock. WT1 is sampled every tenth sample.
        time=f['Time']
        N=wt['RotorSpeed'].size
        require(N>=15000 and abs(time.size-10*N)<10,'WT1 duration mismatch')
        np.testing.assert_allclose(time[75000:150000:10],np.arange(7500,15000)/250,atol=1e-5,rtol=0)
        def ch(k):
            d=wt[k]
            require(d.size==N and not d.is_virtual and d.external is None,'Unrecognized WT1 channel')
            a=d[7500:15000].astype(float).ravel()
            require(len(a)==7500 and np.isfinite(a).all(),k)
            return a
        fast='FA' in wt['Tower']
        axes=['FA','SS'] if fast else ['NS','EW']
        raw,filtered=[np.column_stack([ch(path+'Tower/'+ax) for ax in axes]) for path in ('','FilteredLoads/')]
        return fast,raw,filtered,ch('RotorSpeed')

def evaluate(key,index,simzip):
    member=index.getinfo(f'DATA_test_{key}.nc')
    tunnel=(CACHE/f'{key}.nc').read_bytes()
    require(len(tunnel)==member.file_size and zlib.crc32(tunnel)==member.CRC,'Bad WT1 CRC')
    fast,a,b,r=read_tunnel(tunnel)
    sim=simzip.read(f'Simulations Outputs/G1_Controller_ID{key}.outb')
    q,yaw,speed,trace=read_sim(sim)
    if fast:q*=np.exp(-1j*np.deg2rad(yaw))
    z=np.column_stack([q.real,q.imag])
    costs=np.array([block_cost(z,250),block_cost(a,25),block_cost(b,25)])
    return dict(id=key,fast=int(fast),sim=costs[0],tunnel=costs[1],corrected=costs[2],
        simRPM=speed.mean(),rpm=r.mean(),maxDelta_nNm=float(abs(costs*1e9-EXPECTED[key]).max()),
        simSHA256=hashlib.sha256(sim).hexdigest(),tunnelSHA256=hashlib.sha256(tunnel).hexdigest(),
        simBytes=len(sim),tunnelBytes=len(tunnel),crc32=f'{member.CRC:08x}'),trace

def csvfile(name,records):
    with (OUT/name).open('w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f,list(records[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)

def summarize():
    pairs=[]; table=[]
    for label,lo,hi in GROUPS:
        ids=[key for key in IDS if lo<=key<=hi]
        row={'group':label,'ids':ids,'comparisons':len(ids)*(len(ids)-1)//2}
        for k,name in ((1,'raw'),(2,'corrected')):
            diff={i:EXPECTED[i][0]-EXPECTED[i][k] for i in ids}
            top=max(diff,key=diff.get)
            bottom=min(diff,key=diff.get)
            bound=diff[top]-diff[bottom]
            # Each reported input carries a conservative ±1 nN m arithmetic
            # guard, so a 4-term contrast has an outward allowance of 4.
            row[name]=dict(B_nNm=bound,outward_nNm=bound+4,from_id=top,to_id=bottom,flips=0)
            for first,last in itertools.combinations(ids,2):
                i,j=sorted((first,last),key=lambda q:-EXPECTED[q][0])
                twin=EXPECTED[i][0]-EXPECTED[j][0]
                lab=EXPECTED[i][k]-EXPECTED[j][k]
                row[name]['flips']+=int(twin*lab<0)
                pairs.append(dict(group=label,channel=name,source=i,target=j,twin_nNm=twin,
                    measured_nNm=lab,error_nNm=twin-lab,within=abs(twin-lab)+4<=bound+4))
        table.append(row)
    require(len(pairs)==452 and all(r['within'] for r in pairs),'Comparison count or bounds')
    for name,flips,short in [('raw',3,54),('corrected',1,36)]:
        subset=[a for a in pairs if a['group']!='Helix 0' and a['channel']==name and a['twin_nNm']>127000000]
        require(len(subset)==81 and sum(x['measured_nNm']<0 for x in subset)==flips and
                sum(x['error_nNm']>127000000 for x in subset)==short,'Extrapolation check')
    (OUT/'bounds.json').write_text(json.dumps(table,indent=2)+'\n')
    csvfile('contrasts.csv',pairs)
    return table

def main(quick):
    rows=[];winds=[]
    with zipfile.ZipFile(io.BytesIO((CACHE/'index.bin').read_bytes())) as z,zipfile.ZipFile(CACHE/'openfast.zip') as sz:
        for key in IDS:
            if quick and not (CACHE/f'{key}.nc').exists():continue
            row,v=evaluate(key,z,sz)
            rows.append(row);winds.append(v)
            if row['maxDelta_nNm']>.51:print('Check',key,row['maxDelta_nNm'],[row[k] for k in ('sim','tunnel','corrected')],EXPECTED[key])
    print('Complete pairs',len(rows),'largest rounding residual in nN m',max(x['maxDelta_nNm'] for x in rows))
    require(max(x['maxDelta_nNm'] for x in rows)<.51,'Does not reproduce rounded records')
    if quick:return
    require(len(rows)==69 and sum(x['fast'] for x in rows)==18,'Missing ID or wrong gauge')
    corr=np.corrcoef(winds)[np.triu_indices(len(rows),k=1)]
    require(len(corr)==2346 and (corr>.99).sum()==1164,'Unexpected forcing comparison')
    csvfile('verification.csv',rows)
    table=summarize()
    (OUT/'audit.json').write_text(json.dumps(dict(pairs=len(rows),fast=18,within_group=sum(r['comparisons'] for r in table),
      correlations=len(corr),median_correlation=float(np.median(corr)),above_099=int((corr>.99).sum()),
      max_delta_nNm=max(x['maxDelta_nNm'] for x in rows),md5=hashlib.md5((CACHE/'openfast.zip').read_bytes()).hexdigest()),indent=2)+'\n')
if __name__=='__main__':main('--quick' in sys.argv)
