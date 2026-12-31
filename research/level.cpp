// Same game, one extra steering term. Run from reset so that policy changes
// really change the approach and the actual time of the 5 m crossing.
#include "sweep.hpp"
API void level_batch(int n,int num,int jobs,const double* w,const double* courses,const int* wiring,
    const double* fields,const int* kinds,const double* stream,const double* rules,const double* extra,
    int settings,int check,double* results,double* contact,double* summary,double* hands,double* traces){
    std::atomic<int> next{0};
    auto work=[&](){
        Seat seat;std::vector<double> log(1051*logN);
        std::vector<mjData*> states;
        for(int mode=0;mode<settings;mode++)states.push_back(mj_makeData(bench::models[mode]));
        while(true){
            int i=next++;if(i>=n)break;
            Environment env{courses+14*i,wiring+1050*i,fields+2*ticks*i,kinds[i]};
            for(int j=0;j<num;j++){
                int id=i*num+j;
                auto* raw=traces?traces+id*1051*logN:log.data();
                Branch b(seat,w,env,raw,1,extra+j*Level::width);
                b.run(env,rules+j*instructionN,(const Packet*)(stream+i*ticks*packetWidth),1,results+id*outN,raw);
                double* hand=hands+11*id;
                bool ok=bench::intercept(raw,b.f.frame+1,hand);
                if(check)sweep::run(raw,b.f.frame+1,ok?hand:nullptr,0,summary+sweep::size*id);
                if(!ok)continue;
                for(int mode=0;mode<settings;mode++)
                    bench::bench(bench::models[mode],states[mode],hand,contact+(settings*id+mode)*bench::width,nullptr);
            }
        }
        for(auto* s:states)mj_deleteData(s);
    };
    std::vector<std::thread> pool;
    for(int i=0;i<min(jobs,n);i++)pool.emplace_back(work);
    for(auto& x:pool)x.join();
}
