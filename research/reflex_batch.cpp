// All arms have the exact same pre-5 m schedule. Fast training temporarily
// branches there. Scored panels and the reference check always start over.
API void reflex_batch(int n,int m,int jobs,const double* w,const double* courses,const int* wiring,
    const double* fields,const int* kinds,const double* stream,const double* rules,const double* extra,
    int settings,int reuse,double* results,double* contact,double* summary,double* hands,double* obs,double* traces){
    std::atomic<int> next{0};
    auto work=[&](){
        Seat seat;
        std::vector<double> scratch(1051*logN);
        std::vector<mjData*> states;
        for(int j=0;j<settings;++j)states.push_back(mj_makeData(bench::models[j]));
        mjData* save=reuse?mj_makeData(rig):nullptr;
        while(true){
            int i=next++;if(i>=n)break;
            Environment env{courses+14*i,wiring+1050*i,fields+2*ticks*i,kinds[i]};
            auto fly=[&](int j, Branch& b,double* raw){
                int id=i*m+j;
                auto* cfg=rules+j*instructionN;
                b.run(env,cfg,(const Packet*)(stream+i*ticks*packetWidth),1,results+id*outN,raw);
                auto* row=obs+id*4;
                row[0]=b.guard.estimate.state.x;row[1]=b.guard.estimate.state.y;
                row[2]=b.guard.ready;row[3]=b.guard.use;
                double* hand=hands+11*id;
                bool ok=bench::intercept(raw,b.f.frame+1,hand);
                sweep::run(raw,b.f.frame+1,ok?hand:nullptr,0,summary+sweep::size*id);
                if(!ok)return;
                for(int q=0;q<settings;q++)
                    bench::bench(bench::models[q],states[q],hand,contact+(settings*id+q)*bench::width,nullptr);
            };
            if(reuse){
                Branch base(seat,w,env,scratch.data(),1,extra);
                mj_copyData(save,rig,seat.d);
                for(int j=0;j<m;++j){
                    if(j)mj_copyData(seat.d,rig,save);
                    Branch b=base;
                    fly(j,b,scratch.data());
                }
            }else{
                for(int j=0;j<m;++j){
                    auto* raw=traces?traces+(i*m+j)*1051*logN:scratch.data();
                    Branch b(seat,w,env,raw,1,extra);
                    fly(j,b,raw);
                }
            }
        }
        if(save)mj_deleteData(save);
        for(auto* s:states)mj_deleteData(s);
    };
    std::vector<std::thread> pool;
    for(int i=0;i<min(jobs,n);i++)pool.emplace_back(work);
    for(auto& x:pool)x.join();
}
