// Procedural vehicle audio, driven by the same throttle and joint telemetry.
let a,master,noises=[],servo,sg,bass,bg,rumble,vent,active=false,arrived=0,last;
function level(node,x,rate=.04){node.gain.setTargetAtTime(x,a.currentTime,rate)}
function filtered(type,frequency,gain=0){
    let f=a.createBiquadFilter();f.type=type;f.frequency.value=frequency;f.Q.value=.59;
    let g=a.createGain();g.gain.value=gain;g.connect(master);f.connect(g);return [f,g]
}
function noise(hz,filter){
    let src=a.createBufferSource();src.buffer=a.createBuffer(1,a.sampleRate*3,a.sampleRate);
    let data=src.buffer.getChannelData(0);
    for(let i=0;i<data.length;i++)data[i]=Math.random()*2-1;
    let [f,g]=filtered(filter,hz);src.loop=true;src.connect(f);src.start();return g
}
function osc(shape,hz){
    let o=a.createOscillator(),g=a.createGain();g.gain.value=0;o.type=shape;o.frequency.value=hz;
    o.connect(g);g.connect(master);o.start();return [o,g]
}
function ping(hz,duration,vol,delay=0,end=hz){
    let o=a.createOscillator(),g=a.createGain(),t=a.currentTime+delay;
    o.frequency.setValueAtTime(hz,t);o.frequency.exponentialRampToValueAtTime(end,t+duration);
    g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(vol,t+.006);g.gain.exponentialRampToValueAtTime(.00001,t+duration);
    o.connect(g);g.connect(master);o.start(t);o.stop(t+duration)
}
export function toggleAudio(){
    if(!a){
        a=new AudioContext();master=a.createGain();master.gain.value=.64;
        const limiter=a.createDynamicsCompressor();master.connect(limiter);limiter.connect(a.destination);
        rumble=noise(167,'lowpass');vent=noise(1860,'bandpass');[servo,sg]=osc('triangle',700);[bass,bg]=osc('sine',50)
    }
    active=!active;
    if(active){a.resume();level(master,.68);ping(730,.088,.057)}
    else level(master,0);
    return active
}
export function sounds(f,running,tail=0){
    if(!a||!active)return;
    let p=running?f[11]*Math.max(0,1-tail*3):0;
    level(rumble,p*2.1+(running?.10:0));level(vent,p*.089+(running?.008:0));
    level(bg,.078*p);bass.frequency.setTargetAtTime(39+20*p+2*Math.cos(f[0]*7),a.currentTime,.037);
    let motion=running&&last?Math.min(1,13*Math.hypot(last[29]-f[29],last[30]-f[30],last[14]-f[14])):0;
    servo.frequency.setTargetAtTime(470+970*motion,a.currentTime,.046);level(sg,.017*motion);
    if(running&&last&&!last[21]&&f[21]){ping(390,.2,.127);ping(390,.2,.118,.14)}
    if(running&&last&&last[20]!=f[20])ping(1310,.19,.072,.08);
    if(running&&f[22]&&!arrived){
        ping(132,.61,.46,0,29);
        if(f[22]===1){ping(1220,.41,.082,.2,924);ping(798,.45,.066,.41,1206)}
        else{level(rumble,4.6,.001);ping(80,.98,.32,.02,24)}
    }
    arrived=f[22];last=f
}
