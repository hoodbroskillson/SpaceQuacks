// Independent second-stage game model. The original 50 Hz game keeps running
// for its verdict. The free body gets only position, attitude and velocity up
// to the first 40 mm clearance of the lower pin. No future score is an input.
namespace bench {
constexpr int width=26, row=16, saved=180, maxH=1051;
constexpr double G=9.81, span=6.06, cutoff=.04;
static mjModel* models[5]={};
void qu(mjtNum* q,double u,double v){
    double a=std::hypot(u,v);
    double k=a<1e-12?.5:std::sin(.5*a)/a;
    q[0]=std::cos(a*.5);q[1]=-v*k;q[2]=u*k;q[3]=0.;
}
double clearance(const double* f){
    mjtNum q[4],R[9];qu(q,f[7],f[8]);mju_quat2Mat(R,q);
    return f[3]+29.*(R[8]-1.)-6.3*abs(R[7]);
}
void state(double* f,const double* a,const double* b,double s){
    for(int j=0;j<11;j++)f[j]=a[j]+s*(b[j]-a[j]);
}
bool intercept(const double* trajectory,int count,double* f){
    if(count<2||clearance(trajectory)<=cutoff)return false;
    for(int i=1;i<count;i++){
        const double* a=trajectory+(i-1)*logN;
        const double* b=a+logN;
        if(clearance(b)>cutoff)continue;
        double lower=0,upper=1;
        for(int j=0;j<42;j++){
            double mid=(lower+upper)*.5;
            state(f,a,b,mid);
            if(clearance(f)>cutoff)lower=mid;else upper=mid;
        }
        state(f,a,b,upper);
        return true;
    }
    return false;
}
double layout(const double* f,mjData* d,double& speed,double& down,double& stagger){
    mjtNum *p=d->qpos,*v=d->qvel;
    p[0]=f[1];p[1]=f[2];p[2]=83.+f[3];
    v[0]=f[4];v[1]=f[5];v[2]=f[6];
    qu(p+3,f[7],f[8]);
    constexpr double eps=1.e-5;
    mjtNum q2[4],R[9],R2[9];
    qu(q2,f[7]+eps*f[9],f[8]+eps*f[10]);
    mju_subQuat(v+3,q2,p+3);
    for(int k=3;k<6;k++)v[k]/=eps;
    mju_quat2Mat(R,p+3);mju_quat2Mat(R2,q2);
    double err=0;
    speed=down=0;
    stagger=span*2.*abs(R[7]);
    for(int j:{-1,1}){
        double x=p[0]+29.*R[2]+j*span*R[1],y=p[1]+29.*R[5]+j*span*(R[4]-1.);
        double vel[3];
        for(int k=0;k<3;k++){
            int l=3*k+1;
            vel[k]=v[k]+(29.*(R2[l+1]-R[l+1])+j*span*(R2[l]-R[l]))/eps;
        }
        err=max(err,std::hypot(x,y));
        speed=max(speed,std::hypot(vel[0],vel[1]));
        down=max(down,abs(vel[2]));
    }
    return err;
}
void bench(const mjModel* model,mjData* d,const double* f,double* out,double* recording){
    mj_resetData(model,d);
    double speed,down,stagger;
    double distance=layout(f,d,speed,down,stagger);
    double tilt=std::hypot(f[7],f[8]),spin=std::hypot(f[9],f[10]);
    bool entry=distance<1.30&&speed<1.80&&down<3.2&&tilt<.070&&spin<.13&&stagger<.42;
    out[1]=1;out[2]=f[0];out[3]=entry;
    out[4]=distance;out[5]=speed;out[6]=down;out[7]=stagger;out[8]=tilt;out[9]=spin;
    if(distance>6.0||tilt>.35||spin>.7||down>8.||speed>12.)return;
    out[10]=1;
    const double step=model->opt.timestep;
    const int stride=int(.01/step+.5),steps=stride*saved;
    double first[2]={-1.,-1.},peak[2]={},minLoad=10000,drop=0,penetration=0,rebound=0;
    int good=0,forbidden=0,flat=0;
    double lastRail[2]={},off=0;
    for(int k=0;k<steps;k++){
        auto *q=d->qpos;
        double before[9];std::copy_n(q,9,before);
        double time=k*step;
        mj_step(model,d);
        double force[2]={},norm[2]={};
        for(int j=0;j<d->ncon;j++){
            const auto& c=d->contact[j];
            if(c.efc_address<0)continue;
            int a=c.geom[0],b=c.geom[1];
            bool swap=a>b;
            if(swap)std::swap(a,b);
            mjtNum local[6]={},world[3]={};mj_contactForce(model,d,j,local);
            if(local[0]<=0)continue;
            penetration=max(penetration,-c.dist);
            // Geometry order checked by cradle_init, not by a flight label.
            if(!((a==2&&b==4)||(a==3&&b==6))){forbidden=1;continue;}
            const int side=a-2;
            mju_mulMatTVec3(world,c.frame,local);
            double up=(swap?world[2]:-world[2])/G;
            force[side]+=up;
            norm[side]+=local[0]/G;
        }
        for(int j=0;j<2;j++){
            if(force[j]>.05&&first[j]<0.)first[j]=time;
            peak[j]=max(peak[j],norm[j]);
            drop=max(drop,abs(q[7+j]));
            lastRail[j]=force[j];
        }
        bool both=force[0]>.05&&force[1]>.05;
        good=both?good+1:0;
        if(k>=steps-50*stride)minLoad=min(minLoad,min(force[0],force[1]));
        if(first[0]>=0.||first[1]>=0.)rebound=max(rebound,d->qvel[2]);
        mjtNum R[9];mju_quat2Mat(R,q+3);
        off=max(off,std::hypot(q[0]+29.*R[2],q[1]+29.*R[5]));
        if(q[2]<76.)flat=1;
        if(recording&&k%stride==0){
            auto *target=recording+(k/stride)*row;
            target[0]=time;std::copy_n(before,9,target+1);
            target[10]=force[0];target[11]=force[1];target[12]=good*step;
            target[13]=forbidden;target[14]=peak[0];target[15]=peak[1];
        }
    }
    bool warning=false;
    for(int j=0;j<mjNWARNING;j++)warning=warning||d->warning[j].number;
    bool contacts=first[0]>=0&&first[1]>=0&&max(first[0],first[1])<=.75&&abs(first[0]-first[1])<=.50;
    bool retained=contacts&&good>=50*stride&&!flat&&!forbidden&&max(peak[0],peak[1])<=4.0
      &&drop<=1.10&&penetration<=.10&&rebound<=1.60&&off<=1.85&&!warning;
    double score[]={first[0],first[1],peak[0],peak[1],minLoad,good*step,drop,penetration,rebound,off,
            double(forbidden),double(contacts),double(retained),double(flat),double(warning)};
    std::copy_n(score,width-11,out+11);
    out[0]=entry&&retained;
}
}
API int cradle_init(const char* xml){
    for(int i=0;i<5;i++){
        if(bench::models[i])continue;
        char err[500]={};
        mjModel* m=mj_loadXML(xml,nullptr,err,sizeof(err));
        if(!m){std::fprintf(stderr,"%s",err);return 0;}
        const char* names[]={"tower","hull","port_pin","starboard_pin","port_rail","port_beam","starboard_rail","starboard_beam"};
        if(m->nq!=9||m->nv!=8||m->ngeom!=8)return 0;
        for(int j=0;j<8;j++)if(mj_name2id(m,mjOBJ_GEOM,names[j])!=j)return 0;
        if(i==1||i==2)m->opt.timestep/=(i==1?2:4);
        if(i==3)for(int j=0;j<m->ngeom;j++)m->geom_friction[3*j]=.23;
        if(i==4)for(int j=1;j<3;j++)m->jnt_stiffness[j]*=2;
        bench::models[i]=m;
    }
    return 1;
}
API void cradle_batch(int n,int num,int jobs,const double* w,const double* courses,const int* wiring,
    const double* fields,const int* kinds,const double* stream,const double* rules,int variants,
    double* results,double* benchOut,double* poses,double* recording){
    std::atomic<int> next{0};
    auto work=[&](){
        Seat seat;
        std::vector<double> log(1051*logN);
        std::vector<mjData*> ds;
        for(int v=0;v<variants;v++)ds.push_back(mj_makeData(bench::models[v]));
        while(true){
            int i=next++;
            if(i>=n)break;
            Environment env{courses+14*i,wiring+1050*i,fields+2*ticks*i,kinds[i]};
            for(int j=0;j<num;j++){
                int id=i*num+j;
                Branch b(seat,w,env,log.data(),1);
                b.run(env,rules+j*instructionN,(const Packet*)(stream+i*ticks*packetWidth),1,results+id*outN,log.data());
                auto *hand=poses+11*id;
                if(!bench::intercept(log.data(),b.f.frame+1,hand))continue;
                for(int v=0;v<variants;v++){
                    bench::bench(bench::models[v],ds[v],hand,benchOut+(variants*id+v)*bench::width,
                        recording?recording+(variants*id+v)*bench::saved*bench::row:nullptr);
                }
            }
        }
        for(int j=0;j<variants;j++)mj_deleteData(ds[j]);
    };
    std::vector<std::thread> pool;
    for(int i=0;i<min(jobs,n);i++)pool.emplace_back(work);
    for(auto& x:pool)x.join();
}
API int cradle_pose(int variant,const double* hand,double* stats,double *frames){
    if(variant<0||variant>=5||!bench::models[variant])return 0;
    auto* model=bench::models[variant];auto* d=mj_makeData(model);
    bench::bench(model,d,hand,stats,frames);mj_deleteData(d);
    return 1;
}
