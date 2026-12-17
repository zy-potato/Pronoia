#!/usr/bin/env python3
"""
Pronoia control-loop micro-simulator (local sanity check ONLY, NOT SimAI).

Model: N senders -> one bottleneck switch egress (FIFO, RED/ECN marked at DEQUEUE, as SimAI SwitchNotifyDequeue)
       -> receiver -> per-packet ACK (echoes send timestamp + ECN bit) -> sender.
Limits: single bottleneck, infinite buffer, no ACK coalescing, no reverse-path queueing except an injectable
        extra delay; optional PFC (--pfc KB): one shared XOFF threshold, hop-by-hop hold of in-flight packets.

Usage:
  python3 sim/pronoia_microsim.py                                   # all controllers x all scenarios, no PFC
  python3 sim/pronoia_microsim.py --ctl v11 --pfc 1536              # v11 with PFC at 1.5 MB
  python3 sim/pronoia_microsim.py --ctl v11 --scen 2 --trace 0      # per-update trace of flow 0
  python3 sim/pronoia_microsim.py --ctl v8 --start linerate         # reactive line-rate start (Module 0 baseline)

Controllers:
  v1_1 : R_ref/U_k with (R_ref, t_sync) causal sync and ECN soft-clamp (the "v1.1" fix of v1.0)
  v8   : 2026-12-16 baseline. two-window post-sync causal gradient + reverse-delay ECN gate
  v10  : v8 + window-1 emergency cut + empty-pipe 1.6x boost (rejected)
  v11  : review proposal (reports/2026-12-16-v11-review.md): batched estimator, measured-rate reference,
         inverse-RED ECN ceiling, hold band, loop-delay horizon, prior-scaled AI on increase steps

All numbers printed are micro-model outputs and must never be reported as SimAI results.
"""
import argparse
from collections import deque

# ----------------------------------------------------------------------------
# Network / switch constants (defaults; override via run())
# ----------------------------------------------------------------------------
DEF = dict(C_gbps=400.0, rtt0_us=12.0, mtu_bytes=4096,
           kmin_kb=200.0, kmax_kb=800.0, pmax=0.2, dt_ns=10)


def make_ctx(p):
    C_bps = p["C_gbps"] * 1e9
    C_bpns = C_bps / 8.0 / 1e9
    rtt0 = p["rtt0_us"] * 1000.0
    kmin_b = p["kmin_kb"] * 1024.0
    kmax_b = p["kmax_kb"] * 1024.0
    return dict(C_bps=C_bps, C_bpns=C_bpns, rtt0=rtt0, kmin_b=kmin_b, kmax_b=kmax_b,
                d_min=kmin_b / C_bpns,   # K_min expressed as queueing delay (ns)
                d_max=kmax_b / C_bpns)   # K_max expressed as queueing delay (ns)


# ----------------------------------------------------------------------------
# Shared signal conditioning: reverse-path delay gate (fix for Bug 3)
# Delay above K_min/C that is NOT corroborated by ECN is pulled toward d_target.
# ----------------------------------------------------------------------------
def ecn_gated_delay(dq_bar, p_inst, d_min, d_max, d_target):
    excess = max(0.0, min(1.0, (dq_bar - d_min) / max(1.0, d_max - d_min)))
    s_rev = excess * (1.0 - min(1.0, p_inst / 0.05))
    return (1.0 - s_rev) * dq_bar + s_rev * d_target


# ----------------------------------------------------------------------------
# Controller v1_1  (R_ref / U_k, causal sync on every epoch; soft clamp at K_max/C)
# ----------------------------------------------------------------------------
class CtlV1_1:
    name = "v1_1"

    def __init__(self, ctx):
        self.c = ctx
        self.d_target = min(0.5 * ctx["rtt0"], 0.5 * ctx["d_min"])
        self.U_AI = 0.001

    def init_flow(self, fl, R0, t0):
        fl.update(R=R0, R_ref=R0, t_sync=t0, ep=t0, sdq=0.0, sts=0.0, n=0, ne=0,
                  pdq=0.0, pts=0.0, hp=False, g=0.0, pe=0.0)

    def on_ack(self, fl, arr_t, sts, ecn, q, log):
        c = self.c
        dq = max(0.0, (arr_t - sts) - c["rtt0"])
        fl["sdq"] += dq; fl["sts"] += arr_t; fl["n"] += 1; fl["ne"] += int(ecn)
        if arr_t - fl["ep"] < 0.5 * c["rtt0"]:
            return
        dq_bar = fl["sdq"] / fl["n"]; mid = fl["sts"] / fl["n"]; fe = fl["ne"] / fl["n"]
        fl["pe"] = (15 / 16) * fl["pe"] + (1 / 16) * fe
        if fl["hp"] and mid > fl["pts"]:
            fl["g"] = 0.8 * fl["g"] + 0.2 * (dq_bar - fl["pdq"]) / (mid - fl["pts"])
        fl["pdq"], fl["pts"], fl["hp"] = dq_bar, mid, True
        dqt = (1 - fl["pe"]) * min(dq_bar, c["d_max"]) + fl["pe"] * dq_bar
        if sts >= fl["t_sync"]:
            fl["R_ref"] = fl["R"]; fl["t_sync"] = arr_t
        U = (dqt + c["rtt0"] * max(0.0, 1 + fl["g"])) / (c["rtt0"] + self.d_target)
        U = max(0.5, U / (1 - 0.5 * fl["pe"]))
        fl["R"] = max(1e8, min(c["C_bps"], fl["R_ref"] / U + self.U_AI * c["C_bps"]))
        if log is not None:
            log(arr_t, q, dqt, fl["g"], fl["pe"], U, fl["R"], "")
        fl["ep"] = arr_t; fl["sdq"] = 0.0; fl["sts"] = 0.0; fl["n"] = 0; fl["ne"] = 0


# ----------------------------------------------------------------------------
# Controller v8  (CURRENT BASELINE)
#   * measurement window W = 0.5 RTT0 (wall-clock, opened by first ACK)
#   * a window is "post-sync" iff ALL its ACKed packets were sent at/after t_sync
#   * stage 0 -> first post-sync window = anchor point (w1)
#   * stage 1 -> second post-sync window = gradient g = d(dq_tilde)/d(t_send) and update
#   * pre-sync windows may only issue an emergency CUT (never an increase)
# ----------------------------------------------------------------------------
class CtlV8:
    name = "v8"

    def __init__(self, ctx, d_target_frac=0.6, T_d_rtt=1.0, U_AI=0.0025,
                 udes_lo=0.75, udes_hi=1.45, emerg_g=0.15, emerg_ratio=0.9):
        self.c = ctx
        self.d_target = d_target_frac * ctx["d_min"]
        self.T_d = T_d_rtt * ctx["rtt0"]
        self.U_AI = U_AI
        self.udes_lo, self.udes_hi = udes_lo, udes_hi
        self.emerg_g, self.emerg_ratio = emerg_g, emerg_ratio

    def init_flow(self, fl, R0, t0):
        fl.update(R=R0, R_anchor=R0, t_sync=t0, ep=-1.0, sdq=0.0, sts=0.0, mints=1e18,
                  n=0, ne=0, stage=0, w1_dqt=0.0, w1_ts=0.0, pre_dqt=0.0, pre_ts=-1.0, pe=0.0)

    # --- the two update kernels -------------------------------------------
    def u_des(self, dqt, pe):
        v = 1.0 + (self.d_target - dqt) / self.T_d - 0.25 * pe
        return max(self.udes_lo, min(self.udes_hi, v))

    def post_sync_update(self, fl, arr_t, dqt, mts, pinst, q, log):
        c = self.c
        if fl["stage"] == 0:
            fl["w1_dqt"], fl["w1_ts"], fl["stage"] = dqt, mts, 1
            # fast path: the very first post-sync window is already empty -> probe
            if dqt < 200.0 and pinst < 0.01:
                fl["R_anchor"] = fl["R"]
                fl["R"] = max(1e8, min(c["C_bps"], fl["R_anchor"] * 1.45 + self.U_AI * c["C_bps"]))
                fl["t_sync"] = arr_t; fl["stage"] = 0
                if log is not None:
                    log(arr_t, q, dqt, 0.0, fl["pe"], 1 / 1.45, fl["R"], "empty-probe")
            return
        g = (dqt - fl["w1_dqt"]) / max(100.0, mts - fl["w1_ts"])
        u_tx = max(0.5, min(16.0, 1.0 + g))
        U = u_tx / self.u_des(dqt, fl["pe"])
        fl["R_anchor"] = fl["R"]
        R_ai = self.U_AI * c["C_bps"] if U <= 1.02 else 0.0
        fl["R"] = max(1e8, min(c["C_bps"], fl["R_anchor"] / U + R_ai))
        fl["t_sync"] = arr_t; fl["stage"] = 0
        if log is not None:
            log(arr_t, q, dqt, g, fl["pe"], U, fl["R"], "sync")

    def pre_sync_update(self, fl, arr_t, dqt, mts, fe, q, log):
        if fl["pre_ts"] >= 0 and mts > fl["pre_ts"] + 100.0:
            g_pre = (dqt - fl["pre_dqt"]) / (mts - fl["pre_ts"])
            if (dqt > self.c["d_min"] or fe > 0) and g_pre > self.emerg_g:
                U = min(16.0, 1.0 + g_pre) / max(self.udes_lo, 1.0 + (self.d_target - dqt) / self.T_d - 0.25 * fl["pe"])
                R_cand = fl["R_anchor"] / U
                if R_cand < self.emerg_ratio * fl["R"]:
                    fl["R"] = max(1e8, R_cand); fl["t_sync"] = arr_t; fl["stage"] = 0
                    if log is not None:
                        log(arr_t, q, dqt, g_pre, fl["pe"], U, fl["R"], "emergency")
        fl["pre_dqt"], fl["pre_ts"] = dqt, mts

    # --- per-ACK entry ------------------------------------------------------
    def on_ack(self, fl, arr_t, sts, ecn, q, log):
        c = self.c
        dq = max(0.0, (arr_t - sts) - c["rtt0"])
        if fl["ep"] < 0:
            fl["ep"] = arr_t
        fl["sdq"] += dq; fl["sts"] += sts; fl["mints"] = min(fl["mints"], sts)
        fl["n"] += 1; fl["ne"] += int(ecn)
        if arr_t - fl["ep"] < 0.5 * c["rtt0"]:
            return
        dq_bar = fl["sdq"] / fl["n"]; mts = fl["sts"] / fl["n"]; fe = fl["ne"] / fl["n"]
        fl["pe"] = (7 / 8) * fl["pe"] + (1 / 8) * fe
        pinst = max(fe, fl["pe"])
        fl["fe_last"] = fe
        dqt = ecn_gated_delay(dq_bar, pinst, c["d_min"], c["d_max"], self.d_target)
        if fl["mints"] >= fl["t_sync"]:
            self.post_sync_update(fl, arr_t, dqt, mts, pinst, q, log)
        else:
            self.pre_sync_update(fl, arr_t, dqt, mts, fe, q, log)
        fl["ep"] = arr_t; fl["sdq"] = 0.0; fl["sts"] = 0.0; fl["mints"] = 1e18; fl["n"] = 0; fl["ne"] = 0


# ----------------------------------------------------------------------------
# Controller v10 = v8 + window-1 emergency cut + two-window empty-pipe 1.6x
# ----------------------------------------------------------------------------
class CtlV10(CtlV8):
    name = "v10"

    def __init__(self, ctx):
        super().__init__(ctx, udes_hi=1.30)

    def post_sync_update(self, fl, arr_t, dqt, mts, pinst, q, log):
        c = self.c
        if fl["stage"] == 0:
            fl["w1_dqt"], fl["w1_ts"], fl["stage"] = dqt, mts, 1
            if fl["fe_last"] >= 0.5 or dqt > 2.0 * c["d_min"]:
                dt0 = max(500.0, mts - fl["t_sync"])
                u_lb = max(1.5, 1.0 + (dqt - c["d_min"]) / dt0)
                fl["R_anchor"] = fl["R"]; fl["R"] = max(1e8, fl["R_anchor"] / u_lb)
                fl["t_sync"] = arr_t; fl["stage"] = 0
                if log is not None:
                    log(arr_t, q, dqt, 0.0, fl["pe"], u_lb, fl["R"], "w1-cut")
            return
        g = (dqt - fl["w1_dqt"]) / max(100.0, mts - fl["w1_ts"])
        u_tx = max(0.5, min(16.0, 1.0 + g))
        if fl["w1_dqt"] < 0.1 * self.d_target and dqt < 0.1 * self.d_target and pinst < 0.01:
            ud = 1.60
        else:
            ud = self.u_des(dqt, fl["pe"])
        U = u_tx / ud
        fl["R_anchor"] = fl["R"]
        R_ai = self.U_AI * c["C_bps"] if U <= 1.02 else 0.0
        fl["R"] = max(1e8, min(c["C_bps"], fl["R_anchor"] / U + R_ai))
        fl["t_sync"] = arr_t; fl["stage"] = 0
        if log is not None:
            log(arr_t, q, dqt, g, fl["pe"], U, fl["R"], "sync")



# ----------------------------------------------------------------------------
# Controller v11 (proposal of the 2026-12-16 review; see reports/2026-12-16-v11-review.md)
# Non-topology parameters (4, all from the literature):
#   W = 0.5 RTT0, n_min = 3  (OSCAR Alg.1 batched estimator)      g_e = 1/16 (DCTCP alpha estimator)
#   eta = 0.95               (HPCC: W_AI = W_init (1 - eta) / N, here N = N_prior)
# Everything else comes from the switch/NIC configuration (C, base RTT, MTU, K_min, K_max, P_max) or is measured.
# ----------------------------------------------------------------------------
class CtlV11:
    name = "v11"

    def __init__(self, ctx, W_rtt=0.5, n_min=3, g_e=1 / 16, eta=0.95, ai="prior"):
        self.c = ctx
        self.W, self.n_min, self.g_e, self.eta, self.ai = W_rtt * ctx["rtt0"], n_min, g_e, eta, ai
        self.base = ctx["rtt0"] + ctx["mtu"] / ctx["C_bpns"]    # SimAI pairRtt includes one MTU serialization
        self.eps = ctx["mtu"] / ctx["C_bpns"]                   # "empty queue": less than one packet ahead

    def init_flow(self, fl, R0, t0):
        n = max(1, fl.get("N_prior", 1)) if self.ai == "prior" else self.ai
        fl.update(R=R0, a=(1.0 - self.eta) / n, p=0.0, t_upd=t0,
                  b0=t0 - self.c["mtu"] * 8.0 * 1e9 / R0)       # send time of the packet before the batch
        self._reset(fl)

    @staticmethod
    def _reset(fl):
        fl.update(n=0, ne=0, sx=0.0, sy=0.0, sxx=0.0, sxy=0.0, x1=None, a1=None)

    def on_ack(self, fl, arr_t, sts, ecn, q, log):
        c = self.c
        y = max(0.0, (arr_t - sts) - self.base)                 # queueing delay sample
        x = sts - fl["b0"]                                      # send time, relative to the batch reference
        if fl["x1"] is None:
            fl["x1"], fl["a1"] = x, arr_t                       # batch opens at its first ACK
        fl["n"] += 1; fl["ne"] += int(ecn)
        fl["sx"] += x; fl["sy"] += y; fl["sxx"] += x * x; fl["sxy"] += x * y
        if arr_t - fl["a1"] < self.W or fl["n"] < self.n_min:
            return
        # (1) batched least squares (OSCAR): queueing delay at the batch's first and last send
        n = fl["n"]; X = fl["sx"] / n; Y = fl["sy"] / n
        var = fl["sxx"] / n - X * X
        k = (fl["sxy"] / n - X * Y) / var if var > 1e-6 else 0.0
        y_end = max(0.0, Y + k * (x - X)); y_beg = max(0.0, Y + k * (fl["x1"] - X))
        # (2) ECN ceiling = inverse of the switch's RED curve (marks at dequeue)
        f = fl["ne"] / n
        fl["p"] += self.g_e * (f - fl["p"])
        p = 1.0 if f >= c["pmax"] else max(f, fl["p"])
        d_ecn = float("inf") if p >= c["pmax"] else c["d_min"] + p / c["pmax"] * (c["d_max"] - c["d_min"])
        d = min(y_end, d_ecn)
        clipped = y_end > d_ecn or y_beg > d_ecn
        # (3) rate signals of this batch: own send rate and Lambda/C = 1 + g (both refer to the same packets)
        r_tx = n * c["mtu"] * 8.0 / x * 1e9
        g = 0.0 if (clipped or x <= fl["x1"]) else (d - y_beg) / (x - fl["x1"])
        g = max(g, r_tx / c["C_bps"] - 1.0)                     # the aggregate is at least my own rate
        # (4) desired aggregate u = Lambda'/C over the measured loop delay T
        T = arr_t - fl["b0"]
        if d <= self.eps:
            u = 1.0 + c["d_max"] / T                            # empty: link may idle; one-loop overshoot <= K_max
        else:
            u = 1.0 - max(0.0, d - c["d_min"]) / T               # (0, K_min]: link full, hold; above: drain
        Xf = u / (1.0 + g)
        if Xf >= 1.0:
            # increase: never below the current rate (a stale batch must not undo a newer increase); AI only here
            # AI accrues per unit time (DCQCN-style timer semantics), normalised by the base loop RTT0 + W, so a
            # flow that updates rarely (deep drain, sparse ACKs) is not starved
            ai = fl["a"] * c["C_bps"] * (arr_t - fl["t_upd"]) / (c["rtt0"] + self.W)
            fl["R"] = max(fl["R"], r_tx * Xf) + ai
        else:
            fl["R"] = r_tx * Xf                                   # decrease: absolute target of the fresher batch
        fl["R"] = max(1e8, min(c["C_bps"], fl["R"]))
        fl["t_upd"] = arr_t
        if log is not None:
            log(arr_t, q, d, g, f, u, fl["R"], f"r_tx={r_tx/1e9:.1f}G T={T/1000:.1f}us n={n}")
        fl["b0"] = sts
        self._reset(fl)


CONTROLLERS = {"v1_1": CtlV1_1, "v8": CtlV8, "v10": CtlV10, "v11": CtlV11}


# ----------------------------------------------------------------------------
# Exact-event-time packet engine (fixed-step clock, exact float timestamps)
# PFC (optional, pfc_kb > 0): when the bottleneck queue reaches B_pfc, a PAUSE reaches every sender after
# pfc_delay_ns; RESUME when the queue falls to B_pfc - 3 KB (SimAI SwitchMmu resume_offset). Simplification: one
# shared threshold for all ingress ports (SimAI pauses per ingress port with a dynamic threshold).
# ----------------------------------------------------------------------------
def run(name, flows_cfg, ctl_name="v8", sim_us=400.0, rev_fn=None, start="prior",
        trace=None, quiet=False, pfc_kb=0.0, pfc_delay_ns=1000.0, ctl_kw=None, **over):
    p = dict(DEF); p.update(over)
    c = make_ctx(p)
    c["mtu"] = p["mtu_bytes"]; c["pmax"] = p["pmax"]
    ctl = CONTROLLERS[ctl_name](c, **(ctl_kw or {}))
    dt = p["dt_ns"]; mtu = p["mtu_bytes"]
    fwd_ns = c["rtt0"] / 2.0; rev_ns = c["rtt0"] / 2.0
    flows = []
    for i, f in enumerate(flows_cfg):
        t0 = float(f["start_us"] * 1000.0)
        size = int(f["size_kb"] * 1024) if "size_kb" in f else None      # finite message (bytes) or None
        fl = dict(id=i, start=t0, end=float(f.get("end_us", sim_us + 10) * 1000.0),
                  next_tx=t0, deliv=0, deliv2=0, snd=0, una=0, N_prior=f["N_prior"], size=size, fct=None)
        if start == "linerate":
            R0 = c["C_bps"]
        elif hasattr(ctl, "r0"):
            R0 = ctl.r0(fl)                                                # Module 1 candidates
        else:
            R0 = c["C_bps"] / max(1, f["N_prior"])
        ctl.init_flow(fl, R0, t0)
        flows.append(fl)

    fwd, sw, ack = deque(), deque(), deque()
    q = 0.0; busy = 0.0; rng = 12345
    maxq = 0.0; deq = 0; deq2 = 0; q2_sum = 0.0; q2_n = 0
    half = sim_us * 1000.0 / 2.0
    B = pfc_kb * 1024.0
    sw_paused = False; host_paused = False; pfc_ev = deque(); n_pause = 0; paused_ns = 0.0
    parked = deque(); maxpark = 0; deq4 = 0; q4 = sim_us * 1000.0 * 0.75
    above_kmax_t = None; drain_t = None; min_agg = None; qtr = []

    def log(t, qq, dqt, g, pe, U, R, tag):
        print(f"  t={t/1000:7.1f}us Q={qq/1024:7.1f}KB d={dqt/1000:5.2f}us g={g:+6.3f} "
              f"f={pe:.2f} u={U:6.3f} R={R/1e9:6.1f}G {tag}")

    for step in range(int(sim_us * 1000 // dt)):
        now = float(step * dt)
        while pfc_ev and pfc_ev[0][0] <= now:
            host_paused = pfc_ev.popleft()[1]
        if host_paused:
            paused_ns += dt
        for fl in flows:
            if fl["start"] <= now < fl["end"]:
                if host_paused:
                    fl["next_tx"] = max(fl["next_tx"], now)
                    continue
                while fl["next_tx"] <= now and (fl["size"] is None or fl["snd"] < fl["size"]):
                    tx = fl["next_tx"]
                    fl["next_tx"] = tx + (mtu * 8.0 * 1e9) / fl["R"]
                    fl["snd"] += mtu
                    fwd.append((tx + fwd_ns, fl["id"], tx, mtu))
        # hop-by-hop PFC: while paused, packets reaching the bottleneck switch wait in the upstream hop (parked)
        if B > 0 and not host_paused and parked:
            while parked:
                e, fid, s, pb = parked.popleft(); sw.append((now, fid, s, pb)); q += pb
            maxq = max(maxq, q)
        while fwd and fwd[0][0] <= now:
            e, fid, s, pb = fwd.popleft()
            if B > 0 and host_paused:
                parked.append((e, fid, s, pb)); continue
            sw.append((e, fid, s, pb)); q += pb
            maxq = max(maxq, q)
        if parked:
            maxpark = max(maxpark, len(parked) * mtu)
        while sw and max(sw[0][0], busy) <= now:
            e, fid, s, pb = sw.popleft(); q -= pb
            fin = max(e, busy) + (pb * 8.0 * 1e9) / c["C_bps"]; busy = fin
            if now >= fwd_ns:
                deq += pb
            if now >= half:
                deq2 += pb
            if now >= q4:
                deq4 += pb
            flows[fid]["deliv"] += pb
            if flows[fid]["size"] is not None and flows[fid]["fct"] is None and flows[fid]["deliv"] >= flows[fid]["size"]:
                flows[fid]["fct"] = fin - flows[fid]["start"]
            if now >= half:
                flows[fid]["deliv2"] += pb
            ecn = False
            if q >= c["kmax_b"]:
                ecn = True
            elif q > c["kmin_b"]:
                rng = (1103515245 * rng + 12345) & 0x7fffffff
                if rng / 0x7fffffff < p["pmax"] * (q - c["kmin_b"]) / (c["kmax_b"] - c["kmin_b"]):
                    ecn = True
            extra = float(rev_fn(fin)) if rev_fn else 0.0
            ack.append((fin + rev_ns + extra, fid, s, ecn))
        if B > 0:
            if not sw_paused and q >= B:
                sw_paused = True; n_pause += 1; pfc_ev.append((now + pfc_delay_ns, True))
            elif sw_paused and q <= B - 3072:
                sw_paused = False; pfc_ev.append((now + pfc_delay_ns, False))
        if above_kmax_t is None and q >= c["kmax_b"]:
            above_kmax_t = now
        if above_kmax_t is not None and drain_t is None and q < c["kmin_b"]:
            drain_t = now - above_kmax_t
        if now >= half and step % 10 == 0:
            q2_sum += q; q2_n += 1
        if step % 10 == 0:
            qtr.append((now, q))
        if step % 10 == 0 and now >= 3 * c["rtt0"]:
            agg = sum(fl["R"] for fl in flows if fl["start"] <= now < fl["end"])
            min_agg = agg if min_agg is None else min(min_agg, agg)
        while ack and ack[0][0] <= now:
            a, fid, s, ecn = ack.popleft()
            flows[fid]["una"] += mtu
            ctl.on_ack(flows[fid], a, s, ecn, q, log if (trace is not None and fid == trace) else None)

    util = deq * 8.0 / (c["C_bps"] * (sim_us * 1000.0 - fwd_ns) * 1e-9) * 100.0
    util2 = deq2 * 8.0 / (c["C_bps"] * half * 1e-9) * 100.0
    util4 = deq4 * 8.0 / (c["C_bps"] * (sim_us * 1000.0 - q4) * 1e-9) * 100.0
    live = [fl for fl in flows if fl["end"] > sim_us * 1000]
    r_end = [fl["R"] / 1e9 for fl in live]
    jain = lambda xs: (sum(xs) ** 2) / (len(xs) * sum(x * x for x in xs)) if xs and sum(xs) > 0 else 1.0
    full2 = [fl["deliv2"] for fl in live if fl["start"] <= half]
    rtt0 = c["rtt0"]
    res = dict(name=name, ctl=ctl_name, util=util, util2=util2, util4=util4, park_kb=maxpark / 1024, maxq_kb=maxq / 1024, endq_kb=q / 1024,
               meanq2_kb=(q2_sum / max(1, q2_n)) / 1024, jain_end=jain(r_end), jain_avg2=jain(full2),
               rates=[round(r, 1) for r in r_end[:4]], agg_end=sum(r_end),
               drain_rtt=(None if above_kmax_t is None else (drain_t / rtt0 if drain_t is not None else float("inf"))),
               minagg=(min_agg or 0) / c["C_bps"], pauses=n_pause, paused=paused_ns / (sim_us * 1000) * 100,
               qtr=qtr, fct=[fl["fct"] for fl in flows], cct=(max(fl["fct"] if fl["fct"] is not None else float("inf") for fl in flows)
                                                    if all(fl["size"] for fl in flows) else None))
    if not quiet:
        dr = "  -  " if res["drain_rtt"] is None else ("never" if res["drain_rtt"] == float("inf") else f"{res['drain_rtt']:5.1f}")
        print(f"[{ctl_name:4s}|{start[:5]}|pfc={'on ' if B > 0 else 'off'}] {name:32s} Util={util:5.1f}% Util2={util2:5.1f}% "
              f"MaxQ={res['maxq_kb']:8.1f}KB MeanQ2={res['meanq2_kb']:7.1f}KB EndQ={res['endq_kb']:7.1f}KB "
              f"Jain2={res['jain_avg2']:.3f} drainRTT={dr} minAgg={res['minagg']:.2f}C aggEnd={res['agg_end']:6.1f}G "
              f"PFC={n_pause:3d}/{res['paused']:4.1f}% park={maxpark/1024:6.0f}KB U4={util4:5.1f}% R_end={res['rates']}")
    return res


SCENARIOS = {
    # 7 = 4b: same join as 4, but both flows carry the same prior (consistent collective)
    1: ("1. Exact prior 16:1 (N=16)", lambda: [{"start_us": 0, "N_prior": 16} for _ in range(16)], 300, None),
    2: ("2. Over-est 8x ECMP (N_prior=1)", lambda: [{"start_us": 0, "N_prior": 1} for _ in range(8)], 400, None),
    3: ("3. Under-est 4 of 32 (N_prior=32)", lambda: [{"start_us": 0, "N_prior": 32} for _ in range(4)], 300, None),
    4: ("4. Join fairness (2 flows)", lambda: [{"start_us": 0, "N_prior": 1}, {"start_us": 100, "N_prior": 2}], 1000, None),
    5: ("5. Reverse ACK +40us, no ECN", lambda: [{"start_us": 0, "N_prior": 1}], 300,
        lambda t: 40000 if 50000 <= t <= 200000 else 0),
    6: ("6. Incast 128:1 (N=128)", lambda: [{"start_us": 0, "N_prior": 128} for _ in range(128)], 500, None),
    7: ("4b. Join, consistent prior (N=2)", lambda: [{"start_us": 0, "N_prior": 2}, {"start_us": 100, "N_prior": 2}], 1000, None),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ctl", default="all", help="v1_1 | v8 | v10 | v11 | all")
    ap.add_argument("--scen", default="all", help="1..7 | all  (7 = 4b, consistent prior)")
    ap.add_argument("--start", default="prior", help="prior | linerate")
    ap.add_argument("--pfc", type=float, default=0.0, help="PFC XOFF threshold in KB (0 = no PFC), e.g. 1536")
    ap.add_argument("--trace", type=int, default=None, help="flow id to trace")
    a = ap.parse_args()
    ctls = list(CONTROLLERS) if a.ctl == "all" else [a.ctl]
    scens = list(SCENARIOS) if a.scen == "all" else [int(a.scen)]
    for cn in ctls:
        print("=" * 150)
        for s in scens:
            nm, fc, su, rf = SCENARIOS[s]
            run(nm, fc(), ctl_name=cn, sim_us=su, rev_fn=rf, start=a.start, trace=a.trace, pfc_kb=a.pfc)


if __name__ == "__main__":
    main()


# ----------------------------------------------------------------------------
# Controller "pronoia": the v11 law written with the final naming, plus switches for the D1-D6 experiments.
#   per batch:  d   = forward queueing delay at the batch's last send (ECN-bounded)
#               rho = Lambda / C  (aggregate arrival rate over capacity, from the delay slope)
#               r   = my send rate over the batch,  T = loop delay of the batch
#   law:        u   = desired Lambda'/C ;   R = u * r / rho  (my share r/rho of the link, scaled to u)
# ----------------------------------------------------------------------------
class CtlPronoiaAblation:
    name = "pronoia_abl"

    def __init__(self, ctx, est="ends", ai="prior", target="kmin", floor=None, probe="kmax", start="A",
                 eps0=0.05, W_rtt=0.5, n_min=3, g_e=1 / 16, eta=0.95):
        c = self.c = ctx
        self.est, self.ai, self.floor, self.probe, self.start, self.eps0 = est, ai, floor, probe, start, eps0
        self.W, self.n_min, self.g_e, self.eta = W_rtt * c["rtt0"], n_min, g_e, eta
        self.base = c["rtt0"] + c["mtu"] / c["C_bpns"]          # SimAI pairRtt includes one MTU serialization
        self.eps = c["mtu"] / c["C_bpns"]                        # less than one packet = empty queue
        self.d_t = c["d_min"] if target == "kmin" else 0.5 * c["rtt0"]   # D2: K_min/C  vs  OSCAR 0.5 BDP

    # ---- Module 1 (D5) ----------------------------------------------------
    def r0(self, fl):
        c, N, S = self.c, max(1, fl["N_prior"]), fl["size"]
        if self.start == "B":
            return c["C_bps"] / N * (1 - self.eps0 * (1 - 1 / N))
        if self.start == "C" and S:
            return min(c["C_bps"], c["C_bps"] * S / max(S, N * S - c["kmin_b"]))
        return c["C_bps"] / N

    def init_flow(self, fl, R0, t0):
        if self.ai == "prior":
            a = (1 - self.eta) / max(1, fl["N_prior"])
        elif isinstance(self.ai, float):
            a = self.ai                                          # a given directly (e.g. OSCAR U_AI = 0.001)
        else:
            a = (1 - self.eta) / self.ai                         # HPCC rule with N = N_max
        fl.update(R=R0, a=a, p=0.0, t_upd=t0, b0=t0 - self.c["mtu"] * 8e9 / R0)
        self._reset(fl)

    @staticmethod
    def _reset(fl):
        fl.update(n=0, ne=0, first=None, last=None, sx=0.0, sy=0.0, sxx=0.0, sxy=0.0)

    def on_ack(self, fl, now, ts, ecn, q, log):
        c = self.c
        y = max(0.0, (now - ts) - self.base)
        if fl["first"] is None:
            fl["first"] = (ts, y, now)
        fl["last"] = (ts, y)
        fl["n"] += 1; fl["ne"] += int(ecn)
        x = ts - fl["b0"]; fl["sx"] += x; fl["sy"] += y; fl["sxx"] += x * x; fl["sxy"] += x * y
        if now - fl["first"][2] < self.W or fl["n"] < self.n_min:
            return
        (x1, y1, _), (x2, y2) = fl["first"], fl["last"]
        n = fl["n"]
        if self.est == "ls":                                   # OSCAR batched least squares (ablation)
            X = fl["sx"] / n; Y = fl["sy"] / n; var = fl["sxx"] / n - X * X
            k = (fl["sxy"] / n - X * Y) / var if var > 1e-6 else 0.0
            y1, y2 = max(0.0, Y + k * (x1 - fl["b0"] - X)), max(0.0, Y + k * (x2 - fl["b0"] - X))
        # 1. ECN ceiling on the forward queueing delay (inverse of the RED curve, dequeue marking)
        f = fl["ne"] / n
        fl["p"] += self.g_e * (f - fl["p"])
        p = 1.0 if f >= c["pmax"] else max(f, fl["p"])
        d_ecn = float("inf") if p >= c["pmax"] else c["d_min"] + p / c["pmax"] * (c["d_max"] - c["d_min"])
        d = min(y2, d_ecn)
        # 2. rate signals of the same packets
        r = n * c["mtu"] * 8e9 / (x2 - fl["b0"])
        rho = 1.0 if (y1 > d_ecn or y2 > d_ecn or x2 <= x1) else 1.0 + (d - y1) / (x2 - x1)
        rho = max(rho, r / c["C_bps"])
        T = now - fl["b0"]
        # 3. desired load u
        if d <= self.eps:
            u = 1.0 + (c["kmax_b"] if self.probe == "kmax" else c["kmin_b"]) / (c["C_bpns"] * T)
        else:
            u = 1.0 - max(0.0, d - self.d_t) / T
        # 4. rate
        R = r * u / rho
        if R >= r / rho * 1.0 and u >= rho:                    # increase step (u/rho >= 1)
            R = max(fl["R"], R) + fl["a"] * c["C_bps"] * (now - fl["t_upd"]) / (c["rtt0"] + self.W)
        if self.floor == "always" or (self.floor == "first_loop" and now - fl["start"] < 2 * T):
            R = max(R, c["C_bps"] / max(1, fl["N_prior"]))
        fl["R"] = max(1e8, min(c["C_bps"], R))
        if log is not None:
            log(now, q, d, rho - 1, f, u, fl["R"], f"r={r/1e9:.1f}G T={T/1000:.1f}us n={n}")
        fl["t_upd"] = now; fl["b0"] = x2
        self._reset(fl)


CONTROLLERS["pronoia_abl"] = CtlPronoiaAblation


# ----------------------------------------------------------------------------
# Pronoia (final, 2026-12-17). Notation follows docs/design-overview.md; same structure as src/reference/pronoia.py.
#   Parameters (literature): W = RTT0/2, n_min = 3, a = 0.001 (OSCAR);  g = 1/16 (DCTCP)
#   Topology / switch:       C, RTT0, MTU, K_min, K_max, P_max            Prior: N
#
#   every batch (>= W of ACKs and >= 3 ACKs), from its first and last packet:
#     d   = queueing delay of the last packet, capped by what the ECN marks can confirm
#     rho = 1 + slope of the queueing delay           (= aggregate arrival rate / C)
#     r   = my send rate,  T = loop delay (first send of the batch -> now)
#     u   = 1 - (d - D)/T, held at 1 while 0 < d <= D        (D = K_min/C, the target queue)
#     R   = u * r / rho                                      (my share r/rho, scaled to the target load)
#           increase step (u >= 1 and u >= rho): never below the current R, plus a*C per base loop (fairness)
# ----------------------------------------------------------------------------
class Pronoia:
    name = "pronoia"
    W_RTT, N_MIN, G, A = 0.5, 3, 1 / 16, 0.001

    def __init__(self, ctx):
        c = self.c = ctx
        self.C = c["C_bps"]                                   # bit/s
        self.W = self.W_RTT * c["rtt0"]                       # ns
        self.base_rtt = c["rtt0"] + c["mtu"] / c["C_bpns"]    # ns, as SimAI pairRtt (includes one serialization)
        self.pkt_time = c["mtu"] / c["C_bpns"]                # ns, one packet at line rate
        self.D = c["d_min"]                                   # ns, target queue = K_min / C
        self.D_max, self.P_max = c["d_max"], c["pmax"]

    def init_flow(self, fl, R0, t0):                          # R0 = C S / B from the prior (= C / N: waves here are equal-size)
        fl.update(R=R0, p=0.0, t_upd=t0, b0=t0 - self.c["mtu"] * 8e9 / R0, first=None, last=None, n=0, n_ecn=0)

    def ecn_cap(self, fl, f):
        """Largest forward queueing delay the ECN marks can confirm (inverse of the RED curve)."""
        fl["p"] += self.G * (f - fl["p"])
        p = 1.0 if f >= self.P_max else max(f, fl["p"])
        return float("inf") if p >= self.P_max else self.D + p / self.P_max * (self.D_max - self.D)

    def on_ack(self, fl, now, ts, ecn, q, log):
        delay = max(0.0, (now - ts) - self.base_rtt)
        if fl["first"] is None:
            fl["first"] = (ts, delay, now)
        fl["last"] = (ts, delay)
        fl["n"] += 1; fl["n_ecn"] += int(ecn)
        if now - fl["first"][2] < self.W or fl["n"] < self.N_MIN:
            return
        (x1, y1, _), (x2, y2) = fl["first"], fl["last"]
        n = fl["n"]
        # (SimAI only: a message posted to a QP with nothing left to send moves b0 to one mean interval before x1;
        #  the micro-model has no persistent QPs, so that case never occurs here)
        # 1. measure
        cap = self.ecn_cap(fl, fl["n_ecn"] / n)
        d = min(y2, cap)
        r = n * self.c["mtu"] * 8e9 / (x2 - fl["b0"])
        rho = 1.0 if (y1 > cap or y2 > cap or x2 <= x1) else 1.0 + (d - y1) / (x2 - x1)
        rho = max(rho, r / self.C)
        T = now - fl["b0"]
        # 2. decide the target load
        u = 1.0 if self.pkt_time < d <= self.D else 1.0 - (d - self.D) / T
        # 3. set the rate
        R = u * r / rho
        if u >= max(1.0, rho):                                # queue not above target and more load wanted
            R = max(fl["R"], R) + self.A * self.C * min(now - fl["t_upd"], T) / (self.c["rtt0"] + self.W)
        fl["R"] = min(self.C, max(1e8, R))
        if log is not None:
            log(now, q, d, rho - 1, fl["n_ecn"] / n, u, fl["R"], f"r={r/1e9:.1f}G T={T/1000:.1f}us n={n}")
        fl.update(t_upd=now, b0=x2, first=None, last=None, n=0, n_ecn=0)


CONTROLLERS["pronoia"] = Pronoia
