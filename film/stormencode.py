"""Encode, inspect and decode each 4:5 export. Requires FFmpeg/ffprobe."""
import sys, math, hashlib, subprocess, json, re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUTPUT=ROOT/'Watch'
OUTPUT.mkdir(exist_ok=True)
REFLEX='--reflex' in sys.argv
TRIM='--trim' in sys.argv
LATE='--late' in sys.argv
CONTACT='--contact' in sys.argv
FRAMES=ROOT/'.staging'/('reflex-frames' if REFLEX else 'trim-frames' if TRIM else 'late-frames' if LATE else 'contact-frames' if CONTACT else 'storm-frames')
def inspect(path,w,h,rate,length):
    raw=subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)])
    data=json.loads(raw)
    v,a=data['streams']
    if (v['codec_name'],v['width'],v['height'],v['pix_fmt'],v['r_frame_rate'],int(v['nb_frames']))!=(
            'h264',w,h,'yuv420p',str(rate)+'/1',round(rate*length)):raise RuntimeError('Wrong video format')
    if (a['codec_name'],a['sample_rate'],a['channels'])!=('aac','48000',2):raise RuntimeError('Wrong audio format')
    if any(abs(float(z['duration'])-length)>.03 for z in (a,v,data['format'])):raise RuntimeError('Audio drift')
    with path.open('rb') as f:head=f.read(262144)
    if b'moov' not in head or (b'mdat' in head and head.index(b'mdat')<head.index(b'moov')):raise ValueError('Not fast start')
    subprocess.run(['ffmpeg','-xerror','-v','error','-i',str(path),'-map','0','-f','null','-'],check=True)
    meters=subprocess.run(['ffmpeg','-nostats','-hide_banner','-i',str(path),'-vn','-af',
        'ebur128=peak=true','-f','null','-'],capture_output=True,check=True).stderr.decode(errors='replace')
    LU=float(re.findall(r'I:\s*(-?[.\d]+) LUFS',meters)[-1])
    peak=float(re.findall(r'Peak:\s*(-?[.\d]+) dBFS',meters)[-1])
    if not (-19<LU<-11 and peak<-.4):raise ValueError(f'Check mix loudness {LU}, {peak}')
    result=dict(file=path.name,bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        width=w,height=h,frames=rate*length,frameRate=rate,audioHz=48000,seconds=length,integratedLUFS=LU,
        truePeak=peak,fastStart=True,decode=True)
    print(result,flush=True)
    return result

def encode(mode):
    web=mode=='x'
    w,h,fps=(1080,1350,30) if web else (1728,2160,60)
    name='Six-Readings' if REFLEX else 'Early-Trim' if TRIM else 'Wind-Check' if LATE else 'Two-Rails' if CONTACT else 'Storm-Duck'
    out=OUTPUT/(name+('-X.mp4' if web else '-Master.mp4'))
    vf=('fps=30,' if web else '')+f'scale={w}:{h}:flags=lanczos+accurate_rnd:in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p,setsar=1'
    command=['ffmpeg','-hide_banner','-v','error','-nostdin','-y','-framerate','60','-i',str(FRAMES/'%05d.jpg'),
       '-i',str(ROOT/'film'/'final'/'storm.wav'),'-map','0:v','-map','1:a','-vf',vf,'-t','24',
       '-c:v','libx264','-threads','6' if REFLEX else '12','-profile:v','high','-level:v','4.2' if web else '5.2','-pix_fmt','yuv420p',
       '-g',str(fps*2),'-preset','medium','-crf','15' if web else '14']
    if REFLEX:command[1:1]=['-filter_threads','2','-threads','2']
    if web:command+=['-maxrate','17M','-bufsize','25M']
    command+=['-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:a','aac','-ar','48000',
       '-ac','2','-b:a','192k' if web else '256k','-movflags','+faststart','-metadata','title=Six Readings' if REFLEX else 'title=My Microduck is still in transit' if TRIM else 'title=I lied to a robot duck',
       '-metadata','comment=SpaceQuacks simulation. Clock-compressed replay of paired course '+('2017 under two winds with simulated rail contact. ' if REFLEX else '142 with full-path clearance and simulated rail contact. ' if TRIM else '1962 comparing two trained pilots with simulated rail contact.' if LATE else '1698 with simulated rail contact.' if CONTACT else '7758 with game arrival score.')+' Microduck based on Pollen Robotics. Original sound made with Sound.',str(out)]
    subprocess.run(command,check=True)
    return inspect(out,w,h,fps,24)

if __name__=='__main__':
    for i in range(1440):
        p=FRAMES/f'{i:05d}.jpg'
        if not p.is_file() or p.stat().st_size<35000:raise FileNotFoundError(p)
    results=[encode(mode) for mode in ('x','master')]
    (ROOT/'Evidence'/'Storm'/('six-readings-film.json' if REFLEX else 'early-trim-film.json' if TRIM else 'wind-check-film.json' if LATE else 'cradle-film-check.json' if CONTACT else 'film-check.json')).write_text(json.dumps(results,indent=2)+'\n')
