"""An opt-in additional mode for sensor consistency. Original sources stay pinned."""
from build import *
def world():
    header=(HERE/'world.hpp').read_text()
    a='        auto* a=cfg+4;'
    header=replace_once(header,a,'''        Monitor monitor;
        bool observe=(mode==5 && permit(src[0],mask,domain));
        auto* a=cfg+4;''')
    a='            auto& s=f.s;'
    header=replace_once(header,a,'''            if(observe && k==20)enabled=monitor.consistent();
            auto& s=f.s;''')
    header=replace_once(header,'mode==3?12:', '(mode==3 || mode==5)?12:')
    a='            m.observe(before,f,k,note!=nullptr);'
    header=replace_once(header,a,'''            if(observe && k<20 && src[k].valid(k,12))
                monitor.add(src[k].at(0),obs.instant-trim);
            m.observe(before,f,k,note!=nullptr);''')
    return (HERE/'monitor.hpp').read_text()+'\n'+header

def compile_watch():
    s=extension()
    src=TEMP/'watch.cpp'
    src.write_text(s[:s.index('API void batch(')]+'\n#include "policy.hpp"\n'+world()+'\n#include "native.hpp"\n')
    mj=Path(mujoco.__file__).parent
    win=os.name=='nt'
    args=['g++','-O3','-std=c++20','-DNOMINMAX','-fno-math-errno','-shared',str(src),'-I',str(HERE),
        '-I',str(next((mj/'include').rglob('mujoco.h')).parent.parent)]
    args+=( [str(mj/'mujoco.dll'),'-static'] if win else ['-fPIC',str(next(mj.glob('libmujoco.so*'))),'-pthread'] )
    subprocess.run(args+['-o',str(TEMP/('watch.dll' if win else 'watch.so'))],check=True)
    print('Built consistency monitor')
if __name__=='__main__':compile_watch()
