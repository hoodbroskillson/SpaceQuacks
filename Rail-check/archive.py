"""Package the separately verified rail sensitivity study alongside the offline simulator."""
from pathlib import Path
import hashlib,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'research'))
from distribute import package,check
NAME='Microduck-Rail-Check.zip'
def entries():
    items=['Storm.html','LICENSE','THIRD_PARTY_NOTICES.md']
    required='Rails.html README.md plan.json summary.json conditions.csv proof.py Envelope.lean audit.py independent.py unit.py replay.py pack.py recheck.py browser.mjs archive.py rails.in.html story.py render.mjs cut.js encode.py flight-7423.json film.json Watch/Five-Settings-X.mp4 Watch/Five-Settings.srt Watch/Five-Settings-Cover.jpg Watch/Five-Settings-Deadline.jpg Watch/Five-Settings-Grid.jpg unit.json independent.json lean.json'
    items+=['Rail-check/'+v for v in required.split()]
    items+=['Rail-check/results/'+v for v in ('lock.json','integration.json')]
    items+=['Rail-check/results/'+v+'.npz' for v in ('trim','gust','flip','normal','reversal','honest','sensor','forecast')]
    items+=['Notices/'+p.name for p in (ROOT/'Notices').glob('*') if p.suffix.lower() in ('.md','.txt')]
    return {**{name:name for name in items},'START HERE.txt':'Rail-check/START HERE.txt'}
def main():
    if not __debug__:raise ValueError('Assertions required')
    package(NAME,entries())
    sums=[]
    for k in ['SpaceQuacks-Storm-Source.zip','Microduck-Storm-Lab.zip',NAME]:
        file=ROOT/'Share'/k
        if file.is_file():
            check(file)
            with file.open('rb') as f:bits=hashlib.file_digest(f,'sha256').hexdigest()
            sums.append(bits+'  '+k)
    if len(sums)==3:(ROOT/'Share/SHA256SUMS.txt').write_bytes(('\n'.join(sums)+'\n').encode())
if __name__=='__main__':main()
