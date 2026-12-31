// HDR optical stack for the offline render. All layers use the actual scene
// depth. Everything stays linear until the final output pass.
import {T,clamp,smooth} from '../web/kit.js';
const vertexShader=`
varying vec2 v;
void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}
`;
function pass(source, uniforms){
    const mat=new T.ShaderMaterial({depthTest:false,depthWrite:false,vertexShader,fragmentShader:source,
        uniforms:Object.fromEntries(Object.entries(uniforms).map(([k,value])=>[k,{value}]))});
    const plane=new T.Mesh(new T.PlaneGeometry(2,2),mat);plane.frustumCulled=false;
    return {plane,mat,u:mat.uniforms}
}
function buffer(w,h,msaa=0,z=false){
    let opts={type:T.HalfFloatType,depthBuffer:z,samples:msaa};
    if(z)opts.depthTexture=new T.DepthTexture(w,h,T.UnsignedIntType);
    return new T.WebGLRenderTarget(w,h,opts)
}
const lum=`
uniform sampler2D raw;
uniform vec2 d;
varying vec2 v;
vec3 pixel(vec2 at){
  vec3 c=texture2D(raw,at).rgb;
  float y=max(max(c.r,c.g),c.b);
  return c*(smoothstep(.59,3.3,y)*.83+.04)*min(1.,6./max(y,.01));
}
void main(){
    vec2 e=d*.9;
    gl_FragColor=vec4(.25*(pixel(v+e)+pixel(v-e)+pixel(v+e*vec2(1,-1))+pixel(v+e*vec2(-1,1))),1.);
}
`;
const blur=`
uniform sampler2D img;
uniform vec2 stepSize;
varying vec2 v;
void main(){
    vec3 col=texture2D(img,v).rgb*.227027027;
    col+=.316216216*(texture2D(img,v+stepSize*1.384615385).rgb+texture2D(img,v-stepSize*1.384615385).rgb);
    col+=.070270270*(texture2D(img,v+stepSize*3.230769231).rgb+texture2D(img,v-stepSize*3.230769231).rgb);
    gl_FragColor=vec4(col,1.);
}`;
const lens=`
uniform sampler2D color;
uniform sampler2D depth;
uniform sampler2D broad;
uniform sampler2D tight;
uniform sampler2D streak;
uniform vec2 texel;
uniform vec2 clip;
uniform float focus;
uniform float aperture;
uniform float exposure;
uniform float bloom;
uniform float contact;
uniform float tic;
varying vec2 v;
float zAt(vec2 uv){return clip.x*clip.y/(clip.y-texture2D(depth,uv).r*(clip.y-clip.x));}
float noise(vec2 seed){return fract(52.982*.999*fract(dot(seed,vec2(.06711056,.00583715))));}
void main(){
    float dist=zAt(v);
    float diff=abs(1.-focus/dist);
    vec3 raw=texture2D(color,v).rgb;
    float coc=min(.014,aperture*max(0.,diff-.018));
    vec3 c=raw;
    if(coc>.28*texel.y){
       float w=1.;
       float theta=noise(floor(gl_FragCoord.xy))*.61;
       vec2 arm=vec2(cos(theta),sin(theta));
       mat2 golden=mat2(-.737368879,.675490294,-.675490294,-.737368879);
       for(int i=0;i<SAMPLES;i++){
          arm=golden*arm;
          vec2 a=v+arm*(coc*sqrt((float(i)+.5)/float(SAMPLES)))*vec2(texel.x/texel.y,1.);
          float d=zAt(a);
          float ok=(d<dist*.9)?clamp(abs(1.-focus/d)*aperture/coc,0.,1.):1.;
          vec3 b=texture2D(color,a).rgb;
          float k=ok*(1.+min(1.7,dot(b,vec3(.16,.23,.07))));
          c+=b*k;w+=k;
       }
       c/=w;
    }
    if(contact>.0 && dist<focus*2.){
      float shadow=0.;
      float r=clamp(.013*focus/dist,.003,.03);
      for(int i=0;i<6;i++){
        float a=float(i)*2.415;
        vec2 u=vec2(sin(a),cos(a))*(.27+.12*float(i))*r;
        float l=(dist-zAt(v-u))/focus,h=(dist-zAt(v+u))/focus;
        float k=smoothstep(.0006,.012,l+h);
        shadow+=k*(smoothstep(.0,.012,l)*(1.-smoothstep(.036,.124,l))+smoothstep(.0,.012,h)*(1.-smoothstep(.036,.124,h)));
      }
      c*=1.-clamp(contact*shadow/12.,0.,.57);
    }
    c+=bloom*(texture2D(broad,v).rgb*.13+texture2D(tight,v).rgb*.073+texture2D(streak,v).rgb*vec3(.046,.063,.085));
    vec2 cc=(v-.5)*2.;
    float vignette=1.-.19*dot(cc,cc);
    c*=vignette*exposure;
    float l=dot(c,vec3(.25,.65,.1));
    c=mix(vec3(l),c,1.058);
    c+=vec3(.002,.003,.005)*exp(-l*6.);
    gl_FragColor=vec4(max(c,vec3(0.)),1.);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
    gl_FragColor.rgb=clamp((gl_FragColor.rgb-.38)*1.052+.38+vec3(-.008,-.005,.001),0.,1.);
    gl_FragColor.rgb+=(noise(gl_FragCoord.xy+sin(tic*100.)*711.)-.5)*.008;
}
`;
export function optics(r,width,height,hq){
    // A guard band allows separate side-by-side views without resizing the backbuffer.
    const src=buffer(width,height,hq?4:2,true),bw=Math.ceil(width/4),bh=Math.ceil(height/4);
    const a=buffer(bw,bh),b=buffer(bw,bh),c=buffer(bw,bh),d=buffer(bw,bh);
    const cam=new T.OrthographicCamera(-1,1,1,-1,0,1);
    const down=pass(lum,{raw:src.texture,d:new T.Vector2(1/width,1/height)});
    const gaussian=pass(blur,{img:null,stepSize:new T.Vector2()});
    const final=pass(lens.replaceAll('SAMPLES',hq?'26':'11'),{color:src.texture,depth:src.depthTexture,broad:c.texture,tight:a.texture,streak:d.texture,
       clip:new T.Vector2(),texel:new T.Vector2(1/width,1/height),exposure:1,focus:150,aperture:.002,bloom:.75,contact:.23,tic:0});
    function draw(layer,target){r.setRenderTarget(target);r.render(layer.plane,cam)}
    function spread(from,to,x,y){
        gaussian.u.img.value=from.texture;gaussian.u.stepSize.value.set(x/bw,y/bh);draw(gaussian,to);
    }
    const apply=(stage,{focus=150,dof=.0016,exposure=1,bloom=.58,contact=.46,at=0,heroLayer=null}={})=>{
        const camera=stage.cam;
        r.setRenderTarget(src);
        r.render(stage.scene,camera);
        if(heroLayer){
            r.autoClear=false;r.clearDepth();
            r.render(heroLayer.scene,heroLayer.cam);
            r.autoClear=true;
        }
        draw(down,a);
        spread(a,b,.92,0);spread(b,a,0,.92);
        spread(a,b,3.48,0);spread(b,c,0,3.48);
        spread(a,b,5.44,0);spread(b,d,13,0);
        const u=final.u;
        u.clip.value.set(camera.near,camera.far);u.exposure.value=exposure;
        u.focus.value=focus;u.aperture.value=dof;u.bloom.value=bloom;u.contact.value=contact;
        u.tic.value=at;draw(final,null);
    };
    apply.dispose=()=>{
        for(const target of [src,a,b,c,d])target.dispose();
        for(const node of [down,gaussian,final]){node.plane.geometry.dispose();node.mat.dispose()}
    };
    return apply
}
