"""Rebuild all data and compare the evidence before and after the repeat."""
from pathlib import Path
import subprocess,os,sys,time,json,argparse
from replay import D,ROOT,HERE,sha,encoded
def main():
    if not __debug__:raise ValueError('Enable assertions')
    parser=argparse.ArgumentParser()
    parser.add_argument('--workers',type=int,default=5)
    parser.add_argument('--browser',action='store_true')
    parser.add_argument('--video', action='store_true', help='Verify the studio film and mix when available')
    args=parser.parse_args()
    if not (ROOT/'research/cradle.xml').exists() or not (ROOT/'Storm.html').exists():
        raise ValueError('Copy Rail-check beside research/ in the prepared source project.')
    os.chdir(ROOT)
    os.environ['PYTHONUTF8']='1'
    def record():
        files=[p for p in HERE.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
        return {p.relative_to(HERE).as_posix():sha(p) for p in files}
    before=record()
    assert len([p for p in before if p.startswith('results/') and p.endswith('.npz')])==8
    checks=[]
    def run(cmd):
        start=time.monotonic()
        subprocess.run(cmd,check=True)
        checks.append(dict(step=' '.join(cmd[1:]),seconds=round(time.monotonic()-start,2)))
    for name in ['unit','replay','audit','independent','proof','story','pack']:
        opts=['--workers',str(args.workers)] if name=='replay' else []
        run([sys.executable,'-u','Rail-check/'+name+'.py',*opts])
    if args.video:
        run([sys.executable,'-u','Rail-check/encode.py','--social'])
    if args.browser:run(['node','Rail-check/browser.mjs'])
    after=record()
    assert before==after,[k for k in after if before.get(k)!=after[k]]
    (ROOT/'.staging/rail-recheck.json').write_bytes(encoded(dict(checks=checks,files=after,workers=args.workers)))
    print('PASS all',len(after),'files unchanged. All selected checks passed.')
if __name__=='__main__':main()
