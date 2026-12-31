"""Build the training/interactive core using a local MuJoCo wheel."""
from pathlib import Path
import mujoco,subprocess,sys,shutil,os
here=Path(__file__).resolve().parent
mj=Path(mujoco.__file__).parent
os.chdir(here)
def run(*args):
    print(' '.join(str(x) for x in args),flush=True)
    subprocess.run(args,check=True)
run(sys.executable,'rig.py')
if os.name=='nt':
    # GNU LLD can link to the exports of a DLL directly.
    run('g++','-O3','-std=c++20','-DNOMINMAX','-fno-math-errno','-shared','sequence.cpp','-I',next((mj/'include').rglob('mujoco.h')).parent.parent,mj/'mujoco.dll','-static','-o','flight.dll')
else:
    run('g++','-O3','-std=c++20','-shared','-fPIC','-fno-math-errno','sequence.cpp','-I',next((mj/'include').rglob('mujoco.h')).parent.parent,next(mj.glob('libmujoco.so*')),'-pthread','-o','flight.so')
