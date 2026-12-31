"""Pack the complete Storm Lab into one local HTML file."""
import base64,csv,gzip,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'sim'))
from notices import collect, cockpit_for_browser
OUT=ROOT/'Evidence'/'Storm'
WEB=ROOT/'web'
def read(p):return p.read_text(encoding='utf-8-sig')
def unpack(p):return json.loads(read(p))
def b64(b):return base64.b64encode(b).decode('ascii')
def z(b):return b64(gzip.compress(b,compresslevel=6,mtime=0))
def clean(b):return json.dumps(b,separators=(',',':'),allow_nan=False)
def pack():
    data=unpack(ROOT/'.staging'/'stories.json')
    data['training']=sorted([unpack(f) for f in (OUT/'Training').glob('*.json')],key=lambda x:x['seed'])
    assert len(data['training'])==12 and sum(x['flights'] for x in data['training'])==958464
    data['g1']={'audit':unpack(OUT/'G1'/'audit.json'),'predictions':list(csv.DictReader(read(OUT/'G1'/'prediction.csv').splitlines()))}
    data['proof']=unpack(OUT/'Lean'/'proof-check.json')
    original=unpack(ROOT/'.staging'/'contact-film.json')
    original['story'].update(title='Missing packets',subtitle='Only ten readings arrive. The duck rejects either direction, even on an honest sensor.')
    late=unpack(ROOT/'.staging'/'late-film.json')
    vote=unpack(ROOT/'.staging'/'vote-film.json')
    data['deck'].extend([original['story'],vote['story'],unpack(ROOT/'.staging'/'approach-story.json')])
    data['approach']=unpack(OUT/'Cradle'/'Approach'/'result.json')
    data['clock']=unpack(OUT/'clock.json')
    level=OUT/'Cradle'/'Level'
    data['bank']=unpack(level/'bank.json')
    data['levelStudy']=unpack(level/'result.json')
    data['anchor']=unpack(level/'absolute.json')
    data['levelPilots']=unpack(ROOT/'.staging'/'level-fleet.json')
    gust=OUT/'Cradle'/'Gust'
    data['gustStudy']=unpack(gust/'result.json')
    data['gustBank']=unpack(gust/'bank.json')
    data['gustTraining']=[unpack(gust/(tag+'.json')) for tag in ('Standard','Mixed','Snapshot','Tracking')]
    more=(ROOT/'.staging'/'gust-bank.bin').read_bytes()
    for name,v in unpack(ROOT/'.staging'/'gust-fleet.json').items():
        if name not in data['levelPilots']:data['levelPilots'][name]=v
        else:
            previous=data['levelPilots'][name]
            assert v['trim']==previous['trim'] and v['policy'][:16]==previous['policy'][:16] and v['policy'][0]==1
    reflex=OUT/'Cradle'/'Reflex'
    data['reflexStudy']=unpack(reflex/'result.json')
    data['reflexBank']=unpack(reflex/'bank.json')
    extra=reflex/'Replication'/'result.json'
    data['reflexRepeat']=unpack(extra)
    data['reflexTraining']=[unpack(reflex/(k+'.json')) for k in ('Pulse','Careful')]
    for key,pilot in unpack(ROOT/'.staging'/'reflex-fleet.json').items():
        if key in data['levelPilots']:
            original=data['levelPilots'][key]
            if pilot!=original:
                assert key=='Level' and pilot['trim']==original['trim'] and pilot['policy'][:16]==original['policy'][:16]
        else:data['levelPilots'][key]=pilot
    data['levelTraining']=[dict(tag=tag,**unpack(level/(filename+'.json'))) for tag,filename in [('Level','trim'),('LateTrim','late')]]
    import hashlib
    bank=(ROOT/'.staging'/'flight-bank.bin').read_bytes()
    if hashlib.sha256(bank).hexdigest()!=data['bank']['scenarios']:raise ValueError('Flight bank mismatch')
    if hashlib.sha256(more).hexdigest()!=data['gustBank']['scenarios']:raise ValueError('Wind test mismatch')
    books={}
    for key,meta in [('flight',data['bank']),('gust',data['gustBank']),('reflex',data['reflexBank'])]:
        report=unpack(ROOT/'.staging'/(key+'-bank.json'))
        packed=(ROOT/'.staging'/(key+'-bank.gz')).read_bytes()
        if meta['scenarios']!=report['originalSha256'] or hashlib.sha256(gzip.decompress(packed)).hexdigest()!=report['decodedSha256']:
            raise ValueError('Rebuild compact '+key+' flight file')
        books[key]=b64(packed)
    hero=late
    data['hero']=hero['story']
    data['verifiedContact']={key:{k:v['support'] for k,v in hero[tag].items()} for key,tag in [('inv','trials'),('ok','honest')]}
    data['cradle']=read(ROOT/'research'/'cradle.xml')
    data['rigPilots']={}
    data['rigTraining']=[]
    for tag,stem,mode,mask in [('RigLocal','Local',1,0),('RigCheck','Crosscheck',5,1),('RigForecast','Forecast',2,0)]:
        train=unpack(OUT/'Cradle'/(stem+'.json'))
        data['rigPilots'][tag]=[mode,1,mask,0,*train['weights']]
        data['rigTraining'].append(train)
    data['rigPilots']['Bypass']=[6,*data['rigPilots']['RigCheck'][1:]]
    data['contactStudy']=unpack(OUT/'Cradle'/'result.json')
    data['controlStudy']=unpack(OUT/'Cradle'/'Control'/'result.json')
    data['clearance']=unpack(OUT/'Cradle'/'clearance.json')
    data['verification']={'arrival':unpack(OUT/'reproduction.json'),'contact':unpack(OUT/'Cradle'/'reproduction.json')}
    data['verification'].update(trim=unpack(level/'reproduction.json'),trimAudit=unpack(level/'audit.json'),
          exact=unpack(level/'exact.json'),gustInputs=unpack(gust/'causality.json'),gustAudit=unpack(gust/'audit.json'),
          reflexAudit=unpack(reflex/'audit.json'),reflexClock=unpack(reflex/'prefixes.json'))
    checks=[unpack(d/'wasm.json') for d in (level,gust,reflex)]
    for snap,source in zip(checks,[data['bank'],data['gustBank'],data['reflexBank']]):
        assert snap['reference']==source['scenarios'] and snap['maxMetricError']<1e-6
    data['verification']['browserFlights']={
        'approaches':sum(x['approaches'] for x in checks),
        'trajectoryFrames':sum(x['trajectoryFrames'] for x in checks),
        'maxMetricError':max(x['maxMetricError'] for x in checks),
        'sources':[x['reference'] for x in checks]
    }
    data['verification']['populations']=unpack(OUT/'population-check.json')
    data['verification']['repeat']=unpack(reflex/'Replication'/'verification.json')
    assert data['verification']['repeat']['first']==data['reflexRepeat']['first']
    assert data['verification']['browserFlights']['approaches']==180224
    assert len(data['g1']['predictions'])==15
    for key in ['timing','monitor','replication','shift','resolution','fluid','jitter','gate']:
        if data[key]!=unpack(OUT/(key+'.json')):raise ValueError('Rebuild stale examples: '+key)
    if data['report']!=unpack(OUT/'results.json'):raise ValueError('Stale results')
    wasm=(WEB/'storm.wasm').read_bytes()
    if b'.debug_info' in wasm or b'/users/' in wasm.lower().replace(b'\\',b'/'):raise ValueError('Rebuild the web core')
    assets=dict(books=books,stories=z(clean(data).encode()),xml=cockpit_for_browser(),
        engine=z((ROOT/'node_modules'/'@mujoco'/'mujoco'/'mujoco.wasm').read_bytes()),
        core=z(wasm),worker=z((WEB/'storm-worker.js').read_bytes()))
    shell=read(WEB/'storm.html')
    css=re.sub(r'url\((fonts/[^)]*)\)',lambda m:'url(data:font/woff2;base64,'+b64((WEB/m[1]).read_bytes())+')',read(WEB/'storm.css'))
    css+='\n'+read(WEB/'flight-log.css')
    mark='data:image/svg+xml;base64,'+b64((WEB/'mark.svg').read_bytes())
    bundle=read(WEB/'storm-bundle.js').replace('</script','<\\/script')
    info='\n'.join(p.name+'\n'+read(p) for p in collect() if p.is_file())
    info+='\nG1 matched pairs and prediction aggregates · https://doi.org/10.5194/wes-11-4005-2026\nhttps://doi.org/10.5281/zenodo.18723855\nhttps://doi.org/10.5281/zenodo.18772302\n'
    shell=shell.replace('mark.svg',mark).replace('<link rel="stylesheet" href="storm.css">','<style>'+css+'</style>').replace(
        '<script src="storm.js" defer></script>','<script type="text/plain" id="notices">'+info.replace('</script','<\\/script')+
        '</script>\n<script>window.STORM='+clean(assets).replace('</script','<\\/script')+';</script>\n<script>'+bundle+'</script>')
    if '<script src=' in shell or 'url(fonts/' in shell:raise ValueError('External resource')
    (ROOT/'Storm.html').write_bytes(shell.encode('utf8'))
    print('Storm.html',len(shell.encode('utf8')),'bytes,',len(data['deck'])+1,'curated pairs,',len(data['timing']['cells']),'timing settings.')
if __name__=='__main__':pack()
