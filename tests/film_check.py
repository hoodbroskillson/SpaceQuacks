"""Inspect, fully decode and compare every frame of the final two exports."""
from pathlib import Path
import subprocess,sys,json,hashlib
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Evidence/Storm'
sys.path.insert(0,str(ROOT/'film'))
from stormencode import inspect
def check():
    name='six-readings' if '--reflex' in sys.argv else 'early-trim' if '--trim' in sys.argv else 'wind-check'
    outputs=json.loads((OUT/(name+'-film.json')).read_text())
    summary={}
    versions=[]
    for record in outputs:
        path=ROOT/'Watch'/record['file']
        probe=inspect(path,record['width'],record['height'],record['frameRate'],record['seconds'])
        for key in ('sha256','bytes','frames','seconds','fastStart','decode'):
            if record[key]!=probe[key]:raise ValueError('File identity or format changed')
        # Uniform small luminance readback catches blanks and missing intervals.
        raw=subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(path),
            '-vf','scale=80:100:flags=area,format=gray','-f','rawvideo','-'])
        y=np.frombuffer(raw,np.uint8).reshape(-1,100,80).astype(np.float32)
        assert len(y)==record['frames']
        contrast=y.std(axis=(1,2))
        assert float(contrast.min())>10.0
        delta=np.mean(abs(y[1:]-y[:-1]),axis=(1,2))
        score=dict(frames=len(y),minimumLumaDeviation=float(contrast.min()),maxFrameChange=float(delta.max()),
          medianFrameChange=float(np.median(delta)))
        summary[path.name]=score;versions.append(y)
    web,master=versions
    # fps=30 may round an exact half-way timestamp to either adjacent source.
    def distance(z):return np.mean(abs(web-z),axis=(1,2))
    error=np.minimum(distance(master[::2]),distance(master[1::2]))
    if error.max()>5:raise ValueError('Unexpected content differences')
    summary['alignedFrames']=len(error)
    summary['maxMeanAbsoluteLumaDifference']=float(error.max())
    summary['meanAbsoluteLumaDifference']=float(error.mean())
    print(summary)
    path=OUT/(name+'-decode.json')
    if '--record' in sys.argv or not path.exists():path.write_text(json.dumps(summary,indent=2)+'\n')
if __name__=='__main__':check()
