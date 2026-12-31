"""Make self-contained local archives with a verified, relative-path manifest."""
from pathlib import Path, PurePosixPath
from hashlib import sha256
from zipfile import ZipFile,ZIP_DEFLATED,ZIP_STORED,ZipInfo
import sys,os,json,re,tempfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Share'
OUT.mkdir(exist_ok=True)
ALLOWED={'.lean','.mjs','.js','.md','.txt','.py','.json','.hpp','.cpp','.h','.xml','.woff2','.svg','.html',
    '.css','.csv','.npy','.npz','.gz','.wav','.cmd','.mp4','.jpg','.srt','.vtt'}
def make_source():
    files=['README.md','LICENSE','THIRD_PARTY_NOTICES.md','.gitignore','lean-toolchain','requirements.txt','package-lock.json','package.json']
    files.extend('Watch/'+p.name for p in (ROOT/'Watch').glob('*') if p.suffix=='.srt')
    files.extend(p.name for p in ROOT.glob('*.cmd'))
    for folder in ('tools','docs','Proofs','research','runs/flightline','sim','web','tests','film','Evidence','Pilots','Notices'):
        for p in (ROOT/folder).rglob('*'):
            if not p.is_file() or p.is_symlink() or '__pycache__' in p.parts:continue
            rel=p.relative_to(ROOT).as_posix()
            if rel in ('Notices/README.html','Evidence/Storm/REPORT.html','sim/cockpit.xml'):continue
            if rel in ('web/worker.js','web/flight.js','web/storm-bundle.js','web/storm-worker.js','sim/release.py'):continue
            if p.suffix.lower() not in ALLOWED and not p.name.endswith('LICENSE'):continue
            if p.suffix=='.wav' and p.parent.name!='final':continue
            files.append(rel)
    return {path:path for path in files}
def handoff():
    # Keep the social cuts, not the much larger production masters.
    films=['Early-Trim-X.mp4','Early-Trim-Cover.jpg','Early-Trim-Rails.jpg','Early-Trim-Gap.jpg',
           'Early-Trim.srt','Wind-Check-X.mp4','Wind-Check-Cover.jpg',
           'Wind-Check-Deadline.jpg','Wind-Check.srt','Six-Readings-X.mp4','Six-Readings-Cover.jpg',
           'Six-Readings-Deadline.jpg','Six-Readings-Reflex.jpg','Six-Readings.srt']
    records=['REPORT.md','REPORT.html','timing.csv','comparisons.csv','wind-check-film.json','wind-check-decode.json',
             'independent-audit.json','early-trim-film.json','early-trim-decode.json','six-readings-film.json','six-readings-decode.json','clock.json',
             'browser-check.json','population-check.json','reproduction.json',
             'Cradle/Reflex/Replication/result.json','Cradle/Reflex/Replication/verification.json','Cradle/contrasts.csv','Cradle/film-late.json',
             'Cradle/Control/contrasts.csv','Cradle/clearance.json','G1/prediction.csv','G1/audit.json','g1-repeat.json',
             'G1/bounds.json','G1/verification.csv','G1/contrasts.csv','Lean/proof-check.json',
             'Lean/support-check.json','Lean/mixture-check.json','Lean/reflex-support-check.json','Lean/reflex-check.json','showcase-check.json','Lean/trim-check.json','Lean/trim-support-check.json']
    for folder,items in {
        'Approach':'result geometry wasm',
        'Level':'result absolute bank wasm reproduction audit story exact',
        'Gust':'result bank wasm causality audit exact',
        'Reflex':'result bank wasm audit exact prefixes choice story'
    }.items():
        records += ['Cradle/'+folder+'/'+key+'.json' for key in items.split()]
        if folder!='Approach':records.append('Cradle/'+folder+'/contrasts.csv')
    return {'Storm.html':'Storm.html','Play.html':'Play.html',
            'LICENSE':'LICENSE','THIRD_PARTY_NOTICES.md':'THIRD_PARTY_NOTICES.md',
            **{'Watch/'+p:'Watch/'+p for p in films},
            **{'Notices/'+p.name:'Notices/'+p.name for p in (ROOT/'Notices').glob('*') if p.is_file()},
            **{'Evidence/Storm/'+p:'Evidence/Storm/'+p for p in records}}

def validate_path(name):
    p=PurePosixPath(name)
    if not name or name.startswith('/') or any(part in ('..','.','') for part in name.split('/')) or '\\' in name or ':' in name:
        raise ValueError(name)
    if p.suffix.lower() not in ALLOWED and not p.name.endswith('LICENSE') and name not in ('.gitignore','lean-toolchain'):raise ValueError(name)
    if any(k in name.lower().split('/') for k in ('.venv','node_modules','.staging','.git','__pycache__')):raise ValueError(name)
def check(path,target=None):
    with ZipFile(path) as f:
        names=f.namelist()
        if len(set(name.casefold() for name in names))!=len(names):raise RuntimeError('Duplicate member')
        lines=f.read('SHA256SUMS.txt').decode('ascii').splitlines()
        manifest={x[66:]:x[:64] for x in lines}
        assert set(manifest)==set(names)-{'SHA256SUMS.txt'} and len(manifest)==len(lines)
        for name in names:
            validate_path(name)
            b=f.read(name)
            if name in manifest and sha256(b).hexdigest()!=manifest[name]:raise ValueError('Checksum mismatch '+name)
            if target:
                dest=(target/name).resolve()
                if not dest.is_relative_to(target) or dest.exists():raise ValueError('Unsafe output path '+name)
                dest.parent.mkdir(exist_ok=True,parents=True)
                with dest.open('xb') as fp:fp.write(b)
    return len(manifest)
def package(name,entries):
    dest=OUT/name
    totals=[]
    source=ROOT.resolve()
    def put(z,name,b):
        validate_path(name)
        t=ZipInfo(name,(2026,12,30,12,0,0));t.external_attr=0o644<<16
        codec=ZIP_STORED if Path(name).suffix in ('.npz','.mp4','.jpg','.gz','.woff2') else ZIP_DEFLATED
        z.writestr(t,b,compress_type=codec,compresslevel=6 if codec==ZIP_DEFLATED else None)
    work=dest.with_suffix('.partial')
    with ZipFile(work,'w') as z:
        for key,rel in sorted(entries.items()):
            p=ROOT/rel
            if p.is_symlink() or not p.resolve().is_relative_to(source):raise ValueError(rel)
            b=p.read_bytes()
            if p.suffix.lower() not in ('.npz','.npy','.wav','.gz','.woff2','.jpg','.mp4'):
                if re.search(rb'(?i)([a-z]:[\\/]+users[\\/]+|file:///[a-z]:|/home/[^/\s]+/\.)',b):
                    raise ValueError('Local path in '+rel)
            put(z,key,b)
            totals.append(sha256(b).hexdigest()+'  '+key)
        put(z,'SHA256SUMS.txt',('\n'.join(totals)+'\n').encode('ascii'))
    n=check(work)
    work.replace(dest)
    h=sha256(dest.read_bytes()).hexdigest()
    print(dest.name,n,'files',dest.stat().st_size,'bytes',h,flush=True)
    return h+'  '+dest.name
def main():
    if not __debug__:raise RuntimeError('Enable assertions')
    source='SpaceQuacks-Storm-Source.zip'
    share='Microduck-Storm-Lab.zip'
    if '--extract' in sys.argv or '--extract-share' in sys.argv:
        (ROOT/'.staging').mkdir(exist_ok=True)
        folder=Path(tempfile.mkdtemp(prefix='clean test ',dir=ROOT/'.staging')).resolve()
        check(OUT/(share if '--extract-share' in sys.argv else source),folder)
        print(folder)
        return
    manifests=[]
    if '--share' not in sys.argv:manifests.append(package(source,make_source()))
    if '--source' not in sys.argv:manifests.append(package(share,handoff()))
    if len(manifests)==2:(OUT/'SHA256SUMS.txt').write_text('\n'.join(manifests)+'\n')
if __name__=='__main__':main()
