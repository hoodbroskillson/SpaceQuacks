"""Optional extension applied after the original code is compiled."""
from build import HERE,TEMP,os,subprocess,mujoco,Path,replace_once
def add_level(text):
    text=replace_once(text,'struct Branch {',(HERE/'level.hpp').read_text()+'''
struct Branch {
    const double *profile=nullptr;''')
    text=replace_once(text,'double* trace,int sub):f(seat,w,env.course,0){','double* trace,int sub,const double* profileIn=nullptr):profile(profileIn),f(seat,w,env.course,0){')
    text=replace_once(text,'            env.step(f,obs,-1,nullptr,wind,sub);','''            if(profile){
                Act u=f.brain.think(f.s,f.read,f.throttle);
                Level::apply(u,f.brain,obs.mean,Level::before(f.s.h,profile));
                env.step(f,obs,-1,&u,wind,sub);
            }else env.step(f,obs,-1,nullptr,wind,sub);''')
    text=replace_once(text,'            env.step(f,obs,k,mode>0?&action:nullptr,wind,sub);','''            if(profile)Level::apply(action,f.brain,trim,Level::after(k,profile));
            env.step(f,obs,k,mode>0?&action:nullptr,wind,sub);''')
    return text
def build():
    src=TEMP/'level.cpp'
    src.write_text(add_level((TEMP/'trace.cpp').read_text())+'\n'+(HERE/'level.cpp').read_text())
    mj=Path(mujoco.__file__).parent
    win=os.name=='nt'
    args=['g++','-O3','-std=c++20','-DNOMINMAX','-fno-math-errno','-shared',str(src),'-I',str(HERE),'-I',str(TEMP),
        '-I',str(next((mj/'include').rglob('mujoco.h')).parent.parent)]
    args+=([str(mj/'mujoco.dll'),'-static'] if win else ['-fPIC',str(next(mj.glob('libmujoco.so*'))),'-pthread'])
    subprocess.run(args+['-o',str(TEMP/('level15.dll' if win else 'level15.so'))],check=True)
    print('Built early trim extension')
if __name__=='__main__':build()
