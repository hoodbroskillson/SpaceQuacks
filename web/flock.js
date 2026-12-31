// Compact trajectory stream, see sim/swarm.py. Every path in the projection
// comes from a complete replay of the first course.
export function unpack(buffer){
    const n=new Uint32Array(buffer,0,1)[0],heads=new Uint16Array(buffer,4,n*3);
    const rows=new Int16Array(buffer,4+6*n),index=new Int32Array(n);
    let off=0,duration=0;
    for(let i=0;i<n;i++){
        index[i]=off;off+=6*heads[3*i];
        duration=Math.max(duration,heads[3*i+1]/50)
    }
    return {n,heads,rows,index,duration}
}
export function flightCloud(x,swarm,t,w,h,opts={}){
    const {n,rows:r,index,heads}=swarm;
    let scale=Math.min(w/332,h/367)*(opts.mag||1),theta=opts.angle??(.34+t*.039),ax=Math.cos(theta),ay=Math.sin(theta);
    let z0=h*.88,ox=w*.48;
    let grid=opts.grid!==false;
    if(grid){
        x.fillStyle='#070c12';x.fillRect(0,0,w,h);
        x.lineWidth=1;x.strokeStyle='#17222d';
        x.beginPath();
        for(let i=-4;i<5;i++){
            let tx=ox+i*scale*45;
            x.moveTo(tx,0);x.lineTo(tx,h);
            let ty=z0-i*scale*45;
            x.moveTo(0,ty);x.lineTo(w,ty)
        }x.stroke();
        x.strokeStyle='#315059';x.beginPath();x.moveTo(0,z0);x.lineTo(w,z0);x.stroke();
        x.strokeStyle='#ffd569';x.beginPath();
        x.moveTo(ox-6,z0+5);x.lineTo(ox,z0);x.lineTo(ox+6,z0+5);x.stroke();
    }
    let ended=0;
    const span=opts.span??1.25;
    const tick=Math.floor(t*50),j=Math.floor(t*10),blend=t*10-j;
    const xy=(o,k)=>(r[o+k]*ax+r[o+k+1]*ay)*.01;
    const bins=[[],[],[]];
    for(let i=0;i<n;i++){
        let stop=heads[i*3+1],L=heads[i*3]-1,offset=index[i],end=tick>=stop;
        if(end)ended++;
        let id=end?(heads[i*3+2]===1?2:1):0;
        bins[id].push(i)
    }
    x.save();x.globalCompositeOperation='lighter';
    for(let b of [1,0,2]){
        x.strokeStyle=['rgba(85,186,255,.048)','rgba(244,56,26,.024)','rgba(61,248,202,.1)'][b];
        x.lineWidth=opts.stroke||.7;
        x.fillStyle=['rgba(255,213,114,.38)','rgba(250,76,35,.34)','rgba(68,255,185,.65)'][b];
        let count=0;
        x.beginPath();
        for(let i of bins[b]){
            let L=heads[i*3]-1,offset=index[i],to=Math.min(j,L),o=offset+6*to;
            let a=xy(o,0),z=r[o+2]*.02;
            if(to<L){a+=(xy(o,6)-a)*blend;z+=(r[o+8]*.02-z)*blend}
            let dx=ox+a*scale,dy=z0-z*scale;
            x.moveTo(dx,dy);x.fillRect(dx-1,dy-1,opts.dots||1.7,opts.dots||1.7);
            for(let k=to-1;k>=0&&k>=to-span*10;k-=3){
                let u=offset+6*k;
                x.lineTo(ox+xy(u,0)*scale,z0-r[u+2]*.02*scale)
            }
            if(++count%40===0){x.stroke();x.beginPath()}
        }
        x.stroke()
    }
    x.restore();return ended;
}
