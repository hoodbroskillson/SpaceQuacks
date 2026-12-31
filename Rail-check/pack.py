"""Pack the local interactive supplement. There are no model or network calls in the page."""
from pathlib import Path
import sys,json,re,base64
from audit import PLAN,ROOT,HERE,TEMP,REASONS,D,project
from replay import sha
def b64(p):return base64.b64encode(p.read_bytes()).decode('ascii')
def build(preview):
    data=project(partial=preview)
    readings=dict(panels=data,reasons=REASONS)
    if not preview:
        p=json.loads((HERE/'lean.json').read_text())
        a=json.loads((HERE/'independent.json').read_text())
        assert p['ledger']==sha(TEMP/'ledger.txt') and p['source']==sha(HERE/'Envelope.lean')
        assert p['verifier']==sha(HERE/'proof.py') and a['script']==sha(HERE/'independent.py')
        assert p['theorems']==15 and len(p['rejected'])==11 and a['steps']==829440 and a['integrations']==640
        readings['proof']=dict(count=p['theorems'],mutations=len(p['rejected']),steps=a['steps'],integrations=a['integrations'])
        assert len(data)==8
        from encode import subs
        flight=json.loads((HERE/'flight-7423.json').read_text())
        assert flight['alwaysGained']==data['reversal']['counts']['stableGains']==709
        assert flight['screened']==587 and flight['start']==7423 and flight['finalCandidates']==1
        readings['movieCues']=subs()
    web=ROOT/'web'
    page=(HERE/'rails.in.html').read_text(encoding='utf-8-sig')
    page=page.replace('@@mark@@','data:image/svg+xml;base64,'+b64(web/'mark.svg'))
    for family in ['barlow-latin-500-normal','barlow-latin-700-normal','barlow-condensed-latin-800-normal','ibm-plex-mono-latin-500-normal']:
        page=page.replace('@@'+family+'@@',b64(web/'fonts'/(family+'.woff2')))
    credits='\n'.join((web/'fonts'/(kind+'-LICENSE')).read_text(encoding='utf8') for kind in ['barlow','barlow-condensed','ibm-plex-mono'])
    page=page.replace('@@licenses@@',credits.replace('</script','<\\/script'))
    page=page.replace('@@panels@@',json.dumps(readings,separators=(',',':')).replace('</script','<\\/script'))
    assert '@@' not in page
    dest=(TEMP/'rail-preview.html' if preview else HERE/'Rails.html')
    dest.write_bytes(page.encode())
    print(dest.name,len(page),'characters',sha(dest))
if __name__=='__main__':
    if not __debug__:raise ValueError('Assertions required')
    build('--preview' in sys.argv)
