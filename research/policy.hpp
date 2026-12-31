// This file is deliberately ignorant of course records, true wind, scoring,
// flight schedules and the simulator class. Only delivered observations enter.
constexpr int leads=7, packetWidth=4+2*leads, localN=12, previewN=10, paramN=localN+previewN;
constexpr int instructionN=4+paramN, ticks=270;
struct Packet {
    double sample, complete, delivered, health;
    double x[2*leads]; // prediction of the changing component, 0 ... 1.2 s
    Pair at(int i)const{return {x[2*i],x[2*i+1]};}
    bool valid(int k,int limit)const{
        return sample>=-90 && sample<=complete && complete<=delivered && delivered<=k
             && sample==int(sample) && delivered==int(delivered) && complete==int(complete)
             && k-sample<=limit && health>=1 && health<=3 && health==int(health);
    }
};
static_assert(sizeof(Packet)==packetWidth*sizeof(double));
// The finite group is fixed from visible, pre-action packet metadata.
// The policy never takes the final error, current load or a weather id as input.
int groupOf(const Packet& p){
    if(!p.valid(0,12))return 0;
    if(p.health>=3 && -p.sample<=6)return 1;
    if(p.health>=2 && -p.sample<=10)return 2;
    return 3;
}
bool permit(const Packet& p,int mask,int domain){
    int group=groupOf(p);
    return domain==0 && group>0 && (mask&(1<<(group-1)))!=0;
}

struct Observer {
    Pair mean{},fast{},instant{};
    // Invert accelerations using past readings. The motor gain and true
    // steering transformation are NOT observed. Use our own wiring estimate.
    void update(World a,World b,Pair measured,int estimatedMap){
        auto u=measured.rot(estimatedMap);
        Pair axis=b.tilt-u*.047;
        double theta=axis.norm();
        double vertical=(b.w-a.w)/dt+9.81+.00052*a.w*abs(a.w);
        double thrust=vertical/max(.35,std::cos(theta));
        Pair prop=axis*(thrust*(theta>1e-6?std::sin(theta)/theta:1.));
        Pair raw=(b.vel-a.vel)*(1./dt)+a.vel*.034-prop;
        instant={clamp(raw.x,-7.,7.),clamp(raw.y,-7.,7.)};
        mean=mean*.975+instant*.025;
        fast=fast*.52+instant*.48;
    }
};
struct Control {
    // Pilot #58 holds its own recurrent wiring head throughout the episode.
    // 'eta' uses a scheduled crossing, never the realized crossing time.
    static Act local(const Pilot& pilot,World s,Pair handle,double pedal,
                     const Observer& obs,Pair trim,int k,const double* a){
        Act base=pilot.think(s,handle,pedal);
        double t=3.5-k*dt;
        double middle=clamp((2.4-t)/1.45,0.,1.);
        double end=clamp((1.05-t)/.85,0.,1.);
        double ramp=min(1.,(1.+k)*.04);
        Pair local=obs.fast-trim;
        Pair r=trim*(a[0]+middle*a[1]+end*a[2])
             +local*(a[3]+middle*a[4]+end*a[5])
             +(obs.fast-obs.mean)*a[6]
             +s.vel*(a[7]+end*a[8])+s.pins()*(a[9]+end*a[10])
             +s.rate*(end*a[11]);
        base.muscles=base.muscles+(r*ramp).rot(-pilot.map);
        return base;
    }
    static Act decide(const Pilot& pilot,World s,Pair handle,double pedal,
                      const Observer& obs,Pair trim,int k,const double* a,
                      const Packet* fresh){
        Act out=local(pilot,s,handle,pedal,obs,trim,k,a);
        if(fresh){
            const double* b=a+localN;
            double t=3.50-k*dt;
            Pair delta{};
            for(int i=0;i<leads;++i){
                double ahead=.2*i, until=t-ahead;
                double window=clamp((until+.17)/.34,0.,1.);
                double close=clamp((1.45-until)/1.25,0.,1.);
                double weight=b[i]+close*(b[7]+b[8]*ahead)+b[9]*clamp(1.-abs(until)*2.,0.,1.);
                delta=delta+fresh->at(i)*(window*weight);
            }
            out.muscles=out.muscles+delta.rot(-pilot.map);
        }
        out.muscles={clamp(out.muscles.x,-1.,1.),clamp(out.muscles.y,-1.,1.)};
        return out;
    }
};
