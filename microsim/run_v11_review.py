#!/usr/bin/env python3
"""Reproduces results/microsim/results-2026-12-16-v11.txt (micro-model only, NOT SimAI).
   cd microsim && python3 run_v11_review.py > ../results/microsim/results-2026-12-16-v11.txt      (~15 min, pure Python)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pronoia_microsim as m

LONG = {1: 600, 2: 600, 3: 600, 6: 2000}          # line-rate start needs longer runs to see drain / recovery

def block(title, ctl, start="prior", pfc=0.0, kw=None, dflt=None):
    print("=" * 150); print("#", title, flush=True)
    saved = dict(m.DEF)
    if dflt: m.DEF.update(dflt)
    for k, (nm, fc, su, rf) in m.SCENARIOS.items():
        su2 = LONG.get(k, su) if start == "linerate" else su
        m.run(nm, fc(), ctl_name=ctl, sim_us=su2, rev_fn=rf, start=start, pfc_kb=pfc, ctl_kw=kw)
    m.DEF.clear(); m.DEF.update(saved)

print("# LOCAL MICRO-MODEL OUTPUT. NOT SimAI. DO NOT CITE IN PAPER.")
print("# 400G, RTT0 12us, MTU 4KB, RED 200/800KB Pmax 0.2 (dequeue marking) unless stated. PFC: XOFF 1536KB, resume -3KB, 1us.")
for start in ("prior", "linerate"):
    for pfc in (0.0, 1536.0):
        for ctl in ("v8", "v11"):
            block(f"{ctl} start={start} PFC={'1536KB' if pfc else 'off'}", ctl, start, pfc)
print("\n# Sensitivity of v11 (+-50% on each non-topology parameter), prior start, no PFC")
for k, vals in [("W_rtt", (0.25, 0.75)), ("n_min", (2, 5)), ("g_e", (1 / 32, 1 / 8)), ("eta", (0.925, 0.975))]:
    for v in vals:
        block(f"v11 {k}={v:.4g}", "v11", kw={k: v})
print("\n# Other switch / link configurations, prior start, no PFC")
for tag, d in [("SimAI SimAI.conf 400G ECN: KMIN 800KB KMAX 3200KB PMAX 0.2", dict(kmin_kb=800000 / 1024, kmax_kb=3200000 / 1024)),
               ("200G, RED 200/800KB", dict(C_gbps=200.0))]:
    for ctl in ("v8", "v11"):
        block(f"{ctl} {tag}", ctl, dflt=d)
