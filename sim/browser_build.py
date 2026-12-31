"""Compile the native Flight/Seat/Pilot classes unchanged for WebAssembly."""
from pathlib import Path
import subprocess, sys, os
here=Path(__file__).resolve().parent
root=here.parent
work=root/'.staging'
work.mkdir(exist_ok=True)
core=(here/'core.cpp').read_text()
part=core[core.index('using std::sqrt;'):core.index('API int init(')]
src=work/'flight.cpp'
src.write_text((here/'wasm_prelude.h').read_text()+'\n'+part+'\n'+(here/'wasm_postlude.h').read_text())
env={**os.environ,'ZIG_LOCAL_CACHE_DIR':str(work/'ziglocal'),'ZIG_GLOBAL_CACHE_DIR':str(work/'zigglobal')}
subprocess.run([sys.executable,'-m','ziglang','c++','-target','wasm32-freestanding','-std=c++20',
    '-fno-exceptions','-fno-rtti','-fno-builtin','-nostdlib','-O3','-g0','-Wl,--strip-all','-Wl,--no-entry','-Wl,--export-dynamic',
    '-Wl,--export-memory','-o',str(root/'web'/'flight.wasm'),str(src)],env=env,check=True)
