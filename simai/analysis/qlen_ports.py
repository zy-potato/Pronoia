#!/usr/bin/env python3
"""Where the queues build (T5 diagnosis): per switch port of a T-ToR_128g / T-RO51_128g run, the highest queue and its
time, the number of 1-us samples above 0.5 MB by port class (ToR->spine, spine->ToR, ToR->GPU), and the PFC pauses by
paused port. Needs the run's raw/monitor (qlen.csv at QLEN_MON_INTERVAL 1, ports.csv, pfc.csv). Switch ids 144-151 are
the leaves (ToR / ASW), 152-167 the spines (PSW).

    python3 simai/analysis/qlen_ports.py <run dir>
"""
import sys, csv, collections
run = sys.argv[1].rstrip("/")
peer={}
for r in csv.DictReader(open(run+"/raw/monitor/ports.csv")):
    peer[(int(r['node']),int(r['port']))]=(int(r['peer']),r['kind'])
def kind(n,p):
    pe,k=peer[(n,p)]
    if n<152 and pe<128: return f"ToR{n-144}->GPU{pe}"
    if n<152: return f"ToR{n-144}->spine{pe-152}"
    return f"spine{n-152}->ToR{pe-144}"
best=collections.defaultdict(lambda:(0,0))
over=collections.Counter()
with open(run+"/raw/monitor/qlen.csv") as f:
    next(f)
    for l in f:
        t,n,p,q,b,pb=l.split(',')
        n=int(n); b=int(pb)
        if n<144: continue
        p=int(p); k=kind(n,p)
        cls=k.split('->')[0][:3]+'->'+k.split('->')[1][:3]
        if b>best[k][0]: best[k]=(b,int(t))
        if b>500000: over[cls]+=1
top=sorted(best.items(),key=lambda x:-x[1][0])[:8]
print(run, "top ports:", "; ".join(f"{k} {v[0]/1e6:.2f}MB@{v[1]/1e6:.2f}ms" for k,v in top))
print("   samples (1us) >0.5MB by port class:", dict(over))
pf=collections.Counter()
for r in csv.DictReader(open(run+"/raw/monitor/pfc.csv")):
    if r['type']=='1': pf[kind(int(r['node']),int(r['port'])) if int(r['node'])>=144 else f"host{r['node']}"]+=1
print("   PFC pauses by port:", dict(pf.most_common(6)))
