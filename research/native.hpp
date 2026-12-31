// The copied branch contains the entire pilot and estimator. mj_copyData
// additionally restores integrator warm starts, constraints and controls.
API void experiment(int n,int arms,int nsrc,int workers,int sub,const double* w,
        const double* courses,const int* swaps,const double* field,const int* kinds,
        const double* streams,const double* settings,double* results,double* trace){
    std::atomic<int> next{0};
    auto work=[&](){
        Seat live,backup;
        while(true){
            int i=next++;
            if(i>=n)break;
            Environment env{courses+i*ncase,swaps+i*maxSteps,field+i*ticks*2,kinds[i]};
            Branch origin(live,w,env,trace,sub);
            if(arms>1)mj_copyData(backup.d,rig,live.d);
            for(int j=0;j<arms;++j){
                if(j>0)mj_copyData(live.d,rig,backup.d);
                int id=i*arms+j;
                auto* cfg=settings+id*instructionN;
                auto* packets=(const Packet*)(streams+(i*nsrc+int(cfg[1]))*ticks*packetWidth);
                Branch trial=origin;
                trial.run(env,cfg,packets,sub,results+id*outN,trace);
            }
        }
    };
    std::vector<std::thread> pool;
    for(int i=0;i<min(n,workers);++i)pool.emplace_back(work);
    for(auto& t:pool)t.join();
}
