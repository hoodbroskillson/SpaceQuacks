"""Exercise both the reference computation and a single BLAS worker.

Always write into an isolated folder. A failed repeat cannot change the
reference turbine results in Evidence.
"""
from pathlib import Path
import csv, hashlib, json, math, os, subprocess, sys, tempfile
ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'Evidence/Storm/G1'
WORK=ROOT/'.staging'
def readback(p):
    return {v.name:hashlib.sha256(v.read_bytes()).hexdigest() for v in p.iterdir() if v.is_file()}
def variation(source,trial):
    with source.open(newline='') as a, trial.open(newline='') as b:
        reference=csv.DictReader(a);other=csv.DictReader(b)
        assert reference.fieldnames==other.fieldnames
        worst={};changed=0;rows=0
        for row,x in zip(reference,other,strict=True):
            rows+=1
            for k,v in row.items():
                if v==x[k]:continue
                # Only continuous error measurements may vary. Conditions,
                # record IDs, exclusions and coverage counts must be identical.
                assert k in ('first_RMSE','second_RMSE','mean_record_RMSE','median_record_RMSE','maxAbsBand','max_abs')
                distance=abs(float(v)-float(x[k]))
                assert math.isfinite(distance) and distance<1e-10,(k,v,x[k])
                worst[k]=max(worst.get(k,0),distance)
                changed+=1
        return dict(rows=rows,differingCells=changed,largestAbsoluteDifference=worst)
def main():
    import audit
    import response
    reference=readback(SRC)
    assert len(reference)==7
    WORK.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='G1 replay ',dir=WORK) as name:
        stage=Path(name)
        audit.OUT=response.OUT=stage
        audit.main(False)
        response.run()
        repeated=readback(stage)
        if repeated!=reference:
            changed=[k for k in reference if repeated.get(k)!=reference[k]]
            raise ValueError('Reference mismatch in '+repr(changed)+'. Use the original NumPy build and BLAS threading.')
        print('G1 exact repeat, all seven reference files reproduced.',flush=True)
        # A fresh process is required to change the BLAS thread count.
        subprocess.run([sys.executable,'-u',str(Path(__file__).resolve()),'--worker',str(stage)],check=True,
                       env=dict(os.environ,OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1'))
        files=['prediction.csv','prediction-details.csv']
        assert all(readback(stage)[k]==reference[k] for k in reference if k not in files)
        report={k:variation(SRC/k,stage/k) for k in files}
        assert report['prediction.csv']['rows']==15 and report['prediction-details.csv']['rows']==480
    assert readback(SRC)==reference
    (WORK/'g1-repeat.json').write_text(json.dumps(dict(sha256=reference,singleWorker=report),indent=2)+'\n')
    print('PASS single-worker sensitivity.',report)
if __name__=='__main__':
    if not __debug__:raise ValueError('Checks require assertions')
    if len(sys.argv)>1:
        assert len(sys.argv)==3 and sys.argv[1]=='--worker'
        dest=Path(sys.argv[2]).resolve()
        assert dest.parent==WORK.resolve() and dest.name.startswith('G1 replay ') and (dest/'audit.json').is_file()
        import audit
        import response
        audit.OUT=response.OUT=dest
        response.run()
    else:main()
