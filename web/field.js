import {T,V,group,box,mat,cyl,lit,ring,ball,beam,mesh,glow,tile,pi,tau,rng} from './kit.js';
const zinc=mat(0x87929d,.7,.36),ink=mat(0x1e2633,.53,.45),roof=mat(0xc1c5bc,.32,.64),
   pipe=mat(0xc6c8c5,.69,.32),dry=mat(0x73716b,.08,.87),
   amber=mat(0xf69920,.54,.38),orange=lit(0xff9f43,4.1),led=lit(0xfff0c7,3.45);
export function slab(inner,hi){
    const rand=rng(inner?2366:8844);
    const size=hi?2048:1024;
    const map=tile(size,size,(c,w,h)=>{
        c.fillStyle=inner?'#4d545d':'#86837e';c.fillRect(0,0,w,h);
        let n=inner?16:32,unit=w/n;
        for(let y=0;y<n;y++)for(let x=0;x<n;x++){
            c.fillStyle='rgba(18,27,37,'+(rand()*.172)+')';
            c.fillRect(x*unit,y*unit,unit,unit);
            c.strokeStyle='rgba(21,26,28,.34)';c.lineWidth=1.3;c.strokeRect(x*unit,y*unit,unit,unit);
            c.strokeStyle='rgba(251,242,221,.2)';c.lineWidth=1.1;c.strokeRect(x*unit+1.4,y*unit+1.4,unit-2.8,unit-2.8);
            for(let j=0;j<13;j++){
                c.fillStyle='rgba(17,26,34,'+(.04*rand())+')';c.fillRect(x*unit,y*unit+rand()*unit,unit,1+rand()*unit*.17)
            }
        }
        for(let i=0;i<35000;i++){
            c.fillStyle=i%2?'rgba(255,233,178,.12)':'rgba(22,35,33,.12)';
            c.fillRect(rand()*w,rand()*h,.85+rand()*4,.77+rand()*3.1)
        }
        if(inner){
            let g=c.createRadialGradient(w/2,h/2,28,w/2,h/2,w*.39);
            g.addColorStop(0,'#0e0d08');g.addColorStop(.53,'#12100866');g.addColorStop(1,'#241e1600');
            c.fillStyle=g;c.fillRect(0,0,w,h);
            for(let i=0;i<150;i++){
                c.save();c.translate(w*.5,h*.5);c.rotate(rand()*tau);
                c.fillStyle='rgba(13,10,4,.09)';c.fillRect(0,-w*.008,w*(.13+rand()*.2),w*.024);c.restore();
            }
        }
    });
    return mat(0xffffff,.094,.84,{map});
}
export function utilities(g,hi){
    const rnd=rng(6354);
    // Cable trays and coolant lines stop at the central service ring.
    for(let j=0;j<3;j++){
        const y=57+14*j;
        box(g,dry,[-1,y,1],[97,10,.87]);
        box(g,ink,[-1,y-4.2,1.48],[93,.1,.2]);
        for(let k=0;k<7;k++){
            if(j===2&&(k===0||k===6))continue;
            let x=13*(k-3),h=2.8+1.6*rnd(),w=9+2*rnd();
            let shed=group(g,[x,y,1.49]);
            box(shed,k%4===0?zinc:roof,[0,0,h*.5],[w,5.1,h]);
            box(shed,ink,[0,0,h],[w+.1,5.23,.31]);
            box(shed,zinc,[0,0,h+.26],[w+.05,5.11,.29]);
            box(shed,ink,[2,-2.56,h*.32],[4.2,.08,h*.64]);
            box(shed,amber,[-3,-2.57,h*.32],[1.1,.08,h*.64]);
            box(shed,k%3?led:orange,[1,-2.58,h*.81],[2.65,.13,.19]);
            if(hi){
                for(let v=0;v<22;v++)box(shed,roof,[(v-10.5)*w/22,0,h+.42],[.083,5.07,.082]);
                for(let v=0;v<4;v++){
                    box(shed,zinc,[-4+v*.52,-2.601,h*.45],[.08,.072,h*.91]);
                    box(shed,roof,[2,-2.635,.34+v*.35],[4.2,.043,.06])
                }
            }
            for(let k=0;k<3;k++){
                let a=-3+1.46*k;
                box(shed,roof,[a,1,h+.66],[1.23,1.41,.53]);
                cyl(shed,ink,[a,1,h+.94],.48,.17,'z',12);
                cyl(shed,zinc,[a,1,h+1],.22,.21,'z',12);
            }
        }
        for(let k=0;k<=1;k++)cyl(g,k?pipe:ink,[-5,y+4+k*.87,2.4],.32,80,'x',8);
        for(let k=0;k<=10;k++)box(g,ink,[-45+8*k,y+4.32,1.48],[.41,2.7,1.4])
    }
    for(let k of [-1,1]){
        for(let j=0;j<4;j++){
            let x=k*(51+1.5*j);
            cyl(g,j%2?pipe:ink,[x,25,2.19],j===2?.42:.22,71,'y',10);
            cyl(g,j===2?amber:zinc,[x,-10.5,1.32],.41,1.75,'z',12);
        }
        for(let i=0;i<12;i++){
            let y=-7+i*6;
            box(g,ink,[53*k,y,1.2],[7,.54,1.5]);
            box(g,ink,[53*k,y,3.1],[6.5,.46,.26]);
            for(let s of [-1,1])box(g,zinc,[53*k+s*3.25,y,2.1],[.23,.4,1.99])
        }
    }
    for(let i=0;i<32;i++){
        const block=group(g);
        block.rotation.z=tau*i/32;
        box(block,zinc,[106,0,1.67],[1.21,18,1.87]);
        box(block,ink,[105.36,0,1.99],[.11,17.2,.54]);
        for(let k=-2;k<=2;k++)box(block,amber,[105.26,k*3.4,2],[.12,1.1,.5]);
        if(i%2===0){
            cyl(block,ink,[105,0,5],.18,8.73,'z',8);
            box(block,led,[104.5,0,9],[1.65,.83,.6]);
        }
    }
    // Reinforced service bays around the actual launch ring.
    for(let j=0;j<8;j++){
        let a=group(g);a.rotation.z=(j+.5)*pi/4;
        box(a,ink,[20.5,0,1.16],[6.5,10.6,.27]);
        box(a,zinc,[20.5,0,1.31],[5.9,10.3,.13]);
        for(let s of [-1,1]){
            box(a,amber,[20.5,s*5,1.39],[5.84,.17,.14]);
            for(let k=0;k<10;k++)box(a,ink,[20.5,s*(.2+k*.45),1.4],[5.69,.188,.073])
        }
        for(let k=0;k<4;k++){
            let y=(k-1.5)*.94;
            cyl(a,k%2?pipe:zinc,[12.25,y,1.9],.27,7.14,'x',10)
        }
        box(a,ink,[11.5,0,2.1],[1.2,5.08,1.74]);
        box(a,led,[12.17,0,2.4],[.23,3.46,.11])
    }
}
