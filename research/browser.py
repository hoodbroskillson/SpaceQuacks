"""Export the exact extension used for the frozen training results."""
import os,sys,subprocess
from build import ROOT,SIM,HERE,TEMP,extension
from watch_build import world
s=extension()
part=s[s.index('using std::sqrt;'):s.index('API int init(')]
source=TEMP/'browser-storm.cpp'
source.write_text('\n'.join([(SIM/'wasm_prelude.h').read_text(),part,
    (SIM/'wasm_postlude.h').read_text(),(HERE/'policy.hpp').read_text(),
    world(),(HERE/'browser.cpp').read_text()]))
# Compile the contact-trained steering schedule alongside the archived one.
# The clock argument defaults to zero in the browser bridge.
native=source.read_text()
policy=(HERE/'policy.hpp').read_text()
early=policy[policy.index('struct Control {'):].replace('struct Control {','struct Approach {')
early=early.replace('double t=3.5-k*dt;','double t=1.70-k*dt;').replace('double t=3.50-k*dt;','double t=1.70-k*dt;')
call='Control::decide(f.brain,s,f.read,f.throttle,obs,trim,k,a,note)'
if native.count(call)!=1:raise ValueError('Missing clock hook')
native=native.replace(call,'(rigClock ? '+call.replace('Control','Approach')+' : '+call+')')
native=native.replace('struct Monitor {',early+'\nstatic int rigClock=0;\nstruct Monitor {')
native=native.replace('EXP int simulate(int kind,int sub){','EXP int simulate(int kind,int sub,int profile){rigClock=profile;')
from trace_build import patched
from level_build import add_level
from build import replace_once
from gust_build import add_reaction
from reflex_build import add_reflex
native=add_reflex(add_reaction(add_level(patched(native))))
native=replace_once(native,'EXP int simulate(int kind,int sub,int profile){',
                   'double trimValues[15]; EXP double* trimptr(){return trimValues;}\nEXP int simulate(int kind,int sub,int profile,int useTrim){')
native=replace_once(native,'Branch flight(seat,weights,env,stormTrace,sub);',
                   'Branch flight(seat,weights,env,stormTrace,sub,useTrim?trimValues:nullptr);')
source.write_text(native+'\n'+(HERE/'sweep.hpp').read_text()+"""
double sweepHand[11], sweepValues[sweep::size];
EXP double* handptr(){return sweepHand;}
EXP double* sweepcheck(int n,int valid){
    if(n<1 || n>maxSteps+1)return nullptr;
    sweep::run(stormTrace,n,valid?sweepHand:nullptr,0,sweepValues);
    return sweepValues;
}
""")
env={**os.environ,'ZIG_LOCAL_CACHE_DIR':str(TEMP/'ziglocal'),'ZIG_GLOBAL_CACHE_DIR':str(TEMP/'zigglobal')}
subprocess.run([sys.executable,'-m','ziglang','c++','-target','wasm32-freestanding','-std=c++20',
    '-fno-exceptions','-fno-rtti','-fno-builtin','-nostdlib','-O3','-g0','-Wl,--strip-all','-Wl,--no-entry','-Wl,--export-dynamic',
    '-Wl,--export-memory','-o',str(ROOT/'web'/'storm.wasm'),str(source)],env=env,check=True)
print('Browser simulator built')
