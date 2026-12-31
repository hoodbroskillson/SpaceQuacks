"""Re-run the sealed training and all panels without overwriting their results.
Use --all for everything, or specify one or more stages for a partial audit.
"""
import sys,time,argparse,contextlib,hashlib,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'research'))
from experiment import *
import calibrate,weather,train,watch,challenge

def exact(actual,expected,name='array'):
    if isinstance(actual,dict):
        if json.loads(json.dumps(actual))!=expected:raise AssertionError(name+' differs')
    elif not np.array_equal(actual,expected):
        if np.issubdtype(np.asarray(actual).dtype,np.number):
            print(name,'Max abs discrepancy',np.max(abs(actual-expected)))
        np.testing.assert_array_equal(actual,expected,err_msg=name)

def checkpoint(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def replay(keys):
    print('Replay using',JOBS,'workers',flush=True)
    stamp=verify_freeze()
    wf=OUT/'watch-freeze.json'
    planned=json.loads(wf.read_text())
    if planned.pop('parent')!=stamp or planned!=files(planned):raise ValueError('Watch files changed')
    model,p,gate=get_inputs()
    folder=TEMP/'reproduction'
    folder.mkdir(exist_ok=True)
    out=dict(freeze=stamp,method='Exact equality of every array element and every training history value',stages={})
    elapsed=time.perf_counter()
    def progress(*args):
        print(*args,round(time.perf_counter()-elapsed,1),'s',flush=True)
    def seal(stage,n,**extra):
        out['stages'][stage]=dict(flights=n,**extra)
        progress('PASS',stage,n)
        write_json(folder/'progress.json',out)
    prediction=weather.fit_predictor()
    exact(prediction,model,'Re-fitted predictor')
    progress('Re-fitted all forecast coefficients')
    if 'train' in keys:
        train.STAGE=folder
        train.PRED=prediction
        arts={}
        for run in range(3):
            with (folder/f'seed-{run}.log').open('w') as f,contextlib.redirect_stdout(f):
                train.run(run)
            for v in sorted((OUT/'Training').glob('*.json')):
                if (int(v.stem.split('-')[-1])-3000)//10!=run:continue
                fresh=folder/v.name
                exact(json.loads(fresh.read_text()),json.loads(v.read_text()),v.name)
                arts[v.stem]=checkpoint(v)
            progress('Reproduced',len(arts),'complete searches')
        if len(arts)!=12:raise ValueError('Incomplete training')
        seal('train',12*(79872+9*960),searches=arts,generations=624,rewardEpisodes=12*79872,selectionEpisodes=12*9*960)
    if 'gate' in keys:
        cal=calibrate.stage('calibration',p,model)
        cert=calibrate.stage('certification',p,model)
        exact(cal,np.load(OUT/'calibration.npy'),'calibration')
        exact(cert,np.load(OUT/'certification.npy'),'certification')
        exact(calibrate.decide(cal,cert),gate,'certificate')
        seal('gate',2*len(cert),calibrationHistories=len(cal),certificationPairs=len(cert))
    for name in ('ordinary','hard'):
        if name not in keys:continue
        desc=P['partitions'][name];n=desc['n']
        rules=pilots(p,gate['mask'])
        with np.load(DATA/(name+'.npz')) as f:
            store={k:f[k] for k in f.files}
        exact(list(rules),store['arms'])
        for block in range(desc['blocks']):
            w,z=histories(desc['base']+block,n,int(name=='hard'),model,CHANNELS)
            w=suite(w,p)
            s=slice(block*n,(block+1)*n)
            exact(scenario_hash(w),store['digest'][s],'history digest')
            exact(w.fly(list(rules.values())),store['stats'][s],name)
            exact(groups(z.sensors),store['group'][s])
            for k,v in z.scenario.items():exact(v,store[k][s],k)
            for j,channel in enumerate(CHANNELS):
                e,r,c=error_metrics(z,w.streams[:,j])
                exact(r,store['rmse_'+channel][s])
                if not j:
                    exact(e,store['error'][s]);exact(c,store['valid'][s])
                    exact(w.streams[:,0,0,:4],store['stamp'][s])
            if (block+1)%24==0:progress(name,block+1)
        seal(name,store['stats'].shape[0]*len(rules),records=int(store['stats'].size))
    if 'monitor' in keys:
        info=watch.PLAN;n=info['n']
        cfg=dict(A=spec(1,p),F=spec(3,p,mask=gate['mask']),Watch=watch.armed(p,gate['mask']),Wide=watch.armed(p,7),C=spec(2,p))
        with np.load(DATA/'monitor.npz') as f:
            a=f['stats'];exact(list(cfg),f['arms'])
        for j in range(info['blocks']):
            w,z=histories(info['seed']+j,n,1,model)
            for face in range(2):
                if face:w.streams[:,:,:,4:]*=-1
                actual=watch.run(w,list(cfg.values()))
                exact(actual,a[j*n:(j+1)*n,face],'monitor')
            if (j+1)%16==0:progress('sensor',j+1)
        seal('monitor',int(np.prod(a.shape[:-1])),records=int(a.size))
    if 'challenge' in keys:
        for name in challenge.PANELS:
            desc=P['partitions'][name];n=desc['n']
            with np.load(DATA/(name+'.npz')) as f:store={k:f[k] for k in f.files}
            for block in range(desc['blocks']):
                s=slice(block*n,(block+1)*n)
                arr,arms,aux=challenge.one(name,desc['base']+block,n,model,p,gate)
                exact(arms,store['arms'])
                exact(arr,store['stats'][s],name)
                for k,item in aux.items():exact(item,store[k][s],name+'/'+k)
            count=sum(int(np.prod(store[k].shape[:-1])) for k in ('stats','half','reference') if k in store)
            seal(name,count)
    if 'grid' in keys:
        desc=P['partitions']['grid'];n=desc['n']
        for phase in range(3):
            for band in range(2):
                file=DATA/f'grid-{phase}-{band}.npz'
                with np.load(file) as f:stored={k:f[k] for k in f.files}
                exact(stored['cells'],CELLS)
                for block in range(desc['blocks']):
                    w,meta=controlled(desc['base']+block,n,phase,band)
                    s=slice(block*n,(block+1)*n)
                    m=w.fly(grid_rules(p));check_first(m,meta)
                    exact(m,stored['stats'][s],file.stem)
                    for k,v in meta.items():exact(v,stored[k][s])
                    if (block+1)%32==0:progress(file.stem,block+1)
                seal(file.stem,int(np.prod(stored['stats'].shape[:-1])),records=int(stored['stats'].size))
    if verify_freeze()!=stamp:raise RuntimeError('Input changed since replay began')
    out['flights']=sum(k['flights'] for k in out['stages'].values())
    out['predictorExact']=True
    out['all']=set(keys)==set(choices)
    if out['all']:
        if len(out['stages'])!=16:raise ValueError('Missing panel')
        out['evidence']={str(x.relative_to(OUT).as_posix()):checkpoint(x) for x in sorted(DATA.glob('*.npz'))}
        write_json(OUT/'reproduction.json',out)
    print('Checked',out['flights'],'flights in',len(out['stages']),'stages',flush=True)

choices=['train','gate','ordinary','hard','monitor','challenge','grid']
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--all',action='store_true')
    cli.add_argument('parts',nargs='*')
    a=cli.parse_args()
    if not a.all and (not a.parts or set(a.parts)-set(choices)):cli.error('Use --all or stages '+', '.join(choices))
    replay(choices if a.all else a.parts)
