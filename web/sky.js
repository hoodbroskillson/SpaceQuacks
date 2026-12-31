import {T,V,sun,mat,mesh,pi,rng} from './kit.js';
// A static HDR sky probe, ray marched once. A region of humid evening air
// between the pad and the coast uses the same horizon gradients.
export const SUN=V(-.155,.979,.112).normalize();
const air=`
uniform vec3 sunDir;
uniform highp sampler3D noise3;
float N(vec3 p){return texture(noise3,p/64.).r;}
float noise1(vec3 p){
    float f=0.;
    f=.52*N(p);p=p*2.11+7.61;
    f+=.258*N(p);p=p*2.07+3.43;
    f+=.129*N(p);p=p*2.06+9.2;
    f+=.062*N(p);p=p*2.09+1.5;
    f+=.031*N(p);return f;
}
float density(vec3 p){
    vec3 q=p*vec3(.59,.81,1.04);
    float d=noise1(q*1.54+vec3(5.,-3.3,4.));
    float profile=smoothstep(0.,.22,p.z)*(1.-smoothstep(.3,1.85,p.z));
    return max(0.,(d+.18*profile-.652)*6.1);
}
vec3 sky(vec3 v){
    float z=max(0.,v.z);
    float c=clamp(dot(v,sunDir),0.,1.);
    float glow=pow(c,7.);
    vec3 low=mix(vec3(.425,.398,.489),vec3(1.85,.565,.159),glow);
    vec3 mid=mix(vec3(.036,.133,.268),vec3(.36,.25,.33),glow);
    vec3 high=vec3(.01,.044,.125);
    vec3 s=mix(low,mid,smoothstep(0.,.27,z));
    s=mix(s,high,smoothstep(.13,.8,z));
    s+=vec3(1.6,.74,.27)*pow(c,60.)+vec3(8.2,4.,1.6)*pow(c,730.);
    float sun=smoothstep(.99991,.99995,c);
    s+=vec3(16.,10.,5.)*sun;
    if(v.z<=0.)return mix(s,vec3(.052,.076,.083),smoothstep(0.,.25,-v.z));
    vec3 cirrus=v/max(.045,v.z);
    cirrus*=vec3(2.,6.,1.);
    float veil=smoothstep(.48,.75,noise1(cirrus+vec3(0.,0.,12.)));
    s=mix(s,vec3(.72,.5,.49)+glow*vec3(.8,.3,.07),veil*.31);
    if(z<.005)return s;
    float slope=max(.036,z);
    float stepLen=1.5/(68.*slope);
    vec3 p=v*(.45/slope)+vec3(-2.93,-6.43,-.45);
    vec3 col=vec3(0.);
    float trans=1.;
    for(int i=0;i<68;i++){
        p+=v*stepLen;
        float d=density(p);
        if(d<.001)continue;
        float shade=density(p+sunDir*.21)+.65*density(p+sunDir*.51);
        float phase=.45+.55*glow;
        float key=exp(-shade*3.6);
        vec3 base=mix(vec3(.074,.076,.148),vec3(.204,.174,.227),clamp(p.z*.85,0.,1.));
        base+=key*vec3(1.41,.59,.22)*phase;
        base+=key*key*vec3(.63,.2,.047)*glow;
        float a=1.-exp(-d*stepLen*3.81);
        col+=base*(a*trans);trans*=1.-a;
        if(trans<.008)break;
    }
    return mix(s,s*trans+col,.9*smoothstep(.005,.085,z));
}
`;
export function skybox(r,size=1024){
    const rnd=rng(24243),n=new Uint8Array(64*64*64);
    for(let i=0;i<n.length;i++)n[i]=rnd()*256;
    const noise=new T.Data3DTexture(n,64,64,64);
    noise.format=T.RedFormat;noise.wrapS=noise.wrapT=noise.wrapR=T.RepeatWrapping;noise.minFilter=noise.magFilter=T.LinearFilter;noise.needsUpdate=true;
    const probe=new T.WebGLCubeRenderTarget(size,{type:T.HalfFloatType,generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter});
    const c=new T.CubeCamera(.2,200,probe);
    let s=new T.Scene();
    const uniforms={sunDir:{value:SUN},noise3:{value:noise}};
    let m=new T.ShaderMaterial({side:T.BackSide,uniforms,
        vertexShader:'varying vec3 v;void main(){v=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
        fragmentShader:air+'varying vec3 v;void main(){gl_FragColor=vec4(sky(normalize(v)),1.);}'});
    let o=new T.Mesh(new T.BoxGeometry(120,120,120),m);s.add(o);
    c.update(r,s);o.geometry.dispose();m.dispose();
    return {probe,noise};
}

export function shore(scene,r,hi){
    const {probe,noise}=skybox(r,hi?1536:768);
    scene.background=probe.texture;scene.environment=probe.texture;
    scene.environmentIntensity=1.27;scene.backgroundIntensity=.92;
    scene.fog=new T.FogExp2(0xffd5bb,.00081);
    const m=new T.ShaderMaterial({uniforms:{time:{value:0},noise3:{value:noise},sunDir:{value:SUN}},
        vertexShader:'varying vec3 v;void main(){v=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
        fragmentShader:air+`
        varying vec3 v;
        uniform float time;
        void main(){
            vec3 dir=normalize(v-cameraPosition);
            float dist=length(v-cameraPosition);
            vec2 p=v.xy;
            float x=p.x,y=p.y;
            float coast=.82*noise1(vec3(p*.002,4.7))+.18*noise1(vec3(p*.027,1.33));
            float beach=(y-.41*x)-241.+(coast-.48)*850.;
            float sand=1.-smoothstep(-14.,-3.,beach);
            float detail=N(vec3(p*.27,8.3));
            float soil=noise1(vec3(p*.012,6.82))*.75+detail*.25;
            float inlet=abs(noise1(vec3(p*.0023,11.3))-.46);
            float wetland=smoothstep(112.,360.,length(p))*(1.-smoothstep(.018,.05,inlet));
            float land=sand*(1.-wetland);
            vec3 dry=mix(vec3(.029,.045,.052),vec3(.19,.159,.095),smoothstep(.16,.8,soil));
            dry=mix(dry,vec3(.207,.157,.123)*(.6+soil),smoothstep(-55.,-16.,beach));
            float surf=exp(-abs(beach+2.)*.056)*(.08+.86*detail);
            float scale=.34+.00074*dist;
            vec2 q=vec2(x*1.6,y*5.)/scale;
            float ripple=N(vec3(q*.32,time*.42))+N(vec3(q*.073,1.-time*.14))*.75;
            float spark=pow(smoothstep(.7,1.7,ripple),2.);
            float s=max(0.,dot(normalize(dir.xy),normalize(sunDir.xy)));
            vec3 sea=mix(vec3(.007,.039,.083),vec3(.047,.152,.213),soil);
            sea*=.68+.43*ripple;
            sea+=surf*vec3(.49,.63,.7);
            sea+=pow(s,22.)*vec3(.18,.083,.043)*smoothstep(-.53,-.03,dir.z);
            sea+=pow(s,172.)*(.063+spark*8.)*vec3(1.,.51,.18)*exp(-6.3*abs(dir.z+.104));
            vec3 col=mix(sea,dry,land);
            float fog=1.-exp(-.00046*dist);
            vec3 haze=mix(vec3(.425,.398,.489),vec3(1.85,.565,.159),pow(s,7.));
            float horizonSun=s*length(sunDir.xy);
            haze+=vec3(1.6,.74,.27)*pow(horizonSun,60.)+vec3(8.2,4.,1.6)*pow(horizonSun,730.);
            col=mix(col,haze,clamp(fog,0.,1.));
            gl_FragColor=vec4(col,1.);
            #include <tonemapping_fragment>
            #include <colorspace_fragment>
        }`});
    const plane=mesh(scene,new T.PlaneGeometry(39000,39000),m,[0,0,-.1]);
    plane.receiveShadow=plane.castShadow=false;
    const main=sun(scene,0xffcf96,[-190,500,264],3.2,124,hi?4096:2048);
    main.target.position.z=85;main.position.z+=85;
    sun(scene,0x9ad9ff,[82,-62,103],1.1);
    scene.add(new T.HemisphereLight(0x97c8ff,0x59474c,.53));
    return t=>{m.uniforms.time.value=t}
}
