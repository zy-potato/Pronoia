#!/usr/bin/env python3
"""All-to-All waves at each receiver (T5): for TR-M's EP All-to-All (SimCCL splits every rank's data evenly over its 7
peers on other servers: flows of 14967808 or 29028352 B), every receiver gets its waves of 7 flows one after the other;
the flows of one size into one receiver, sorted by start time, are cut into waves of 7. Per wave: span = last end -
first start (the receiver's view of the collective's completion), end spread = last end - first end; ideal = the
wave's bytes on the wire (60 B per 4096 B payload) at 400 Gb/s. Prints mean, P50, P99, max over all waves (ms).

    python3 simai/analysis/a2a_waves.py <run dir> [...]
"""
import sys, collections, statistics
def node(h): ip=int(h,16)-0x0b000001; return (ip>>16)*256+((ip>>8)&0xff)
for run in sys.argv[1:]:
    g=collections.defaultdict(list)
    for l in open(run+"/raw/fct.txt"):
        v=l.split(); size=int(v[4])
        if size not in (14967808, 29028352): continue
        s,d=node(v[0]),node(v[1])
        if s//8==d//8: continue
        g[(d,size)].append((int(v[5]),int(v[5])+int(v[6])))
    spreads=[]; spans=[]; ideal=[]
    for (d,size),fl in g.items():
        fl.sort(); cl=[fl[i:i+7] for i in range(0,len(fl),7)]
        assert len(fl)%7==0
        for c in cl:
            if len(c)!=7: continue
            ends=[e for _,e in c]; st=min(s for s,_ in c)
            spans.append((max(ends)-st)/1e6); spreads.append((max(ends)-min(ends))/1e6)
            B=7*size; ideal.append((B+(-(-B//4096))*60)*8/400e9*1e3)
    q=lambda x,p: sorted(x)[min(len(x)-1,int(p*len(x)))]
    print(f"{run.rstrip('/').split('/')[-2]:<22} waves {len(spans)}  span mean {statistics.mean(spans):.3f} P50 {q(spans,.5):.3f} "
          f"P99 {q(spans,.99):.3f} max {max(spans):.3f} ms (ideal {statistics.mean(ideal):.3f})  end spread mean "
          f"{statistics.mean(spreads):.3f} P99 {q(spreads,.99):.3f} ms")
