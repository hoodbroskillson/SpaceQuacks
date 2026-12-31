from watch_build import *
def compile_cradle():
    s=extension()
    src=TEMP/'cradle.cpp'
    # Use one extra timing profile for agents trained against contact. The
    # normal profile is unchanged. This is a fixed 1.70 s schedule.
    policy=(HERE/'policy.hpp').read_text()
    alt=policy[policy.index('struct Control {'):]
    alt=replace_once(alt,'struct Control {','struct Approach {')
    alt=replace_once(alt,'double t=3.5-k*dt;','double t=1.70-k*dt;')
    alt=replace_once(alt,'double t=3.50-k*dt;','double t=1.70-k*dt;')
    a='Control::decide(f.brain,s,f.read,f.throttle,obs,trim,k,a,note)'
    b=replace_once(world(),a,'(cfg[1]==1 ? '+a.replace('Control','Approach')+' : '+a+')')
    src.write_text(s[:s.index('API void batch(')]+'\n#include "policy.hpp"\n'+alt+'\n'+b+'\n#include "cradle.hpp"\n')
    mj=Path(mujoco.__file__).parent
    win=os.name=='nt'
    args=['g++','-O3','-std=c++20','-DNOMINMAX','-fno-math-errno','-shared',str(src),'-I',str(HERE),
        '-I',str(next((mj/'include').rglob('mujoco.h')).parent.parent)]
    args+=( [str(mj/'mujoco.dll'),'-static'] if win else ['-fPIC',str(next(mj.glob('libmujoco.so*'))),'-pthread'] )
    subprocess.run(args+['-o',str(TEMP/('cradle.dll' if win else 'cradle.so'))],check=True)
    print('Built capture model')
if __name__=='__main__':compile_cradle()
