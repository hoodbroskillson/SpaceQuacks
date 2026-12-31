// Optional intervention interface. The archived simulator and learned pilot
// in core.cpp remain unchanged. A positive command is one immediate switch.
// 1, 2, 3 = quarter-turns. 4 restores the original map. 0 leaves it alone.
#include "core.cpp"
static inline void change(Flight &flight,int direction) {
    if (!flight.reason && direction>0 && direction<=4) {
        flight.c[12]=flight.frame;
        flight.c[13]=direction & 3;
    }
}
API int step_sequence(Live* chair,double x,double y,double p,int flip,int count,double *out) {
    change(chair->f,flip);
    return live_step(chair,x,y,p,0,count,out);
}
API int trace_sequence(const double* weights,const double* cases,int mode,const double* program,int count,double* out,double* stats) {
    Seat seat;
    Flight flight(seat,weights,cases,mode);
    int j=0;
    flight.save(out);
    while(!flight.reason) {
        if (j<count && int(program[2*j])==flight.frame) {
            change(flight,int(program[2*j+1]));
            ++j;
        }
        flight.step();
        flight.save(out+flight.frame*nframe);
    }
    Result result=flight.finish();
    std::memcpy(stats,&result,sizeof result);
    return flight.frame+1;
}
