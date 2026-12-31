// Operates only on a past change of the estimated acceleration. The initial
// trim and all k=0 actions are identical to Level. The ten values are local
// coefficients. Neither mode reads from an upstream packet or the world.
struct Reaction {
    Pair state{};
    void update(Act& action, const Pilot& brain, const Observer& obs, Pair trim,
                int k, const double* weights, int mode) {
        if(k<1 || (mode!=7 && mode!=8))return;
        // The 120 ms window averages the completed six 20 ms steps.
        // Mode 7 keeps that result. Mode 8 continues exponential smoothing.
        if(k<=6 || mode==8){
            Pair sample=obs.instant-trim;
            double t=1./double(min(6,k));
            state=state*(1.-t)+sample*t;
        }
        if(k<6)return;
        double position=clamp((k-6)/12.,0.,9.);
        int i=min(8,int(position));
        double u=position-i;
        double gain=weights[i]*(1.-u)+weights[i+1]*u;
        Level::apply(action,brain,state,gain);
    }
};
