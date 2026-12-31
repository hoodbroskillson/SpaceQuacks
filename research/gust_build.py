"""Add two optional local-only modes without changing the frozen profiles."""
from build import HERE,TEMP,os,subprocess,mujoco,Path,replace_once

def add_reaction(text):
    text=replace_once(text,'struct Branch {',(HERE/'reaction.hpp').read_text()+'\nstruct Branch {')
    text=replace_once(text,'        auto* a=cfg+4;','        auto* a=cfg+4; Reaction reaction;')
    hook='            if(profile)Level::apply(action,f.brain,trim,Level::after(k,profile));'
    return replace_once(text,hook,hook+'\n            if(mode>=7)reaction.update(action,f.brain,obs,trim,k,a+localN,mode);')

def build():
    src=TEMP/'reaction.cpp'
    src.write_text(add_reaction((TEMP/'level.cpp').read_text()))
    mj=Path(mujoco.__file__).parent
    win=os.name=='nt'
    args=['g++','-O3','-std=c++20','-DNOMINMAX','-fno-math-errno','-shared',str(src),'-I',str(HERE),'-I',str(TEMP),
        '-I',str(next((mj/'include').rglob('mujoco.h')).parent.parent)]
    args+=([str(mj/'mujoco.dll'),'-static'] if win else ['-fPIC',str(next(mj.glob('libmujoco.so*'))),'-pthread'])
    subprocess.run(args+['-o',str(TEMP/('reaction.dll' if win else 'reaction.so'))],check=True)
    print('Built causal reaction extension')
if __name__=='__main__':build()
