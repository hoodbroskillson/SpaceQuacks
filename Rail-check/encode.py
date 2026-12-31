"""Make the social cut and high-resolution master for the five-setting replay.
The two distributed videos are fixed artifacts. A fresh render can differ by driver.
"""
from pathlib import Path
import numpy as np
import sys,os,json,subprocess,shutil,re,hashlib
from replay import HERE,ROOT,sha,encoded
sys.path.insert(0,str(ROOT/'film'))
from stormencode import inspect
TEMP=ROOT/'.staging'
OUT=HERE/'Watch'
META=HERE/'film.json'
def subs():
    s=(OUT/'Five-Settings.srt').read_text(encoding='utf-8-sig')
    groups=s.strip().split('\n\n')
    cues=[]
    def seconds(v):
        h,m,s=re.split(':',v)
        return 3600*int(h)+60*int(m)+float(s.replace(',','.'))
    for i,x in enumerate(groups):
        label,times,*text=x.splitlines()
        assert int(label)==i+1 and 1<=len(text)<=2
        start,end=map(seconds,times.split(' --> '))
        assert end>start and (not cues and start==0 or cues and 0<=start-cues[-1][1]<=.02)
        cues.append([start,end,'\n'.join(text)])
    assert cues[-1][1]==24 and len(cues)==12
    return cues
def filename(web):return 'Five-Settings-'+('X' if web else 'Master')+'.mp4'
def record(where):
    frames=TEMP/'five-frames'
    if len(list(frames.glob('*.jpg')))!=1440:raise ValueError('Render frames 0 through 1439 first')
    for idx in range(1440):
        if (frames/f'{idx:05d}.jpg').stat().st_size<35000:raise ValueError('Unexpected frame '+str(idx))
    where.mkdir(parents=True,exist_ok=True)
    for web in [True,False]:
        width,height,fps=(1080,1350,30) if web else (1728,2160,60)
        target=where/filename(web)
        if target.exists():raise FileExistsError(target)
        vf=('fps=30,' if web else '')+f'scale={width}:{height}:flags=lanczos+accurate_rnd:in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p,setsar=1'
        cmd=['ffmpeg','-nostdin','-v','error','-xerror','-n','-threads','2','-filter_threads','2','-framerate','60',
            '-i',str(frames/'%05d.jpg'),'-i',str(ROOT/'film/final/storm.wav'),'-map','0:v','-map','1:a','-t','24',
            '-vf',vf,'-c:v','libx264','-threads','7','-profile:v','high','-level:v','4.2' if web else '5.2',
            '-pix_fmt','yuv420p','-g',str(fps*2),'-preset','medium','-crf','15' if web else '14']
        if web:cmd+=['-maxrate','17M','-bufsize','25M']
        cmd+=['-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:a','aac','-ar','48000','-ac','2',
           '-b:a','192k' if web else '256k','-movflags','+faststart','-metadata','title=Five Settings',
           '-metadata','comment=SpaceQuacks simulation. Selected reversal 7423. Five contact settings. Microduck adapted from Pollen Robotics. Original audio made with Sound.',str(target)]
        print('Encoding',target.name,flush=True)
        subprocess.run(cmd,check=True)
    for key,frame in [('Cover',38),('Deadline',1051),('Grid',1295)]:
        copy=where/('Five-Settings-'+key+'.jpg')
        if copy.exists():raise FileExistsError(copy)
        shutil.copyfile(frames/f'{frame:05d}.jpg',copy)
def verify(where,webOnly=False):
    result=dict(id=7423,files=[],shots={},cueCount=len(subs()),captionHash=sha(OUT/'Five-Settings.srt'),
        records=sha(HERE/'flight-7423.json'),script=sha(HERE/'cut.js'),mix=sha(ROOT/'film/final/storm.wav'))
    if META.exists():ref=json.loads(META.read_text())
    views=[]
    for i,(w,h,rate) in enumerate([(1080,1350,30),(1728,2160,60)]):
        if webOnly and i:break
        path=where/filename(not i)
        info=inspect(path,w,h,rate,24)
        v=np.frombuffer(subprocess.check_output(['ffmpeg','-threads','2','-filter_threads','2','-v','error','-xerror',
              '-i',str(path),'-vf','scale=80:100:flags=area,format=gray','-f','rawvideo','-']),np.uint8).reshape(-1,100,80).astype(np.float32)
        assert len(v)==24*rate and v.std(axis=(1,2)).min()>10
        info['minimumLumaDeviation']=float(v.std(axis=(1,2)).min())
        views.append(v);result['files'].append(info)
    for key in ('Cover','Deadline','Grid'):
        f=where/('Five-Settings-'+key+'.jpg')
        result['shots'][f.name]=sha(f)
    if not webOnly:
        a,b=views
        best=np.minimum.reduce([np.mean(np.abs(a-b[j::2]),axis=(1,2)) for j in range(2)])
        assert len(best)==720 and best.max()<5.0
        result['alignment']=dict(frames=len(best),maxMeanAbsoluteDifference=float(best.max()),averageDifference=float(best.mean()))
    if META.exists() and where==OUT:
        for k,v in result.items():
            if k=='files' and webOnly:assert v==ref[k][:1]
            else:assert v==ref[k],k
    elif '--record' in sys.argv and not webOnly and where==OUT:
        with META.open('xb') as f:f.write(encoded(result))
    print('PASS 24 s video, master comparison' if not webOnly else 'PASS social video',flush=True)
    return result
if __name__=='__main__':
    if not __debug__:raise ValueError('Assertions required')
    folder=TEMP/'five-fresh' if '--fresh' in sys.argv else OUT
    if '--record' in sys.argv:
        if META.exists() and folder==OUT:raise ValueError('Use --fresh to re-encode a copy')
        record(folder)
    elif not META.exists():raise ValueError('No film reference')
    verify(folder,'--social' in sys.argv)
