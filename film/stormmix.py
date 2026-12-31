"""Sample-accurate 48 kHz mix. The three sources are original Sound renders.
The complete master mix in film/final is sufficient for rebuilding the movie.
"""
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy import signal
ROOT=Path(__file__).resolve().parents[1]
TMP=ROOT/'.staging'
SR=48000
def source(path):
    sr,s=wavfile.read(path)
    if sr!=SR or s.shape[1]!=2:raise ValueError('Unexpected mix format')
    return s.astype(float)/32768
score=source(TMP/'original.wav')
fx=source(TMP/'audio'/'foley.wav')
bird=source(TMP/'audio'/'quack.wav')
N=lambda t:round(t*SR)
db=lambda d:10**(d/20)
keys=np.array([(0,-1),(1.72,-1),(2.16,-4),(4,-3),(4.2,-.8),(6.16,-.8),(6.55,-3),(9.1,-3),
               (9.35,-6),(9.78,-5),(10,-2),(11.7,-2),(12,-.7),(14,-.9),(14.4,-2.7),
               (18.25,-2.8),(18.9,-4),(19.37,-2),(20,-1),(22.67,-.5),(22.9,-6),(24,-12)])
mix=score*db(np.interp(np.arange(len(score))/SR,*keys.T))[:,None]
def lay(t,a,b,volume,rate=1.,pan=0.,low=40,high=16000,source=fx,fadein=.01,fadeout=.08):
    x=source[N(a):N(b)].copy()
    if rate<0:x=x[::-1];rate=-rate
    if rate!=1:x=signal.resample_poly(x,1000,round(rate*1000),axis=0)
    x=signal.sosfilt(signal.butter(2,[low,high],fs=SR,btype='bandpass',output='sos'),x,axis=0)
    ii=min(len(x)//2,N(fadein));ff=min(len(x)//2,N(fadeout))
    x[:ii]*=np.sin(np.linspace(0,np.pi/2,ii))[:,None]**2
    x[-ff:]*=np.cos(np.linspace(0,np.pi/2,ff))[:,None]**2
    x*=db(volume)*np.sqrt([1-pan,1+pan])
    t=N(t);n=min(len(x),len(mix)-t)
    mix[t:t+n]+=x[:n]
def click(t,g=0,rate=1,p=0):lay(t-.042/rate,1.064,1.42,g,rate,p,130,16000)
def air(t,d,g,pan=0):lay(t,2.42,5.94,g,3.52/d,pan,52,13000,fadein=.22,fadeout=.39)
lay(.02,.12,1.22,-6.7,1.08,-.24,95)
lay(1.79,1.60,2.76,-9,1.44,.15)
air(2.025,2.18,-12,.09)
click(4.12,-4.5,1.2);click(4.58,0,.94,.35)
lay(4.60,11.82,12.49,-6,.74,-.17)
lay(6.05,1.65,2.64,-7,1.5,-.13)
air(6.38,3.58,-11.7,-.2)
lay(8.79,3.9,5.65,-10,1.61,.17)
lay(9.03,6.43,7.44,-5,.91,-.12,28,1100)
click(10.018,-6,-1.2)
lay(11.75,.32,1.33,-8,1.29,-.23)
click(12.005,-4,1.53)
for i in range(4):click(12.375+i*.375,-10.8,.97+i*.15,.32-i*.15)
lay(13.431,11.85,12.44,-3,1.25,-.2)
lay(13.93,1.67,2.84,-10.5,1.23,.25)
air(14.2,4.23,-13,-.38);air(14.34,4.78,-14,.34)
lay(18.32,6.43,7.98,-7.5,1.05,-.53,42,2300)
# At 19.24 s the second arm reaches the tower plane.
hit=14.2+(3.36+.23)/4.13*5.8
lay(hit-.054,8.887,11.62,-1.8,.966,.21)
lay(hit-.045,8.896,9.57,-6.75,1.53,.47,450)
lay(hit-.069,6.47,7.94,-8.5,.73,.06,25,185)
click(hit+.31,-5,.81,.26)
lay(19.88,11.83,12.59,-5,.96,-.21)
click(22.87,-3,1.23,.28)
lay(23.075,.53,1.65,1.95,1.31,-.08,120,13500,bird)
mix=signal.sosfilt(signal.butter(2,29,fs=SR,btype='highpass',output='sos'),mix,axis=0)
mix[:120]*=np.linspace(0,1,120)[:,None];mix[-4100:]*=np.linspace(1,0,4100)[:,None]
final=.93*np.tanh(1.36*mix)
if len(final)!=24*SR or not np.isfinite(final).all():raise ValueError('Invalid mix')
wavfile.write(ROOT/'film'/'final'/'storm.wav',SR,np.rint(final*32767).astype('int16'))
print('Synchronized contact at',round(hit,3),'seconds. Peak',float(np.max(abs(final))))
