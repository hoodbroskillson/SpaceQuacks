// Browser port: only the API around the flight core changes. The JavaScript
// host bridges these eight joints to the official @mujoco/mujoco WASM runtime.
#define EXP extern "C" __attribute__((visibility("default")))
extern "C" {
__attribute__((import_module("host"),import_name("reset"))) void host_reset();
__attribute__((import_module("host"),import_name("step"))) void host_step(int);
__attribute__((import_module("host"),import_name("exp"))) double xexp(double);
__attribute__((import_module("host"),import_name("cos"))) double xcos(double);
__attribute__((import_module("host"),import_name("sin"))) double xsin(double);
__attribute__((import_module("host"),import_name("tanh"))) double xtanh(double);
__attribute__((import_module("host"),import_name("log1p"))) double xlog1p(double);
void *memcpy(void *dest,const void *src,__SIZE_TYPE__ n){
    auto* d=(unsigned char*)dest;auto *s=(const unsigned char*)src;
    for(unsigned j=0;j<n;j++)d[j]=s[j];
    return dest;
}
void *memset(void *dest,int x,__SIZE_TYPE__ n){
    auto* d=(unsigned char*)dest;for(unsigned j=0;j<n;j++)d[j]=x;
    return dest;
}
}
namespace std{
    double exp(double x){return xexp(x);}
    double cos(double x){return xcos(x);}
    double sin(double x){return xsin(x);}
    double tanh(double x){return xtanh(x);}
    double log1p(double x){return xlog1p(x);}
    double sqrt(double x){return __builtin_sqrt(x);}
    double abs(double x){return __builtin_fabs(x);}
    template<typename T>T min(T a,T b){return a<b?a:b;}
    template<typename T>T max(T a,T b){return a>b?a:b;}
    template<typename T>T clamp(T x,T a,T b){return min(b,max(x,a));}
    template<typename T,typename U>void copy_n(T* a,int n,U* b){for(int i=0;i<n;i++)b[i]=a[i];}
    const double *max_element(const double *p,const double *end){auto *q=p;for(;p!=end;p++)if(*p>*q)q=p;return q;}
}
struct mjModel{};
struct mjData{
    double ctrl[4],qpos[8],actuator_force[4],efc_pos[3];
    int eq_active[2],nefc;
};
mjData bridge;
mjData* mj_makeData(mjModel*){return &bridge;}
void mj_deleteData(mjData*){}
void mj_resetData(mjModel*,mjData* d){
    *d=mjData{};d->eq_active[0]=d->eq_active[1]=1;d->nefc=3;host_reset();
}
void mj_step(mjModel*,mjData* d){host_step(d->eq_active[0]);}
