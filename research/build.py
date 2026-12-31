"""Build the weather extension without changing one byte of the frozen game."""
import hashlib, json, os, subprocess, sys
from pathlib import Path
import mujoco

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
SIM=ROOT/'sim'
TEMP=ROOT/'.staging'
TEMP.mkdir(exist_ok=True)

def replace_once(source, a, b):
    if source.count(a)!=1: raise RuntimeError('Core hook changed: '+a)
    return source.replace(a,b)

def extension():
    path=SIM/'core.cpp'
    expected=json.loads((ROOT/'Evidence'/'report.json').read_text())['sha256']['core.cpp']
    if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:raise RuntimeError('Unexpected legacy core')
    s=path.read_text()
    s=replace_once(s,'void step(Act hand={})','void step(Act hand={},const Act* command=nullptr,const Pair* field=nullptr,int refine=1)')
    s=replace_once(s,'Act a=mode==3?hand:brain.think(s,read,throttle);','Act a=command?*command:(mode==3?hand:brain.think(s,read,throttle));')
    s=replace_once(s,'        s.rate=s.rate+', '''        if(field) wind=*field;
        // Diagnostic only. Preserve the full-step engine gain and the 50 Hz sensor loop.
        for(int sub=0;sub<refine;sub++){
        const double dt=::dt/refine;
        s.rate=s.rate+''')
    s=replace_once(s,'(throttle-s.engine)*.19','(throttle-s.engine)*(refine==1?.19:(refine==2?.1:1-std::sqrt(.9)))')
    s=replace_once(s,'        effort+=dt*read.dot(read);','        }\n        effort+=dt*read.dot(read);')
    return s

def build():
    s=extension()
    part=s[:s.index('API void batch(')]
    src=TEMP/'storm.cpp'
    src.write_text(part+'\n#include "policy.hpp"\n#include "world.hpp"\n#include "native.hpp"\n')
    mj=Path(mujoco.__file__).parent
    win=os.name=='nt'
    args=['g++','-O3','-std=c++20','-DNOMINMAX','-fno-math-errno','-shared',str(src),'-I',str(HERE),
        '-I',str(next((mj/'include').rglob('mujoco.h')).parent.parent)]
    args+=( [str(mj/'mujoco.dll'),'-static'] if win else ['-fPIC',str(next(mj.glob('libmujoco.so*'))),'-pthread'] )
    subprocess.run(args+['-o',str(TEMP/('storm-v2.dll' if win else 'storm-v2.so'))],check=True)
    print('Built weather extension against archived core',hashlib.sha256((SIM/'core.cpp').read_bytes()).hexdigest()[:16])

if __name__=='__main__':build()
