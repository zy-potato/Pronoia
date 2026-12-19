"""Pronoia: sender-side, per-QP rate control for RoCEv2 in AI training and inference networks.

Reference implementation of the control law, with no simulator attached. It is the readable form of the algorithm;
the SimAI implementation (branch pronoia of the SimAI-Sender and ns-3-alibabacloud-e2e forks; docs/code-map.md lists
its files and functions) follows it line by line.

Inputs, all available to a sender without switch changes:
  per flow, once, before it starts (the prior):  C, S, B; per message of a long-lived flow (a collective's persistent
                                                 QP, T5), once, when it is posted:  S, B of that message
  per ACK:  send time of the acked packet (the sender's own record, TIMELY SIGCOMM'15 3.1, Swift SIGCOMM'20 3.2;
            SimAI PRONOIA_TX_TS 1), the time it reached the receiver (written into the ACK by the receiver; clocks
            synchronized, e.g. PTP), its ECN echo, the bytes it acknowledges
  per path: F0, the forward base one-way delay (propagation and one MTU serialization per hop), and RTT0 (base RTT)
  per switch configuration: K_min, K_max, P_max of RED/ECN

The default path (fair = 29, owd = True) is the control law since T4 (2026-12-18): m29 with the forward one-way
queueing delay. owd = False measures RTT - RTT0 instead (as first designed); fair 0 is the law as first designed and
1-28 the earlier candidates, kept to reproduce earlier results. T5 candidates for ECMP collisions (fix plan C,
reports/2026-12-18-t5-fix-plan.md section 4): fair 30 (C3-b), 31 (C3-b + C2), 32 (C3-a), and the window win 1-3 (C1).

Units: time in ns, rates in bit/s, sizes in bytes.

The four constants, each from the literature:
  W_RTT = 0.5      a batch spans at least RTT0 / 2         OSCAR (NSDI'26) Table 4: tau = 0.5 RTT_base
  N_MIN = 3        a batch holds at least 3 ACKs           OSCAR Alg. 1: no estimate from fewer than 3 ACKs
  A     = 0.001    additive increase, a fraction of C      OSCAR U_AI = 0.001
  G     = 1/16     EWMA gain of the ECN fraction           DCTCP (SIGCOMM'10) Eq. (1) (DCQCN uses 1/256)
                   (unused by fair 30, 31: no ECN cap on the one-way delay, fix plan C3-b)
"""

INF = float("inf")


class Pronoia:
    W_RTT, N_MIN, A, G = 0.5, 3, 0.001, 1 / 16

    def __init__(self, C, rtt0, k_min, k_max, p_max, mtu, r_min=1e9, fair=29, net_rtt=None, owd=True, fwd0=None, hdr=52,
                 win=0, abl=0):
        self.C = C                                  # bit/s, the receiver NIC rate (the bottleneck the prior refers to)
        self.rtt0 = rtt0                            # ns
        self.owd = owd                              # queueing delay from the one-way delay (receiver time - send time)
        self.fwd0 = fwd0                            # ns, forward base one-way delay of the path (owd only)
        assert not owd or fwd0 is not None, "the one-way delay needs the path's forward base delay"
        self.hdr = hdr                              # bytes of header per packet (mtu = payload + hdr on the wire): 52 B
                                                    # (SimAI PRONOIA_TX_TS 1), 60 B with a send timestamp in the packet
        assert fair not in (30, 31, 33, 34) or owd, "fair 30, 31, 33 (no ECN cap) are defined on the one-way delay"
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
        #   T5 (fix plan C, ECMP collisions; all on top of 29):
        #   30 (C3-b): no ECN cap on the one-way delay (the cap kept reverse-path delay out of y, v11 A4/A5; the one-way
        #       delay has none), d = y2 and rho from y1, y2; G unused
        #   31 (C3-b + C2): 30, and the ACKs that 29 skips (packets sent before the last update) form batches of their
        #       own (same W, N_MIN); when one shows d > D and rho > 1, R <- min(R, u r / rho) with r that batch's own
        #       send rate (the rate before the update) as the reference: HPCC SIGCOMM'19 3.3 eq. (4), a reaction to
        #       every ACK without reacting twice to the same congestion; increases stay once per loop
        #   32 (C3-a): the ECN cap clips both ends, y1 and y2, and the slope is computed (not rho = 1)
        #   33 (K3-b): 30 with the slope beyond one packet also in the rate (rho = rho_m): a delay change within one
        #       packet is the interleaving of the arrivals, not a slope (reports/2026-12-19-t5-kv.md)
        self.fair = fair
        self.abl = abl                              # fair 34: PRONOIA_ABL bits (_m1)
        # win (C1, SimAI PRONOIA_WIN): bytes in flight, a sending constraint next to the rate (window()); 0 none;
        # 4 (K3-a): window 1 set at a start or restart only, cleared by the first rate update
        self.win = win
        self.y_rev = 0.0                            # ns, reverse-path queueing of the latest ACK (owd: rev - (RTT0 - F0))
        self.pre = None                             # fair 31: the batch of skipped ACKs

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
        self.pre = None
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
        if B is None or B <= S:                     # no prior, or B = S (fix plan B: the loop's state is kept, since a
                                                    # persistent QP keeps its 5-tuple, its ECMP path and the collision it
                                                    # learnt): the wave's deadline belongs to the first message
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
        self.pre = None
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
            self.y_rev = max(0.0, now - rx_time - (self.rtt0 - self.fwd0))   # the ACK's own wait on the way back
        else:
            y = max(0.0, (now - send_time if rtt is None else rtt) - self.rtt0)
        if self.fair >= 12 and self.first is None and send_time < self.t_upd and not (self.fair == 34 and self.abl & 128):
            out = self._pre_ack(now, send_time, y, acked_bytes) if self.fair == 31 else None
            self.b0 = max(self.b0, send_time)       # sent before the last update: not in this batch (one update per loop)
            return out
        if self.first is None:
            self.first = (send_time, y, now)
        self.last = (send_time, y)
        self.n += 1
        self.n_ecn += bool(ecn)
        self.bytes += acked_bytes
        if now - self.first[2] < self.W or self.n < self.N_MIN or send_time <= self.b0:
            return None
        return self._update(now)

    def _slope_beyond_pkt(self, d, y1, x1, x2, r):
        """fair >= 19: the delay change over a batch is known to one packet; only the part beyond it is a slope"""
        dy = d - y1
        dy = max(0.0, dy - self.pkt) if dy > 0 else min(0.0, dy + self.pkt)
        return max(1.0 + dy / (x2 - x1), r / self.C)

    def _pre_ack(self, now, x, y, nbytes):
        """fair 31 (C2): an ACK of a packet sent before the last update. Returns the rate when its batch closes."""
        if self.pre is None:
            self.pre = {"b0": self.b0, "x1": x, "y1": y, "a1": now, "n": 0, "bytes": 0}
        q = self.pre
        q["n"] += 1
        q["bytes"] += nbytes
        if now - q["a1"] < self.W or q["n"] < self.N_MIN or x <= q["b0"]:
            return None
        self.pre = None                             # the next one starts after x (self.b0 becomes x)
        x1, y1, x2, d, b0 = q["x1"], q["y1"], x, y, q["b0"]
        r = q["bytes"] * 8e9 / (x2 - b0)            # the batch's own send rate: the rate before the last update
        rho = 1.0 + (d - y1) / (x2 - x1) if x2 > x1 else 1.0
        rho_m = self._slope_beyond_pkt(d, y1, x1, x2, r) if x2 > x1 else max(1.0, r / self.C)
        rho = max(rho, r / self.C)
        T = now - b0
        u, R = 1.0, self.R
        if d > self.D and rho > 1.0:                # the law's decision (29) on these ACKs, as a decrease only
            Di = self.pkt + (self.D - self.pkt) * (1 - r / (rho * self.C))
            dq = max(0.0, d + (rho_m - 1) * (now - x2))
            Dt = Di if dq <= self.D else self.D
            u = 1.0 + (Dt - dq) / (T - d + max(Dt, dq) + (now - x2))
            R = min(self.R, max(self.r_min, u * r / rho))
        self.R = R
        self.decided = {"d": d, "r": r, "rho": rho, "u": u, "R": R, "inc": 2, "win": self.window(R)}
        return R

    def window(self, R):
        """C1 (SimAI PRONOIA_WIN): bytes in flight at rate R. R (T0 + D) is OSCAR (NSDI'26) Alg. 2 line 12,
        w = max(u D_target mu, BDP_base) with r = u mu and D_target = T0 + D; R y_rev is added because the window
        spans a round trip while the law sees only the forward queue (one-way delay, U7-3): y_rev is the latest ACK's
        own wait on the way back.  win 1: max(R (T0 + D), C T0) + R y_rev;  2: R (T0 + D) + R y_rev (no BDP floor);
        3: R T0 + R y_rev (HPCC SIGCOMM'19 3.2, W = B T scaled by R / C: no room for the target queue).
        Compared with the payload in flight (the platform's count), at least one packet."""
        if not self.win:
            return None
        T0 = self.rtt0
        w = {1: max(R * (T0 + self.D), self.C * T0), 2: R * (T0 + self.D), 3: R * T0, 4: max(R * (T0 + self.D), self.C * T0)}[self.win]
        payload = round(self.pkt * self.C / 8e9) - self.hdr
        return max(payload, int((w + R * self.y_rev) / 8e9))

    def ecn_cap(self, f):
        """Largest forward queueing delay that the ECN marks can confirm: the RED curve read backwards.
        Reverse-path delay brings no marks, so delay above this cap is not counted as queue."""
        self.p_hat += self.G * (f - self.p_hat)
        p = 1.0 if f >= self.p_max else max(f, self.p_hat)
        return INF if p >= self.p_max else self.K + p / self.p_max * (self.D_max - self.K)

    def _m1(self, now):
        """fair 34 (M1, prune plan 3.3): 30 as one expression per step; abl: the PRONOIA_ABL bits (1 Dt = D, 2 a C only
        when u >= 1, 4 no a C, 8 dq = d, 16 no lag in the horizon, 32 the raw slope, 64 no pace cap, 128 no fresh batch;
        256 the empty-queue probe and 512 the increase step's max as in 30: fair 34 with abl 768 = fair 30)"""
        (x1, y1, _), (x2, d) = self.first, self.last
        a, lag, T = self.abl, now - x2, now - self.b0
        r = self.bytes * 8e9 / (x2 - self.b0)
        dy = d - y1
        rho = max(1.0 + dy / (x2 - x1) if x2 > x1 else 1.0, r / self.C)
        if not a & 32:                              # for the queue ahead: only the change beyond one packet is a slope
            dy = max(0.0, dy - self.pkt) if dy > 0 else min(0.0, dy + self.pkt)
        rho_m = max(1.0 + dy / (x2 - x1) if x2 > x1 else 1.0, r / self.C)
        dq = d if a & 8 else max(0.0, d + (rho_m - 1) * lag)   # the queue the new rate meets
        share = not a & 1 and d > self.pkt and dq <= self.D
        Dt = self.pkt + (self.D - self.pkt) * (1 - r / (rho * self.C)) if share else self.D
        u = 1.0 + (Dt - dq) / (T - d + max(Dt, dq) + (0.0 if a & 16 else lag))
        if a & 256 and d <= self.pkt:
            u = 1.0 + (self.D - d) / (T - d + self.D)
        ai = 0.0 if a & 4 or (a & 2 and u < 1.0) else self.A * self.C * min(now - self.t_upd, T) / (self.rtt0 + self.W)
        R = u * r / rho
        if a & 512 and u >= max(1.0, rho):
            R = max(self.R, R)
        self.R = min(self.C, max(self.r_min, R + ai))
        if not a & 64 and self.t_dl and now < self.t_dl and self.unsent is not None:
            self.R = min(self.R, max(self.r_min, self.unsent * 8e9 / (self.t_dl - now)))
        self.decided = {"d": d, "r": r, "rho": rho, "u": u, "R": self.R, "inc": int(u >= max(1.0, rho)),
                        "win": 0 if self.win == 4 else self.window(self.R)}
        self.t_upd, self.b0 = now, x2
        self._new_batch()
        return self.R

    def _update(self, now):
        (x1, y1, _), (x2, y2) = self.first, self.last
        # a message posted after the flow had sent everything leaves a send pause before this batch: measure from one
        # mean sending interval of the batch before its first packet, not from the end of the previous batch
        if self.t_post > self.b0 and x1 >= self.t_post and x2 > x1:
            self.b0 = x1 - (x2 - x1) // (self.n - 1)            # whole ns, as the NIC's clock
        if self.fair == 34:
            return self._m1(now)
        # 1. measure
        cap = INF if self.fair in (30, 31, 33) else self.ecn_cap(self.n_ecn / self.n)   # 30, 31, 33: no ECN cap (C3-b)
        d = min(y2, cap)                                        # queueing delay now
        r = self.bytes * 8e9 / (x2 - self.b0)                   # my send rate over the batch
        if self.fair == 32:                                     # C3-a: both ends clipped to the cap, slope computed
            y1 = min(y1, cap)
        sloped = x2 > x1 and (self.fair == 32 or not (y1 > cap or y2 > cap))
        rho = 1.0 + (d - y1) / (x2 - x1) if sloped else 1.0     # total arrival rate / C = delay slope + 1
        if self.fair == 33 and sloped:                          # K3-b: only the slope beyond one packet, also here
            rho = self._slope_beyond_pkt(d, y1, x1, x2, r)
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
                if self.fair >= 21 and sloped:                  # 21, 22: only the part beyond one packet is a measured slope
                    slope = self._slope_beyond_pkt(d, y1, x1, x2, r) - 1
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
        if self.fair >= 29 and self.t_dl and now < self.t_dl and self.unsent is not None:
            self.R = min(self.R, max(self.r_min, self.unsent * 8e9 / (self.t_dl - now)))   # no faster than the wave's pace
        self.decided = {"d": d, "r": r, "rho": rho, "u": u, "R": self.R, "inc": int(u >= max(1.0, rho)),
                        "win": 0 if self.win == 4 else self.window(self.R)}            # for simai/tests/ref_vs_trace.py
        self.t_upd, self.b0 = now, x2
        self.pre = None
        self._new_batch()
        return self.R
