"""An independent check of how OSCAR's control law was read: replays it (as read from the authors' rocev2-oscar.cc) on
the per-packet samples (send time, RTT, ACK time) that the authors' simulator records for the long flow of fig9b
(ccStats.delay with detailedSenderStats), and prints every rate change. The output must equal ccStats.rate of the same
run, value for value (it does: 26 of 26 changes, README). Window ratio at send = packets in flight (sent, this one
included, minus acknowledged before this send) / target BDP in packets.
    python3 replay_oscar.py <authors' output fig9b JSON> [base RTT ns, default 12179]"""
import json, sys, bisect
def replay(samples, base, tau, ai, hai, C, pkt, Q, t_lo=0, t_hi=1e12, start=1.0, minr=0.001, verbose=True):
    sends=[s for s,_,_ in samples]; acks=sorted(a for _,_,a in samples)
    target=base+Q*8/C*1e9
    tgt_pkts=target*1e-9*C/8/pkt
    n=0;sx=sy=sxx=sxy=sr=0;tsu=0;ws=0;ratio=start;out=[]
    for i,(ts,dly,now) in enumerate(samples):
        inflight=(i+1)-bisect.bisect_right(acks,ts)   # acked strictly before or at send
        wr=inflight/tgt_pkts
        sx+=ts;sy+=dly;sxx+=ts*ts;sxy+=ts*dly;sr+=wr;n+=1
        if tsu==0: tsu=ts+tau; ws=ts
        calc=False
        if ts>tsu and n>=3:
            we=ts;den=n*sxx-sx*sx;k=(n*sxy-sx*sy)/den if den else 0;avg=sy/n;avgR=sr/n
            orc=n*pkt*8/((we-ws)/1e9)/C
            if we-ws>3*tau:k=0;orc=0
            calc=True;n=0;sx=sy=sxx=sxy=sr=0;tsu=0
        cur=ratio
        if calc and avg<base+1000: cur=min(1,cur+hai)
        elif calc:
            k=max(k,-0.9);scale=target/avg;bg=orc/(1+k);bd=avgR*scale
            if avg<base+1000: bd=orc*scale;bg=bd
            if orc==0 and k==0: bg=bd
            cur=max(bg,bd) if avg<target-500 else min(bg,bd)
            cur=min(1,cur+ai)
        cur=max(minr,cur)
        if cur!=ratio:
            ratio=cur; out.append((now,ratio))
            if verbose and t_lo<=now<=t_hi: print(f'{now/1e3:8.2f} {ratio*100:7.2f}')
    return out
if __name__=='__main__':
    d=json.load(open(sys.argv[1]))
    dl=d['flowStatistics'][0]['ccStats']['delay']
    smp=[(x['sendTimeNs']-1e8,x['delayNs'],x['recvTimeNs']-1e8) for x in dl]
    replay(smp, base=float(sys.argv[2]) if len(sys.argv) > 2 else 12179, tau=5000, ai=0.0012, hai=0.01, C=100e9, pkt=1060, Q=75000)
