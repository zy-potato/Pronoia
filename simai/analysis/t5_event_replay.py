#!/usr/bin/env python3
"""T5 fix plan, part C: replay one ECMP collision of a TR-M x T-ToR run from its instrumentation (no new simulation)
and estimate what the candidate changes would have done to it. Numbers of reports/2026-12-18-t5-fix-plan.md section 4.

Needs a run with PRONOIA_TRACE 2 and QLEN_MON_INTERVAL 1 (raw/pronoia_trace.txt, raw/pronoia_acks.txt,
raw/monitor/qlen.csv); default event: runs/202612/1218-rc1-pronoia-t5-verify/trm-tor-c2, spine12 -> ToR6 at 132.52 ms.

    python3 simai/analysis/t5_event_replay.py <run dir> <work dir>      # work dir: extracted windows (about 100 MB)

What it does:
  1. flows into the congested port: the flows into the rack whose forward one-way delay tracks the port's queue;
  2. replay: their packets (send times of the acked packets) enter a 400 Gb/s FIFO at send time + 2 hops + the
     upstream ToR->spine queue; checked against qlen.csv (the port) and pfc.csv (spine ingress pause);
  3. counterfactuals: the new flow under an in-flight window (C1), the other flows' cut brought forward to the first
     batch that shows rho > 1 (C2); the other flows' sends and the new flow's rate schedule otherwise as run (frozen);
  4. C3: the same batches decided with the 0.5-BDP ECN cap (marks: RED expectation at the delay each packet saw),
     with both ends capped (C3-a) and without a cap (C3-b); the m29 law re-derived from the trace columns.
These are first-order estimates for choosing candidates, not results: the law's reaction to a smaller queue is not
modelled. Decisions come from SimAI runs.
"""
import collections, os, statistics, subprocess, sys

RUN = sys.argv[1].rstrip("/")
RUN = next(p for p in (RUN + "/s1/raw", RUN + "/raw", RUN) if os.path.isfile(p + "/pronoia_trace.txt"))
WORK = sys.argv[2]
os.makedirs(WORK, exist_ok=True)
T_LO, T_HI = 132380000, 132620000            # ns, the event
PORT, UP = (164, 7), {"ToR2": (146, 29), "ToR5": (149, 29)}   # spine12 -> ToR6; source ToRs' uplinks to spine12
RACK = range(96, 112)                         # GPUs under ToR6
C_B = 400e9 / 8 / 1e9                         # bytes per ns at 400 Gb/s
FWD, HOP = 4324, 1081                         # cross-rack forward base delay; one hop (1 us + one 4096 B packet)
T0, D = 8324, 4162                            # cross-rack base RTT; target D = min(K_min / C, RTT_net / 2)
BDP = T0 * C_B


def node(ip):
    return (int(ip) >> 8) & 0xffff


def extract():
    """time windows of the big files (awk: the ACK file is about 5 GB)"""
    jobs = [("qlen.csv", f"awk -F, 'NR>1 && $1>={T_LO - 100000} && $1<={T_HI + 200000}' {RUN}/monitor/qlen.csv"),
            ("trace.txt", f"LC_ALL=C awk 'NR>1 {{t=$1+0; if(t>={T_LO - 400000} && t<={T_HI + 400000}) print; else if (t>{T_HI + 1000000}) exit}}' {RUN}/pronoia_trace.txt"),
            ("acks.txt", f"LC_ALL=C awk 'NR>1 {{t=$2+0; if(t>={T_LO - 600000} && t<={T_HI + 400000}) print; else if (t>{T_HI + 1000000}) exit}}' {RUN}/pronoia_acks.txt"),
            ("sp.txt", f"LC_ALL=C grep -E '^(S|P) ' {RUN}/pronoia_acks.txt")]
    for name, cmd in jobs:
        out = os.path.join(WORK, name)
        if not os.path.exists(out):
            subprocess.run(cmd + f" > {out}", shell=True, check=True)


extract()
Q = collections.defaultdict(dict)                       # (node, port) -> {us: bytes}
for l in open(os.path.join(WORK, "qlen.csv")):
    t, n, p, _, _, pb = l.split(",")
    Q[(int(n), int(p))][int(t) // 1000] = int(pb)


def qb(k, t):
    return Q[k].get(int(t) // 1000, 0)


# per-ACK records of flows into the rack: (send time, forward one-way queueing delay, ecn, acked bytes, reverse time)
ACKS = collections.defaultdict(list)
for l in open(os.path.join(WORK, "acks.txt")):
    f = l.split()
    if f[0] != "A":
        continue
    src, dst = int(f[2]), node(f[3])
    if dst in RACK and src // 16 != 6:
        now, ts, rev = int(f[1]), int(f[5]), int(f[8])
        ACKS[(src, dst, int(f[4]))].append((ts, max(0.0, (now - rev) - ts - FWD), int(f[6]), int(f[7]), rev, now))

# 1. which flows cross the port: their delay never falls well below the port's queueing delay while it is high
print("1. flows into rack 6 in the event; min(OWD - port queueing delay) while the port holds > 200 KB")
VIA = []
for k, v in sorted(ACKS.items()):
    w = [(ts, y) for ts, y, *_ in v if T_LO <= ts <= T_HI]
    res = [y - qb(PORT, ts + 2 * HOP) * 8 / 400 for ts, y in w if qb(PORT, ts + 2 * HOP) > 200000]
    if not res:
        continue
    via = min(res) > -3000
    VIA += [k] if via else []
    print(f"   {k[0]:3d} -> {k[1]:3d}  max OWD {max(y for _, y in w) / 1e3:5.1f} us  min diff {min(res) / 1e3:6.1f} us  {'via the port' if via else ''}")
SRC_UP = {k[0]: UP["ToR2"] if k[0] // 16 == 2 else UP["ToR5"] for k in VIA}


def arrive(src, ts):
    return ts + 2 * HOP + qb(SRC_UP[src], ts + HOP) / C_B


def pkts(k):
    return [(ts, a + 60 * ((a + 4095) // 4096)) for ts, y, e, a, rev, now in sorted(ACKS[k])]


def fifo(arrivals):
    free, res = 0, []
    for a, w, tag in sorted(arrivals):
        s = max(a, free)
        free = s + w / C_B
        res.append((a, s, free, w, tag))
    return res


def backlog(res, tags=None, lo=T_LO // 1000, hi=T_HI // 1000 + 20):
    out = {}
    for us in range(lo, hi):
        t, b = us * 1000, 0.0
        for a, s, f, w, tag in res:
            if (tags is None or tag in tags) and a <= t < f:
                b += w if t < s else w * (f - t) / (f - s)
        out[us] = b
    return out


# 2. replay as run
A = [(arrive(k[0], ts), w, k[0]) for k in VIA for ts, w in pkts(k) if T_LO - 80000 <= ts <= T_HI + 20000]
res = fifo(A)
bl = backlog(res)
print("\n2. replay vs qlen.csv (MB), 10-us steps:")
print("   " + "  ".join(f"{us}:{bl[us] / 1e6:.2f}/{qb(PORT, us * 1000) / 1e6:.2f}" for us in range(132400, 132620, 20)))
pk = max(bl, key=bl.get)
print(f"   peak {bl[pk] / 1e6:.2f} MB at {pk} us (qlen.csv {max(Q[PORT].values()) / 1e6:.2f} MB)")
buf = 3.2 * 3.125 * 1024 * 1024                   # a spine: 8 ports x 400G, 3.125 MB per Tbps (base.conf)
free0 = buf - 8 * 150000 - 8 * 4096               # minus PFC headroom (3 x rate x link delay) and reserve per port
print(f"   spine PFC threshold (free shared buffer >> 3): empty {free0 / 8 / 1e6:.2f} MB, with 1.6 MB in use {(free0 - 1.6e6) / 8 / 1e6:.2f} MB")
for l in open(os.path.join(RUN, "monitor", "pfc.csv")):
    v = l.strip().split(",")
    if v[0].isdigit() and T_LO <= int(v[0]) <= T_HI and v[-1] == "1":
        print(f"   PFC pause in pfc.csv: {int(v[0]) / 1e3:.1f} us, node {v[1]} port {v[3]} (ToR2 -> spine12)")
        break
newk = [k for k in VIA if min(ts for ts, *_ in ACKS[k] if ts >= T_LO + 90000) > T_LO + 90000]
NEW = newk[0][0] if newk else 35
t0, t1 = arrive(NEW, min(ts for ts, *_ in ACKS[newk[0]] if ts >= T_LO + 90000)) if newk else 132479700, pk * 1000
print(f"   bytes into the port from {t0 / 1e3:.1f} to {t1 / 1e3:.1f} us (the rise):")
for k in VIA:
    b = sum(w for a, w, s in A if s == k[0] and t0 <= a < t1)
    print(f"     {k[0]} -> {k[1]}: {b / 1e6:.3f} MB = {b / C_B / (t1 - t0):.2f} C")

# 3. counterfactuals for the new flow (35 -> 99, new QP, B = S, line rate) and the others' cut time
START = 132477570
SCHED = [(START, 1.0)]                            # the new flow's rates as the law set them (trace)
LATE = {}                                         # the others' cut in the rise: (time, new rate)
for l in open(os.path.join(WORK, "trace.txt")):
    f = l.split()
    now, k = int(f[0]), (int(f[1]), node(f[2]))
    if k == (NEW, 99) and START < now < T_HI:
        SCHED.append((now, float(f[20]) / 4e11))
    if k[0] != NEW and k[0] in SRC_UP and pk * 1000 - 10000 <= now <= pk * 1000 + 10000 and float(f[15]) > 1.3:
        LATE.setdefault(k[0], (now, float(f[20]) / 4e11, float(f[13]) / 4e11))
REV = statistics.median(rev for ts, y, e, a, rev, now in ACKS[(NEW, 99, 10000)] if ts >= START)
first_ack = min(now for ts, y, e, a, rev, now in ACKS[(NEW, 99, 10000)] if ts >= START)
print(f"\n3. new flow {NEW} -> 99: first packet {START / 1e3:.2f} us, first ACK {first_ack / 1e3:.2f} us, reverse time median {REV:.0f} ns")
print("   its rates (R/C) as run: " + ", ".join(f"{t / 1e3:.2f}: {r:.2f}" for t, r in SCHED))
print("   the others' cut in the rise (time, R/C, r/C): " + ", ".join(f"{s}: {t / 1e3:.2f} {r:.2f} {o:.2f}" for s, (t, r, o) in sorted(LATE.items())))
T_C2 = first_ack + D                              # the first batch of the others showing the rise closes about then


def rate_at(t):
    r = SCHED[0][1]
    for ts, x in SCHED:
        if t >= ts:
            r = x
    return r


def run(label, win=None, c2=None):
    O = []
    for k in VIA:
        if k[0] == NEW:
            continue
        tc, rn, ro = LATE.get(k[0], (0, 1, 1))
        keep = 0.0
        for ts, w in pkts(k):
            if not (T_LO - 80000 <= ts <= T_HI + 20000):
                continue
            if c2 is not None and c2 <= ts < tc:      # C2: the cut lands at c2 (thin the packets to the new rate)
                keep += rn / ro
                if keep < 1:
                    continue
                keep -= 1
            O.append((arrive(k[0], ts), w, k[0]))
    for ts, w in pkts((NEW, 99, 10000)):              # the new flow's earlier message (before START), as run
        if T_LO - 80000 <= ts < START:
            O.append((arrive(NEW, ts), w, NEW))
    O.sort()
    free, res, i, pend, ts = 0, [], 0, [], START
    W = 4156

    def enq(a, w, tag):
        nonlocal free
        s = max(a, free)
        free = s + w / C_B
        res.append((a, s, free, w, tag))
        return free
    while ts < T_HI + 20000:
        if win is not None:                           # self-clocked: wait for ACKs while in flight + 1 packet > window
            while sum(1 for x in pend if x > ts) * W + W > win(rate_at(ts)):
                ts = min(x for x in pend if x > ts)
        a = arrive(NEW, ts)
        while i < len(O) and O[i][0] <= a:
            enq(*O[i])
            i += 1
        pend.append(enq(a, W, NEW) + 2 * HOP + REV)
        pend = [x for x in pend if x > ts - 1]
        ts += W / (rate_at(ts) * C_B)
    while i < len(O):
        enq(*O[i])
        i += 1
    lo = START // 1000                                # the second rise only (the new flow's); the first (132.40 ms) is unchanged
    b, ing = backlog(res, lo=lo), backlog(res, tags={k[0] for k in VIA if k[0] // 16 == 2}, lo=lo)
    p, pi = max(b, key=b.get), max(ing, key=ing.get)
    print(f"   {label:44s} peak {b[p] / 1e6:.2f} MB at {p} us; > 0.5 MB {sum(v > 5e5 for v in b.values()):3d} us; "
          f"ToR2 ingress at spine12 max {ing[pi] / 1e6:.2f} MB")


print("   counterfactuals from the new flow's start on (others' sends and the new flow's rates frozen; first-order estimates):")
osc = lambda r: max(r * (T0 + D) * C_B, BDP)
run("C0 as run")
run("C1-a OSCAR window max(R (T0 + D), C T0)", win=osc)
run("C1-b HPCC window R T0 (VAR_WIN)", win=lambda r: r * T0 * C_B)
run("C1-c window R (T0 + D), no floor", win=lambda r: r * (T0 + D) * C_B)
run(f"C2 others cut at {T_C2 / 1e3:.1f} us", c2=T_C2)
run("C1-a + C2", win=osc, c2=T_C2)

# 4. C3: the same batches with the 0.5-BDP ECN cap
C, PKT = 400e9, 4156 * 8e9 / 400e9


def red(y, kmin, kmax, pmax=0.2):
    q = y * C / 8e9
    return 1.0 if q > kmax else (pmax * (q - kmin) / (kmax - kmin) if q > kmin else 0.0)


def capf(f, kmin, kmax, pmax=0.2):
    p = 1.0 if f >= pmax else f
    return float("inf") if p >= pmax else (kmin + p / pmax * (kmax - kmin)) * 8e9 / C


def m29(now, x1, y1, x2, y2, b0, r, Rold, ai, cap, Dt_, both=False):
    """PRONOIA_FAIR 29's decision from one batch (rdma-hw.cc HandleAckPronoia); both: C3-a (both ends capped)"""
    d = min(y2, cap)
    if both:
        y1 = min(y1, cap)
        rho = 1.0 if x2 <= x1 else 1 + (d - y1) / (x2 - x1)
    else:
        rho = 1.0 if (y1 > cap or y2 > cap or x2 <= x1) else 1 + (d - y1) / (x2 - x1)
    dy = d - y1
    rho_m = rho if rho == 1.0 and not both else 1 + (max(0, dy - PKT) if dy > 0 else min(0, dy + PKT)) / max(1, x2 - x1)
    rho = max(rho, r / C)
    T = now - b0
    s = r / (rho * C)
    Di = PKT + (Dt_ - PKT) * (1 - s)
    dq = max(0.0, d + (max(rho_m, r / C) - 1) * (now - x2))
    Dt = Di if dq <= Dt_ else Dt_
    u = 1 + (Dt - dq) / (T - d + max(Dt, dq) + (now - x2))
    if d <= PKT:
        u = 1 + (Dt_ - d) / (T - d + Dt_)
    R = u * r / rho
    R = max(Rold, R) + ai if u >= max(1, rho) else R + ai   # m27-29: the a C term on every update (trace column ai)
    return min(C, max(1e9, R))


print("\n4. C3: batches of the flows via the port, R/C as run (HPCC-paper ECN) and with the 0.5-BDP cap "
      "(K_min 200 KB, K_max 800 KB, P_max 0.2); rows where any differs by > 0.02")
print("   batch            y1 -> y2 (us)  f     cap   | run  re-derived | 0.5 BDP as is  C3-a both capped  C3-b no cap")
viaset = {(k[0], k[1]) for k in VIA}
for l in open(os.path.join(WORK, "trace.txt")):
    f = l.split()
    now, k = int(f[0]), (int(f[1]), node(f[2]))
    if k not in viaset or not (T_LO <= now <= T_HI):
        continue
    x1, y1, x2, y2, b0 = int(f[6]), float(f[7]), int(f[8]), float(f[9]), int(f[10])
    r, Rold, R, ai = float(f[13]), float(f[19]), float(f[20]), float(f[22])
    cap_run = float(f[11]) if float(f[11]) > 0 else float("inf")
    yb = [y for ts, y, *_ in ACKS[next(q for q in VIA if q[:2] == k)] if x1 <= ts <= x2]
    fr = sum(red(y, 200000, 800000) for y in yb) / max(1, len(yb))
    cap = capf(fr, 200000, 800000)
    re = m29(now, x1, y1, x2, y2, b0, r, Rold, ai, cap_run, D)
    a, b, c = (m29(now, x1, y1, x2, y2, b0, r, Rold, ai, cap, 4000), m29(now, x1, y1, x2, y2, b0, r, Rold, ai, cap, 4000, both=True),
               m29(now, x1, y1, x2, y2, b0, r, Rold, ai, float("inf"), 4000))
    if max(abs(a - c), abs(b - c), abs(a - R)) / C > 0.02:
        print(f"   {now / 1e3:.2f} {k[0]:2d}->{k[1]:3d}  {y1 / 1e3:4.1f} -> {y2 / 1e3:4.1f}  {fr:.2f} {cap / 1e3 if cap < 1e17 else float('inf'):5.1f} | "
              f"{R / C:.2f} {re / C:.2f}       | {a / C:.2f}           {b / C:.2f}              {c / C:.2f}")

# 5. B: posts of B = S messages to an idle QP (restarts at line rate under PRONOIA_COLL_PRIOR 1, 2), whole run
P, NEWQP = [], collections.Counter()
for l in open(os.path.join(WORK, "sp.txt")):
    f = l.split()
    if f[0] == "S":
        NEWQP["B > S" if int(f[12]) > int(f[11]) else "B = S"] += 1
    elif f[0] == "P":
        NEWQP[f"post {'idle' if f[5] == '1' else 'busy'} {'B > S' if int(f[7]) > int(f[6]) else 'B = S'}"] += 1
        if f[5] == "1" and f[6] == f[7]:
            P.append((int(f[1]), (int(f[2]), int(f[3]), int(f[4]))))
P.sort()
print("\n5. B: new QPs and posts by prior (whole run):", dict(NEWQP))
last, pend, after, j, tot, hi = {}, {}, [], 0, 0, 0
with open(os.path.join(RUN, "pronoia_trace.txt")) as fh:
    next(fh)
    for l in fh:
        f = l.split()
        t, k = int(f[0]), (int(f[1]), int(f[2]), int(f[3]))
        while j < len(P) and P[j][0] <= t:
            pend[P[j][1]] = last.get(P[j][1])
            j += 1
        rho = float(f[15])
        tot += 1
        hi += rho > 1.3
        if k in pend:
            prev = pend.pop(k)
            after.append((prev[1] / 4e11 if prev else None, rho, prev[0] if prev else None, t))
        last[k] = (t, float(f[20]))
n = len(after)
rs = sorted(a[0] for a in after if a[0] is not None)
low = [a for a in after if a[0] is not None and a[0] < 0.5]
print(f"   idle B = S restarts with a later batch: {n}; R/C the loop had learnt before: P10 {rs[len(rs) // 10]:.2f} "
      f"P50 {rs[len(rs) // 2]:.2f}; first batch after the restart with rho > 1.3: {100 * sum(a[1] > 1.3 for a in after) / n:.1f}% "
      f"(all batches {100 * hi / tot:.2f}%); restarts from R < 0.5 C: {len(low)}, of these rho > 1.3 next: {sum(a[1] > 1.3 for a in low)}")
