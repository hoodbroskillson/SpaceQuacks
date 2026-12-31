// Exploratory, prospective follow-up. Compare each 0-lead forecast to
// the observer reading that becomes available at the END of that tick.
// No controller divergence during collection. Decide once at t=400 ms.
struct Monitor {
    int n=0;
    double xy=0, xx=0, yy=0;
    void add(Pair predicted,Pair sensed){
        ++n;
        xy+=predicted.dot(sensed);
        xx+=predicted.dot(predicted);
        yy+=sensed.dot(sensed);
    }
    bool consistent()const{
        return n>=14 && xx>=.0004*n && yy>=.0004*n &&
               xx<=16.*yy && yy<=16.*xx && xy>0 && 4.*xy*xy>=xx*yy;
    }
};
