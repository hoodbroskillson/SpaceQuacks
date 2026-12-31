double weights[nweights],conditions[ncase],row[nframe],stats[nstat];
alignas(Seat) unsigned char chair[sizeof(Seat)];
alignas(Flight) unsigned char storage[sizeof(Flight)];
void* operator new(__SIZE_TYPE__,void* p){return p;}
Flight* game;
EXP double* inputs(){return weights;}
EXP double* course(){return conditions;}
EXP double* buffer(){return bridge.ctrl;}
EXP double* rowptr(){return row;}
EXP void begin(int mode){
    Seat* seat=new(chair)Seat();
    game=new(storage) Flight(*seat,weights,conditions,mode);
    game->save(row);
}
EXP int step(double x,double y,double p,int flip){
    if(!game->reason&&flip>0&&flip<=4){game->c[12]=game->frame;game->c[13]=flip&3;}
    if(!game->reason)game->step({{x,y},p});
    game->save(row);
    return game->reason;
}
EXP double* summary(){
    auto result=game->finish();
    memcpy(stats,&result,sizeof(result));return stats;
}
