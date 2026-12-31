import {T,V,group,mesh,box,ring,cyl,ball,beam,hose,mat,lit,label,tile,face,bake,glow,pi,tau,clamp,mix,smooth,rng} from './kit.js';
import {fragments} from './particles.js';
let cloudMap=null;
function smoke(){
    if(cloudMap)return cloudMap;
    const rand=rng(3009);
    const w=256;
    const vals=new Float32Array(w*w);
    for(let i=0;i<w*w;i++)vals[i]=rand();
    function fbm(x,y){
        let s=0;
        for(let i=0;i<7;i++){
            let u=x*(4<<i),v=y*(4<<i),ix=Math.floor(u),iy=Math.floor(v);
            let fu=smooth(0,1,u-ix),fv=smooth(0,1,v-iy);
            let p=(a,b)=>vals[(a&255)+(b&255)*w];
            s+=mix(mix(p(ix,iy),p(ix+1,iy),fu),mix(p(ix,iy+1),p(ix+1,iy+1),fu),fv)*(.47*.56**i)
        }
        return s
    }
    let tex=tile(w,w,(ctx,w,h)=>{
        let a=ctx.createImageData(w,w);
        for(let y=0;y<h;y++)for(let x=0;x<w;x++){
            let u=(x+.5)/w,v=(y+.5)/h,f=fbm(u,v);
            let d=Math.hypot(2*u-1,2*v-1);
            let den=clamp(1-d+(f-.54)*.87)*smooth(.998,.78,d);
            let l=clamp(.64+(f-.5)*.38+(.5-v)*.58+(.5-u)*.23+.43*(1-den)**6);
            let j=(x+y*w)*4;
            a.data.set([255*l,254*l,255*Math.min(1,l+.03),255*den**1.46],j)
        }
        ctx.putImageData(a,0,0)
    });
    return cloudMap=tex
}
// A camera-facing plume volume along each nozzle. Cylinder radius, compression
// cells and turbulent envelope all follow recorded thrust, even during failure.
function fire(nozzle,i){
    const m=new T.ShaderMaterial({
        side:T.DoubleSide,transparent:true,depthWrite:false,blending:T.AdditiveBlending,
        uniforms:{clock:{value:i},p:{value:1},offset:{value:i*1.91}},
        vertexShader:`varying vec2 v;void main(){v=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
        fragmentShader:`
        varying vec2 v;uniform float clock;uniform float p;uniform float offset;
        float hash(vec2 p){vec3 p3=fract(vec3(p.xyx)*.1031);p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);}
        float noise(vec2 p){vec2 a=floor(p),b=fract(p);b=b*b*(3.-2.*b);
            return mix(mix(hash(a),hash(a+vec2(1,0)),b.x),mix(hash(a+vec2(0,1)),hash(a+1.),b.x),b.y);}
        void main(){
            float y=1.-v.y;
            float xx=v.x*2.-1.;
            float waves=clock*9.21+offset;
            vec2 uv=vec2(xx*6.,y*16.-waves);
            float turb=.56*noise(uv)+.28*noise(uv*2.3)+.16*noise(uv*6.5)-.5;
            float ph=sin(53.*sqrt(y+.015)+noise(vec2(y*6.,clock*7.))*.75);
            float width=.167+.46*y+.035*ph+turb*.38*y;
            float radial=abs(xx+turb*.34*y)/max(.05,width);
            float edge=exp(-1.42*pow(radial,2.8));
            float envelope=pow(max(.0,1.-y),1.5);
            float diamonds=pow(max(0.,ph),3.)*exp(-radial*radial*4.);
            vec3 core=mix(vec3(.45,.44,1.),vec3(1.,.18,.032),smoothstep(.02,.39,y));
            core+=vec3(.75,.25,.15)*(turb+1.1);
            core+=vec3(1.,.44,.08)*smoothstep(.2,.43,y);
            core+=vec3(.95,.94,1.)*(diamonds+smoothstep(.38,.0,y))*.76;
            vec3 col=core*edge*envelope*(.83+1.22*turb)*(.75+.67*p);
            col+=vec3(.20,.034,.003)*exp(-.89*radial)*envelope;
            gl_FragColor=vec4(col,max(0.,min(1.,p*18.)));
        }`});
    const geo=new T.PlaneGeometry(1,1).translate(0,-.5,0);
    const o=mesh(nozzle,geo,m);o.renderOrder=7;
    return o
}
export function exhaust(scene,hull,quality){
    const debris=fragments(scene,quality);
    let jet=group(hull,[0,0,-34.28]);
    let flames=[];
    const boom=glow(jet,[0,0,-3],0xff762d,22,.94);
    const corona=glow(jet,[0,0,-1],0xffede1,9,1);
    const orb=new T.PointLight(0xff6a24,800,63,2);orb.position.z=-3;jet.add(orb);
    for(let i=0;i<3;i++){
        let b=group(jet,[.87*Math.cos(tau*i/3),.87*Math.sin(tau*i/3),0]);
        let nozzle=cyl(b,lit(0xffffff,5),[0,0,0],.72,.23,'z',24);
        let plume=fire(b,i);flames.push([plume,nozzle]);
    }
    let r=rng(497), map=smoke(),particles=[];
    let shower=group(scene);
    function puff(type,i,n){
        const sprite=new T.Sprite(new T.SpriteMaterial({map,depthWrite:false,transparent:true,fog:true}));
        shower.add(sprite);
        sprite.renderOrder=type==2?2:1;
        particles.push({o:sprite,type,phase:i/n,az:r()*tau,fade:r(),speed:r(),spin:(r()-.5)*2,du:r()-.5})
    }
    for(let [type,n] of [[0,quality?145:73],[1,quality?148:72],[2,quality?60:36],[3,quality?90:48],[4,quality?194:80],[5,quality?98:44]])for(let i=0;i<n;i++)puff(type,i,n);
    const under=glow(scene,[0,0,25],0xff7828,72,.6),burst=glow(scene,[0,0,0],0xff5828,100,0),flash=glow(scene,[0,0,0],0xffedaf,90,0);
    const one=V(1,0,0),down=V(0,-1,0),to=V(),dv=V(),fwd=V();
    return (f,time,cam,tail,success,broken)=>{
        const a=time,p=f[11]*clamp(1-tail*(success?2.35:4.6)),pos=hull.position;
        jet.rotation.set(-f[16]*.047,f[15]*.047,0);
        jet.visible=p>.003;orb.intensity=1300*p;
        jet.updateWorldMatrix(true,true);
        const base=jet.getWorldPosition(V());
        let axis=V(0,0,-1).transformDirection(jet.matrixWorld);
        let len=(6+p*42)*(1+.046*Math.sin(81*a)+.023*Math.sin(a*145));
        to.subVectors(cam.position,base).normalize();
        dv.crossVectors(to,axis).normalize();fwd.crossVectors(axis,dv).normalize();
        let inv=jet.getWorldQuaternion(new T.Quaternion()).invert();
        let q=new T.Quaternion().setFromRotationMatrix(new T.Matrix4().makeBasis(dv,axis.clone().negate(),fwd)).premultiply(inv);
        flames.forEach(([o,disc],i)=>{
            o.quaternion.copy(q);o.scale.set(8.7, len*(1+i*.023),1);
            o.material.uniforms.clock.value=a;o.material.uniforms.p.value=p;disc.visible=p>.04
        });
        boom.material.opacity=smooth(0,.46,p)*(.88+.11*Math.sin(81*a));
        corona.material.opacity=clamp(p*2.5);
        const low=smooth(102,45,base.z),ringtime=clamp(1-tail*.57);
        under.material.opacity=low*clamp(p)*.66;under.position.set(base.x,base.y,18);
        let impact=broken?clamp(tail*8)*Math.exp(-tail*2):0;
        debris(base,tail,broken,axis);
        burst.position.set(base.x,base.y,Math.max(8,base.z+4));
        flash.position.copy(burst.position);burst.material.opacity=impact*2;flash.material.opacity=impact*1.5;
        burst.scale.setScalar(110+tail*160);flash.scale.setScalar(56+tail*70);
        for(let {o,type,phase,az,fade,speed,spin,du} of particles){
            let u=(phase+a*(.28+speed*.035))%1,x=Math.cos(az),y=Math.sin(az);
            let opacity=0,size=1;
            if(type===0){
                // Gas expanding below the moving nozzles.
                u=(phase+a*(.87+speed*.19))%1;
                let off=(3.85+9*u)*du*u*2.4;
                o.position.copy(base).addScaledVector(axis,3+len*(.43+1.45*u));
                o.position.x+=off*x;o.position.y+=off*y;
                size=4+u*(19+speed*8);
                opacity=(.065+.23*fade)*smooth(0,.4,u)*smooth(1,.61,u)*clamp(p*2.6);
                o.material.color.setRGB(1.33,1.1,1.02).lerp(new T.Color(3.8,1.1,.25),smooth(.65,.0,u)*.91)
            }else if(type===1){
                // Pad wash rolls out radially, then rises behind the vehicle.
                let rad=7+u*(45+42*speed);
                o.position.set(x*rad+du*11+u*13,y*rad+du*7,10+u*(17+fade*29)+spin*6);
                size=21+u*54;
                opacity=.94*low*smooth(1,.68,u)*smooth(0,.18,u)*ringtime;
                o.material.color.setRGB(.86,.93,1.09).lerp(new T.Color(2.4,1.41,.61),smooth(.49,0,u)*clamp(p*3));
            }else if(type===2){
                // Wisps vent from just below the hot-stage ring.
                u=(phase+a*.41)%1;
                o.position.set(4.2*(du<0?1:-1),-1.47,21).applyQuaternion(hull.quaternion).add(pos);
                o.position.x+=u*(x*3+8+du*8);o.position.y+=u*(y*6-4);
                o.position.z+=u*(14+speed*13+Math.min(51,Math.max(-f[6],0))*.98);
                size=1.8+u*15;
                opacity=(.24+.36*fade)*smooth(.0,.18,u)*smooth(1,.14,u)*(.24+.76*smooth(4,19,f[3]));
                o.material.color.setRGB(1.4,1.52,1.65)
            }else if(type===3){
                // Hot streaks at the envelope of the plume.
                u=(phase+a*(1.83+speed*.73))%1;
                o.position.copy(base).addScaledVector(axis,3+len*u);
                o.position.x+=x*(1+3*u)*fade;
                o.position.y+=y*(1+3*u)*fade;
                size=2.2+u*(5.2+speed*3);
                opacity=(.28+.71*speed)*smooth(0,.5,u)*smooth(1,.69,u)*clamp(p*2.6);
                o.material.color.setRGB(6.,1.5+.79*fade,.23)
            }else if(type===4){
                if(broken&&tail>0){
                    u=clamp((tail-.38*phase)*.7);
                    let rad=52*fade*(1-Math.exp(-u*4.5)),bright=clamp(1-u*(1.04+.43*speed));
                    o.position.copy(burst.position).addScaledVector(axis,-Math.max(0,du*100)).add(V(x*rad,y*rad,u*42*speed));
                    size=9+u*61;
                    opacity=clamp(u*17)*smooth(1,.64,u);
                    o.material.color.setRGB(.046+bright**5*13,.032+bright**7*4,.044+bright**10*.48)
                }
            }else if(type===5&&success&&tail>phase*.48){
                u=clamp((tail-phase*.48)*.47);
                let side=du>0?1:-1;
                let d=3+u*(12+speed*10);
                o.position.set(pos.x+d*.8+3*x*u,pos.y+side*(5.2+u*6)+y*u*5,pos.z+28+u*(7+spin*11));
                size=1+u*(11+fade*13);
                opacity=smooth(0,.084,u)*smooth(.96,.14,u)*(.3+.36*fade);
                o.material.color.setRGB(1.8,1.87,1.98)
            }
            o.material.opacity=opacity;o.visible=opacity>.003;
            o.material.rotation=az+u*spin;o.scale.setScalar(size)
        }
    }
}
