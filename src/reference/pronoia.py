"""Pronoia: closed-loop, sender-side, per-QP rate control for RoCEv2 in AI training networks.

The readable form of the algorithm, with no simulator attached; RdmaHw::HandleAckPronoia (branch pronoia-closed-loop of
ns-3-alibabacloud-e2e) follows it line by line, and simai/tests/ref_vs_trace.py checks that both decide the same rates.

The sender knows, for every acknowledged packet, when it was sent (x, its own record) and when it reached the receiver
(rx, carried by the ACK; synchronized clocks, e.g. PTP), and for the path F0, the forward base one-way delay, and T0, the
base RTT. RTT_max is the network's largest base RTT. No switch support, no ECN, no prior knowledge of the traffic.

Units: ns, bit/s, bytes. Constants: a batch spans W = T0 / 4 (sensitivity) and 3 ACKs (OSCAR, NSDI'26, Alg. 1);
D = RTT_max / 7 (DCTCP, SIGCOMM'10, eq. 13); the gap is closed in 2 loops (stability, docs/design-overview.md section 5);
at most 2 BDP in flight (BBR's cwnd_gain). The square root in the target follows Swift (SIGCOMM'20, section 3.5).
"""
import math


class Pronoia:
    def __init__(self, C, T0, F0, rtt_max, hdr=52, mtu=4096, r_min=1e9, W=0.25, n_min=3, d=1 / 7, loops=2):
        self.C, self.T0, self.F0, self.hdr, self.r_min = C, T0, F0, hdr, r_min
        self.W = W * T0                     # a batch spans at least W of sending time
        self.n_min = n_min                  # and holds at least n_min ACKs
        self.D = d * rtt_max                # target queueing delay of a flow alone
        self.loops = loops                  # the gap is closed within this many loops
        self.R = C                          # start at line rate with the first batch only (+ 1 packet: it must span W)
        self.win = int(self.W * C / 8e9 + mtu)
        self.t_upd = self.n = 0             # time of the last update; ACKs in the batch

    def on_resume(self, t):
        """A message is posted after everything had been sent: start a new batch, so that none spans the pause."""
        self.t_upd, self.n = t, 0

    def on_ack(self, t, x, rx, seq):
        """An ACK at time t for the packet sent at x, received at rx, ending at byte seq. True when the rate changed."""
        y = max(0.0, rx - x - self.F0)                      # its queueing delay
        if x < self.t_upd:                                  # sent before the last update: one update per loop
            return False
        if self.n == 0:
            self.x1, self.rx1, self.s1 = x, rx, seq
        self.n += 1
        if x - self.x1 < self.W or self.n < self.n_min:
            return False

        # 1. measure: the rate at which the bottleneck delivers this flow
        B = seq - self.s1 + (self.n - 1) * self.hdr
        mu = min(self.C, 8e9 * B / (rx - self.rx1))
        # 2. target: the queueing delay this flow aims at, lower for a flow with a larger share
        q = self.D * math.sqrt(self.C / mu)
        # 3. rate: close the gap q - y within two loops, one to see a new rate and one to act on it
        T = self.loops * (t - x)
        u = 1 + (q - y) / T
        self.R = min(self.C, max(self.r_min, u * mu))

        self.win = int(2 * self.C * self.T0 / 8e9)          # the rate is in control now; two BDP for late ACKs
        self.sample = dict(y=y, mu=mu, q=q, T=T, u=u)
        self.t_upd, self.n = t, 0
        return True
