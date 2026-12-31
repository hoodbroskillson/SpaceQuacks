"""Out-of-sample trial, mechanical controls ablation and determinism checks.
Never uses eval trials for pilot selection. Run only on a completed run.
"""
import json, sys, argparse, hashlib
import numpy as np
from flight import *

def evaluate(folder, count=1024, seed=809127, jobs=12):
    winner=json.loads((folder/'pilot.json').read_text())
    history=json.loads((folder/'progress.json').read_text())
    options=json.loads((folder/'options.json').read_text())
    assert len(history)==options['generations']
    weights=winner['weights']
    cases=skies(count,seed,True)
    clean=cases.copy();clean[:,13]=0
    extreme=skies(count//2,seed+1,True,1.7)
    conditions={'normal':(clean,0),'rewired':(cases,0),'frozen':(cases,1),
                'disconnected':(cases,2),'stress':(extreme,0)}
    data={};results={}
    for title,(scenarios,mode) in conditions.items():
        st=batch(weights,scenarios,mode=mode,jobs=jobs)[0]
        results[title]=st
        good=st[:,0]>0; corrected=st[:,11]>=0
        data[title]=dict(n=len(st),caught=int(good.sum()),rate=good.mean(),
            median_miss_m=float(np.median(st[:,3])),median_vertical_m_s=float(np.median(st[:,5])),
            p95_miss_m=float(np.quantile(st[:,3],.95)),
            corrections=int(corrected.sum()),
            max_joint_error_mm=float(1000*st[:,9].max()),
            median_identify_s=float(np.median(st[corrected,11]-st[corrected,10])) if corrected.any() else None)
        print(title,data[title],flush=True)
    for mode in (0,1,2):
        for i in (0,3,5):
            tr,s=trace(weights,cases[i],mode)
            assert np.array_equal(np.array(list(s.values())),results[('rewired','frozen','disconnected')[mode]][i])
            live=Live(weights,cases[i],mode)
            for frame in tr[1:]:
                assert np.array_equal(live.step(),frame)
            live.close()
            if mode==2:
                assert np.all(tr[:,14]==0) and np.all(tr[:,11]==0)
    def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    report=dict(seed=seed,validation_used_for_selection=True,results=data,leader=winner['generation'],
        training_flights=history[-1]['training_flights'],candidates=history[-1]['candidates_to_date'],
        initial_attempts=history[0]['attempts'],initial_catches=history[0]['catches'],
        first_catch=next((p['generation'] for p in history if p['catches']),None),
        sha256={p.name:sha(p) for p in [folder/'pilot.json',DIR/'core.cpp',DIR/'cockpit.xml',DIR/'evolve.py']})
    (folder/'report.json').write_text(json.dumps(report,indent=2))
    np.savez_compressed(folder/'verification.npz',cases=cases,extreme=extreme,**results)
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--run',default='flightline');p.add_argument('--count',type=int,default=1024)
    p.add_argument('--seed',type=int,default=941523);p.add_argument('--jobs',type=int,default=12)
    o=p.parse_args()
    evaluate(ROOT/'runs'/o.run,o.count,o.seed,o.jobs)
