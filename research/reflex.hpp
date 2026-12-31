// Four extra floats for testing are logged outside the existing flight state.
// The mode-9 duck can enable an extra learned motion. Neither the simulator's
// future nor an upstream prediction appears in this interface.
struct Reflex {
    Reaction estimate{};
    bool ready=false, use=false;
    void update(Act& action,const Pilot& pilot,const Observer& obs,Pair trim,
                int k,const double* cfg) {
        Act candidate=action;
        estimate.update(candidate,pilot,obs,trim,k,cfg+4+localN,7);
        if(k==6) {
            ready=true;
            const auto z=estimate.state;
            // cfg[2] limits change across the rails. cfg[3] rejects weak signals.
            use=abs(z.y)<=cfg[2] && z.dot(z)>=cfg[3]*cfg[3];
        }
        if(use)action=candidate;
    }
};
