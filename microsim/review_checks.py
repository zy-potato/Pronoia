#!/usr/bin/env python3
"""Stage-1 review checks of the reference control law (src/reference/pronoia.py), micro-model ONLY.

Packet-level, event-driven: flows paced by their Pronoia rate cross a chain of store-and-forward links (FIFO,
RED/ECN marked at dequeue from the bytes still queued, as SimAI SwitchNotifyDequeue + ShouldSendCN); per-packet
ACKs return on an uncongested reverse path (ACK_HIGH_PRIO 1). Unlike pronoia_microsim.py, each flow has its own
propagation delay (RTT fairness) and path (several bottlenecks in series). No PFC, infinite buffers.

  python3 microsim/review_checks.py stability | rtt | multihop | ecn | all

All numbers are micro-model outputs (logic checks), never SimAI results.
"""
import heapq
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "reference"))
from pronoia import Pronoia  # noqa: E402

PKT = 4096                  # bytes on the wire per packet
GBPS = 1e9


class Link:
    def __init__(self, C, kmin, kmax, pmax, prop_ns):
        self.C, self.kmin, self.kmax, self.pmax, self.prop = C, kmin, kmax, pmax, prop_ns
        self.q = []             # queued packets (FIFO)
        self.qbytes = 0
        self.busy = False
        self.maxq = 0
        self.trace = []         # (t, queued bytes) at each arrival


class Flow:
    def __init__(self, fid, path, C, start_ns, size, B, kmin, kmax, pmax, extra_prop_ns=0.0):
        self.fid, self.path, self.start, self.size = fid, path, start_ns, size
        self.extra = extra_prop_ns
        self.sent = self.acked = 0
        self.fct = None
        self.B = B
        self.ctl_args = (C, kmin, kmax, pmax)
        self.updates = []       # (t, R, batch size n)


def simulate(links, flows, sim_ns, seed=1):
    rng = random.Random(seed)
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
        f.ctl = Pronoia(C, f.rtt0, kmin, kmax, pmax, PKT)
        f.R0 = f.ctl.start(f.start, f.size if f.size else 10 ** 12, f.B)
        f.prop_back = prop
        push(f.start, "send", f)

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
            push(t + PKT * 8e9 / f.ctl.R, "send", f)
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
                push(t + f.prop_back, "ack", f, pkt["ts"], pkt["ecn"])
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


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    for name, fn in (("stability", check_stability), ("rtt", check_rtt), ("multihop", check_multihop), ("ecn", check_ecn)):
        if which in (name, "all"):
            fn()
