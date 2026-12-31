// Build after trace_build.py. The generated simulator is used without edits.
#include "trace.cpp"
#include "sweep.hpp"
API void sweep_segment(const double* test,double* out,int n){
 for(int i=0;i<n;i++){
    auto b=test+9*i;
    out[i]=sweep::segment({b[0],b[1],b[2]},{b[3],b[4],b[5]},{b[6],b[7],b[8]});
 }
}
API void sweep_frame(const double* test,double* out,int n,int old){
 for(int i=0;i<n;i++){
    sweep::State s(test+11*i);sweep::Body r(s);
    double a=sweep::angle(old?s.p.z-83.:r.clearance,old);
    auto g=sweep::separation(s,r,a);auto d=out+5*i;
    d[0]=g.value;d[1]=g.body;d[2]=g.box;d[3]=r.clearance;d[4]=a;
 }
}
API void sweep_trace(const double* trace,int n,int old,double* out){
 double f[11]={};
 bool valid=bench::intercept(trace,n,f);
 sweep::run(trace,n,valid?f:nullptr,old,out);
}
API void sweep_batch(int n,int num,int jobs,const double* w,const double* courses,const int* wiring,
    const double* fields,const int* kinds,const double* stream,const double* rules,
    double* results,double* summary,double* poses){
    std::atomic<int> next{0};
    auto work=[&](){
        Seat seat;
        std::vector<double> log(1051*logN);
        while(true){
            int i=next++;
            if(i>=n)break;
            Environment env{courses+14*i,wiring+1050*i,fields+2*ticks*i,kinds[i]};
            for(int j=0;j<num;j++){
                int id=i*num+j;
                Branch b(seat,w,env,log.data(),1);
                b.run(env,rules+j*instructionN,(const Packet*)(stream+i*ticks*packetWidth),1,results+id*outN,log.data());
                double* hand=poses+11*id;int count=b.f.frame+1;
                bool ok=bench::intercept(log.data(),count,hand);
                sweep::run(log.data(),count,ok?hand:nullptr,0,summary+sweep::size*id);
            }
        }
    };
    std::vector<std::thread> pool;
    for(int i=0;i<min(jobs,n);i++)pool.emplace_back(work);
    for(auto& x:pool)x.join();
}
