// Continuous, kinematic clearance diagnostic for the linearly interpolated
// approach. No contact forces before handoff. No input to either controller.
// Portable in the freestanding browser core and native replay.
namespace sweep {
using std::min; using std::max; using std::abs; using std::sqrt;
constexpr int size=9;
constexpr double guard=1.e-8;
struct V {
 double x,y,z;
 V operator+(V b)const{return{x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return{x-b.x,y-b.y,z-b.z};}
 V operator*(double s)const{return{x*s,y*s,z*s};}
 double norm()const{return sqrt(x*x+y*y+z*z);}
};
struct State {
 double t,ax,ay;
 V p;
 explicit State(const double* f):t(f[0]),ax(f[7]),ay(f[8]),p{f[1],f[2],83.+f[3]}{}
 State(const State& a,const State& b,double s){
   t=a.t+s*(b.t-a.t);ax=a.ax+s*(b.ax-a.ax);ay=a.ay+s*(b.ay-a.ay);
   p=a.p+(b.p-a.p)*s;
 }
};
struct Body {
 V z,y;
 double clearance;
 explicit Body(const State& f){
    // R = exp([-ay, ax, 0]). Only columns 3 and 2 are needed.
    double r=sqrt(f.ax*f.ax+f.ay*f.ay),c=std::cos(r);
    double k=r<1.e-10?1.:std::sin(r)/r;
    double b=r<1.e-6?.5-r*r/24.:(1.-c)/(r*r);
    z={k*f.ax,k*f.ay,c};y={-b*f.ax*f.ay,1.-b*f.ay*f.ay,-k*f.ay};
    clearance=f.p.z-83.+29.*(c-1.)-6.3*abs(y.z);
 }
};
double angle(double c,int old){
 double a=old?(c-2.8)/33.2:(c-.04)/4.96;
 a=min(1.,max(0.,a));
 return .35*a*a*(3.-2.*a);
}
// Segment versus AABB. Split at each face crossing. On a piece the
// squared distance is a convex quadratic, including zero on interior pieces.
double segment(V p,V q,V half){
 double a[3]={p.x,p.y,p.z},v[3]={q.x-p.x,q.y-p.y,q.z-p.z},h[3]={half.x,half.y,half.z};
 double cuts[8]={0.,1.};int n=2;
 for(int i=0;i<3;i++)if(v[i]!=0.)for(int sign=-1;sign<=1;sign+=2){
    double t=(sign*h[i]-a[i])/v[i];if(t<=0.||t>=1.)continue;
    int j=n++;for(;j&&cuts[j-1]>t;j--)cuts[j]=cuts[j-1];cuts[j]=t;
 }
 double best=1e30;
 for(int j=1;j<n;j++){
    double l=cuts[j-1],r=cuts[j],b=0.,c=0.;
    for(int i=0;i<3;i++){
      double x=a[i]+.5*(l+r)*v[i];
      if(abs(x)<=h[i])continue;
      b+=v[i]*(a[i]-(x>0?h[i]:-h[i]));c+=v[i]*v[i];
    }
    double t=c>0.?max(l,min(r,-b/c)):l;
    double d=0.;
    for(int i=0;i<3;i++){double e=max(0.,abs(a[i]+v[i]*t)-h[i]);d+=e*e;}
    best=min(best,d);
 }
 return sqrt(best);
}
struct Box {
 V center,half; double co,si;
 V local(V p)const{
    V a=p-center;return {a.x*co+a.y*si,-a.x*si+a.y*co,a.z};
 }
};
struct Gap {
 double value=1.e9; int body=-1,box=-1;
 void examine(V a,V b,double radius,int id,const Box& obstacle,int obj){
    V p=obstacle.local(a),q=obstacle.local(b);
    double d=segment(p,q,obstacle.half)-radius;
    if(d<value){value=d;body=id;box=obj;}
 }
};
Gap separation(const State& f,const Body& r,double theta){
   Gap g;
   double co=std::cos(theta),si=std::sin(theta);
   V top=f.p+r.z*29.,bottom=f.p-r.z*29.;
   for(int i=0;i<5;i++){
      int sign=i<3?-1:1;
      bool beam=i==2||i==4;
      Box b=i==0?Box{{-27.,0.,75.},{6.,6.,75.},1.,0.}:
        Box{{-22.+15.*co,sign*(6.06+15.*si),111.6-(beam?.65:.065)},
            {18.5,beam?1.075:.29,beam?.375:.065},co,sign*si};
      int geom=i==0?0:i+3;
      g.examine(bottom,top,4.5,1,b,geom);
      for(int k=-1;k<=1;k+=2)g.examine(top+r.y*(4.7*k),top+r.y*(6.3*k),.4,k<0?2:3,b,geom);
   }
   return g;
}
// A point at radius R moves at most R times the change in rotation
// vector along a straight segment. max radius of a capsule endpoint < 30.
// Arm box corners are less than 34 from the hinge axis. Compensate both
// motions when bounding the minimum distance over a half interval.
struct Audit {
 int old,visits=0,depth=0;
 double* out;
 Audit(int profile,double* v):old(profile),out(v){for(int i=0;i<size;i++)out[i]=0.;out[5]=1.;}
 int interval(const State& a,const State& b,int level=0){
    visits++;depth=max(level,depth);
    // Above both obstacles even for a fully inverted capsule.
    if(min(a.p.z,b.p.z)>187.)return 0;
    State f(a,b,.5); Body r(f);
    double dx=b.ax-a.ax,dy=b.ay-a.ay;
    double change=.5*((b.p-a.p).norm()+30.*sqrt(dx*dx+dy*dy));
    double c=old?f.p.z-83.:r.clearance,theta=angle(c,old);
    double travel=34.*max(theta-angle(c-change,old),angle(c+change,old)-theta);
    auto gap=separation(f,r,theta);
    double bound=gap.value-change-travel-guard;
    if(bound>0.){out[5]=min(out[5],bound);return 0;}
    if(gap.value<=0.||level>=15){
       out[1]=f.t;out[2]=gap.body;out[3]=gap.box;out[4]=gap.value;out[5]=0.;
       return gap.value<=0.?1:2;
    }
    int earlier=interval(a,f,level+1);
    // If the first half is too close to call, the second may still
    // provide a definite intersection. An unresolved gap can never pass.
    if(earlier==1)return earlier;
    int later=interval(f,b,level+1);
    return later?later:earlier;
 }
};
void run(const double* trace,int n,const double* hand,int old,double* out){
 Audit z(old,out);
 if(!hand||n<2){out[0]=3;out[5]=0;return;}
 State last(trace),finalPose(hand);
 out[8]=finalPose.t;
 for(int i=1;i<n;i++){
    State f(trace+i*logN);
    bool stop=f.t>=finalPose.t;
    if(stop)f=finalPose;
    if(f.t>last.t){
       int status=z.interval(last,f);
       if(status)out[0]=status;
    }
    if(out[0]==1||stop)break;
    last=f;
    if(i==n-1){out[0]=3;out[5]=0;}
 }
 out[6]=z.visits;out[7]=z.depth;
}
}
