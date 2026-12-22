"""Pronoia: closed-loop, sender-side, per-QP rate control for RoCEv2 in AI training networks.

The readable form of the algorithm, with no simulator attached; RdmaHw::HandleAckPronoia (branch pronoia-closed-loop of
ns-3-alibabacloud-e2e) follows it line by line, and simai/tests/ref_vs_trace.py checks that both decide the same rates.

The sender knows, for every acknowledged packet, when it was sent (x, its own record) and when it reached the receiver
(rx, carried by the ACK; synchronized clocks, e.g. PTP), and for the path F0, the forward base one-way delay, and T0, the
base RTT. RTT_max is the network's largest base RTT. No switch support, no ECN, no prior knowledge of the traffic.

Units: ns, bit/s, bytes. The four constants are OSCAR's (NSDI'26): W = T0 / 2 (Table 4), 3 ACKs (Alg. 1),
a = 0.001 (U_AI), D = RTT_max / 2 (D_target = 1.5 RTT_base, section 4).
"""


class Pronoia:
    def __init__(self, C, T0, F0, rtt_max, mtu=4096, hdr=52, r_min=1e9, W=0.5, n_min=3, a=0.001, d=0.5):
        self.C, self.T0, self.F0, self.mtu, self.hdr, self.r_min = C, T0, F0, mtu, hdr, r_min
        self.W = W * T0                     # a batch spans at least W of sending time
        self.n_min = n_min                  # and holds at least n_min ACKs
        self.a = a                          # additive increase per update, a fraction of C
        self.D = d * rtt_max                # target queueing delay
        self.R = C                          # start at line rate, with one BDP in flight
        self.win = int(C * T0 / 8e9)
        self.t_upd = self.n = 0             # time of the last update; ACKs in the batch

    def on_ack(self, t, x, rx, seq):
        """An ACK at time t for the packet sent at x, received at rx, ending at byte seq. True when the rate changed."""
        y = max(0.0, rx - x - self.F0)                      # queueing delay of the packet
        y_rev = max(0.0, t - rx - (self.T0 - self.F0))      # queueing delay of the ACK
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
        q = self.D * (1 - mu / self.C)
        # 3. rate: close the gap q - y within one loop T, from the first sample until a new rate shows
        T = (t - self.x1) + (t - x)
        u = 1 + (q - y) / T
        self.R = min(self.C, max(self.r_min, u * mu + self.a * self.C))

        self.win = self.window(self.R, y_rev)
        self.sample = dict(y=y, mu=mu, q=q, T=T, u=u)
        self.t_upd, self.n = t, 0
        return True

    def window(self, R, y_rev):
        """Bytes in flight at rate R: OSCAR's max(R (T0 + D), C T0), plus what waits behind reverse traffic."""
        w = max(R * (self.T0 + self.D), self.C * self.T0) + R * y_rev
        return max(self.mtu, int(w / 8e9))
