// Standalone browser runner. Same observer, gate, policy, traces and scoring.
double stormField[ticks*2], stormSettings[instructionN], stormOutput[outN];
int stormWiring[maxSteps];
Packet stormPackets[ticks];
double stormTrace[(maxSteps+1)*logN];
EXP double* fieldptr(){return stormField;}
EXP int* wireptr(){return stormWiring;}
EXP Packet* packetptr(){return stormPackets;}
EXP double* configptr(){return stormSettings;}
EXP double* resultptr(){return stormOutput;}
EXP double* traceptr(){return stormTrace;}
EXP int profile(){return groupOf(stormPackets[0]);}
EXP int authorized(int mask,int domain){return permit(stormPackets[0],mask,domain);}
EXP int simulate(int kind,int sub){
    Seat seat;
    Environment env{conditions,stormWiring,stormField,kind};
    Branch flight(seat,weights,env,stormTrace,sub);
    flight.run(env,stormSettings,stormPackets,sub,stormOutput,stormTrace);
    return flight.f.frame+1;
}
