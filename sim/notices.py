"""Collect the exact notices distributed with the installed dependencies."""
from pathlib import Path
import importlib.metadata,shutil
root=Path(__file__).resolve().parents[1]
base=root/'Notices'
def collect():
    base.mkdir(exist_ok=True)
    sources={'Pollen-LICENSE.txt':root/'sim/robot/LICENSE','Three-LICENSE.txt':root/'node_modules/three/LICENSE',
        'Barlow-LICENSE.txt':root/'web/fonts/barlow-LICENSE','Barlow-Condensed-LICENSE.txt':root/'web/fonts/barlow-condensed-LICENSE',
        'Plex-Mono-LICENSE.txt':root/'web/fonts/ibm-plex-mono-LICENSE'}
    m=importlib.metadata.distribution('mujoco')
    for key,source in [('MuJoCo-LICENSE.txt','LICENSE'),('MuJoCo-third-party.md','LICENSES_THIRD_PARTY.md')]:
        f=next(v for v in m.files if str(v).replace(chr(92),'/').endswith('.dist-info/licenses/'+source))
        sources[key]=Path(m.locate_file(f))
    for key,p in sources.items():shutil.copyfile(p,base/key)
    return [base/'README.md',root/'LICENSE',root/'THIRD_PARTY_NOTICES.md']+[base/p for p in sources]
if __name__=='__main__':print(*collect(),sep='\n')

def cockpit_for_browser():
    # Preserve the hash-locked generated file for the recorded experiments.
    note = '<!-- Modified by SpaceQuacks contributors, 2026. Seated controls adapted from Pollen Robotics microduck_rl. See Notices/Pollen-LICENSE.txt. -->'
    return note + chr(10) + (root/'sim'/'cockpit.xml').read_text(encoding='utf-8')
