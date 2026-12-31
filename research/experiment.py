"""Precommitted holdouts. Run after training, calibration and program freeze."""
import argparse, hashlib, time
from engine import *
from weather import groups, histories, error_metrics, CHANNELS
from diagnostic import controlled, grid_rules, check_first, CELLS, PHASES, BANDS
from calibrate import FROZEN,weights,files,check_off
from control import pilots,suite
from reporting import describe,paired,combine,cols,dump_csv
from bounds import P

DATA=OUT/'Flights'
DATA.mkdir(exist_ok=True)
def verify_freeze(create=False):
    if files(FROZEN)!=json.loads((OUT/'precert.json').read_text()):raise RuntimeError('Precert file changed')
    paths=FROZEN+['research/'+p+'.py' for p in ('experiment','control','reporting')]
    paths+=['Evidence/Storm/'+p for p in ('gate.json','calibration.npy','certification.npy','precert.json')]
    paths+=sorted(x.relative_to(ROOT).as_posix() for x in (OUT/'Training').glob('*.json') if x.relative_to(ROOT).as_posix() not in paths)
    if len([q for q in paths if '/Training/' in q])!=12:raise ValueError('Missing training records')
    value=files(paths)
    path=OUT/'freeze.json'
    if create and not path.exists():write_json(path,value)
    fixed=json.loads(path.read_text())
    if value!=fixed:raise ValueError('Frozen input changed: '+str([k for k,v in fixed.items() if value.get(k)!=v]))
    return hashlib.sha256(path.read_bytes()).hexdigest()

def get_inputs():
    return (json.loads((OUT/'predictor.json').read_text()),weights(P['policy']['main']),
            json.loads((OUT/'gate.json').read_text()))

def scenario_hash(w):
    def one(i):
        h=hashlib.sha256()
        for x in (w.cases,w.swaps,w.field,w.kinds,w.streams):
            h.update(x[i].tobytes())
        return h.hexdigest()
    return np.asarray([one(i) for i in range(len(w))])

def save(path,**content):
    tmp=path.with_suffix('.pending.npz')
    np.savez_compressed(tmp,**content)
    with np.load(tmp,allow_pickle=False) as f:
        for k,v in content.items():np.testing.assert_array_equal(v,f[k])
    tmp.replace(path)

def confirm(name,model,p,gate):
    info=P['partitions'][name]
    rules=pilots(p,gate['mask'])
    order=list(rules);loc=order.index('A');select=order.index('F')
    hard=int(name=='hard')
    results=[];metas=[]
    start=time.perf_counter()
    for j in range(info['blocks']):
        seed=info['base']+j
        n=info['n']
        world,z=histories(seed,n,hard,model,CHANNELS)
        world=suite(world,p)
        m=world.fly(list(rules.values()))
        group=groups(z.sensors)
        np.testing.assert_array_equal(m[:,loc],m[:,order.index('B')])
        np.testing.assert_array_equal(m[:,select,COL['group']],group)
        np.testing.assert_array_equal(m[:,select,COL['enabled']],(2*gate['mask']>>group)&1)
        check_off(m,select,loc)
        err,rms,count=error_metrics(z,world.streams[:,0])
        stamp=world.streams[:,0,0,:4]
        meta={**z.scenario,'trial':np.arange(j*n,(j+1)*n),'group':group,
              'error':err,'rmse':rms,'valid':count,'stamp':stamp,'digest':scenario_hash(world)}
        # Separate matched prediction errors on the same available packets.
        for k,channel in enumerate(CHANNELS):
            e,r,v=error_metrics(z,world.streams[:,k])
            meta['rmse_'+channel]=r
        metas.append(meta);results.append(m)
        if (j+1)%8==0:print(name,j+1,info['blocks'],'blocks in',round(time.perf_counter()-start,1),'s',flush=True)
    allresults=np.vstack(results);meta=cols(metas)
    if len(set(meta['digest']))!=len(allresults):raise ValueError('Duplicate weather')
    save(DATA/(name+'.npz'),stats=allresults,arms=np.array(order),fields=np.array(FIELDS),**meta)

def summaries():
    _,_,gate=get_inputs()
    report=dict(freeze=verify_freeze(),gate=gate,weights=dict(ordinary=.5,hard=.5))
    family=2*len(P['contrasts'])
    ids=set()
    tab=[]
    for name in ('ordinary','hard'):
        with np.load(DATA/(name+'.npz')) as f:
            arms=f['arms'].tolist()
            data=f['stats']
            info=P['partitions'][name]
            if data.shape!=(info['blocks']*info['n'],len(arms),len(FIELDS)):raise ValueError('Incomplete trial panel')
            if ids.intersection(f['digest']):raise ValueError('Duplicate population record')
            ids.update(f['digest'])
            np.testing.assert_array_equal(f['trial'],np.arange(len(data)))
            by={k:data[:,idx] for idx,k in enumerate(arms)}
            off=check_off(data,arms.index('F'),arms.index('A'))
            arm={k:describe(v) for k,v in by.items()}
            contrasts={}
            for a,b in P['contrasts']:
                contrasts[a+'-'+b]=v=paired(by[a],by[b],family)
                tab.append(dict(population=name,comparison=a+'-'+b,**v))
            np.testing.assert_array_equal(by['A'],by['B'])
            bins=[]
            for g in range(4):
                match=f['group']==g
                eligible=match&(by['F'][:,COL['enabled']]>0)
                n=int(match.sum())
                radius=gate['groups'].get(str(g),{}).get('radius_milli')
                covered=int((f['error'][match]*1000<=radius).sum()) if radius is not None else None
                bins.append(dict(group=g,n=n,enabled=int(eligible.sum()),covered=covered,
                    local=int(by['A'][match,0].sum()),forecast=int(by['C'][match,0].sum()),gated=int(by['F'][match,0].sum()),
                    rescue=int((by['F'][match,0]>by['A'][match,0]).sum()),spoil=int((by['F'][match,0]<by['A'][match,0]).sum())))
            active=(by['F'][:,COL['enabled']]>0)
            rmse={k:float(f['rmse_'+k][active].mean()) if active.any() else None for k in CHANNELS}
            strata={}
            for label,mask in [('calm',f['calm']),('gust misses corridor',f['miss']),('blind',f['blind']),
                               ('change sign possible',~(f['calm']|f['miss']|f['blind']))]:
                strata[label]=dict(n=int(mask.sum()),**{k:int(by[k][mask,0].sum()) for k in ('A','C','E','F')})
            report[name]=dict(arms=arm,contrasts=contrasts,off=off,coverage=bins,acceptedRMSE=rmse,regimes=strata)
            print(name,'F-A',contrasts['F-A'],flush=True)
    report['balanced']={k:combine(v,report['hard']['contrasts'][k]) for k,v in report['ordinary']['contrasts'].items()}
    tab.extend(dict(population='balanced',comparison=k,**v) for k,v in report['balanced'].items())
    dump_csv(OUT/'comparisons.csv',tab)
    write_json(OUT/'results.json',report)

def run_grid(phase,band,p):
    info=P['partitions']['grid']
    path=DATA/f'grid-{phase}-{band}.npz'
    if path.exists():
        with np.load(path) as f:
            np.testing.assert_array_equal(f['cells'],np.asarray(CELLS))
            if f['stats'].shape!=(info['blocks']*info['n'],len(CELLS)+1,len(FIELDS)):raise ValueError('Incomplete sweep')
        return
    allrows=[];metas=[]
    now=time.perf_counter()
    for j in range(info['blocks']):
        seed=info['base']+j
        w,meta=controlled(seed,info['n'],phase,band)
        r=w.fly(grid_rules(p))
        check_first(r,meta)
        allrows.append(r);metas.append(meta)
        if (j+1)%16==0:print('grid',phase,band,j+1,info['blocks'],'elapsed',round(time.perf_counter()-now,2),flush=True)
    save(path,stats=np.vstack(allrows),cells=np.asarray(CELLS),fields=np.array(FIELDS),**cols(metas))

def summarize_grid():
    rows=[]
    for phase,t in enumerate(PHASES):
        for band in range(2):
            with np.load(DATA/f'grid-{phase}-{band}.npz') as f:
                m=f['stats']
                check_first(m,f)
                for j,(w,e) in enumerate(CELLS):
                    v=paired(m[:,j+1],m[:,0],P['test']['grid']['cells'])
                    rows.append(dict(phase=phase,onset=t,level=band,requested=w,usable=(w//20)*20,error=e,
                         noEffect=int((m[:,j+1,COL['first']]<0).sum()),**v))
    if len(rows)!=252:raise RuntimeError('Incomplete timing test')
    dump_csv(OUT/'timing.csv',rows)
    write_json(OUT/'timing.json',dict(freeze=verify_freeze(),cells=rows,levels=BANDS))
    print('Grid',dict(zip(*np.unique([r['decision'] for r in rows],return_counts=True))),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--freeze',action='store_true')
    parser.add_argument('--holdout',action='store_true')
    parser.add_argument('--grid',action='store_true')
    parser.add_argument('--summarize',action='store_true')
    args=parser.parse_args()
    print('Freeze',verify_freeze(args.freeze),flush=True)
    model,p,gate=get_inputs()
    if args.holdout:
        for name in ('ordinary','hard'):
            if not (DATA/(name+'.npz')).exists():confirm(name,model,p,gate)
        summaries()
    if args.grid:
        for phase in range(3):
            for level in range(2):run_grid(phase,level,p)
        summarize_grid()
    if args.summarize:
        summaries();summarize_grid()
    verify_freeze()
