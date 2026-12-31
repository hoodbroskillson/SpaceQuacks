"""Local-only SpaceQuacks flight deck. Browser controls drive a native MuJoCo instance."""
import argparse, gzip, hashlib, ipaddress, json, mimetypes, secrets, sys, time, webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import parse_qs,urlsplit
from threading import Lock,Timer
from functools import lru_cache
from flight import *
WEB=ROOT/'web'
DEFAULT='flightline'
RUNS=ROOT/'runs'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def run_dir(name):
    if name!=DEFAULT and not (name.startswith('lab-') and name.replace('-','').isalnum()):
        raise ValueError('Bad experiment name')
    return RUNS/name
@lru_cache(maxsize=1)
def first_course():
    with np.load(RUNS/DEFAULT/'gen000.npz') as z:return z['cases'][0].copy()
@lru_cache(maxsize=1)
def reference():
    # This trace deliberately uses the same weather as the 10,000 first flights.
    a,stat=trace(read(RUNS/DEFAULT/'pilot.json')['weights'],first_course())
    return dict(path=a[:,1:4].round(5).tolist(),stats=stat)
def chart(folder):
    history=read(folder/'progress.json')
    for s in history:s.pop('weights')
    leader=read(folder/'pilot.json')
    return {'reference':reference(),'run':folder.name,'progress':history,'leader':leader['generation'],'leaderWeights':leader['weights'],
            'options':read(folder/'options.json'),
            'gauntlet':read(folder/'gauntlet.json') if (folder/'gauntlet.json').exists() else None,
            'verified':read(folder/'report.json') if (folder/'report.json').exists() else None,
            'experiments':[DEFAULT]+[p.name for p in sorted(RUNS.glob('lab-*'),reverse=True) if (p/'progress.json').exists()]}
def measured(suite,trial):
    if suite in ('normal','rewired','stress'):
        with np.load(RUNS/DEFAULT/'verification.npz') as test:
            cases=test['extreme' if suite=='stress' else 'cases']
            if not 1<=trial<=len(cases):raise ValueError('Unknown test number')
            c=cases[trial-1].copy()
        if suite=='normal':c[13]=0
        return c,()
    if suite not in ('three','eight','forty'):raise ValueError('Unknown test')
    with np.load(RUNS/DEFAULT/'gauntlet.npz') as test:
        cases=test['starts']
        if not 1<=trial<=len(cases):raise ValueError('Unknown test number')
        return cases[trial-1].copy(),test[suite][trial-1]
def settings(q):
    folder=run_dir(q.get('run',DEFAULT));seed=int(q.get('seed',15))
    if not 0<=seed<=999:raise ValueError('Invalid seed')
    gen=int(q.get('gen',-1));mode=int(q.get('mode',0))
    if not 0<=mode<=3:raise ValueError('Invalid pilot')
    if gen==-1:pilot=read(folder/'pilot.json')
    else:pilot=read(folder/'progress.json')[max(0,gen)]
    weights=pilot['weights']
    if q.get('weights'):
        weights=list(map(float,q['weights'].split(',')))
        if len(weights)!=26 or not all(abs(v)<=100 for v in weights):raise ValueError('Invalid pilot')
        pilot={'generation':int(q['trained'])}
    if gen==-2:
        with np.load(folder/'gen000.npz') as z:
            n=int(q.get('cadet',0));founders=z['weights']
            if n<0 or n>=len(founders):raise ValueError('Unknown pilot number')
            weights=founders[n].tolist()
            original=z['cases'][0].copy()
    hc=max(.5,min(2.5,float(q.get('level',1))))
    c=skies(1,seed,True,hc)[0]
    program=()
    if int(q.get('first',0))==1:c=original if gen==-2 else first_course().copy()
    if q.get('suite'):
        c,program=measured(q['suite'],int(q.get('trial',1)))
    if str(q.get('failure',0))=='1':
        with np.load(RUNS/DEFAULT/'verification.npz') as z:c=z['extreme'][820].copy()
    if 'swap' in q:c[12]=max(0,min(1100,int(q['swap'])))
    if 'turn' in q:c[13]=max(0,min(3,int(q['turn'])))
    if q.get('changes'):
        program=[tuple(map(int,part.split('.'))) for part in q['changes'].split(',')]
        if any(len(pair)!=2 for pair in program):raise ValueError('Bad schedule')
        c[13]=0
    return dict(g=weights,c=c,mode=mode,gen=pilot['generation'],seed=seed,level=hc,run=folder.name,program=program)
def flight(q):
    p=settings(q);a,s=trace(p.pop('g'),p['c'],p['mode'],p.pop('program'))
    p['c']=p['c'].round(7).tolist()
    return dict(**p,frames=a.round(7).tolist(),stats=s)
def jsonbytes(data):return json.dumps(data,separators=(',',':'),allow_nan=False).encode()
def restrict(host,port):
    return host in (f'localhost:{port}',f'127.0.0.1:{port}')
class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def body(self,data,kind='application/json',status=200,encoded=False):
        if not isinstance(data,bytes):data=jsonbytes(data)
        if not encoded and len(data)>2048 and 'gzip' in self.headers.get('Accept-Encoding','') and not kind.startswith('font/'):
            data=gzip.compress(data,2);encoded=True
        self.send_response(status)
        self.send_header('Content-Type',kind)
        self.send_header('Content-Length',str(len(data)))
        if encoded:self.send_header('Content-Encoding','gzip')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(data)
    def approved(self):
        host=self.headers.get('Host')
        return restrict(host,self.server.server_port) and self.headers.get('Origin','http://'+host)=='http://'+host
    def do_GET(self):
        try:
            if not self.approved():return self.body({},status=403)
            u=urlsplit(self.path);q={k:v[0] for k,v in parse_qs(u.query).items()};path=u.path
            if path=='/api/physics':return self.body((ROOT/'node_modules/@mujoco/mujoco/mujoco.wasm').read_bytes(),'application/wasm')
            if path=='/api/core':return self.body((WEB/'flight.wasm').read_bytes(),'application/wasm')
            if path=='/api/chair':return self.body((DIR/'cockpit.xml').read_bytes(),'text/plain')
            if path=='/api/history':return self.body(chart(run_dir(q.get('run',DEFAULT))))
            if path=='/api/flight':return self.body(flight(q))
            if path in ('/api/swarm','/api/class'):
                blob='class.bin.gz' if path.endswith('class') else 'swarm.bin.gz'
                return self.body((RUNS/DEFAULT/blob).read_bytes(),'application/octet-stream',encoded=True)
            if path=='/api/ping':return self.body({'app':'SpaceQuacks','version':1})
            if path=='/':path='/index.html'
            file=(WEB/path[1:]).resolve()
            if file.is_relative_to(WEB) and file.is_file() and file.suffix in ('.html','.css','.js','.woff2','.svg','.webp','.jpg','.png','.json','.mp4'):
                return self.body(file.read_bytes(),{'.js':'text/javascript','.woff2':'font/woff2'}.get(file.suffix,mimetypes.guess_type(file.name)[0] or 'application/octet-stream'))
            self.body({'error':'Not found'},status=404)
        except (BrokenPipeError,ConnectionResetError):pass
        except (ValueError,OSError,IndexError,KeyError,AssertionError) as e:self.body({'error':str(e)},status=400)
    def do_POST(self):
        try:
            if not self.approved() or self.headers.get('Content-Type')!='application/json':return self.body({},status=403)
            n=int(self.headers.get('Content-Length',0))
            if n<2 or n>2048:return self.body({},status=400)
            q=json.loads(self.rfile.read(n))
            if not isinstance(q,dict):raise ValueError('Bad payload')
            with self.server.lock:
                active=self.server.sessions
                now=time.monotonic()
                for key in list(active):
                    if now-active[key][1]>180:active.pop(key)[0].close()
                if self.path=='/api/begin':
                    if len(active)>=16:active.pop(next(iter(active)))[0].close()
                    p=settings(q);key=secrets.token_hex(12)
                    obj=Live(p['g'],p['c'],3);active[key]=(obj,now)
                    answer={'id':key,'row':obj.step(ticks=0).tolist(),'c':p['c'].tolist()}
                elif self.path=='/api/step':
                    key=q['id'];obj,_=active[key];active[key]=(obj,now)
                    axes=[float(q[k]) for k in ('x','y','p')]
                    if not all(-1<=a<=1 for a in axes):raise ValueError('Axis out of bounds')
                    rows=[]
                    for j in range(max(1,min(8,int(q['ticks'])))):
                        row=obj.step(*axes,max(0,min(4,int(q.get('swap',0)))) if j==0 else 0)
                        rows.append(row.round(7).tolist())
                        if row[22]:active.pop(key)[0].close();break
                    answer={'rows':rows}
                elif self.path=='/api/end':
                    if q['id'] in active:active.pop(q['id'])[0].close()
                    answer={}
                else:return self.body({},status=404)
            self.body(answer)
        except (ValueError,TypeError,OSError,IndexError,KeyError):self.body({'error':'Bad request or expired flight'},status=400)
    def log_message(self,fmt,*args):
        if self.server.verbose and '/step' not in self.path:super().log_message(fmt,*args)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=8457)
    parser.add_argument('--open',action='store_true')
    parser.add_argument('--verbose',action='store_true')
    o=parser.parse_args()
    url=f'http://127.0.0.1:{o.port}/'
    try:srv=ThreadingHTTPServer(('127.0.0.1',o.port),Handler)
    except OSError as exc:
        from urllib.request import urlopen
        try:
            if json.load(urlopen(url+'api/ping',timeout=1))['app']=='SpaceQuacks':
                if o.open:webbrowser.open(url)
                sys.exit(0)
        except Exception:pass
        raise exc
    srv.verbose=o.verbose;srv.sessions={};srv.lock=Lock()
    if o.open:Timer(.4,webbrowser.open,[url]).start()
    print('SpaceQuacks   /   '+url+'   /   Ctrl+C to close',flush=True)
    try:srv.serve_forever()
    except KeyboardInterrupt:pass
    finally:srv.server_close()
