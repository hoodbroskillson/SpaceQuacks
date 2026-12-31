"""Foley edit and stereo mix for the feature, flight comparison and 40-switch short.
All sound comes from the three original Sound renders. No network or music
catalog. Frame times match story.js. Raw sources are kept in the local studio.
"""
from pathlib import Path
import json,numpy as np
from scipy.io import wavfile
from scipy import signal
from scipy.ndimage import uniform_filter1d

base=Path(__file__).resolve().parents[1]/'.staging'
audio=base/'audio'
fs=48000
def source(name):
    p=next(audio.glob('music-'+name+'s-*.wav'))
    sr,x=wavfile.read(p)
    assert sr==fs and x.ndim==2 and x.shape[1]==2
    return x.astype('float64')/32768
music=source('31.2')
reel=source('15')
duck=source('3.5')
data=json.loads((base/'flightData.json').read_bytes())
def a(t):return round(t*fs)
def level(db):return 10**(db/20)
def gain(keys,L):
    k,v=zip(*keys)
    return level(np.interp(np.arange(L)/fs,k,v))[:,None]
def window(lo,hi,track=reel):
    return track[a(lo):a(hi)].copy()
def edge(x,left=.007,right=.036):
    l=min(a(left),len(x)//2)
    r=min(a(right),len(x)//2)
    if l:x[:l]*=np.sin(np.linspace(0,np.pi*.5,l))[:,None]**2
    if r:x[-r:]*=np.cos(np.linspace(0,np.pi*.5,r))[:,None]**2
    return x
def change(x,rate):
    n=round(len(x)/rate)
    return signal.resample_poly(x,1000,round(rate*1000),axis=0)[:n]
def filt(x,low=0,high=0):
    if low:x=signal.sosfilt(signal.butter(2,low,'high',fs=fs,output='sos'),x,axis=0)
    if high:x=signal.sosfilt(signal.butter(2,high,'low',fs=fs,output='sos'),x,axis=0)
    return x
def place(start,x,db=0,rate=1.,pan=0.,low=0.,high=0.,lf=.005,rf=.019):
    if rate<0:x=x[::-1].copy();rate=-rate
    if rate!=1:x=change(x,rate)
    x=edge(filt(x.copy(),low,high),lf,rf)
    x*=level(db)*np.sqrt([1-pan,1+pan])
    j=a(start);i=max(0,-j);j=max(0,j);count=min(len(mix)-j,len(x)-i)
    if count>0:mix[j:j+count]+=x[i:i+count]
def repeat_air(t,d,dbf,rate=1.,pan=0.,high=14000):
    # Crossfaded nozzle bed. Gain envelope is expressed in local seconds.
    source=change(window(2.46,5.86),rate)
    n=a(d);v=np.zeros((n,2))
    b=a(.41)
    for j in range(0,n,len(source)-b):
        seg=edge(source.copy(),.41,.41)[:n-j]
        v[j:j+len(seg)]+=seg
    place(t,v*gain(dbf,n),pan=pan,high=high,rf=.076)
def ramp(t,d,db,pan=0,q=.89):
    x=window(1.805,2.8)
    play=change(x,len(x)/a(d))
    place(t,play,db,pan=pan,high=5400,rf=.18)
def click(t,db=0,rate=1.,pan=0.):
    place(t-.047/rate,window(1.062,1.323),db,rate,pan)
def chirp(t,db=0,rate=1.,pan=0.):
    place(t-.037/rate,window(11.88,12.45),db,rate,pan)
def latch(t):
    # The first transient from the metal mechanism meets the contact frame.
    place(t-.054,window(8.893,11.52),-4.2,.934,low=41)
    place(t-.042,window(8.91,9.69),-7.1,1.58,pan=-.28,low=570)
    place(t-.074,window(6.47,8.03),-7.2,.68,high=221)
    place(t+.13,window(4.6,6.455),-12,1.6,pan=.28,low=1063,lf=.086,rf=.4)
    click(t+.28,-3,.58,-.31);chirp(t+.59,-.1,1.09,.09)
def cinema():
    global mix
    # Keep the mechanical cues forward of the score. Clear space for the hit,
    # then let the last reverb fall below one close-miked duck call.
    scoregain=[(0,-.2),(1.6,1.25),(2.4,-3.5),(3.9,-3),(5.27,-5.5),(5.36,-11.3),
         (5.87,-4),(6.7,0),(8.65,-2),(10.2,-.9),(11.65,-3.65),(12.26,-5.3),
         (14.3,-5.5),(15.3,0),(16.2,-2.3),(18.36,-3.3),(19.2,-1.1),(21.26,-3.9),
         (23.5,-4.2),(24.75,-4.2),(25.48,-6.4),(25.69,-12.7),(25.98,-8),
         (26.57,-3.75),(28.87,-2.1),(29.73,-6.1),(31.17,-21)]
    mix=edge(music.copy(),.001,.19)*gain(scoregain,len(music))
    place(-.04,window(.19,1.28),-2.1,1.46,.12,low=89)
    chirp(.07,-1.2,1.38,-.13)
    # Stereo parallax as the full cohort is revealed.
    ramp(.97,1.59,-7.6,-.58)
    ramp(1.26,1.37,-9.2,.6)
    for j in range(13):
        click(.94+j*.125-j*j*.004,-6.1-.88*j,.95+.07*j,(-1)**j*.72)
    place(2.16,window(1.86,5.64),-8.45,1.16,-.04,high=7900,rf=.2)
    place(2.292,window(6.45,8.04),-10.9,.63,.14,high=135)
    place(4.17,window(1.89,3.26),-8.1,1.04,.39,low=115,rf=.23)
    # Pilot 6523 meets the tower, followed by the first-flight cloud.
    place(5.347,window(6.459,8.42),-3.25,.94)
    place(5.342,window(6.48,7.85),-6.6,.527,high=360)
    place(5.416,window(8.896,10.74),-9.35,1.4,-.47,low=400)
    place(5.972,window(1.914,3.44),-11.8,.87,.32,low=410,rf=.49)
    place(6.48,window(1.79,3.41),-13.5,-.83,-.65,low=690,lf=.38)
    for j in range(24):
        start=6.48+.27*np.sqrt(j)+.028*j
        click(start,-13.-j*.35,.8+((7*j)%13)*.098,np.sin(j*3.54)*.81)
    chirp(7.279,-3.5,.66)
    # Real servo transitions, swept foot and launch.
    place(8.636,window(.16,1.30),.46,1.73,-.29)
    place(9.57,window(.27,1.30),-1.4,-1.52,.27)
    place(10.24,window(.055,1.34),.24,.96,.11)
    click(11.26,-5,.71,.39)
    place(11.381,window(1.818,5.72),-7,.88,0.,high=9600,rf=.49)
    ramp(11.295,.59,-6.5,.53)
    place(11.60,window(6.46,7.82),-10.7,.65,high=153)
    click(13.872,-3.4,.73,-.11)
    # Electrical switch and an abrupt stereo inversion.
    place(14.58,window(.6,1.29),-2.9,-1.24,.54)
    chirp(14.743,.38,.61,-.12);chirp(15.007,-.55,.61,.12)
    click(15.391,1.25,.78)
    click(15.47,-2.8,1.1,-.35)
    ramp(15.71,.65,-8.2,-.1)
    repeat_air(15.87,3.5,[(0,-14),(.42,-12.2),(2.17,-8.8),(2.52,-7.8),(2.92,-26)],.72,-.78,5200)
    repeat_air(15.932,3.68,[(0,-15),(.4,-12.48),(1.65,-12.9),(3.24,-10.1),(3.65,-15)],.94,.75,6700)
    chirp(16.575,1.66,1.03,.56)
    place(18.44,window(8.896,10.5),-10.5,.9,-.8,low=160)
    chirp(18.515,-.17,.49,-.73)
    # Chase, broadside approach, the final latch and the test scorecard.
    ramp(19.02,.85,-9.93,.52)
    repeat_air(19.10,6.86,[(0,-13),(.4,-6.45),(1.3,-7.26),(2.1,-10.75),(3.68,-11.55),(4.6,-13),(6.28,-15),(6.62,-17),(6.85,-50)],.82,0,6000)
    place(20.63,window(1.79,2.86),-11.7,1.079,-.55,rf=.29)
    place(23.54,window(.175,1.33),-6.4,.61,.23,low=111)
    latch(25.72)
    chirp(27.93,-.8,1.34)
    place(28.61,window(.12,1.33),-6.72,1.42,.08)
    place(29.60,window(.54,1.71,duck),2.5,1.09,0.,low=98)
    click(30.609,-9,.86)
    save('mix')
def proof():
    global mix
    mix=np.zeros((a(17.4),2))
    f=np.array(data['hero']['frames'])
    power=f[:,11]
    points=[(j*.02,-39+26*min(1,p*1.84)) for j,p in enumerate(power) if j%5==0]
    points+=[(14.88,-17),(15.15,-43),(15.36,-70)]
    repeat_air(0.,15.5,points,.95,0.,6100)
    # Joint travel gates the servo layer during the uncut replay.
    activity=np.linalg.norm(np.gradient(f[:,28:32],axis=0),axis=1)*50
    envelope=uniform_filter1d(np.minimum(1,activity*1.14),8)
    env=np.interp(np.arange(len(mix))/fs,f[:,0],envelope,right=0)
    noise=np.tile(edge(window(.215,.931),.006,.014),(27,1))[:len(mix)]
    mix+=noise*env[:,None]
    click(.17,-7);click(1.36,-9,.73)
    click(2.72,-2,.81);chirp(2.76,-.2,.72)
    chirp(4.72,-.31,.53,-.67)
    latch(14.82)
    place(16.562,window(.61,1.52,duck),1.67,1.27)
    mix*=level(4.38)
    save('proof')
def save(name):
    # Very gentle saturation of the loudest transients. FFmpeg measures the
    # encoded mix for delivery. All cues are sample-aligned on a 48 kHz grid.
    a1=filt(edge(mix,.003,.12),low=31)
    z=.946*np.tanh(a1*1.38)
    print(name,len(z)/fs,'s','peak',round(np.max(abs(z)),4),'RMS',round(10*np.log10(np.mean(z*z)),2))
    wavfile.write(audio/(name+'.wav'),fs,np.round(z*32766).astype('int16'))
def remix():
    global mix
    # The first switch starts at 4.28 on the film clock. Time transients to
    # individual physical events, including repeated returns to normal steering.
    track=window(9.04,29.44,music)
    cue=[(0,-2.6),(.32,-1.15),(1.95,-1.44),(2.2,-4.6),(3.2,-2.8),(4.26,-4.6),
         (6.0,-4.65),(7.1,-2.9),(8.3,-5.28),(10.8,-3.94),(12.5,-4.44),
         (13.5,-1.77),(15.3,-3.84),(16.44,-5.7),(16.62,-12.42),(17.18,-4.9),
         (17.6,-2.92),(18.62,-1.47),(19.12,-4.52),(19.5,-8.1),(20.34,-21)]
    mix=edge(track,.071,.4)*gain(cue,len(track))
    place(.0,window(.164,1.34),-1.75,1.1,-.24)
    chirp(.072,-1.6,1.23,.22)
    ramp(1.47,.82,-8.27,.35)
    place(1.933,window(6.442,7.64),-11.44,.69,high=175)
    f=np.array(data['forty']['frames'])
    times=np.where(np.diff(f[:,40])!=0)[0]
    assert len(times)==40
    power=f[:,11]
    points=[(j*.02,-32+22*min(1,p*1.31)) for j,p in enumerate(power) if j%5==0]
    points+=[(14.67,-17),(14.98,-48),(15.24,-70)]
    repeat_air(2.,15.25,points,.92,0.,6200)
    for j,i in enumerate(times):
        angle=int(f[i+1,40])
        t=f[i,0]+2
        click(t,-5.4 if j%10==0 else -8.65,rate=[1.22,1.33,.884,1.024][angle],pan=[-.13,.43,.15,-.47][angle])
        if j%10==0:chirp(t,-7.6,1.15+j*.007,-.27)
    ramp(6.006,.63,-10.35,-.67)
    ramp(7.902,.79,-11.3,.61)
    chirp(12.859,-2.8,1.23)
    place(13.962,window(.152,1.295),-5.65,.595,.21,low=94)
    latch(2+data['forty']['stats']['seconds'])
    place(18.98,window(.54,1.75,duck),2.97,1.04,.06,low=94)
    save('remix')
if __name__=='__main__':
    import sys
    if len(sys.argv)==1 or 'mix' in sys.argv:cinema()
    if len(sys.argv)==1 or 'proof' in sys.argv:proof()
    if len(sys.argv)==1 or 'remix' in sys.argv:remix()
