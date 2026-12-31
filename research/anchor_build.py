"""Add an alternative exogenous disturbance clock for verification only."""
from build import HERE,TEMP,os,subprocess,mujoco,Path,replace_once
def build():
    src=TEMP/'anchor.cpp'
    s=(TEMP/'level.cpp').read_text()
    s=replace_once(s,'    Pair flow(const Flight& f,int k)const{','''    int startFrame=-1;
    Pair flow(const Flight& f,int k)const{
        k=f.frame-startFrame;''')
    s=replace_once(s,'API void level_batch(int n,int num,int jobs,const double* w,',
                      'API void anchored_batch(const int* release,int n,int num,int jobs,const double* w,')
    key='            Environment env{courses+14*i,wiring+1050*i,fields+2*ticks*i,kinds[i]};'
    s=replace_once(s,key,key+'\n            env.startFrame=release[i];')
    src.write_text(s)
    mj=Path(mujoco.__file__).parent
    win=os.name=='nt'
    args=['g++','-O3','-std=c++20','-DNOMINMAX','-fno-math-errno','-shared',str(src),'-I',str(HERE),'-I',str(TEMP),
        '-I',str(next((mj/'include').rglob('mujoco.h')).parent.parent)]
    args+=([str(mj/'mujoco.dll'),'-static'] if win else ['-fPIC',str(next(mj.glob('libmujoco.so*'))),'-pthread'])
    subprocess.run(args+['-o',str(TEMP/('anchor.dll' if win else 'anchor.so'))],check=True)
    print('Built paired absolute weather clock')
if __name__=='__main__':build()
