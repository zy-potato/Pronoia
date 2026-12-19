"""Pronoia: sender-side, per-QP rate control for RoCEv2 in AI training and inference networks.

Reference implementation of the control law, with no simulator attached. It is the readable form of the algorithm;
the SimAI implementation (branch pronoia of the SimAI-Sender and ns-3-alibabacloud-e2e forks; docs/code-map.md lists
its files and functions) follows it line by line. Only the final law is kept (T5 code convergence, 2026-12-19: the
pruning of reports/2026-12-19-t5-prune.md kept every structure); earlier candidates are reproduced by older commits.

Inputs, all available to a sender without switch changes:
  per flow, once, before it starts (the prior):  C, S, B; per message of a long-lived flow (a collective's persistent
                                                 QP), once, when it is posted:  S, B of that message
  per ACK:  send time of the acked packet (the sender's own record, TIMELY SIGCOMM'15 3.1, Swift SIGCOMM'20 3.2), the
            time it reached the receiver (written into the ACK by the receiver; clocks synchronized, e.g. PTP), the
            bytes it acknowledges
  per path: F0, the forward base one-way delay (propagation and one MTU serialization per hop), and RTT0 (base RTT);
            RTT_max, the network's largest base RTT
  per switch configuration: K_min of RED/ECN

Units: time in ns, rates in bit/s, sizes in bytes.

The four constants, each from the literature (OSCAR, NSDI'26):
  W_RTT = 0.5      a batch spans at least RTT0 / 2               Table 4: tau = 0.5 RTT_base
  N_MIN = 3        a batch holds at least 3 ACKs                 Alg. 1: no estimate from fewer than 3 ACKs
  A     = 0.001    additive increase per loop, a fraction of C   U_AI = 0.001
  D <= RTT_max / 2 the target queue at most half a base BDP      D_target = 1.5 RTT_base (section 4, appendix A.2)
"""


class Pronoia:
    W_RTT, N_MIN, A = 0.5, 3, 0.001

    def __init__(self, C, rtt0, k_min, mtu, fwd0, net_rtt, r_min=1e9, hdr=52):
        self.C = C                                  # bit/s, the receiver NIC rate (the bottleneck the prior refers to)
        self.rtt0 = rtt0                            # ns
        self.fwd0 = fwd0                            # ns, forward base one-way delay of the path
        self.hdr = hdr                              # bytes of header per data packet (mtu = payload + hdr on the wire)
        self.W = self.W_RTT * rtt0                  # ns, shortest batch
        self.D = min(k_min * 8e9 / C, 0.5 * net_rtt)   # ns, target queueing delay
        self.pkt = mtu * 8e9 / C                    # ns, one packet (on the wire, headers included) at line rate
        self.r_min = r_min
        self.y_rev = 0.0                            # ns, the latest ACK's own wait on the way back

    # ------------------------------------------------------------------ start
    def start(self, now, S, B=None):
        """Start rate from the prior: this flow's share of its wave's bytes into the receiver, C S / B.
        B = bytes of all flows into the same receiver released together (this one included); C / N for N equal flows.
        Every flow of the wave then ends at B / C, the wave's ideal completion time (Varys MADD)."""
        B = S if B is None or B < S else B
        self.R = min(self.C, max(self.r_min, self.C / (B / S)))   # the NIC cannot pace below its minimum rate
        self.t_upd = now                            # time of the last rate update
        self.t_post = None                          # time a message was posted to the flow after it had sent everything
        self.b0 = now - self.pkt * self.C / self.R  # reference send time: one packet gap before the first packet
        self.t_dl = now + self._wire(B) * 8e9 / self.C   # the wave's ideal end: B on the wire / C (pace cap M)
        self._new_batch()
        return self.R

    def _wire(self, B):
        payload = self.pkt * self.C / 8e9 - self.hdr
        return B + -(-B // payload) * self.hdr

    def _new_batch(self):
        self.first = None                           # (send time x1, delay y1, arrival a1) of the batch's first ACK
        self.last = None                            # (send time x2, delay y2) of its last ACK
        self.n = self.bytes = 0

    def on_post(self, now, idle, S=None, B=None, pace=False):
        """A new message on a long-lived flow (a persistent QP). idle: the flow had nothing left to send.
        S, B: the message's prior (a collective message, B = the bytes of its step into the receiver NIC from other
        servers); B None: no prior. pace: the pace cap M holds per message (SimAI PRONOIA_COLL_PRIOR 2; 1 without).
        Returns the new rate when the message restarts the flow, else None."""
        if B is None or B <= S:                     # no prior, or B = S: the loop's state is kept (the QP keeps its
            self.t_dl = None                        # 5-tuple and ECMP path); the wave's end belongs to the first message
            if idle:
                self.t_post = now
            return None
        wave = self._wire(B) * 8e9 / self.C
        if not idle:                                # busy: the closed loop goes on; with M the messages end end to end
            self.t_dl = max(self.t_dl or now, now) + wave if pace else None
            return None
        self.R = min(self.C, max(self.r_min, self.C / (B / S)))   # idle: the prior holds per message, as for a new flow
        self.t_upd = self.t_post = now
        self.b0 = now - self.pkt * self.C / self.R
        self.t_dl = now + wave if pace else None
        self._new_batch()
        return self.R

    # ------------------------------------------------------------------ per ACK
    def on_ack(self, now, send_time, rx_time, acked_bytes, unsent):
        """Returns the new rate after a batch closes, else None (rate unchanged). rx_time: when the acked packet reached
        the receiver (carried by the ACK); unsent: bytes not yet sent, on the wire."""
        self.unsent = unsent
        y = max(0.0, rx_time - send_time - self.fwd0)                    # forward queueing delay
        self.y_rev = max(0.0, now - rx_time - (self.rtt0 - self.fwd0))   # the ACK's own wait on the way back
        if self.first is None and send_time < self.t_upd:
            self.b0 = max(self.b0, send_time)       # sent before the last update: not in this batch (one update per loop)
            return None
        if self.first is None:
            self.first = (send_time, y, now)
        self.last = (send_time, y)
        self.n += 1
        self.bytes += acked_bytes
        if now - self.first[2] < self.W or self.n < self.N_MIN or send_time <= self.b0:
            return None
        return self._update(now)

    def window(self, R):
        """Bytes in flight at rate R: OSCAR (NSDI'26) Alg. 2 line 12, w = max(u D_target mu, BDP_base) with u mu = R and
        D_target = RTT0 + D, plus R y_rev (the window spans a round trip, the law sees only the forward queue).
        Compared with the payload in flight (the platform's count), at least one packet."""
        w = max(R * (self.rtt0 + self.D), self.C * self.rtt0) + R * self.y_rev
        return max(round(self.pkt * self.C / 8e9) - self.hdr, int(w / 8e9))

    def _update(self, now):
        (x1, y1, _), (x2, d) = self.first, self.last
        # a message posted after the flow had sent everything leaves a send pause before this batch: measure from one
        # mean sending interval of the batch before its first packet, not from the end of the previous batch
        if self.t_post is not None and self.t_post > self.b0 and x1 >= self.t_post and x2 > x1:
            self.b0 = x1 - (x2 - x1) // (self.n - 1)            # whole ns, as the NIC's clock
        # 1. measure
        r = self.bytes * 8e9 / (x2 - self.b0)                   # my send rate over the batch
        dy = d - y1
        rho = max(1.0 + dy / (x2 - x1) if x2 > x1 else 1.0, r / self.C)   # total arrival rate / C
        dy = max(0.0, dy - self.pkt) if dy > 0 else min(0.0, dy + self.pkt)
        rho_m = max(1.0 + dy / (x2 - x1) if x2 > x1 else 1.0, r / self.C)  # only the change beyond one packet
        T, lag = now - self.b0, now - x2                        # this loop; what the other flows did since x2 is unseen
        # 2. target load: the queue the new rate meets, against my share point (or D above it), within one loop
        dq = max(0.0, d + (rho_m - 1) * lag)
        Dt = self.pkt + (self.D - self.pkt) * (1 - r / (rho * self.C)) if dq <= self.D else self.D
        if d <= self.pkt:                           # empty queue: no share to read; probe to D over the loop at D
            u = 1.0 + (self.D - d) / (T - d + self.D)
        else:
            u = 1.0 + (Dt - dq) / (T - d + max(Dt, dq) + lag)
        # 3. rate: my share r / rho of the arrivals scaled to u C; an increase step never lowers the rate; a C per loop
        ai = self.A * self.C * min(now - self.t_upd, T) / (self.rtt0 + self.W)
        R = u * r / rho
        if u >= max(1.0, rho):
            R = max(self.R, R)
        self.R = min(self.C, max(self.r_min, R + ai))
        if self.t_dl and now < self.t_dl:           # M: no faster than the pace that ends the flow at the wave's end
            self.R = min(self.R, max(self.r_min, self.unsent * 8e9 / (self.t_dl - now)))
        self.decided = {"d": d, "r": r, "rho": rho, "u": u, "R": self.R, "win": self.window(self.R)}
        self.t_upd, self.b0 = now, x2
        self._new_batch()
        return self.R
