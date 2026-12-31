// SpaceQuacks: an arcade tower-catch game, NOT a vehicle flight dynamics model.
// The only path from the three policy outputs to the booster is through mj_step,
// two unpowered stick slides and an unpowered sprung foot pedal.
#include <mujoco/mujoco.h>
#include <array>
#include <vector>
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <thread>
#include <cstring>
#include <memory>
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C" __attribute__((visibility("default")))
#endif

using std::sqrt; using std::abs; using std::min; using std::max; using std::clamp;
constexpr double dt=.02;
constexpr int maxSteps=1050, nweights=26, ncase=14, nstat=14, nframe=41;
struct Pair {
    double x=0,y=0;
    Pair operator+(Pair a)const{return {x+a.x,y+a.y};}
    Pair operator-(Pair a)const{return {x-a.x,y-a.y};}
    Pair operator*(double k)const{return {k*x,k*y};}
    double dot(Pair a)const{return x*a.x+y*a.y;}
    double norm()const{return sqrt(dot(*this));}
    Pair rot(int k)const{switch(k&3){case 1:return {-y,x};case 2:return {-x,-y};case 3:return {y,-x};default:return *this;}}
};
struct World {
    Pair loc,vel,tilt,rate;
    double h=0,w=0,engine=0;
    void init(const double* c){
        loc={c[0],c[1]}; vel={c[2],c[3]}; tilt={c[4],c[5]}; rate={0,0};
        h=c[6]; w=c[7]; engine=0;
    }
    Pair pins()const{return loc+tilt*29.;} // lift lugs above the centre of mass
};
struct Act {Pair muscles;double ankle;};
struct Pilot {
    const double* g=nullptr; int map=0;
    // Two parameter-tied horizontal neurons and a vertical neuron. Features
    // have different physical scales. All gains, including trim, are evolved.
    Act think(const World &s, Pair handle,double pedal)const{
        double h=max(0.,s.h), near=1./(1+h*.025);
        auto steer=[&](double x,double v,double a,double w,double last){
            double f=(g[0]+g[1]*near)*x/20+(g[2]+g[3]*near)*v/6
                    +(g[4]+g[5]*near)*a/.20+(g[6]+g[7]*near)*w/.33
                    +g[8]*last;
            return std::tanh(f);
        };
        Pair last=handle.rot(map);
        Pair u={steer(s.loc.x,s.vel.x,s.tilt.x,s.rate.x,last.x),
                steer(s.loc.y,s.vel.y,s.tilt.y,s.rate.y,last.y)};
        double p=g[9]+g[10]*h/270+g[11]*s.w/50+g[12]*sqrt(h/270)+g[13]*s.w*abs(s.w)/2500
            +g[14]*near+g[15]*s.w*near/6+g[16]*pedal+g[17]*s.tilt.dot(s.tilt)
            +g[18]*sqrt(h)*near/3+g[19]*s.engine;
        return {u.rot(-map),.5+.5*std::tanh(p)};
    }
};
struct Result {
    double catches,score,t,miss,vside,vdown,deg,reason,h,peakError,firstChange,identified,fuel,roughness;
};
static_assert(sizeof(Result)==nstat*sizeof(double));
static mjModel* rig=nullptr;
struct Seat {
    mjData* d;
    Seat():d(mj_makeData(rig)){}
    ~Seat(){mj_deleteData(d);}
    void reset(bool unplug){
        mj_resetData(rig,d);
        double zero[4]={-.07,.08,0,-.52};
        for(int i=0;i<4;++i)d->ctrl[i]=d->qpos[i]=zero[i];
        if(unplug) d->eq_active[0]=d->eq_active[1]=0;
        for(int i=0;i<35;++i)mj_step(rig,d);
    }
    void step(Act a){
        double f=clamp(a.muscles.x,-1.,1.);
        d->ctrl[0]=-.07-.44*f; d->ctrl[1]=.08-.44*f;
        d->ctrl[2]=.44*clamp(a.muscles.y,-1.,1.);
        d->ctrl[3]=-.52-.89*clamp(a.ankle,0.,1.);
        for(int i=0;i<4;i++) mj_step(rig,d);
    }
    Pair stick()const{
        double x=d->qpos[4],y=d->qpos[5];
        // Correct for the arc of the beak with a two-dimensional stick cam.
        double u=(x+.00865e3*y*y-.00059)/.0213, v=y/.0252;
        return {clamp(u,-1.,1.),clamp(v,-1.,1.)};
    }
    double pedal() const {return clamp(d->qpos[7]/.8846,0.,1.);}
};
struct Flight {
    World s; Pilot brain; Seat &seat;
    double c[ncase], err=0,fuel=0,twitch=0,effort=0,follow=0;
    int frame=0,reason=0,mode=0; // 0 adaptive, 1 frozen wiring, 2 disconnect both, 3 human
    Pair memory{}; int votes=0,changed=-1,discovered=-1;
    Act sent={}; Pair read={},drive={}; double throttle=0;
    Flight(Seat& seat_,const double* g,const double* settings,int mode_):seat(seat_),mode(mode_){
        std::copy_n(settings,ncase,c);
        s.init(c);brain.g=g;seat.reset(mode==2);
    }
    // Learned recurrent steering head. All 6 coefficients are selected by
    // flight scores along with the 20 flight weights. Architectural prior:
    // the four possible control axes are separated by quarter-turns.
    // This receives sensor readings and the previous hypothesis only.
    void identify(Pair rate0,Pair tilt0,Pair rate1,Pair measured){
        if(mode!=0)return;
        const double *g=brain.g;
        Pair z=(rate1-rate0)*(g[20]/dt)+rate0*(2*g[21])+tilt0*g[22];
        double retain=.98/(1+std::exp(-g[23]));
        double gain=1./(.08*std::exp(g[24])+measured.dot(measured));
        double latch=.20*std::exp(g[25]);
        Pair evidence={measured.dot(z),measured.rot(1).dot(z)};
        memory=memory*retain+evidence*gain;
        const double logits[4]={memory.x,memory.y,-memory.x,-memory.y};
        int best=int(std::max_element(logits,logits+4)-logits);
        if(logits[best]-logits[brain.map]>latch){
            brain.map=best; ++votes;
        }
    }
    void step(Act hand={}){
        Act a=mode==3?hand:brain.think(s,read,throttle);
        seat.step(a);
        auto *d=seat.d;
        read=seat.stick();throttle=seat.pedal();
        if(mode!=2){
            // The first three equality rows are the socket residual in metres.
            for(int i=0;i<min(3,(int)d->nefc);i++)err=max(err,abs(d->efc_pos[i]));
        }
        int event=(int)c[12], wire=(int)c[13];
        int map=frame>=event?wire:0;
        if(map && changed<0) changed=frame;
        drive=read.rot(map);
        auto rate0=s.rate,tilt0=s.tilt;
        // Independently integrated game vehicle. Passive angular damping,
        // gimbal reaction, thrust slew, gravity and a repeatable gust field.
        double t=frame*dt;
        Pair wind={c[8]*(.70+.30*std::sin(t*1.27+c[10])),
                   c[9]*(.76+.24*std::cos(t*1.73+c[10]))};
        s.rate=s.rate+(drive*1.48-s.rate*1.7-s.tilt*1.05+wind*.014)*dt;
        s.tilt=s.tilt+s.rate*dt;
        s.engine += (throttle-s.engine)*.19;
        double thrust=25.2*s.engine*c[11];
        Pair thrustline=s.tilt-drive*.047;
        double angle=thrustline.norm();
        Pair accel=thrustline*(thrust*(angle>1e-6?std::sin(angle)/angle:1))
            +wind-s.vel*.034;
        s.vel=s.vel+accel*dt; s.loc=s.loc+s.vel*dt;
        s.w+=dt*(thrust*std::cos(angle)-9.81-.00052*s.w*abs(s.w));
        s.h+=dt*s.w;
        fuel+=s.engine*dt;
        effort+=dt*read.dot(read);
        auto delta=a.muscles-sent.muscles;
        twitch+=delta.dot(delta)+(a.ankle-sent.ankle)*(a.ankle-sent.ankle);
        follow+=dt*(min(3.,s.loc.norm()/40)+s.tilt.norm())/(1+s.h*s.h/1600);
        sent=a;
        identify(rate0,tilt0,s.rate,read);
        // Evaluation instrumentation only. Never influences the next action.
        if(map && brain.map==map && discovered<0)discovered=frame+1;
        frame++;
        auto pins=s.pins();
        if(s.h<=0){
            bool ok=pins.norm()<1.3 && s.vel.norm()<1.8 && abs(s.w)<3.2
                     && s.tilt.norm()<.070 && s.rate.norm()<.13;
            reason=ok?1:(pins.norm()>=1.3?2:(abs(s.w)>=3.2?3:4));
        } else if(s.h<94 && std::abs(s.loc.x+27)<11.5 && abs(s.loc.y)<11.5) reason=5;
        else if(s.loc.norm()>190||s.tilt.norm()>1.14||s.h>480)reason=6;
        else if(frame>=maxSteps)reason=7;
    }
    Result finish()const{
        double miss=s.pins().norm(),lat=s.vel.norm(),tilt=s.tilt.norm(),spin=s.rate.norm();
        // Reward placement, gentle contact, low drift and a clean vertical attitude.
        // No action targets, trajectory labels or optimizer access to future states.
        double loss=1.14*std::log1p(miss/1.3)+1.23*std::log1p(abs(s.w)/2.7)
                   +.79*std::log1p(lat/1.7)+.55*std::log1p(tilt/.06)+.36*std::log1p(spin/.12)
                   +.018*twitch+.026*effort+.055*follow+.017*frame*dt;
        if(reason>4)loss+=4.3+.014*max(0.,s.h);
        if(reason==1)loss-=1.2;
        loss+=.035*votes;
        return {double(reason==1),-loss,frame*dt,miss,lat,-s.w,tilt*57.29578,double(reason),s.h,
                err,changed<0?-1:changed*dt,discovered<0?-1:discovered*dt,fuel,twitch};
    }
    void save(double *p)const{
        double f[nframe]={frame*dt,s.loc.x,s.loc.y,s.h,s.vel.x,s.vel.y,s.w,s.tilt.x,s.tilt.y,
            s.rate.x,s.rate.y,s.engine,read.x,read.y,throttle,drive.x,drive.y,sent.muscles.x,
            sent.muscles.y,sent.ankle,double(brain.map),double(changed>=0),double(reason),
            s.pins().x,s.pins().y,fuel,double(votes),err};
        for(int i=0;i<8;++i)f[28+i]=seat.d->qpos[i];
        for(int i=0;i<4;++i)f[36+i]=seat.d->actuator_force[i];
        f[40]=double(changed<0?0:c[13]);
        std::copy_n(f,nframe,p);
    }
};
API int init(const char *path){
    if(rig)return 1;
    char buf[2048]={};rig=mj_loadXML(path,nullptr,buf,sizeof buf);
    if(!rig){std::fprintf(stderr,"%s\n",buf);return 0;}
    return rig->nq==8&&rig->nu==4&&rig->neq==2;
}
API void batch(int n,int tests,int threads,const double* weights,const double* cases,int mode,double* out){
    std::atomic<int> next{0};
    auto worker=[&](){
        Seat seat;
        while(true){
            int i=next++;
            if(i>=n*tests)break;
            Flight f(seat,weights+(i/tests)*nweights,cases+(i%tests)*ncase,mode);
            while(!f.reason)f.step();
            Result r=f.finish();std::memcpy(out+i*nstat,&r,sizeof r);
        }
    };
    std::vector<std::thread> pool;
    for(int j=0;j<min(n*tests,threads);j++)pool.emplace_back(worker);
    for(auto &th:pool)th.join();
}
API int trace(const double* weights,const double* cases,int mode,double* out,double* stats){
    Seat seat;Flight f(seat,weights,cases,mode);
    f.save(out);
    while(!f.reason){f.step();f.save(out+f.frame*nframe);}
    Result r=f.finish();std::memcpy(stats,&r,sizeof r);
    return f.frame+1;
}
struct Live {
    double g[nweights];Seat seat;Flight f;
    Live(const double *weights,const double* settings,int m):f(seat,g,settings,m){std::copy_n(weights,nweights,g);}
};
API Live* start_live(const double* weights,const double* settings,int mode){return new Live(weights,settings,mode);}
API void close_live(Live* l){delete l;}
API int live_step(Live* l,double x,double y,double p,int flip,int count,double* out){
    auto& f=l->f;
    if(flip>0&&f.changed<0){f.c[12]=f.frame;f.c[13]=flip;}
    for(int k=0;k<count&&!f.reason;k++) f.step({{x,y},p});
    f.save(out);
    return f.reason;
}
