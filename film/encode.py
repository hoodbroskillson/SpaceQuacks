"""Encode the 60 Hz framebuffer sequences and verify stream parameters."""
from pathlib import Path
import os, sys, json, subprocess as sp
base=Path(__file__).resolve().parents[1]
src=base/'.staging'
out=base/'Watch'
out.mkdir(exist_ok=True)
def go(label):
    proof=label=='proof';remix=label=='remix';x=label!='master'
    frames=src/(label if (remix or proof) else 'master')
    length=17.4 if proof else 20.4 if remix else 31.2
    audio=src/'audio'/(label+'.wav' if (remix or proof) else 'mix.wav')
    if not audio.is_file():audio=base/'film'/'final'/audio.name
    name={'x':'SpaceQuacks-X.mp4','master':'SpaceQuacks-Master.mp4','proof':'SpaceQuacks-Uncut.mp4','remix':'SpaceQuacks-40-Switches.mp4'}[label]
    file=out/name
    w,h=(1920,1080) if proof else (1080,1350) if x else (1728,2160)
    fps=30 if x else 60
    for j in range(round(60*length)):
        q=frames/('%05d.jpg'%j)
        assert q.is_file() and q.stat().st_size>25000,q
    filter=('fps=30,' if x else '')+f'scale={w}:{h}:flags=lanczos+accurate_rnd:in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p,setsar=1'
    cap=['-maxrate','17M','-bufsize','25M'] if x else []
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-stats_period','4','-stats','-nostdin','-y',
         '-framerate','60','-i',str(frames/'%05d.jpg'),'-i',str(audio),
         '-map','0:v','-map','1:a','-vf',filter,'-t',str(length),
         '-c:v','libx264','-threads','12','-profile:v','high','-level:v','4.2' if x else '5.2',
         '-pix_fmt','yuv420p','-g',str(fps*2),'-preset','medium','-crf','15' if x else '14',*cap,
         '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
         '-c:a','aac','-ar','48000','-ac','2','-b:a','192k' if x else '256k',
         '-movflags','+faststart','-metadata','title=SpaceQuacks | '+('Matched flight 0906' if proof else '40 steering changes' if remix else 'Microduck flight school'),
         '-metadata','comment=Original simulated flights. Microduck kinematics adapted from Pollen Robotics. Music and effects made with Sound.',str(file)]
    sp.run(cmd,check=True)
    streams=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(file)]))['streams']
    v,a=streams
    assert (v['width'],v['height'],v['codec_name'],v['pix_fmt'],v['r_frame_rate'])==(w,h,'h264','yuv420p',str(fps)+'/1')
    assert a['codec_name']=='aac' and a['channels']==2
    assert int(v['nb_frames'])==round(length*fps)
    assert all(abs(float(u['duration'])-length)<.025 for u in streams)
    sp.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(file),'-map','0','-f','null','-'],check=True)
    print(name,f'{file.stat().st_size/1e6:.1f} MB',v['nb_frames'],'frames',length,'s / passed',flush=True)
if __name__=='__main__':
    for q in sys.argv[1:] or ['x','proof','remix','master']:go(q)
