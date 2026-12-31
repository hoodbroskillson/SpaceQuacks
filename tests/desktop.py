from pathlib import Path
import sys, threading, subprocess
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'sim'))
from serve import ThreadingHTTPServer,Handler,ROOT
with ThreadingHTTPServer(('127.0.0.1',0),Handler) as s:
    s.verbose=False;s.sessions={};s.lock=threading.Lock()
    threading.Thread(target=s.serve_forever,daemon=True).start()
    try:
        base='http://127.0.0.1:'+str(s.server_port)+'/'
        for script in sys.argv[1:] or ['features']:
            if script not in ('features','fresh','train','explorer'):raise ValueError(script)
            subprocess.run(['node','tests/'+script+'.mjs',base],cwd=ROOT,check=True)
    finally:s.shutdown()
