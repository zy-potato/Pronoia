"""Pronoia: closed-loop, sender-side, per-QP rate control for RoCEv2 in AI training networks.

The readable form of the algorithm, with no simulator attached; RdmaHw::HandleAckPronoia (ns-3-alibabacloud-e2e) follows it
line by line, and simai/tests/ref_vs_trace.py checks that both decide the same rates.

The sender knows, for every acknowledged packet, when it was sent (x, its own record) and when it reached the receiver
(rx, carried by the ACK; synchronized clocks, e.g. PTP), and for the path F0, the forward base one-way delay, and T0, the
base RTT. RTT_max is the network's largest base RTT. No switch support, no ECN, no prior knowledge of the traffic.

Units: ns, bit/s, bytes. Constants: a batch is N packets (sensitivity); D = RTT_max / 7 (DCTCP, SIGCOMM'10, eq. 13). The square root in the target follows Swift (SIGCOMM'20, 3.5).
"""
import math


class Pronoia:
    def __init__(self, C, T0, F0, rtt_max, hdr=52, mtu=4096, r_min=1e9, N=8, d=1 / 7, loops=0, target=0):
        self.C, self.T0, self.F0, self.hdr, self.r_min = C, T0, F0, hdr, r_min
        self.N = N                          # packets in a batch
        self.D = d * rtt_max                # target queueing delay of a flow alone
        self.loops = loops                  # ablation: close the gap within this many loops; 0: T = t - x1, the algorithm
        self.target, self.rtt_max = target, rtt_max   # trial, 1: the target follows the congestion window mu RTT, not the rate mu
        self.R = C                          # start at line rate, with the first batch only
        self.win = N * mtu
        self.t_new = self.n = 0             # packets sent before t_new are not sampled; ACKs in the batch

    def on_resume(self, t):
        """A message is posted after everything had been sent: start a new batch, so that none spans the pause."""
        self.t_new, self.n = t, 0

    def on_ack(self, t, x, rx, seq):
        """An ACK at time t for the packet sent at x, received at rx, ending at byte seq. True when the rate changed."""
        y = max(0.0, rx - x - self.F0)                      # its queueing delay
        if x < self.t_new:                                  # sent before the pause
            return False
        if self.n == 0:
            self.x1, self.rx1, self.s1 = x, rx, seq
        self.n += 1
        if self.n < self.N:
            return False

        # 1. measure: the rate at which the bottleneck delivers this flow
        B = seq - self.s1 + (self.n - 1) * self.hdr
        mu = min(self.C, 8e9 * B / (rx - self.rx1))
        # 2. target: the queueing delay this flow aims at, lower for a flow with a larger share
        q = self.D * math.sqrt(self.C * self.rtt_max / (mu * (t - x)) if self.target else self.C / mu)
        # 3. rate: close the gap q - y within T, the time since the batch began to be sent: its length plus one loop
        T = self.loops * (t - x) if self.loops else t - self.x1
        u = 1 + (q - y) / T
        self.R = min(self.C, max(self.r_min, u * mu))

        self.win = int(self.C * (self.T0 + self.D) / 8e9)   # what a flow has in flight at its target, at most
        self.sample = dict(y=y, mu=mu, q=q, T=T, u=u)
        self.n = 0
        return True
