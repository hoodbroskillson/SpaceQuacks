import {T,V,group,mesh,box,ring,cyl,ball,beam,hose,mat,lit,label,tile,face,bake,glow,pi,tau,clamp,mix,smooth,rng} from './kit.js';
import {slab,utilities} from './field.js';
const iron=mat(0x35404b,.76,.42),rail=mat(0x888f90,.85,.37),titanium=mat(0x949ba1,.72,.26),
      tar=mat(0x121721,.31,.57),graphite=mat(0x171d27,.66,.41),burnt=mat(0x3b3533,.85,.4),
      nickel=mat(0xd6d5cf,.87,.28),ceramic=mat(0xbcc1be,.4,.52),pump=mat(0xcd7830,.64,.37),
      pale=mat(0xb2ada0,.16,.79),deck=mat(0x525963,.61,.50),safety=mat(0xff990b,.47,.45),
      work=lit(0xffdcc1,3.5),cold=lit(0xb0e5ff,2.3),red=lit(0xff3106,3.1);
const random=rng(90118);
function annulus(p,g,m,r1,r2,n=48){
    let o=mesh(g,new T.RingGeometry(r1,r2,n),m,p);
    o.material.side=T.DoubleSide;return o
}
function sheet(){
    let grain=tile(1536,3072,(ctx,w,h)=>{
        let grad=ctx.createLinearGradient(0,0,0,h);
        for(let [t,c] of [[0,'#c0bfbb'],[.095,'#999c9e'],[.12,'#e8edeb'],[.82,'#a6a6a5'],[.93,'#554d4b'],[1,'#312c2a']])grad.addColorStop(t,c);
        ctx.fillStyle=grad;ctx.fillRect(0,0,w,h);
        for(let i=0;i<32;i++){
            let top=h*i/32;
            ctx.fillStyle='rgba(10,10,20,'+(random()*.2)+')';ctx.fillRect(0,top,w,h/32);
            ctx.fillStyle='#263242';ctx.fillRect(0,top,w,2);
            ctx.fillStyle='#eeeeea';ctx.fillRect(0,top+2,w,1);
            for(let j=0;j<11;j++){
                let x=(Math.round(random()*w)+j*42)%w;
                ctx.fillStyle='rgba(30,30,33,.13)';ctx.fillRect(x,top,2,h/32)
            }
        }
        for(let i=0;i<25000;i++){
            ctx.fillStyle=random()>.52?'rgba(231,239,254,.102)':'rgba(23,29,32,.092)';
            ctx.fillRect(random()*w,random()*h,13+random()*324,.4+random()*.8)
        }
        for(let i=0;i<3200;i++){
            ctx.fillStyle='rgba(14,17,18,.064)';ctx.fillRect(random()*w,h,3+random()*5,-(random()**3)*720)
        }
        for(let i=0;i<=3;i++){
            ctx.save();ctx.translate(74+w/3*i,524);
            ctx.fillStyle='#222731';ctx.fillRect(-54,-5,108,100);
            ctx.fillStyle='#e6e5d9';ctx.textAlign='center';ctx.font='900 67px Barlow';ctx.fillText('01',0,68);
            ctx.fillStyle='#1a1e24';ctx.fillRect(-54,97,108,9);
            ctx.beginPath();ctx.moveTo(-93,291);ctx.lineTo(4,164);ctx.lineTo(70,264);ctx.lineTo(3,227);ctx.fill();
            ctx.strokeStyle='#20222b';ctx.lineWidth=8;ctx.beginPath();ctx.ellipse(1,249,123,25,-.47,0,tau);ctx.stroke();
            ctx.fillStyle='#20252b';ctx.font='900 32px Barlow';ctx.fillText('QUACK',0,344);
            ctx.restore()
        }
    });
    grain.wrapS=T.RepeatWrapping;
    const m=mat(0xe0edf4,.85,.23,{map:grain});
    m.onBeforeCompile=s=>{
        s.fragmentShader=s.fragmentShader.replace('#include <roughnessmap_fragment>',
            '#include <roughnessmap_fragment>\nroughnessFactor+=.039*sin(vMapUv.y*654.2)+.025*sin(vMapUv.y*1392.)+.012*cos(vMapUv.x*400.);')
        s.fragmentShader=s.fragmentShader.replace('#include <opaque_fragment>', `
            float a=vMapUv.x*6.2831853;
            float front=vMapUv.y;
            float r=sin(a+.17+.012*sin(front*199.));
            float refl=.47+.76*pow(abs(r),3.)+.59*exp(-44.*pow(abs(r-.5),2.));
            float keylight=exp(-220.*pow(abs(r-.77),2.))+.4*exp(-120.*pow(abs(r+.47),2.));
            outgoingLight*=refl*vec3(.88,.97,1.1);
            outgoingLight+=vec3(1.,.72,.4)*keylight*min(1.,diffuseColor.r*1.7)*1.15;
            #include <opaque_fragment>`)
    };
    return m;
}
function fin(parent,theta){
    let g=group(parent,[0,0,31.19]);g.rotation.z=theta;
    box(g,tar,[4.55,0,0],[1.3,1.38,2.93],.12);
    cyl(g,steelOrDark(),[5.2,0,0],.49,2.35,'x',18);
    box(g,iron,[5.22,0,0],[.68,2.3,1.26]);
    let grid=group(g,[7.55,0,0]);grid.rotation.x=.10;
    for(let s of [-1,1]){
        box(grid,graphite,[s*2.22,0,0],[.19,5.68,1.02]);
        box(grid,graphite,[0,s*2.77,0],[4.48,.16,1.02]);
        box(grid,iron,[0,s*2.76,.53],[4.48,.18,.055]);
        box(grid,iron,[s*2.24,0,.52],[.15,5.68,.055]);
    }
    // Diamond grid cells, clipped against the outer rails.
    for(let sign of [-1,1])for(let i=-8;i<=8;i++){
        let k=i*.56,mn=Math.max(-2.22,-2.76-k),mx=Math.min(2.22,2.76-k);
        if(mn<mx)beam(grid,iron,[mn,sign*(mn+k),0],[mx,sign*(mx+k),0],[.087,.88]);
    }
}
function steelOrDark(){return iron}
function boosterMesh(g){
    cyl(g,sheet(),[0,0,-1.8],4.5,61.6,'z',128);
    ball(g,titanium,[0,0,28.3],[4.48,4.48,2.55],64);
    for(let i=0;i<33;i++){
        let z=-32.6+i*61.6/32;
        ring(g,i<6?burnt:titanium,[0,0,z],4.502,.023,'z',96)
    }
    for(let k=0;k<4;k++){
        let racetrack=group(g);
        racetrack.rotation.z=(k+.5)*pi/2;
        box(racetrack,iron,[4.48,0,-2],[.19,.99,56]);
        box(racetrack,rail,[4.59,0,-1],[.18,.72,53]);
        for(let i=-25;i<=25;i+=2.5)box(racetrack,iron,[4.705,0,i],[.071,.75,.21]);
        for(let j of [-1,1])cyl(racetrack,nickel,[4.49,j*.53,0],.076,54,'z',10);
        for(let i=0;i<6;i++)box(racetrack,graphite,[4.51,1.08,-29+2*i],[.25,1.32,.95]);
        fin(g,k*pi/2+pi/4)
    }
    for(let s of [-1,1]){
        box(g,iron,[0,s*4.49,28.9],[1.56,.7,2.6]);
        cyl(g,nickel,[0,s*5.48,29],.4,2.39,'y',48);
        cyl(g,graphite,[0,s*6.64,29],.55,.25,'y',48);
        ring(g,titanium,[0,s*6.77,29],.506,.036,'y');
        ring(g,safety,[0,s*6.795,29],.43,.037,'y');
        cyl(g,rail,[0,s*6.787,29],.33,.087,'y',48);
        cyl(g,iron,[0,s*6.858,29],.219,.069,'y',8);
        cyl(g,graphite,[0,s*6.891,29],.112,.025,'y',6);
        for(let i=0;i<8;i++){
            let a=i*pi/4;
            cyl(g,nickel,[.283*Math.sin(a),s*6.858,29+.283*Math.cos(a)],.034,.064,'y',6)
        }
        for(let z of [28.5,29.8])for(let k of [-1,1])
            cyl(g,rail,[k*.61,s*4.877,z],.077,.077,'y',6);
        if(s===1)for(let i=0;i<14;i++)cyl(g,graphite,[4.51*Math.cos(i*tau/14),4.51*Math.sin(i*tau/14),26.9],.036,.73,'z',8);
        for(let x of [-.45,.45])beam(g,rail,[x,s*4.5,30.4],[x,s*5.94,29],.21)
    }
    for(let z of [28.9,29.3,33.25,33.6]){
        ring(g,titanium,[0,0,z],4.47,.16,'z',96)
    }
    cyl(g,rail,[0,0,33.84],4.5,.54,'z',96,4.5,true);
    cyl(g,graphite,[0,0,29.75],4.5,.52,'z',96,4.5,true);
    for(let i=0;i<24;i++){
        let o=group(g);o.rotation.z=tau*i/24;
        box(o,iron,[4.4,0,31.54],[.29,.25,3.22]);
        beam(o,titanium,[4.45,-.055,30.1],[4.39,1.09,33.25],.105);
        box(o,tar,[4.53,0,27.9],[.15,.49,1.1]);
    }
    for(let i=0;i<48;i++){
        let o=group(g);o.rotation.z=tau*i/48;
        let h=9+random();
        cyl(o,burnt,[4.515,0,-32.58+h*.5],.077,h,'z',8);
        if(i%3==0){
            box(o,graphite,[4.54,0,-30],[.22,.38,5]);
            box(o,iron,[4.66,0,-30],[.09,.34,4.1])
        }
    }
    for(let z of [-32.54,-32,-29,-27.3,-25])ring(g,burnt,[0,0,z],4.55,.077,'z',80);
    cyl(g,tar,[0,0,-32.33],4.49,.28,'z',72);
    for(let [cnt,r] of [[20,3.74],[10,2.31],[3,.87]]){
        for(let i=0;i<cnt;i++){
            let t=i*tau/cnt,x=r*Math.cos(t),y=r*Math.sin(t);
            let b=group(g,[x,y,-32.52]);
            cyl(b,rail,[0,0,-.45],.39,.97,'z',18);
            cyl(b,burnt,[0,0,-1.28],cnt==3?.736:.58,1.03,'z',28,.275,true);
            cyl(b,tar,[0,0,-1.29],cnt==3?.714:.56,1.02,'z',28,.25,true).material.side=T.DoubleSide;
            cyl(b,graphite,[0,0,-.85],.31,.14,'z',24);
            ring(b,iron,[0,0,-1.79],cnt==3?.73:.59,.038,'z',28);
            for(let j=0;j<3;j++)ring(b,pump,[0,0,-.53+.17*j],.4,.038,'z',14)
        }
    }
    bake(g);
}
export function makeBooster(scene){
    const hull=group(scene);
    boosterMesh(hull);
    return hull
}
function walk(g,x1,x2,y,z,s=1){
    beam(g,rail,[x1,y,z+1],[x2,y,z+1],.085);
    beam(g,iron,[x1,y,z+.52],[x2,y,z+.52],.06);
    for(let i=x1;i<=x2;i+=1.5)box(g,rail,[i,y,z+.5],[.074,.074,1]);
}
function flood(g,p,tint=cold,s=.5){
    let [x,y,z]=p;
    box(g,iron,[x,y,z],[.64*s,1.54*s,.97*s]);
    box(g,tint,[x+.34*s,y,z],[.1*s,1.38*s,.8*s]);
    glow(g,[x+.56*s,y-.14*s,z],tint==cold?0xabcfff:0xff9d44,6.7*s,.65)
}
export const TOWER=-27,COM=83,PINS=112;
function catcher(scene,s){
    let g=group(scene,[TOWER+5,s*6.06,PINS-.4]);
    let top=group(g);
    // Twin steel tongs. z=0 is the upper edge of the bearing rail.
    box(top,iron,[15,0,-.65],[37,2.15,.75]);
    box(top,graphite,[15,0,-.18],[37,.94,.36]);
    box(top,rail,[15,0,-.065],[37,.58,.13]);
    box(top,iron,[9.8,0,-3],[26,2.47,.66]);
    box(top,graphite,[.4,0,-2],[7,3.5,7.8]);
    cyl(top,titanium,[0,0,-1.8],1.51,9,'z');
    for(let k of [-1,1]){
        beam(top,iron,[22,k*1.02,-3],[33.35,k*.93,-.71],.43);
        for(let i=0;i<9;i++){
            beam(top,rail,[-2+i*2.74,k,-2.93],[-.59+i*2.74,k,-.81],.29);
            beam(top,iron,[-.59+i*2.74,k,-.81],[.74+i*2.74,k,-2.93],.25);
        }
        beam(top,iron,[1.5,k,-1.4],[1.5,k,10],.8);
        beam(top,iron,[1.5,k,10],[8.2,k,-1.13],.58);
        beam(top,iron,[1.5,k,10],[-3.8,k,-.94],.54);
        beam(top,graphite,[1.5,k,10],[16.2,k,-.55],.118,true);
        beam(top,graphite,[1.5,k,10],[12.8,k,-.64],.118,true);
        beam(top,titanium,[1.6,k,9.65],[8.7,k,6.9],.215,true)
    }
    for(let sgn of [-1,1]){
        box(top,titanium,[21,sgn*.29,-.093],[11,.05,.15]);
        for(let k=0;k<34;k++){
            let a=14.6+k*.42;
            cyl(top,titanium,[a,sgn*.49,-.22],.052,.069,'y',6);
            cyl(top,graphite,[a,sgn*1.089,-.949],.043,.062,'y',6)
        }
        for(let j of [17.7,26.5]){
            box(top,graphite,[j,sgn*1.12,-.63],[1.46,.28,.75],.07);
            box(top,work,[j,sgn*1.272,-.61],[1.25,.028,.09]);
            for(let k=0;k<6;k++)box(top,rail,[j-.5+k*.2,sgn*1.271,-.74],[.053,.031,.12]);
        }
    }
    for(let j=0;j<13;j++)box(top,j%2?tar:safety,[19+j*.58,s*1.088,-.61],[.59,.08,.48]);
    for(let j=0;j<3;j++)flood(top,[9+11*j,s*1.24,-1.3],work,.52);
    box(top,safety,[33.45,0,-.57],[.44,2.2,1.05]);
    box(top,red,[33.76,0,-.52],[.2,1.9,.61]);glow(top,[34,0,-.42],0xff3012,4.3,.8);
    bake(top);
    return g;
}
function truss(st){
    let width=5.52;
    for(let k of [-1,1])for(let s of [-1,1]){
        box(st,iron,[k*width,s*width,75],[1.31,1.31,149.7]);
        for(let i=0;i<12;i++)box(st,graphite,[k*width,s*width,4+12*i],[1.49,1.49,.63]);
        cyl(st,titanium,[k*(width+.31),s*(width+.77),77],.136,144,'z',10);
    }
    for(let k=0;k<4;k++){
        let side=group(st);side.rotation.z=k*pi/2;
        for(let i=0;i<12;i++){
            let z=3+12*i;
            box(side,iron,[width,0,z],[.74,11.1,.78]);
            for(let s of [-1,1]){
                beam(side,k==0?rail:iron,[width+s*.13,s*5.5,z],[width+s*.13,-s*5.5,z+12],.49);
                beam(side,rail,[width,s*5.5,z+6],[width,s*2.73,z+9],.18);
            }
            if(k==3 || k==0){
                box(side,tar,[width,0,z+6],[.64,1.16,1.16]);
                for(let v of [-1,1])box(side,rail,[width+.8,4.1*v,z+6],[.22,.24,12.4]);
            }
        }
    }
    for(let i=0;i<13;i++){
        let z=3+12*i;
        box(st,deck,[0,0,z],[11,11,.23]);
        for(let s of [-1,1]){walk(st,-5.9,5.9,5.3*s,z);if(i%3==1)flood(st,[6.3,5.8*s,z+1],cold,.34)}
        for(let j=0;j<2;j++)beam(st,rail,[-3,j?-4:4,z+6*j],[-3,j?4:-4,z+6+6*j],[1.4,.35]);
    }
    for(let i=0;i<12;i++){
        let x=-3.82+i*.7;
        cyl(st,[rail,iron,graphite,titanium][i%4],[x,-5.12,73],i%3?.16:.31,143,'z',10)
    }
    box(st,iron,[0,0,149.5],[14,14,4]);box(st,deck,[0,0,152],[15,15,1.4]);
    for(let k of [-1,1]){
        walk(st,-7,7,k*7,152.7);box(st,tar,[2,k*4,153.9],[6,3.8,2.8]);
        flood(st,[7.13,6.69*k,150.5],cold,1.2);
        for(let j=0;j<2;j++){
            let x=(j-.5)*12,y=k*6;
            cyl(st,iron,[x,y,157],.136,11);
            cyl(st,red,[x,y,162.7],.24,.38);
            glow(st,[x,y,162.7],0xff290e,6,.97)
        }
        box(st,iron,[0,k*6.84,103],[15,1.9,27]);
        for(let j=0;j<3;j++){
            box(st,deck,[-5+j*2.6,k*7.9,104],[1.75,.3,23]);
            cyl(st,rail,[-4.9+j*2.6,k*8.19,103],.17,25,'z',12);
        }
        for(let j=0;j<4;j++){
            let z=89+j*8.9;
            box(st,rail,[-1,k*8.61,z],[16,1.62,.28]);
            walk(st,-8.6,6.8,k*9.4,z);
            for(let i=0;i<3;i++)box(st,work,[5.9-i*6.3,k*9.43,z-.41],[1.3,.12,.16])
        }
        box(st,deck,[5,k*7.33,101],[6,1.4,24]);
        for(let i=0;i<6;i++){
            box(st,graphite,[-1,k*7.98,93+i*4.2],[14,1.17,.77]);
            cyl(st,rail,[4,k*8.78,93+i*4.2],1,.62,'y');
            cyl(st,tar,[4,k*9.13,93+i*4.2],.71,.22,'y',12);
            cyl(st,rail,[4,k*9.28,93+i*4.2],.40,.22,'y',6);
            box(st,safety,[6.79,k*7.66,94+i*4.2],[1.04,1.25,1.74]);
        }
        for(let i=0;i<5;i++)cyl(st,graphite,[-1+i*1.1,k*6.18,129],.076,44,'z',8);
        for(let i=0;i<4;i++)cyl(st,graphite,[-1+i*1.1,k*6.18,44],.076,89,'z',8);
    }
    box(st,tar,[-1,-9.45,103.1],[8,.26,5]);
    label(st,'01',[-1,-9.626,103.1],6.6,5,'#f8f6ea','#10202c',[0,-1,0]);
    for(let k of [-1,1]){
        box(st,iron,[k*6.5,0,1],[5.9,17,2]);
        cyl(st,titanium,[k*5,-1,159],.24,17);
        for(let j of [-1,1])beam(st,iron,[k*5,-1,164],[k*5,j*5,153],.09,true)
    }
    bake(st)
}
export function tower(scene){
    let st=group(scene,[TOWER,0,0]);truss(st);
    let arms=[catcher(scene,-1),catcher(scene,1)];
    return (h,done,tail,rig=null,opening=null)=>{
        let open=opening??smooth(2.8,36,h),give=done?.55*(1-Math.exp(-6*tail)*Math.cos(tail*9)):0;
        for(let j=0;j<2;j++){
            arms[j].rotation.z=(j?1:-1)*(.35*open);
            arms[j].position.z=PINS-.4+(rig?rig[8+j]:-give)
        }
        return give
    }
}

export function pad(scene,hi=false){
    let g=group(scene);
    cyl(g,slab(false,hi),[0,0,.23],114,.58,'z',96);
    cyl(g,slab(true,hi),[0,0,.72],55,.62,'z',96);
    for(let r of [16,40,54,98,100])ring(g,pale,[0,0,r<55?1.04:.54],r,.116,'z',96);
    for(let k=0;k<24;k++){
        let b=group(g);b.rotation.z=tau*k/24;box(b,safety,[42,0,1.08],[2.7,.37,.13])
    }
    for(let j=0;j<8;j++){
        let legs=group(g);legs.rotation.z=j*pi/4;
        beam(legs,deck,[11,0,1],[7.6,0,13],2.39);
        beam(legs,tar,[11,1,1],[7.6,1,13],.56);
        box(legs,iron,[7,0,14.2],[5.5,4.6,2]);
        box(legs,rail,[8.67,0,16.9],[2.3,3,1.7]);
        box(legs,iron,[8.67,0,17.8],[2.6,3.6,.5]);
        for(let y of [-1,1])beam(legs,titanium,[8.8,y*1.54,14],[8.75,y*1.54,18],.2,true)
    }
    for(let z of [12.63,14,15.6,16.2])ring(g,iron,[0,0,z],9.5,.55,'z',64);
    annulus([0,0,16.4],g,deck,5.7,9.5,64);cyl(g,iron,[0,0,14.7],9.62,3,'z',64,9.62,true);
    for(let j=0;j<14;j++){
        let x=-74-33*(j%4),y=-29+32*(j>>2),r=j%3==0?12:9,h=18+random()*27;
        cyl(g,pale,[x,y,.64],r+2,1.7,'z',40);
        cyl(g,ceramic,[x,y,h*.5],r,h,'z',40);
        ball(g,ceramic,[x,y,h],[r,r,r*.42],32);
        for(let i=1;i<=12;i++)ring(g,rail,[x,y,i*h/12],r,.084,'z',36);
        for(let i=0;i<18;i++){
            let a=i*pi/9;
            let px=x+(r+.12)*Math.cos(a),py=y+(r+.12)*Math.sin(a);
            cyl(g,titanium,[px,py,h*.5],i%3?.075:.23,h,'z',6);
            cyl(g,rail,[px,py,h+.55],.08,1.4,'z',6);
        }
        ring(g,rail,[x,y,h+1.2],r+.12,.1,'z',36);
        ring(g,deck,[x,y,h-.65],r+.25,.37,'z',36);
        for(let q=0;q<2;q++)cyl(g,deck,[x+r*.71,y-r*.8+q*.93,h*.47],.18,h*.94,'z',10);
        for(let q=0;q<24;q++)box(g,rail,[x+r*.71,y-r*.8+.46,q*h/26],[.16,1.3,.13]);
        for(let i=0;i<2;i++)cyl(g,titanium,[x+r,y+i,1+h*.5],.29,h+1,'z',10);
        cyl(g,rail,[x,y,h+.42*r],1.7,1.6);
        if(j%3==0)glow(g,[x,y,h+.42*r+1],0xff3300,7,.84)
    }
    for(let j=0;j<40;j++){
        const x=-100-400*random(),y=160*random()-140;
        const h=6+random()**2*45,w=10+random()*21;
        box(g,j%4==0?ceramic:deck,[x,y,h*.5],[w,w,h]);
        box(g,j%5?rail:iron,[x,y,h],[w+1,w+1,1.9]);
        box(g,work,[x+.506*w,y,h-2.2],[1,.65*w,.38]);
        box(g,tar,[x+.505*w,y,h*.36],[1,w*.67,h*.65])
    }
    for(let k=0;k<4;k++){
        box(g,deck,[-311,-55-k*18,.29],[756,13,1]);
        box(g,pale,[-311,-49-k*18,.94],[756,.32,.21]);
        for(let i=0;i<34;i++){
            let x=57-i*21;box(g,pale,[x,-55-k*18,.94],[8,.24,.21]);
            if(k==0){cyl(g,iron,[x,-49,6],.14,12,'z',6);box(g,work,[x,-49,12],[1.3,1.3,.4])}
        }
    }
    for(let i=0;i<7;i++){
        let p=[-60-i*1.3,45,4+i*.7];
        hose(g,i%3?rail:ceramic,[p,[-46,45,p[2]],[-40,38,p[2]],[-31,16,p[2]],[-23,16,p[2]],[-8,7,p[2]]],.36)
    }
    utilities(g,hi);
    for(let j=0;j<6;j++){
        let a=group(g);a.rotation.z=tau*(j+.5)/6;
        cyl(a,iron,[47,0,8],.27,16);
        box(a,tar,[47,0,16],[3.6,2,1]);box(a,work,[46.7,0,16.6],[3.4,1.85,.86]);
        glow(a,[46.7,0,17.1],0xffab54,9,.97)
    }
    bake(g)
}
