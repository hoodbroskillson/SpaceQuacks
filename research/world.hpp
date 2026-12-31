// All world-only information stays on this side of the controller interface.
constexpr int outN=nstat+24, logN=nframe+18;
struct Environment {
    const double* course;
    const int* wiring;
    const double* changing;
    int kind; // 0 = archived weather, 1 = plane, 2 = path-dependent near-tower wake
    Pair flow(const Flight& f,int k)const{
        const auto& c=course;
        if(kind==0){
            double t=f.frame*dt;
            return {c[8]*(.70+.30*std::sin(t*1.27+c[10])),
                    c[9]*(.76+.24*std::cos(t*1.73+c[10]))};
        }
        Pair steady={c[8]*.70,c[9]*.76};
        if(k<0 || k>=ticks)return steady;
        Pair u={changing[2*k],changing[2*k+1]};
        if(kind==2){
            // A deliberately synthetic spatial gradient. Re-sample at our
            // own location and attitude, not at another arm's trajectory.
            double along=std::tanh((f.s.loc.x+11.*f.s.tilt.x)*.34);
            double across=std::tanh((f.s.loc.y+11.*f.s.tilt.y)*.42);
            double wake=1./(1.+f.s.h*f.s.h*.26);
            u=u*(1.+.18*along*wake)+u.rot(1)*(.12*across*wake);
        }
        return steady+u;
    }
    void step(Flight& f,Observer& observer,int k,const Act* a,Pair& wind,int refine)const{
        if(int swap=wiring[f.frame]){
            f.c[12]=f.frame;
            f.c[13]=swap&3;
        }
        World prev=f.s;
        wind=flow(f,k);
        f.step({},a,&wind,refine);
        observer.update(prev,f.s,f.read,f.brain.map);
    }
};
bool crossesTower(World a,World b){
    // Intersect the swept straight segment with the legacy open tower box.
    double lo=0.,hi=1.;
    auto clip=[&](double v,double w,double lhs,double rhs){
        if(v==w)return lhs<v && v<rhs;
        double l=(lhs-v)/(w-v),r=(rhs-v)/(w-v);
        lo=max(lo,min(l,r));hi=min(hi,max(l,r));
        return lo<hi;
    };
    return clip(a.h,b.h,0.,94.)&&clip(a.loc.x,b.loc.x,-38.5,-15.5)&&clip(a.loc.y,b.loc.y,-11.5,11.5);
}
struct Measures{
    int sat=0,used=0,unsafe=0,first=-1,late=0;
    double maxRate=0,peak=0,minGap=1e6,variation=0;
    // Interpolated midpoint-plane diagnostic for two opposing fittings.
    // These are arrival margins, not forces or a latch/contact model.
    double fitErr=-1,fitSpeed=-1,fitVertical=-1,split=-1,fitOK=0,crossTime=-1;
    void observe(World before,const Flight& f,int k,bool feed){
        auto& s=f.s;
        if(crossesTower(before,s)||f.reason==5)unsafe=1;
        if(k>=0){
            double m=max(abs(f.sent.muscles.x),abs(f.sent.muscles.y));
            if(m>=.999 || f.sent.ankle>=.999 || f.sent.ankle<=.001)++sat;
            if(feed){++used;if(first<0)first=k;}
            maxRate=max(maxRate,s.rate.norm());
            peak=max(peak,max(s.tilt.norm()/.07,s.pins().norm()/1.3));
            if(s.h<94)minGap=min(minGap,max(abs(s.loc.x+27)-11.5,abs(s.loc.y)-11.5));
        }
        if(s.h<=0 && before.h>0){
            double r=before.h/(before.h-s.h);
            crossTime=(f.frame-1+r)*dt;
            Pair a=before.tilt+(s.tilt-before.tilt)*r;
            Pair w=before.rate+(s.rate-before.rate)*r;
            Pair p=before.loc+(s.loc-before.loc)*r+a*29.;
            Pair v=before.vel+(s.vel-before.vel)*r+w*29.;
            double vz=before.w+(s.w-before.w)*r;
            // The game's two-axis small-angle model, plus a rigid
            // 3 m half-span along the x axis tipped by the pitch angle.
            split=6.*abs(std::sin(a.x));
            for(int sign=-1;sign<=1;sign+=2){
                Pair d=p+Pair{sign*3.*(std::cos(a.x)-1),0};
                Pair vfit=v+Pair{-sign*3.*std::sin(a.x)*w.x,0};
                fitErr=max(fitErr,d.norm());
                fitSpeed=max(fitSpeed,vfit.norm());
                fitVertical=max(fitVertical,abs(vz-sign*3.*std::cos(a.x)*w.x));
            }
            fitOK=fitErr<1.30 && fitSpeed<1.80 && fitVertical<3.20 && split<.42
               && a.norm()<.070 && w.norm()<.13 && !unsafe;
        }
    }
};
void record(double* ptr,const Flight& f,const Observer& o,Pair wind,Pair trim,int k,
            bool enabled=false,const Packet* packet=nullptr){
    if(!ptr)return;
    double* p=ptr+f.frame*logN;
    f.save(p);
    auto predicted=packet?packet->at(3):Pair{};
    double z[]={double(k),wind.x,wind.y,o.instant.x,o.instant.y,o.fast.x,o.fast.y,
        trim.x,trim.y,double(enabled),double(packet!=nullptr),predicted.x,predicted.y,
        packet?k-packet->sample:-1.,f.memory.x,f.memory.y,o.mean.x,o.mean.y};
    std::copy_n(z,logN-nframe,p+nframe);
}
struct Branch {
    Flight f;
    Observer obs{};
    Measures m{};
    Pair trim{};
    int start=0;
    Branch(Seat& seat,const double* w,const Environment& env,double* trace,int sub):f(seat,w,env.course,0){
        record(trace,f,obs,{},{},-1);
        while(!f.reason && f.s.h>5.){
            World before=f.s;
            Pair wind;
            env.step(f,obs,-1,nullptr,wind,sub);
            m.observe(before,f,-1,false);
            record(trace,f,obs,wind,obs.mean,-1);
        }
        trim=obs.mean;
        start=f.frame;
    }
    void run(const Environment& env,const double* cfg,const Packet* src,int sub,double* out,double* trace){
        int mode=int(cfg[0]), mask=int(cfg[2]), domain=int(cfg[3]);
        int group=groupOf(src[0]);
        bool enabled=(mode==2 || mode==4 || (mode==3&&permit(src[0],mask,domain)));
        auto* a=cfg+4;
        while(!f.reason){
            int k=f.frame-start;
            auto& s=f.s;
            World before=s;
            const Packet* note=nullptr;
            if(enabled && k<ticks){
                const Packet& q=src[k];
                if(q.valid(k,mode==3?12:(mode==4?ticks:40))) note=&q;
                else ++m.late;
            }
            Act action{};
            if(mode>0)action=Control::decide(f.brain,s,f.read,f.throttle,obs,trim,k,a,note);
            Pair wind;
            env.step(f,obs,k,mode>0?&action:nullptr,wind,sub);
            m.observe(before,f,k,note!=nullptr);
            record(trace,f,obs,wind,trim,k,enabled,note);
        }
        Result result=f.finish();
        double spin=f.s.rate.norm(), load=max(max(result.miss/1.3,abs(result.vdown)/3.2),max(result.vside/1.8,max(f.s.tilt.norm()/.07,spin/.13)));
        double rest[]={spin,.070-f.s.tilt.norm(),double(m.unsafe),double(f.reason>=6),
            double(m.sat),double(f.frame-start),double(start),double(enabled),double(m.used),double(m.first),
            m.maxRate,m.peak,m.minGap,m.fitErr,m.fitSpeed,m.fitVertical,m.split,m.fitOK,m.crossTime,
            double(m.late),load,trim.x,trim.y,double(group)};
        static_assert(sizeof(rest)==(outN-nstat)*sizeof(double));
        memcpy(out,&result,sizeof(result));std::copy_n(rest,outN-nstat,out+nstat);
    }
};
