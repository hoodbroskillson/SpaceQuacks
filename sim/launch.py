"""Windows shortcut for a separate, fully recorded pilot class. Never reuse a run."""
import argparse, datetime, os, secrets
from flight import ROOT
from evolve import run
from verify import evaluate
from gauntlet import play

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--size',choices=['quick','full'],default='full')
    p.add_argument('--seed',type=int)
    p.add_argument('--jobs',type=int,default=min(12,max(1,(os.cpu_count() or 2)-1)))
    p.add_argument('--dry-run',action='store_true')
    args=p.parse_args()
    quick=args.size=='quick'
    seed=args.seed if args.seed is not None else secrets.randbelow(2**31-1)+1
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    folder=ROOT/'runs'/f'lab-{stamp}-{seed}'
    if folder.exists():raise FileExistsError(folder)
    opt=argparse.Namespace(run=folder.name,seed=seed,founders=384 if quick else 10000,
          pop=72 if quick else 224,generations=24 if quick else 161,tests=3 if quick else 4,
          jobs=max(1,min(32,args.jobs)),warm=None,sigma=.16)
    print(f'SpaceQuacks  /  {opt.founders:,} founders, {opt.generations} generations, {opt.jobs} CPU workers')
    print(f'Seed {seed}   Folder {folder}')
    print('To follow progress, open Native Simulator.cmd and select this run under Training.')
    if args.dry_run:return
    run(opt)
    # Independent seeds, separate from selection and the featured benchmark.
    evaluate(folder,128 if quick else 2048,seed+10_000_000_000,opt.jobs)
    play(argparse.Namespace(run=folder.name,seed=seed+20_000_000_000,count=64 if quick else 1024,jobs=opt.jobs))
    print('Saved',folder/'pilot.json')
    print('Load it in SpaceQuacks under Training > Train pilots > Load pilot.')
if __name__=='__main__':main()
