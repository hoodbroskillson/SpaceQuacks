// Extra learned trim for the seated game pilot. Uses the measured observer
// state and current height or elapsed decision index. No world, gate,
// impact time, contact score or future weather is passed in.
struct Level {
    // 14 learned values, followed by an external schedule selector.
    static constexpr int width=15;
    static double before(double h,const double* a){
        constexpr double knots[]={5.,6.5,9.,13.,18.,26.,39.,59.,91.};
        if(a[14]!=0.||h>=91.)return 0.;
        if(h<=5.)return a[0];
        for(int i=0;i<8;i++)if(h<=knots[i+1]){
            double u=(h-knots[i])/(knots[i+1]-knots[i]);
            return a[i]*(1.-u)+(i==7?0.:a[i+1])*u;
        }
        return 0.;
    }
    static double after(int k,const double* a){
        if(a[14]!=0.){
            double u=clamp(k*13./105.,0.,13.);
            int i=min(12,int(u));
            return (1.-(u-i))*a[i]+(u-i)*a[i+1];
        }
        int j=min(4,k/21);double x=clamp(k/21.-j,0.,1.);
        return (1.-x)*a[j+8]+x*a[j+9];
    }
    static void apply(Act& u,const Pilot& brain,Pair mean,double strength){
        Pair d=mean.rot(-brain.map)*strength;
        u.muscles.x=clamp(u.muscles.x+d.x,-1.,1.);
        u.muscles.y=clamp(u.muscles.y+d.y,-1.,1.);
    }
};
