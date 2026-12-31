"""Add trace capture for the rail pilots. Mode 6 bypasses only the final monitor vote."""
from cradle_build import *
def patched(source):
    # Exactly the same 20 sensor samples, clock, network, and packet age rule.
    for a,b in [('bool observe=(mode==5 && permit','bool observe=((mode==5 || mode==6) && permit'),
                ('enabled=monitor.consistent();','enabled=(mode==6 || monitor.consistent());'),
                ('mode==3 || mode==5','mode==3 || mode==5 || mode==6')]:
        source=replace_once(source,a,b)
    return source

def compile_trace():
    src=TEMP/'trace.cpp'
    # Always regenerate cradle.cpp before the first build, via cradle_build.py.
    src.write_text(patched((TEMP/'cradle.cpp').read_text())+'\n#include "native.hpp"\n')
    mj=Path(mujoco.__file__).parent
    win=os.name=='nt'
    args=['g++','-O3','-std=c++20','-DNOMINMAX','-fno-math-errno','-shared',str(src),'-I',str(HERE),
        '-I',str(next((mj/'include').rglob('mujoco.h')).parent.parent)]
    args+=([str(mj/'mujoco.dll'),'-static'] if win else ['-fPIC',str(next(mj.glob('libmujoco.so*'))),'-pthread'])
    subprocess.run(args+['-o',str(TEMP/('trace.dll' if win else 'trace.so'))],check=True)
    print('Built rail trace and matched one-bit control')
if __name__=='__main__':compile_trace()
