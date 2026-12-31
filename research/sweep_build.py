"""Standalone kinematic clearance check. Does not change the stored controller or scores."""
from build import HERE,TEMP,os,subprocess,mujoco,Path
def compile_sweep():
    src=HERE/'sweep.cpp'
    mj=Path(mujoco.__file__).parent
    win=os.name=='nt'
    args=['g++','-O3','-std=c++20','-DNOMINMAX','-fno-math-errno','-shared',str(src),'-I',str(HERE),'-I',str(TEMP),
        '-I',str(next((mj/'include').rglob('mujoco.h')).parent.parent)]
    args+=([str(mj/'mujoco.dll'),'-static'] if win else ['-fPIC',str(next(mj.glob('libmujoco.so*'))),'-pthread'])
    subprocess.run(args+['-o',str(TEMP/('sweep.dll' if win else 'sweep.so'))],check=True)
    print('Built moving arm clearance checker')
if __name__=='__main__':compile_sweep()
