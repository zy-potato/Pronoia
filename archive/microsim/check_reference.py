"""Runs the reference implementation (src/reference/pronoia.py) inside the micro-model next to the micro-model's own
Pronoia class, on the calibrated workloads of exp_d.py. They differ only in one convention: the reference (like SimAI)
takes RTT0 with one serialization included for the batch length and the AI period, the micro-model class excludes it,
so results agree closely but not bit for bit.  python3 check_reference.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "src", "reference"))
import pronoia_microsim as m
import exp_d
from pronoia import Pronoia as Ref


class RefInSim:
    name = "pronoia_ref"

    def __init__(self, c):
        self.c = c
        self.kw = dict(C=c["C_bps"], rtt0=c["rtt0"] + c["mtu"] / c["C_bpns"], k_min=c["d_min"] * c["C_bps"] / 8e9,
                       k_max=c["d_max"] * c["C_bps"] / 8e9, p_max=c["pmax"], mtu=c["mtu"], r_min=1e8)

    def init_flow(self, fl, R0, t0):
        fl["ref"] = Ref(**self.kw)
        fl["R"] = fl["ref"].start(t0, S=1.0, B=self.c["C_bps"] / R0)      # B / S = C / R0, i.e. the same start rate

    def on_ack(self, fl, now, ts, ecn, q, log):
        R = fl["ref"].on_ack(now, ts, now - ts, ecn, self.c["mtu"])
        if R is not None:
            fl["R"] = R


m.CONTROLLERS["pronoia_ref"] = RefInSim
for wl in ["T1-moe16", "T1-moe128", "T2-ecmp4", "T3-pd", "T4-under", "T5-cross", "T7-small-64"]:
    for ctl in ("pronoia", "pronoia_ref"):
        exp_d.show(f"{wl} {ctl}", exp_d.run(wl, None, ctl=ctl))
