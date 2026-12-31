"""Repeat the two searches and every post-hoc trim comparison from scratch."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'research'))
from level_study import *
def main():
    stamp=lock();checks={}
    with TemporaryDirectory(dir=TEMP) as folder:
        for late,tag in enumerate(['trim','late']):
            path=Path(folder)/(tag+'.json')
            data=evolve(target=path,late=late)
            assert digest(path)==digest(TARGET/path.name)
            checks[tag]=dict(training=data['rewardEpisodes'],selection=data['selectionEpisodes'],hash=digest(path))
            print('PASS all weights and history',tag,flush=True)
    for cmd in (['research/level_study.py','--repeat'],['tests/level_anchor.py']):
        subprocess.run([sys.executable,'-u',*cmd],check=True,cwd=ROOT)
    assert lock()==stamp
    summary=dict(freeze=stamp,training=checks,panelApproaches=sum(b*n*7 for _,b,n in PLAN['groups'].values()),
         sensitivityExtras=512*4*7,absoluteApproaches=8192*3)
    write_json(TARGET/'reproduction.json',summary)
    print('PASS all trim replays',summary,flush=True)
if __name__=='__main__':main()
