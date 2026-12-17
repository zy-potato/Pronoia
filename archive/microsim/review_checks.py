#!/usr/bin/env python3
"""Stage-1 review checks of the reference control law (src/reference/pronoia.py), micro-model ONLY.

Packet-level, event-driven: flows paced by their Pronoia rate cross a chain of store-and-forward links (FIFO,
RED/ECN marked at dequeue from the bytes still queued, as SimAI SwitchNotifyDequeue + ShouldSendCN); per-packet
ACKs return on an uncongested reverse path (ACK_HIGH_PRIO 1). Unlike pronoia_microsim.py, each flow has its own
propagation delay (RTT fairness) and path (several bottlenecks in series). No PFC, infinite buffers.

  python3 microsim/review_checks.py stability | rtt | multihop | ecn | all          (stage 1, law as designed)
  python3 microsim/review_checks.py fair [--jobs n]                                  (stage 3: candidates b, c vs. the law)
  python3 microsim/review_checks.py fair-diag [--jobs n]     (stage 3 diagnostics: pacing jitter; (c) with a C per estimate)

All numbers are micro-model outputs (logic checks), never SimAI results.
"""
import collections
import heapq
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "src", "reference"))
from pronoia import Pronoia  # noqa: E402

PKT = 4096                  # bytes on the wire per packet
GBPS = 1e9
SEED = 1                    # RED marking and pacing jitter
JITTER = 0.0                # harness only: each pacing gap is scaled by 1 + U(-JITTER, JITTER) (0: exact pacing, as SimAI)
BASE_RTT = "pair"           # harness only: "pair" gives each flow its own path's RTT0; "max" gives every flow the largest
                            # (what SimAI did before PRONOIA_PAIR_RTT: the platform forces GLOBAL_T 1, stage 4)


class Link:
    def __init__(self, C, kmin, kmax, pmax, prop_ns):
        self.C, self.kmin, self.kmax, self.pmax, self.prop = C, kmin, kmax, pmax, prop_ns
        self.q = []             # queued packets (FIFO)
        self.qbytes = 0
        self.busy = False
        self.maxq = 0
        self.trace = []         # (t, queued bytes) at each arrival


class Flow:
    def __init__(self, fid, path, C, start_ns, size, B, kmin, kmax, pmax, extra_prop_ns=0.0, prior=None, fair=0):
        self.fid, self.path, self.start, self.size = fid, path, start_ns, size
        self.extra = extra_prop_ns
        self.prior = prior      # (S, B) given to start(), overriding (size, B); for long-lived flows
        self.fair = fair        # Pronoia(fair=...): 0 the law as designed, 1 candidate (b), 2 candidate (c)
        self.sent = self.acked = 0
        self.fct = None
        self.B = B
        self.ctl_args = (C, kmin, kmax, pmax)
        self.updates = []       # (t, R, batch size n)
        self.rev_ns = 0.0       # extra reverse-path (ACK) delay, constant (stage 4: robustness to reverse delay, D2)
        self.last_ack = 0.0


def simulate(links, flows, sim_ns, seed=None):
    rng = random.Random(SEED if seed is None else seed)
    ev = []
    seq = 0

    def push(t, kind, *a):
        nonlocal seq
        heapq.heappush(ev, (t, seq, kind, a)); seq += 1

    for f in flows:
        # base RTT as SimAI pairRtt: one serialization per hop plus propagation both ways
        ser = sum(PKT * 8e9 / links[h].C for h in f.path)
        prop = sum(links[h].prop for h in f.path) + f.extra
        f.rtt0 = ser + 2 * prop
        C, kmin, kmax, pmax = f.ctl_args
        f.ctl = Pronoia(C, f.rtt0, kmin, kmax, pmax, PKT, fair=f.fair)
        f.R0 = f.ctl.start(f.start, *(f.prior or (f.size if f.size else 10 ** 12, f.B)))
        f.prop_back = prop
        push(f.start, "send", f)
    if BASE_RTT == "max":
        big = max(f.rtt0 for f in flows)
        for f in flows:
            f.ctl.rtt0, f.ctl.W = big, f.ctl.W_RTT * big

    def link_arrive(t, h, pkt):
        L = links[h]
        L.q.append(pkt); L.qbytes += PKT
        L.maxq = max(L.maxq, L.qbytes); L.trace.append((t, L.qbytes))
        if not L.busy:
            L.busy = True
            push(t + PKT * 8e9 / L.C, "deq", h)

    while ev:
        t, _, kind, a = heapq.heappop(ev)
        if t > sim_ns:
            break
        if kind == "send":
            f = a[0]
            if f.size is not None and f.sent >= f.size:
                continue
            f.sent += PKT
            pkt = dict(f=f, ts=t, hop=0, ecn=False)
            push(t + links[f.path[0]].prop + (f.extra if len(f.path) == 1 else 0), "arr", pkt)
            gap = PKT * 8e9 / f.ctl.R
            push(t + (gap * (1 + JITTER * (2 * rng.random() - 1)) if JITTER else gap), "send", f)
        elif kind == "arr":
            pkt = a[0]
            link_arrive(t, pkt["f"].path[pkt["hop"]], pkt)
        elif kind == "deq":
            h = a[0]; L = links[h]
            pkt = L.q.pop(0); L.qbytes -= PKT
            # RED at dequeue on the bytes still queued
            if L.qbytes >= L.kmax:
                pkt["ecn"] = True
            elif L.qbytes > L.kmin and rng.random() < L.pmax * (L.qbytes - L.kmin) / (L.kmax - L.kmin):
                pkt["ecn"] = True
            if L.q:
                push(t + PKT * 8e9 / L.C, "deq", h)
            else:
                L.busy = False
            f = pkt["f"]; pkt["hop"] += 1
            if pkt["hop"] < len(f.path):
                nxt = links[f.path[pkt["hop"]]]
                push(t + nxt.prop, "arr", pkt)
            else:
                # receiver -> ACK on the uncongested reverse path
                f.last_ack = max(t + f.prop_back + f.rev_ns, f.last_ack)     # FIFO on the way back
                push(f.last_ack, "ack", f, pkt["ts"], pkt["ecn"])
        elif kind == "ack":
            f, ts, ecn = a
            f.acked += PKT
            if f.size is not None and f.acked >= f.size and f.fct is None:
                f.fct = t - f.start
            ctl = f.ctl
            n_before = ctl.n
            R = ctl.on_ack(t, ts, t - ts, ecn, PKT)
            if R is not None:
                f.updates.append((t, R, n_before + 1))
    return links, flows


def rate_avg(f, t0, t1):
    """time-weighted mean of the flow's rate over [t0, t1] from its update log"""
    cur, acc, last = f.R0, 0.0, t0
    for t, R, _ in f.updates:
        if t <= t0:
            cur = R
            continue
        if t >= t1:
            break
        acc += cur * (t - last)
        last, cur = t, R
    return (acc + cur * (t1 - last)) / (t1 - t0)


# ------------------------------------------------------------------ checks
def check_stability():
    """Prior over-estimate (k flows each start at line rate, as when an ECMP collision puts k flows on one link that
    each believed they had it alone); queue around the target D = K_min: min / mean / max queued bytes in three
    windows. A decaying (max - min) means the loop settles; a constant one is a limit cycle."""
    print("== stability: k flows start at C on one 400G link (prior over-estimate x k); queue KB per window min/mean/max")
    wins = ((50e3, 150e3), (150e3, 350e3), (350e3, 600e3))
    print(f"{'ECN':10} {'k':>3} {'RTT0 us':>8} {'peak MB':>8} {'D KB':>6}  " + "  ".join(f"{int(w0/1e3)}-{int(w1/1e3)}us".rjust(17) for w0, w1 in wins))
    for ecn_name, kmin, kmax in (("HPCC 1.6MB", 1600e3, 6400e3), ("0.5BDP", 200e3, 800e3)):
        for k in (4, 16):
            for prop in (1000.0, 3000.0):
                C = 400 * GBPS
                L = [Link(C, kmin, kmax, 0.2, prop)]
                fl = [Flow(i, [0], C, 0.0, None, None, kmin, kmax, 0.2) for i in range(k)]
                simulate(L, fl, 600e3)
                cols = []
                for w0, w1 in wins:
                    qs = [q for t, q in L[0].trace if w0 <= t < w1]
                    cols.append(f"{min(qs)/1e3:5.0f}/{sum(qs)/len(qs)/1e3:5.0f}/{max(qs)/1e3:5.0f}" if qs else "-")
                print(f"{ecn_name:10} {k:3d} {fl[0].rtt0/1e3:8.2f} {L[0].maxq/1e6:8.2f} {kmin/1e3:6.0f}  " + "  ".join(c.rjust(17) for c in cols))


def check_rtt():
    """Two long-lived flows on one 400G link, base RTTs differing 2x (same-rail vs cross-spine); throughput ratio."""
    print("== RTT fairness: 2 flows, one 400G link, prior C/2 each; mean rate over the last half of 4 ms")
    print(f"{'ECN':10} {'RTT0 a/b us':>12} {'rate a / b Gbps':>18} {'a/b':>6}")
    for ecn_name, kmin, kmax in (("HPCC 1.6MB", 1600e3, 6400e3), ("0.5BDP", 200e3, 800e3)):
        for extra in (0.0, 2000.0, 6000.0):
            C = 400 * GBPS
            L = [Link(C, kmin, kmax, 0.2, 1000.0)]
            fl = [Flow(0, [0], C, 0.0, None, 2, kmin, kmax, 0.2),
                  Flow(1, [0], C, 0.0, None, 2, kmin, kmax, 0.2, extra_prop_ns=extra)]
            sim = 4e6                           # prior S = 1, B = 2: R0 = C / 2
            simulate_with_prior(L, fl, sim, S=1, B=2)
            ra, rb = rate_avg(fl[0], sim / 2, sim) / GBPS, rate_avg(fl[1], sim / 2, sim) / GBPS
            print(f"{ecn_name:10} {fl[0].rtt0/1e3:5.2f}/{fl[1].rtt0/1e3:5.2f} {ra:8.1f} / {rb:7.1f} {ra/rb:6.2f}")


def simulate_with_prior(L, fl, sim, S, B):
    """as simulate(), with an explicit (S, B) prior for long-lived flows"""
    orig = Pronoia.start

    def start(self, now, S_, B_=None):
        return orig(self, now, S, B)
    Pronoia.start = start
    try:
        return simulate(L, fl, sim)
    finally:
        Pronoia.start = orig


def check_multihop():
    """Parking lot: flow A crosses links 1 and 2, flow B only link 1, flow C only link 2 (all 400G). Max-min fair
    share is C/2 for every flow. Path-summed delay and marks make A see both queues."""
    print("== multi-hop (parking lot): A on links 1+2, B on 1, C on 2; max-min fair = 200 Gbps each")
    print(f"{'ECN':10} {'A':>7} {'B':>7} {'C':>7} {'util1 %':>8} {'util2 %':>8}")
    for ecn_name, kmin, kmax in (("HPCC 1.6MB", 1600e3, 6400e3), ("0.5BDP", 200e3, 800e3)):
        C = 400 * GBPS
        L = [Link(C, kmin, kmax, 0.2, 1000.0), Link(C, kmin, kmax, 0.2, 1000.0)]
        fl = [Flow(0, [0, 1], C, 0.0, None, None, kmin, kmax, 0.2),
              Flow(1, [0], C, 0.0, None, None, kmin, kmax, 0.2, extra_prop_ns=1000.0),
              Flow(2, [1], C, 0.0, None, None, kmin, kmax, 0.2, extra_prop_ns=1000.0)]
        sim = 4e6
        simulate_with_prior(L, fl, sim, S=1, B=2)
        r = [rate_avg(f, sim / 2, sim) / GBPS for f in fl]
        print(f"{ecn_name:10} {r[0]:7.1f} {r[1]:7.1f} {r[2]:7.1f} {(r[0]+r[1])/400*100:8.1f} {(r[0]+r[2])/400*100:8.1f}")


def check_ecn():
    """How often the inverse-RED cap is informative: batch sizes and ECN fractions at the batch closes of an incast,
    and the share of batches whose cap is infinite (f >= P_max) or finite."""
    print("== ECN cap: N-to-1 incast on one 400G link, prior C/N; batches where the cap is finite / infinite")
    print(f"{'ECN':10} {'N':>3} {'batches':>8} {'n=3 %':>6} {'f=0 %':>6} {'0<f<Pmax %':>11} {'f>=Pmax %':>10}")
    for ecn_name, kmin, kmax in (("HPCC 1.6MB", 1600e3, 6400e3), ("0.5BDP", 200e3, 800e3)):
        for N in (4, 16, 64):
            C = 400 * GBPS
            L = [Link(C, kmin, kmax, 0.2, 1000.0)]
            fl = [Flow(i, [0], C, 0.0, 4 << 20, N, kmin, kmax, 0.2) for i in range(N)]
            # record the ECN fraction of each batch through a wrapper around ecn_cap
            seen = []
            orig = Pronoia.ecn_cap

            def cap(self, f):
                seen.append((self.n, f))
                return orig(self, f)
            Pronoia.ecn_cap = cap
            try:
                simulate_with_prior(L, fl, 3e6, S=1, B=N)
            finally:
                Pronoia.ecn_cap = orig
            nb = len(seen) or 1
            n3 = sum(1 for n, f in seen if n == 3) / nb * 100
            f0 = sum(1 for n, f in seen if f == 0) / nb * 100
            mid = sum(1 for n, f in seen if 0 < f < 0.2) / nb * 100
            hi = sum(1 for n, f in seen if f >= 0.2) / nb * 100
            print(f"{ecn_name:10} {N:3d} {len(seen):8d} {n3:6.1f} {f0:6.1f} {mid:11.1f} {hi:10.1f}")


# ------------------------------------------------------------------ stage 3: fair convergence, candidates (b) and (c)
FAIRS = {0: "law", 1: "b", 2: "c", 12: "l", 17: "m17", 21: "m21", 22: "m22"}
ECNS = (("HPCC 1.6MB", 1600e3, 6400e3), ("0.5BDP", 200e3, 800e3))
WIN = 50e3                  # ns, window of the convergence-time metric
CONV = 1.1                  # converged: max / min of the windowed mean rates <= CONV from then on (metric, not control law)


def check_base_rtt():
    """Stage 4: why the micro-model did not reproduce SimAI's RTT case. Two flows, RTT0 2.08 / 6.08 us, prior C / 2 each,
    rate over the last half of 4 ms, with each flow's own RTT0 (as the micro-model always did) and with the largest RTT0
    for both (SimAI before PRONOIA_PAIR_RTT)."""
    global BASE_RTT
    print("== RTT case, base RTT per pair vs. network max (micro-model); mean rate over the last half of 4 ms")
    print(f"{'ECN':10} {'base RTT':>8} {'RTT0 a/b us':>12} {'rate a / b Gbps':>18} {'a/b':>7}")
    for ecn_name, kmin, kmax in (("HPCC 1.6MB", 1600e3, 6400e3), ("0.5BDP", 200e3, 800e3)):
        for mode in ("pair", "max"):
            BASE_RTT = mode
            C = 400 * GBPS
            L = [Link(C, kmin, kmax, 0.2, 1000.0)]
            fl = [Flow(0, [0], C, 0.0, None, None, kmin, kmax, 0.2, prior=(1, 2)),
                  Flow(1, [0], C, 0.0, None, None, kmin, kmax, 0.2, extra_prop_ns=2000.0, prior=(1, 2))]
            sim = 4e6
            simulate(L, fl, sim)
            ra, rb = rate_avg(fl[0], sim / 2, sim) / GBPS, rate_avg(fl[1], sim / 2, sim) / GBPS
            print(f"{ecn_name:10} {mode:>8} {fl[0].rtt0/1e3:5.2f}/{fl[1].rtt0/1e3:5.2f} {ra:8.1f} / {rb:7.1f} {ra/rb:7.2f}")
    BASE_RTT = "pair"


def fairness_metrics(fl, t_from, sim):
    """mean rates over the last half, max/min ratio, Jain index; convergence time after the last flow starts"""
    rates = [rate_avg(f, sim / 2, sim) for f in fl]
    jain = sum(rates) ** 2 / (len(rates) * sum(x * x for x in rates))
    conv = None
    t = t_from
    while t + WIN <= sim:
        w = [rate_avg(f, t, t + WIN) for f in fl]
        if max(w) / min(w) > CONV:
            conv = None
        elif conv is None:
            conv = t - t_from
        t += WIN
    return rates, max(rates) / min(rates), jain, conv


def fair_case(args):
    """one fairness scenario; returns a printable row"""
    kind, x, fair, ecn = args
    ecn_name, kmin, kmax = ecn
    C = 400 * GBPS
    sim = 10e6
    L = [Link(C, kmin, kmax, 0.2, 1000.0)]
    if kind == "stagger":       # same RTT, prior C/2 each, second flow starts x ns later
        fl = [Flow(0, [0], C, 0.0, None, None, kmin, kmax, 0.2, prior=(1, 2), fair=fair),
              Flow(1, [0], C, x, None, None, kmin, kmax, 0.2, prior=(1, 2), fair=fair)]
    elif kind == "rtt":         # RTT0 2.08 vs. 2.08 + 2x ns, prior C/2 each, both start at 0
        fl = [Flow(0, [0], C, 0.0, None, None, kmin, kmax, 0.2, prior=(1, 2), fair=fair),
              Flow(1, [0], C, 0.0, None, None, kmin, kmax, 0.2, extra_prop_ns=x, prior=(1, 2), fair=fair)]
    else:                       # join: flow 0 alone from 0 at line rate; flow 1 joins at x ns knowing nothing (line rate)
        fl = [Flow(0, [0], C, 0.0, None, None, kmin, kmax, 0.2, prior=(1, 1), fair=fair),
              Flow(1, [0], C, x, None, None, kmin, kmax, 0.2, prior=(1, 1), fair=fair)]
    simulate(L, fl, sim)
    rates, ratio, jain, conv = fairness_metrics(fl, max(f.start for f in fl), sim)
    return (kind, x, ecn_name, fair, rates, ratio, jain, conv, fl[0].rtt0, fl[1].rtt0, L[0].maxq)


def incast_case(args):
    """N-to-1 incast, 4 MiB per flow, prior C/N: completion time over the ideal N S / C, peak queue"""
    N, fair, ecn = args
    ecn_name, kmin, kmax = ecn
    C = 400 * GBPS
    S = 4 << 20
    L = [Link(C, kmin, kmax, 0.2, 1000.0)]
    fl = [Flow(i, [0], C, 0.0, S, N, kmin, kmax, 0.2, fair=fair) for i in range(N)]
    ideal = N * S * 8e9 / C
    simulate(L, fl, 3 * ideal + 100e3)
    done = all(f.fct is not None for f in fl)
    cct = max(f.fct for f in fl) if done else float("inf")
    return (N, ecn_name, fair, cct / ideal, L[0].maxq, max(f.fct for f in fl if f.fct) / min(f.fct for f in fl if f.fct))


def stability_case(args):
    """as check_stability: k flows start at C (prior over-estimate x k); queue per window"""
    k, prop, fair, ecn = args
    ecn_name, kmin, kmax = ecn
    C = 400 * GBPS
    L = [Link(C, kmin, kmax, 0.2, prop)]
    fl = [Flow(i, [0], C, 0.0, None, None, kmin, kmax, 0.2, fair=fair) for i in range(k)]
    simulate(L, fl, 600e3)
    cols = []
    for w0, w1 in ((50e3, 150e3), (150e3, 350e3), (350e3, 600e3)):
        qs = [q for t, q in L[0].trace if w0 <= t < w1]
        cols.append((min(qs), sum(qs) / len(qs), max(qs)) if qs else None)
    rates = [rate_avg(f, 350e3, 600e3) for f in fl]
    return (k, prop, ecn_name, fair, fl[0].rtt0, L[0].maxq, kmin, cols, sum(rates) / C)


def multihop_case(args):
    fair, ecn = args
    ecn_name, kmin, kmax = ecn
    C = 400 * GBPS
    L = [Link(C, kmin, kmax, 0.2, 1000.0), Link(C, kmin, kmax, 0.2, 1000.0)]
    fl = [Flow(0, [0, 1], C, 0.0, None, None, kmin, kmax, 0.2, prior=(1, 2), fair=fair),
          Flow(1, [0], C, 0.0, None, None, kmin, kmax, 0.2, extra_prop_ns=1000.0, prior=(1, 2), fair=fair),
          Flow(2, [1], C, 0.0, None, None, kmin, kmax, 0.2, extra_prop_ns=1000.0, prior=(1, 2), fair=fair)]
    sim = 10e6
    simulate(L, fl, sim)
    r = [rate_avg(f, sim / 2, sim) / GBPS for f in fl]
    return (ecn_name, fair, r, L[0].maxq, L[1].maxq)


def check_fair(jobs):
    from multiprocessing import Pool
    F = list(FAIRS)
    fair_args = ([("stagger", x, v, e) for e in ECNS for x in (0.0, 300.0, 1234.0) for v in F]
                 + [("rtt", x, v, e) for e in ECNS for x in (0.0, 2000.0, 6000.0) for v in F]
                 + [("join", x, v, e) for e in ECNS for x in (1e6,) for v in F])
    inc_args = [(N, v, e) for e in ECNS for N in (4, 16, 64) for v in F]
    stab_args = [(k, p, v, e) for e in ECNS for k in (4, 16) for p in (1000.0, 3000.0) for v in F]
    mh_args = [(v, e) for e in ECNS for v in F]
    with Pool(jobs) as pool:
        fr = pool.map_async(fair_case, fair_args, chunksize=1)
        ir = pool.map_async(incast_case, inc_args, chunksize=1)
        sr = pool.map_async(stability_case, stab_args, chunksize=1)
        mr = pool.map_async(multihop_case, mh_args, chunksize=1)
        fr, ir, sr, mr = fr.get(), ir.get(), sr.get(), mr.get()
    print("# variants: law = as designed; b = smoothed r, rho (g = 1/16) outside increase steps; c = a C on every update")
    print(f"== fairness: 2 long flows, one 400G link, 10 ms; rates = mean over 5-10 ms; conv = time after the later start "
          f"from which every {WIN/1e3:.0f} us window has max/min <= {CONV}")
    print(f"{'case':16} {'ECN':10} {'var':>3} {'RTT0 us':>11} {'rate 0 / 1 Gbps':>16} {'max/min':>7} {'Jain':>6} {'conv us':>8} {'peak q KB':>9}")
    for kind, x, en, v, rates, ratio, jain, conv, r0, r1, mq in fr:
        tag = {"stagger": f"stagger {x:.0f}ns", "rtt": f"rtt +{2*x/1e3:.0f}us", "join": f"join @{x/1e6:.0f}ms"}[kind]
        cs = f"{conv/1e3:8.0f}" if conv is not None else "    none"
        print(f"{tag:16} {en:10} {FAIRS[v]:>3} {r0/1e3:5.2f}/{r1/1e3:5.2f} {rates[0]/GBPS:7.1f}/{rates[1]/GBPS:7.1f}  {ratio:7.3f} {jain:6.4f} {cs} {mq/1e3:9.0f}")
    print("== incast: N-to-1, 4 MiB each, prior C/N; CCT / (N S / C), peak queue, slowest/fastest FCT")
    print(f"{'ECN':10} {'N':>3} {'var':>3} {'CCT/ideal':>9} {'peak q KB':>9} {'FCT max/min':>11}")
    for N, en, v, ci, mq, spread in ir:
        print(f"{en:10} {N:3d} {FAIRS[v]:>3} {ci:9.4f} {mq/1e3:9.0f} {spread:11.4f}")
    print("== stability: k flows start at C (prior over-estimate x k); queue KB per window min/mean/max; util = sum of rates / C over 350-600 us")
    print(f"{'ECN':10} {'k':>3} {'var':>3} {'RTT0 us':>8} {'peak MB':>8} {'D KB':>6}  " + "  ".join(w.rjust(17) for w in ("50-150us", "150-350us", "350-600us")) + f" {'util':>6}")
    for k, p, en, v, rtt0, mq, kmin, cols, util in sr:
        cs = "  ".join((f"{a/1e3:5.0f}/{b/1e3:5.0f}/{c/1e3:5.0f}" if a is not None else "-").rjust(17) for a, b, c in (c_ or (None, None, None) for c_ in cols))
        print(f"{en:10} {k:3d} {FAIRS[v]:>3} {rtt0/1e3:8.2f} {mq/1e6:8.2f} {kmin/1e3:6.0f}  {cs} {util:6.3f}")
    print("== multi-hop (parking lot, 10 ms, mean over 5-10 ms): A on links 1+2, B on 1, C on 2; max-min fair = 200 Gbps each")
    print(f"{'ECN':10} {'var':>3} {'A':>7} {'B':>7} {'C':>7} {'util1 %':>8} {'util2 %':>8} {'peak q1/q2 KB':>14}")
    for en, v, r, q1, q2 in mr:
        print(f"{en:10} {FAIRS[v]:>3} {r[0]:7.1f} {r[1]:7.1f} {r[2]:7.1f} {(r[0]+r[1])/400*100:8.1f} {(r[0]+r[2])/400*100:8.1f} {q1/1e3:6.0f}/{q2/1e3:6.0f}")


def diag_case(args):
    """fair_case under a harness setting: pacing jitter j, RED/jitter seed, and for 'c-lit' candidate (c) with the
    OSCAR-literal term a C per estimate (no time normalization: min(now - t_upd, T) / (RTT0 + W) replaced by 1)"""
    global JITTER, SEED
    var, j, seed, kind, x, e = args
    JITTER, SEED = j, seed
    orig = Pronoia._update
    if var == "c-lit":
        def upd(self, now):
            save = (self.rtt0, self.W)
            self.rtt0, self.W = min(now - self.t_upd, now - self.b0), 0.0
            try:
                return orig(self, now)
            finally:
                self.rtt0, self.W = save
        Pronoia._update = upd
    try:
        r = fair_case((kind, x, {"law": 0, "b": 1, "c": 2, "c-lit": 2}[var], ECNS[e]))
    finally:
        Pronoia._update = orig
    return (var, j, seed, kind, x, ECNS[e][0], r[5], r[7])


def diag_updates():
    """per-flow update breakdown of the law (fair = 0), same RTT, both start at 0 with C/2, HPCC ECN, 4 ms; updates
    after 2 ms: increase / decrease steps, mean increase, mean decrease factor, ACKs per batch"""
    rec = collections.defaultdict(list)
    orig = Pronoia._update

    def upd(self, now):
        R_old, n = self.R, self.n
        R = orig(self, now)
        rec[id(self)].append((now, R_old, R, n))
        return R
    Pronoia._update = upd
    try:
        e = ECNS[0]
        L = [Link(400 * GBPS, e[1], e[2], 0.2, 1000.0)]
        fl = [Flow(i, [0], 400 * GBPS, 0.0, None, None, e[1], e[2], 0.2, prior=(1, 2)) for i in range(2)]
        simulate(L, fl, 4e6)
    finally:
        Pronoia._update = orig
    print("# law, same RTT, both at C/2 from 0, HPCC ECN, 4 ms; updates after 2 ms")
    for f in fl:
        u = [x for x in rec[id(f.ctl)] if x[0] > 2e6]
        inc = [x for x in u if x[2] > x[1]]
        dec = [x for x in u if x[2] < x[1]]
        print(f"flow {f.fid}: rate {rate_avg(f, 2e6, 4e6)/GBPS:.1f} Gbps, updates {len(u)}, increase {len(inc)} "
              f"(mean +{sum(x[2]-x[1] for x in inc)/len(inc)/GBPS:.3f} G; a C = {Pronoia.A*400:.1f} G per loop), "
              f"decrease {len(dec)} (mean factor {sum(x[2]/x[1] for x in dec)/len(dec):.4f}), "
              f"ACKs per batch {sum(x[3] for x in u)/len(u):.2f}")


def check_fair_diag(jobs):
    from multiprocessing import Pool
    diag_updates()
    cases = (("stagger", 0.0), ("stagger", 300.0), ("rtt", 6000.0), ("join", 1e6))
    args = [(v, j, s, k, x, e) for j in (0.0, 0.1, 0.5) for v in ("law", "b", "c", "c-lit") for k, x in cases
            for e in (0, 1) for s in (1, 2)]
    with Pool(jobs) as pool:
        res = pool.map(diag_case, args, chunksize=1)
    print("# diagnostics: harness pacing jitter (each gap x (1 + U(-j, j)), seeded) and candidate (c) read literally "
          "(c-lit: a C per estimate, as OSCAR adds U_AI per estimate); 10 ms, max/min of the mean rates over 5-10 ms")
    print(f"{'jitter':>6} {'var':>5} {'case':14} {'ECN':10} {'seed 1':>14} {'seed 2':>14}")
    by = collections.defaultdict(dict)
    for var, j, seed, kind, x, en, ratio, conv in res:
        by[(j, var, kind, x, en)][seed] = f"{ratio:.3f}" + ("" if conv is None else f" c{conv/1e3:.0f}")
    for (j, var, kind, x, en), d in by.items():
        tag = {"stagger": f"stagger {x:.0f}ns", "rtt": f"rtt +{2*x/1e3:.0f}us", "join": "join @1ms"}[kind]
        print(f"{j:6.1f} {var:>5} {tag:14} {en:10} {d[1]:>14} {d[2]:>14}")
    print("(cNNNN: converged after NNNN us by the same criterion as above; no suffix: never)")


def rev_case(args):
    """stage 4, D2 for the candidates: a constant extra delay on the ACK path (not queueing at the bottleneck, so no
    ECN marks confirm it). solo: one flow at line rate, utilization; pair: two flows C/2, delay on flow 1 only, share
    ratio; incast16: 16 x 4 MiB, prior C/16, delay on all, CCT / ideal"""
    kind, delta, fair, ecn = args
    ecn_name, kmin, kmax = ecn
    C = 400 * GBPS
    L = [Link(C, kmin, kmax, 0.2, 1000.0)]
    if kind == "solo":
        fl = [Flow(0, [0], C, 0.0, None, None, kmin, kmax, 0.2, prior=(1, 1), fair=fair)]
        fl[0].rev_ns = delta
        sim = 4e6
        simulate(L, fl, sim)
        return (kind, delta, ecn_name, fair, rate_avg(fl[0], sim / 2, sim) / C, None, L[0].maxq)
    if kind == "pair":
        fl = [Flow(i, [0], C, 0.0, None, None, kmin, kmax, 0.2, prior=(1, 2), fair=fair) for i in range(2)]
        fl[1].rev_ns = delta
        sim = 6e6
        simulate(L, fl, sim)
        ra, rb = rate_avg(fl[0], sim / 2, sim), rate_avg(fl[1], sim / 2, sim)
        return (kind, delta, ecn_name, fair, (ra + rb) / C, ra / rb, L[0].maxq)
    N, S = 16, 4 * 2 ** 20
    fl = [Flow(i, [0], C, 0.0, S, N * S, kmin, kmax, 0.2, fair=fair) for i in range(N)]
    for f in fl:
        f.rev_ns = delta
    simulate(L, fl, 50e6)
    cct = max(f.fct for f in fl) if all(f.fct for f in fl) else float("inf")
    return (kind, delta, ecn_name, fair, cct / (N * S * 8e9 / C), max(f.fct for f in fl) / min(f.fct for f in fl), L[0].maxq)


def check_rev(jobs):
    """reverse delay only, law / m17 / m21 (share point on the band (one packet, D])"""
    from multiprocessing import Pool
    F = [0, 17, 21, 22]
    rev_args = [(k, dl, v, e) for e in ECNS for k in ("solo", "pair", "incast16") for dl in (0.0, 50.0, 100.0, 300.0, 1000.0) for v in F]
    with Pool(jobs) as pool:
        rr = pool.map(rev_case, rev_args, chunksize=1)
    print("# micro-model only. law = as designed; m17 = candidate 17; m21 = 17 + slope beyond one packet + share point on (one packet, D]; m22 = m21 + gain over the lag now - x2")
    print(f"{'case':9} {'delay ns':>8} {'ECN':10} {'var':>3} {'util|CCT':>9} {'ratio':>7} {'peak q KB':>9}")
    for kind, dl, en, v, a, b, mq in rr:
        print(f"{kind:9} {dl:8.0f} {en:10} {FAIRS[v]:>3} {a:9.4f} {b if b is not None else float('nan'):7.3f} {mq/1e3:9.0f}")


def check_conv(jobs):
    """stage 4, second part: the law (0), candidate l (12) and m17 (17) on the stage-3 checks plus reverse delay"""
    global FAIRS
    from multiprocessing import Pool
    F = [0, 12, 22]
    fair_args = ([("stagger", x, v, e) for e in ECNS for x in (0.0, 300.0, 1234.0) for v in F]
                 + [("rtt", x, v, e) for e in ECNS for x in (0.0, 2000.0, 6000.0) for v in F]
                 + [("join", x, v, e) for e in ECNS for x in (1e6,) for v in F])
    rev_args = [(k, dl, v, e) for e in ECNS for k in ("solo", "pair", "incast16") for dl in (0.0, 100.0, 300.0, 1000.0, 4000.0) for v in F]
    with Pool(jobs) as pool:
        rr = pool.map_async(rev_case, rev_args, chunksize=1)
        fr = pool.map_async(fair_case, fair_args, chunksize=1)
        rr, fr = rr.get(), fr.get()
    print("# micro-model only. variants: law = as designed; l = candidate 12; m22 = candidate 22 (stage 4)")
    print(f"== fairness: 2 long flows, one 400G link, 10 ms; rates = mean over 5-10 ms")
    print(f"{'case':16} {'ECN':10} {'var':>3} {'RTT0 us':>11} {'rate 0 / 1 Gbps':>16} {'max/min':>7} {'Jain':>6} {'conv us':>8} {'peak q KB':>9}")
    for kind, x, en, v, rates, ratio, jain, conv, r0, r1, mq in fr:
        tag = {"stagger": f"stagger {x:.0f}ns", "rtt": f"rtt +{2*x/1e3:.0f}us", "join": f"join @{x/1e6:.0f}ms"}[kind]
        cs = f"{conv/1e3:8.0f}" if conv is not None else "    none"
        print(f"{tag:16} {en:10} {FAIRS[v]:>3} {r0/1e3:5.2f}/{r1/1e3:5.2f} {rates[0]/GBPS:7.1f}/{rates[1]/GBPS:7.1f}  {ratio:7.3f} {jain:6.4f} {cs} {mq/1e3:9.0f}")
    print("== reverse delay (constant extra ACK delay; solo/pair: utilization over the last half, pair: share ratio "
          "flow 0 / flow 1 (the delayed one); incast16: CCT/ideal, FCT max/min)")
    print(f"{'case':9} {'delay ns':>8} {'ECN':10} {'var':>3} {'util|CCT':>9} {'ratio':>7} {'peak q KB':>9}")
    for kind, dl, en, v, a, b, mq in rr:
        print(f"{kind:9} {dl:8.0f} {en:10} {FAIRS[v]:>3} {a:9.4f} {b if b is not None else float('nan'):7.3f} {mq/1e3:9.0f}")


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which == "rev":
        check_rev(int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 3)
        sys.exit(0)
    if which == "conv":
        check_conv(int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 3)
        sys.exit(0)
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else os.cpu_count()
    if which == "fair":
        check_fair(jobs)
        sys.exit(0)
    if which == "fair-diag":
        check_fair_diag(jobs)
        sys.exit(0)
    if which == "base-rtt":     # stage 4: the RTT case with per-pair vs. network-max base RTT (SimAI's forced GLOBAL_T 1)
        check_base_rtt()
        sys.exit(0)
    for name, fn in (("stability", check_stability), ("rtt", check_rtt), ("multihop", check_multihop), ("ecn", check_ecn)):
        if which in (name, "all"):
            fn()
