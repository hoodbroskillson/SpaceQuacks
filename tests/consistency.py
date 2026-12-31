"""Check stored hashes, selected traces and held-out scores. Also write the
common fixture used for browser MuJoCo and native parity checks.
"""
import hashlib, sys, json, argparse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'sim'))
from serve import RUNS,DEFAULT,ROOT,DIR,settings,read
from flight import trace,skies,np,batch
folder=RUNS/DEFAULT
def test(all_tests=False):
    log=read(folder/'report.json')
    tests=read(folder/'gauntlet.json')
    winner=read(folder/'pilot.json');g=winner['weights']
    for name,sha in log['sha256'].items():
        p=(folder if name=='pilot.json' else DIR)/name
        assert hashlib.sha256(p.read_bytes()).hexdigest()==sha,name
    assert tests['pilot_sha256']==log['sha256']['pilot.json']
    hist=read(folder/'progress.json')
    assert sum(v['attempts'] for v in hist)==212032
    assert sum(v['candidates'] for v in hist)==45840
    assert len(hist)==161 and max(hist,key=lambda s:s['quality'])['generation']==58
    assert hist[0]['catches']==0 and next(v['generation'] for v in hist if v['catches'])==4
    for i,v in enumerate(hist):
        with np.load(folder/('gen%03d.npz'%i)) as z:
            stats=z['stats']
            assert int(stats[:,:,0].sum())==v['catches'] and stats[:,:,0].size==v['attempts']
            assert np.isfinite(stats).all() and z['weights'].shape==(v['candidates'],26)
            powers=z['finalists']
            assert (powers==v['weights']).all(1).any()
            if i==0:
                assert z['weights'].shape[0]==10000
                found=stats.copy()
    packets=[]
    def add(opts,expected=None):
        st=settings(opts)
        p=np.asarray(st['program'],int).tolist()
        f,s=trace(st['g'],st['c'],st['mode'],p)
        if expected is not None:np.testing.assert_allclose(list(s.values()),expected[:14],rtol=1e-12,atol=1e-13)
        packets.append(dict(g=st['g'],c=st['c'].tolist(),mode=st['mode'],program=p,rows=f.tolist()))
        return f,s
    for i in [0,94,6522,9999]:add(dict(gen=-2,cadet=i,first=1),found[i,0])
    for seed in [15,42,906]:
        x,s=add(dict(seed=seed,turn=2))
        y,lost=add(dict(seed=seed,turn=2,mode=1))
        off,unplugged=add(dict(seed=seed,turn=2,mode=2))
        assert s['caught'] and not lost['caught'] and not unplugged['caught']
        assert np.all(off[:,11]==0) and np.all(off[:,14]==0)
        np.testing.assert_array_equal(x[:int(50*s['swapped'])+1],y[:int(50*s['swapped'])+1])
        if seed==906:
            assert round(s['identified']-s['swapped'],2)==.04 and s['seconds']==14.82 and lost['seconds']==4.72
            assert round(s['miss']*100,1)==2.6
    with np.load(folder/'verification.npz') as z:
        n=len(z['cases'])
        np.testing.assert_array_equal(z['cases'],skies(n,log['seed'],True))
        for key,mode,suite in [('normal',0,'normal'),('rewired',0,'rewired'),('disconnected',2,'rewired'),('frozen',1,'rewired'),('stress',0,'stress')]:
            saved=z[key];counts=log['results'][key];c=z['extreme'] if suite=='stress' else z['cases']
            if suite=='normal':c[:,13]=0
            assert counts['caught']==saved[:,0].sum() and counts['n']==len(saved)
            i=820 if key=='stress' else min(len(saved)-1,1309)
            _,s=add(dict(suite=suite,trial=i+1,mode=mode),saved[i])
            if key=='stress':assert s['reason']==4 and round(s['degrees'],2)==4.16
            if all_tests:
                np.testing.assert_allclose(batch(g,c,mode,jobs=10)[0],saved,rtol=1e-12,atol=1e-13)
                print('Rechecked',key,len(saved),flush=True)
    with np.load(folder/'gauntlet.npz') as z:
        for q in ('three','eight','forty'):
            st=tests['tests'][q]
            for mode in [0,1]:
                ref=z[q+('_stats' if mode==0 else '_frozen')]
                assert ref[:,0].sum()==st['caught' if mode==0 else 'fixed_caught']
                for i in (0,len(ref)-1):add(dict(suite=q,trial=i+1,mode=mode),ref[i])
                if all_tests:
                    c=z['starts'];p=z[q]
                    def verify(i):
                        _,s=trace(g,c[i],mode,p[i])
                        np.testing.assert_allclose(list(s.values()),ref[i,:14],rtol=1e-12,atol=1e-13)
                    with ThreadPoolExecutor(10) as pool:list(pool.map(verify,range(len(ref))))
                    print('Rechecked',q,mode,len(ref),flush=True)
    _,s=add(dict(seed=906,changes='136.2,174.4,291.2,417.4'))
    assert s['caught']
    (ROOT/'.staging').mkdir(exist_ok=True)
    (ROOT/'.staging/native.json').write_text(json.dumps(packets,separators=(',',':')))
    print('Verified hashes and history. Built',len(packets),'matched traces for the web runtime.')
if __name__=='__main__':test('--all' in sys.argv)
