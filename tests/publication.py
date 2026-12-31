"""Cross-check the viewing copy against frozen outcomes, media and formal receipts."""
import csv,hashlib,json,sys,base64,gzip
from pathlib import Path
from urllib.parse import urlsplit,unquote
from html.parser import HTMLParser
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Evidence/Storm'
sys.path.insert(0,str(ROOT/'research'))
from distribute import handoff
def read(p):return p.read_text(encoding='utf-8-sig')
def load(k):return json.loads(read(OUT/(k+'.json')))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.href=[];self.ids=set();self.tables=[];self.table=None
    def handle_starttag(self,tag,attributes):
        a=dict(attributes)
        if 'id' in a:
            assert a['id'] not in self.ids,a['id']
            self.ids.add(a['id'])
        for k in ('href','poster','src'):
            if k in a:
                self.href.append((tag,a[k]))
        if tag=='table':
            self.table=[]
            self.tables.append(self.table)
        if tag=='tr' and self.table is not None:self.table.append([])
        if tag in ['th','td'] and self.table is not None:self.table[-1].append('')
    def handle_data(self,txt):
        if self.table and self.table[-1]:self.table[-1][-1]+=txt
    def handle_endtag(self,tag):
        if tag=='table':self.table=None

def links(path,files):
    parser=Links()
    parser.feed(read(path))
    count=0
    for kind,h in parser.href:
        if h.startswith('data:'):continue
        parts=urlsplit(h)
        if parts.scheme:
            assert kind=='a' and parts.scheme=='https'
            continue
        assert not parts.netloc
        if not parts.path:
            assert parts.fragment in parser.ids,h
        else:
            file=(path.parent/unquote(parts.path)).resolve()
            relative=file.relative_to(ROOT).as_posix()
            assert relative in files and file.is_file(),relative
        count+=1
    return count,parser.tables

def check():
    viewer=read(ROOT/'Play.html')
    paper=read(OUT/'REPORT.md')
    lookup=handoff()
    for key,rel in lookup.items():
        if key.endswith('.jpg') and not (ROOT/rel).is_file() and not key.endswith('-Cover.jpg'):continue
        assert (ROOT/rel).is_file(),key
    assert not any('Master' in k for k in lookup)
    paths=0
    for path in [ROOT/'Play.html',ROOT/'Notices/README.html',OUT/'REPORT.html']:
        count,tables=links(path,lookup)
        paths+=count
        assert '{{' not in read(path)
    assert len(tables)>=7
    level=load('Cradle/Level/result')['groups']['hard']
    pair=level['pairs']['Level-LateTrim']
    early=level['pilots']['Level']['held'];late=level['pilots']['LateTrim']['held']
    assert (early,late)==(7927,5840)
    for v in (early,late):
        assert '<dd>'+format(v,',')+'</dd>' in viewer
        assert format(100*v/pair['n'],'.2f')+'%' in paper
    assert format(100*pair['net'],'+.2f')+' percentage points' in paper
    assert format(100*pair['low'],'+.2f')+' to '+format(100*pair['high'],'+.2f') in paper
    assert load('Cradle/Level/wasm')['outcomes']==load('Cradle/Level/bank')['sums']==[213,52,2139,5788]
    assert [row[1] for row in tables[0][1:]]==['5,788','2,139','52','213','8,192']
    counters=0
    starts=approaches=frames=endpoints=0
    maxerr=0.
    for section in ['Level','Gust','Reflex']:
        p='Cradle/'+section+'/'
        scores=load(p+'result');bank=load(p+'bank')
        replay=load(p+'wasm')
        assert scores['freeze']==bank['freeze']==sha(OUT/(p+'freeze.json'))
        assert replay['reference']==bank['scenarios'] and 0<=replay['maxMetricError']<1e-6
        starts+=bank['count'];approaches+=replay['approaches'];frames+=replay['trajectoryFrames']
        maxerr=max(maxerr,replay['maxMetricError'])
        exact=load(p+'exact')
        assert exact['source']==sha(OUT/(p+'result.json'))
        endpoints+=exact['checks']
        with (OUT/(p+'contrasts.csv')).open(newline='',encoding='utf-8-sig') as stream:
            rows=list(csv.DictReader(stream))
        assert len(rows)*6==exact['checks']
        if section=='Level':continue
        pilots=['LateTrim','Level','Standard','Mixed','Snapshot','Tracking'] if section=='Gust' else ['Level','Mixed','Snapshot','Pulse','Careful','Reflex']
        matching=[v for v in tables if any('Careful'==h for h in v[0])==(section=='Reflex') and 'Snapshot' in v[0] and len(v)==7]
        assert len(matching)==1
        for (k,z),row in zip(scores['groups'].items(),matching[0][1:],strict=True):
            observed=[int(v.replace(',','')) for v in row[1:]]
            assert observed==[z['pilots']['Level']['n']]+[z['pilots'][name]['held'] for name in pilots],(k,row)
            counters+=len(pilots)+1
    assert (starts,approaches,endpoints,counters)==(20480,180224,786,84)
    for metric in (starts,approaches,endpoints,frames):assert format(metric,',') in paper,metric
    # Read the actual payload of the stand-alone page.
    body=read(ROOT/'Storm.html')
    payload=json.loads(body.split('window.STORM=',1)[1].split(';</script>',1)[0])
    # The app removes the solidus escape as it parses the JSON.
    manifest=json.loads(gzip.decompress(base64.b64decode(payload['stories'])))
    for src,key in [('Cradle/Gust/result','gustStudy'),('Cradle/Level/result','levelStudy'),
                    ('Cradle/Reflex/result','reflexStudy'),('Cradle/Reflex/Replication/result','reflexRepeat'),
                    ('Lean/proof-check','proof'),('Cradle/Reflex/bank','reflexBank'),
                    ('Cradle/Gust/bank','gustBank'),('Cradle/Level/bank','bank')]:
        assert load(src)==manifest[key],src
    for k in ('flight','gust','reflex'):
        assert base64.b64decode(payload['books'][k])==(ROOT/'.staging'/(k+'-bank.gz')).read_bytes()
    for key,val in load('population-check').items():
        if key in ['rewardEvaluations','checkpointEvaluations','calibrationEvaluations']:
            assert format(val,',') in paper
    for k,z in load('Lean/proof-check')['modules'].items():
        assert z['sourceHash']==sha(ROOT/'Proofs'/(k+'.lean')),k
    proof=manifest['proof']
    assert sum(r['proofs'] for r in proof['modules'].values())==proof['theorems']==105
    assert len(proof['negativeTests'])==54
    assert len(proof['modules'])==10 and 'mixture' in proof and 'reflexFilm' in proof
    bench=[load('Lean/'+item+'support-check') for item in ('','trim-','reflex-')]
    assert sum(v['integrationSteps'] for v in bench)==64800 and sum(v['runs'] for v in bench)==50
    original=load('Cradle/Level/story')
    assert original['story']['id']==142
    for pilot in ['LateTrim','Level']:
        x=original['checks'][pilot]['support']
        assert format(100*x['split'],'.2f')+' cm' in paper
    sensor=load('Cradle/film-late')
    assert sensor['course']==1962
    for pilot in sensor['pilots']:
        assert sensor['honest'][pilot]['support']['held']==1
        t=sensor['trials'][pilot]['support']
        assert format(max(t['firstPort'],t['firstStar']),'.2f')+' s</dd>' in viewer
    focus=load('Cradle/Reflex/story')
    primary=manifest['reflexStudy']['groups']
    assert focus['id']==2017 and focus['scores']['reversal']==[5156,6,1013,2017]
    for side,q in focus['scores'].items():
        p=primary[side]['pairs']['Reflex-Level']
        assert p['n']==sum(q) and q[2]==p['gain'] and q[1]==p['loss']
    for duck in ['Level','Reflex']:
        total=primary['reversal']['pilots'][duck]['held']
        assert '<dd>'+format(total,',')+'</dd>' in viewer
    repeat=manifest['reflexRepeat']
    assert repeat['first']==load('Cradle/Reflex/Replication/verification')['first']
    assert repeat['tests']==65536 and repeat['bothCriteria']
    assert repeat['first']==6 and 'At 6%' in paper and len(repeat['mixtures'])==101
    assert manifest['verification']['repeat']==load('Cradle/Reflex/Replication/verification')
    assert manifest['verification']['populations']==load('population-check')
    assert manifest['verification']['browserFlights']['approaches']==approaches
    rep_tables=[v for v in tables if 'Gains over Early trim' in v[0]]
    assert len(rep_tables)==1 and len(rep_tables[0])==3
    for key,row in zip(['normal','reversal'],rep_tables[0][1:],strict=True):
        z=repeat['groups'][key]
        d=z['pairs']['Reflex-Level']
        expected=[z['pilots'][s]['held'] for s in ['Level','Pulse','Reflex']]+[z['used'],d['gain'],d['loss']]
        assert row[1:]==[format(v,',') for v in expected],(key,row,expected)
        counters+=len(expected)
        decimals=3 if key=='normal' else 2
        for field in ('net','low','high'):
            v=format(100*d[field],'.'+str(decimals)+'f').replace('-','−')
            assert v in paper,(key,field,v)
    for idx in (5,6,10):
        v=format(100*repeat['mixtures'][idx]['low'],'.3f')
        assert v in paper,(idx,v)
    assert load('Lean/mixture-check')['source']==sha(OUT/'Cradle/Reflex/Replication/result.json')
    for heading in ('105 theorems','10 modules','54 altered examples'):assert heading in paper
    assert load('g1-repeat')['sha256']=={v.name:sha(v) for v in (OUT/'G1').iterdir() if v.is_file()}
    check=load('browser-check')
    assert check['offline'] and not check['errors'] and check['remoteRequests']==0
    assert any('101 mixtures' in event for event in check['actions'])
    shown=load('showcase-check')
    assert shown['offline'] and len(shown['films'])==3 and sum(v['cues'] for v in shown['films'])==35
    for name in ['Early-Trim','Wind-Check','Six-Readings']:
        record=load(name.lower()+'-film')
        assert load(name.lower()+'-decode')['alignedFrames']==720
        stem=ROOT/'Watch'/name
        assert (stem.with_suffix('.srt')).is_file()
        assert len(record)==2 and all(v['decode'] and v['seconds']==24 for v in record)
        assert [v['sha256'] for v in record]==[sha(ROOT/'Watch'/v['file']) for v in record]
    print('PASS launch pages,',paths,'local references,',counters,'weather table values,',approaches,'archived approaches, all film scores, proof receipts and simulator payload')
if __name__=='__main__':
    if not __debug__:raise ValueError('Checks require enabled assertions')
    check()
