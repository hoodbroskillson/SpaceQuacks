"""A guarded response option for the same native and browser pilots."""
from build import HERE,TEMP,os,subprocess,mujoco,Path,replace_once

def add_reflex(s):
    s=replace_once(s,'struct Branch {',(HERE/'reflex.hpp').read_text()+'\nstruct Branch {\n    Reflex guard{};')
    hook='            if(mode>=7)reaction.update(action,f.brain,obs,trim,k,a+localN,mode);'
    return replace_once(s,hook,'            if(mode==9)guard.update(action,f.brain,obs,trim,k,cfg);\n'
                        '            else if(mode>=7)reaction.update(action,f.brain,obs,trim,k,a+localN,mode);')

def build():
    src=TEMP/'reflex.cpp'
    src.write_text(add_reflex((TEMP/'reaction.cpp').read_text())+'\n'+(HERE/'reflex_batch.cpp').read_text())
    mj=Path(mujoco.__file__).parent
    win=os.name=='nt'
    args=['g++','-O3','-std=c++20','-DNOMINMAX','-fno-math-errno','-shared',str(src),'-I',str(HERE),'-I',str(TEMP),
        '-I',str(next((mj/'include').rglob('mujoco.h')).parent.parent)]
    args+=([str(mj/'mujoco.dll'),'-static'] if win else ['-fPIC',str(next(mj.glob('libmujoco.so*'))),'-pthread'])
    subprocess.run(args+['-o',str(TEMP/('reflex.dll' if win else 'reflex.so'))],check=True)
    print('Built optional guarded response')
if __name__=='__main__':build()
