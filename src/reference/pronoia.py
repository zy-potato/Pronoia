"""Pronoia: sender-side, per-QP rate control for RoCEv2 in AI training and inference networks.

Reference implementation of the control law, with no simulator attached. It is the readable form of the algorithm;
the SimAI implementation (branch pronoia of the SimAI-Sender and ns-3-alibabacloud-e2e forks; docs/code-map.md lists
its files and functions) follows it line by line.

Inputs, all available to a sender without switch changes:
  per flow, once, before it starts (the prior):  C, S, B; per message of a long-lived flow (a collective's persistent
                                                 QP, T5), once, when it is posted:  S, B of that message
  per ACK:  send time of the acked packet (echoed), the time it reached the receiver (written into the ACK by the
            receiver; clocks synchronized, e.g. PTP), its ECN echo, the bytes it acknowledges
  per path: F0, the forward base one-way delay (propagation and one MTU serialization per hop), and RTT0 (base RTT)
  per switch configuration: K_min, K_max, P_max of RED/ECN

The default path (fair = 29, owd = True) is the control law since T4 (2026-12-18): m29 with the forward one-way
queueing delay. owd = False measures RTT - RTT0 instead (as first designed); fair 0 is the law as first designed and
1-28 the earlier candidates, kept to reproduce earlier results.

Units: time in ns, rates in bit/s, sizes in bytes.

The four constants, each from the literature:
  W_RTT = 0.5      a batch spans at least RTT0 / 2         OSCAR (NSDI'26) Table 4: tau = 0.5 RTT_base
  N_MIN = 3        a batch holds at least 3 ACKs           OSCAR Alg. 1: no estimate from fewer than 3 ACKs
  A     = 0.001    additive increase, a fraction of C      OSCAR U_AI = 0.001
  G     = 1/16     EWMA gain of the ECN fraction           DCTCP (SIGCOMM'10) Eq. (1) (DCQCN uses 1/256)
"""

INF = float("inf")


class Pronoia:
    W_RTT, N_MIN, A, G = 0.5, 3, 0.001, 1 / 16

    def __init__(self, C, rtt0, k_min, k_max, p_max, mtu, r_min=1e9, fair=29, net_rtt=None, owd=True, fwd0=None, hdr=60):
        self.C = C                                  # bit/s, the receiver NIC rate (the bottleneck the prior refers to)
        self.rtt0 = rtt0                            # ns
        self.owd = owd                              # queueing delay from the one-way delay (receiver time - send time)
        self.fwd0 = fwd0                            # ns, forward base one-way delay of the path (owd only)
        assert not owd or fwd0 is not None, "the one-way delay needs the path's forward base delay"
        self.hdr = hdr                              # bytes of header per packet (mtu = payload + hdr on the wire)
        self.W = self.W_RTT * rtt0                  # ns, shortest batch
        self.K = k_min * 8e9 / C                    # ns, queueing delay at which marking starts = K_min / C
        self.D = self.K                             # ns, target queueing delay = K_min / C
        # step-3 candidates (23-28) as combinations: E empty-queue probe (23-28), H slope extrapolated no further than its
        # span (24, 25, 28), K target at most half the network's base BDP (25-28), A the a C term on every update (27, 28)
        self.H, self.Kc, self.Ac = fair in (24, 25, 28), fair >= 25, fair >= 27
        if self.Kc and net_rtt:                  # 25: at most half the network's base BDP (OSCAR NSDI'26 4, A.2:
            self.D = min(self.D, 0.5 * net_rtt)     # D_target = 1.5 RTT_base), whatever K_min is (net_rtt: SimAI maxRtt)
        self.D_max = k_max * 8e9 / C                # ns, queueing delay at which marking reaches P_max
        self.p_max = p_max
        self.pkt = mtu * 8e9 / C                    # ns, one packet (on the wire, headers included) at line rate
        self.r_min = r_min
        # fair (stage 3 candidates for fair convergence; 0 = the law as designed):
        #   1 (b): steps that are not increase steps use r and rho smoothed by an EWMA of gain G (no new constant)
        #   2 (c): every update adds the a C term, as OSCAR Alg. 2 line 11 adds U_AI after every estimate
        #   12 (l, stage 4): a batch holds only packets sent after the last update; up to D the target is the share
        #      point D (1 - s), s = r / (rho C), both ways (no hold band); no a C
        #   17 (stage 4): l + the queue the new rate meets, d + (rho - 1)(now - x2), and the gain over the loop at the
        #      larger of that queue and the target, T - d + max(target, queue)
        #   21: 17 with the slope beyond one packet for that queue and the share point on the band (one packet, D]
        #   22: 21 with the gain also over the lag now - x2 (SimAI PRONOIA_FAIR 22)
        #   23 (step 3): 22, and an empty queue (d <= one packet, as in the law) shows no share: probe to D over the
        #      loop at D, u = 1 + (D - d) / (T - d + D) (the time scale of 13)
        #   24: 23 with the slope extrapolated no further than the span it was measured over, min(now - x2, x2 - x1)
        #   25: 24 with D at most half the network's base BDP (OSCAR's target), whatever K_min is
        #   26: 23 with that D (no 24);  27: 26 with the a C term on every update (OSCAR);  28: 27 with 24
        #   29: 27, and never faster than the pace that ends the flow at its wave's ideal end t_dl = start + B / C
        #       (Varys MADD through the whole flow): R <= unsent / (t_dl - now) (on the wire)
        self.fair = fair

    # ------------------------------------------------------------------ start
    def start(self, now, S, B=None):
        """Start rate from the prior: this flow's share of its wave's bytes into the receiver, C S / B.
        B = bytes of all flows into the same receiver released together (this one included); C / N for N equal flows.
        Every flow of the wave then ends at B / C, the wave's ideal completion time (Varys MADD)."""
        B = S if B is None or B < S else B
        self.R = min(self.C, max(self.r_min, self.C / (B / S)))   # the NIC cannot pace below its minimum rate
        self.p_hat = 0.0                            # EWMA of the ECN fraction
        self.t_upd = now                            # time of the last rate update
        self.t_post = -INF                          # time a message was posted to the flow after it had sent everything
        self.r_bar = self.rho_bar = None            # fair = 1: EWMA of r and rho, set by the first batch
        self.b0 = now - self.pkt * self.C / self.R  # reference send time: one packet gap before the first packet
        payload = self.pkt * self.C / 8e9 - self.hdr
        self.t_dl = now + (B + -(-B // payload) * self.hdr) * 8e9 / self.C   # fair 29: the wave's ideal end, B on the wire / C
        self._new_batch()
        return self.R

    def _new_batch(self):
        self.first = None                           # (send time x1, delay y1, arrival a1) of the batch's first ACK
        self.last = None                            # (send time x2, delay y2) of its last ACK
        self.n = self.n_ecn = self.bytes = 0

    def on_post(self, now, idle, S=None, B=None, pace=False):
        """A new message on a long-lived flow (a persistent QP). idle: the flow had nothing left to send.
        S, B: the message's prior (T5: a collective message, B = the bytes of its step into the receiver NIC from other
        servers); B None: no prior. pace: the pace cap M holds per message (SimAI PRONOIA_COLL_PRIOR 2; 1 without).
        Returns the new rate when the message restarts the flow, else None."""
        if B is None or B < S:                      # no prior: the wave's deadline belongs to the first message
            self.t_dl = None
            if idle:
                self.t_post = now
            return None
        payload = self.pkt * self.C / 8e9 - self.hdr
        wave = (B + -(-B // payload) * self.hdr) * 8e9 / self.C   # B on the wire / C
        if not idle:                                # busy: the closed loop goes on; with M the messages end end to end,
            self.t_dl = max(self.t_dl or now, now) + wave if pace else None   # each at its own wave's pace
            return None
        # idle: the prior holds per message, as for a new flow (the rate the loop learnt belongs to the previous step)
        self.R = min(self.C, max(self.r_min, self.C / (B / S)))
        self.t_upd = self.t_post = now              # the send pause before it counts as for any post to an idle flow
        self.b0 = now - self.pkt * self.C / self.R
        self.t_dl = now + wave if pace else None
        self._new_batch()                           # p_hat (the ECN EWMA) is kept
        return self.R

    # ------------------------------------------------------------------ per ACK
    def on_ack(self, now, send_time, rx_time, ecn, acked_bytes, unsent=None, rtt=None):
        """Returns the new rate after a batch closes, else None (rate unchanged). rx_time: when the acked packet reached
        the receiver (carried by the ACK); rtt: now - send_time, used only with owd = False. unsent: bytes not yet sent,
        on the wire (fair 29 only)."""
        self.unsent = unsent
        if self.owd:                                # forward queueing delay: the ACK's way back does not count
            y = max(0.0, rx_time - send_time - self.fwd0)
        else:
            y = max(0.0, (now - send_time if rtt is None else rtt) - self.rtt0)
        if self.fair >= 12 and self.first is None and send_time < self.t_upd:
            self.b0 = max(self.b0, send_time)       # sent before the last update: not in this batch (one update per loop)
            return None
        if self.first is None:
            self.first = (send_time, y, now)
        self.last = (send_time, y)
        self.n += 1
        self.n_ecn += bool(ecn)
        self.bytes += acked_bytes
        if now - self.first[2] < self.W or self.n < self.N_MIN or send_time <= self.b0:
            return None
        return self._update(now)

    def ecn_cap(self, f):
        """Largest forward queueing delay that the ECN marks can confirm: the RED curve read backwards.
        Reverse-path delay brings no marks, so delay above this cap is not counted as queue."""
        self.p_hat += self.G * (f - self.p_hat)
        p = 1.0 if f >= self.p_max else max(f, self.p_hat)
        return INF if p >= self.p_max else self.K + p / self.p_max * (self.D_max - self.K)

    def _update(self, now):
        (x1, y1, _), (x2, y2) = self.first, self.last
        # a message posted after the flow had sent everything leaves a send pause before this batch: measure from one
        # mean sending interval of the batch before its first packet, not from the end of the previous batch
        if self.t_post > self.b0 and x1 >= self.t_post and x2 > x1:
            self.b0 = x1 - (x2 - x1) // (self.n - 1)            # whole ns, as the NIC's clock
        # 1. measure
        cap = self.ecn_cap(self.n_ecn / self.n)
        d = min(y2, cap)                                        # queueing delay now
        r = self.bytes * 8e9 / (x2 - self.b0)                   # my send rate over the batch
        if y1 > cap or y2 > cap or x2 <= x1:
            rho = 1.0
        else:
            rho = 1.0 + (d - y1) / (x2 - x1)                    # total arrival rate / C = delay slope + 1
        rho = max(rho, r / self.C)
        T = now - self.b0                                       # this loop's length
        # 2. target load: bring the queue back to D within one loop; hold while full and not above target
        u = 1.0 if self.pkt < d <= self.D else 1.0 - (d - self.D) / T
        if self.fair >= 12:
            s_ = r / (rho * self.C)                             # my share of the arrivals
            if self.fair >= 21:                                 # share point on the band (one packet, D]: up to one packet
                Di = self.pkt + (self.D - self.pkt) * (1 - s_)  # counts as an empty queue, as in the law
            else:
                Di = self.D * (1 - s_)                          # share point
            if self.fair == 12:
                u = 1.0 + (Di - d) / T if d <= self.D else u
            else:
                slope = rho - 1                                 # 17: the measured slope
                if self.fair >= 21 and not (y1 > cap or y2 > cap or x2 <= x1):
                    dy = d - y1                                 # 21, 22: only the part beyond one packet is a measured slope
                    dy = max(0.0, dy - self.pkt) if dy > 0 else min(0.0, dy + self.pkt)
                    slope = max(1.0 + dy / (x2 - x1), r / self.C) - 1
                horizon = min(now - x2, x2 - x1) if self.H else now - x2   # 24: no further than measured
                dq = max(0.0, d + slope * horizon)              # the queue the new rate meets (slope over the ACK's way back)
                Dt = Di if dq <= self.D else self.D
                H = T - d + max(Dt, dq)                         # the loop at the larger of queue and target (> 0)
                if self.fair >= 22:
                    H += now - x2                               # the other flows' updates since x2 are not seen yet
                u = 1.0 + (Dt - dq) / H
                if self.fair >= 23 and d <= self.pkt:           # empty queue: no share to read; probe to D (loop at D)
                    u = 1.0 + (self.D - d) / (T - d + self.D)
        if self.fair == 1:
            if self.r_bar is None:
                self.r_bar, self.rho_bar = r, rho
            else:
                self.r_bar += self.G * (r - self.r_bar)
                self.rho_bar += self.G * (rho - self.rho_bar)
        # 3. rate: my share r / rho of the arrivals, scaled to the target load u C
        ai = self.A * self.C * min(now - self.t_upd, T) / (self.rtt0 + self.W)   # a C per loop, common to all flows
        if self.fair >= 12 and not self.Ac:
            ai = 0.0                                            # the share point equalizes
        R = u * r / rho
        if u >= max(1.0, rho):                                  # increase step: never lower, plus a common a C per loop
            R = max(self.R, R) + ai
        elif self.fair == 1:
            R = u * self.r_bar / self.rho_bar
        elif self.fair == 2 or self.Ac:
            R += ai
        self.R = min(self.C, max(self.r_min, R))           # r_min: the NIC's minimum rate (SimAI MIN_RATE)
        if self.fair == 29 and self.t_dl and now < self.t_dl and self.unsent is not None:
            self.R = min(self.R, max(self.r_min, self.unsent * 8e9 / (self.t_dl - now)))   # no faster than the wave's pace
        self.decided = {"d": d, "r": r, "rho": rho, "u": u, "R": self.R}   # for simai/tests/ref_vs_trace.py
        self.t_upd, self.b0 = now, x2
        self._new_batch()
        return self.R
