#!/usr/bin/env python3
"""D1-D6 decision experiments on a micro-model calibrated to SimAI Spectrum-X 400G (micro-model only, NOT SimAI)."""
import sys, os, statistics as st
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pronoia_microsim as m

CAL = dict(C_gbps=400.0, rtt0_us=4.3, mtu_bytes=4096, kmin_kb=800000 / 1024, kmax_kb=3200000 / 1024, pmax=0.2)
MB = 1024

def F(n, size_kb, N, start=0.0, grp=""):
    return [dict(start_us=start, N_prior=N, size_kb=size_kb, grp=grp) for _ in range(n)]

def W(name):  # training / inference workloads
    if name == "T1-moe16":   return F(16, 1 * MB, 16), 700
    if name == "T1-moe128":  return F(128, 512, 128), 2000
    if name.startswith("T2-ecmp"):                                    # k ring flows hashed onto one uplink, prior N=1
        k = int(name[7:]); return F(k, 4 * MB, 1), 400 + 100 * k
    if name == "T3-pd":                                               # 8 prefill->decode KV + decode small flows
        return F(8, 4 * MB, 8, grp="kv") + sum((F(1, 64, 1, start=10 + 20 * i, grp="dec") for i in range(30)), []), 900
    if name == "T8-join":    return [dict(start_us=0, N_prior=1, size_kb=40 * MB, grp=""), dict(start_us=100, N_prior=2, size_kb=40 * MB, grp="")], 1200
    if name == "T4-under":   return F(4, 4 * MB, 16), 700              # prior 16, only 4 senders present
    if name == "T5-cross":   return F(6, 4 * MB, 6, grp="A") + F(2, 4 * MB, 2, grp="B"), 1000
    if name.startswith("T7-small"):
        s = int(name.split("-")[-1]); return F(16, s, 16), 200
    raise KeyError(name)

def run(wl, kw, pfc=0.0, rev=None, start="prior", ctl="pronoia_abl"):
    cfg, su = W(wl)
    saved = dict(m.DEF); m.DEF.update(CAL)
    try:
        r = m.run(wl, cfg, ctl_name=ctl, sim_us=su, quiet=True, ctl_kw=kw, pfc_kb=pfc, rev_fn=rev, start=start)
    finally:
        m.DEF.clear(); m.DEF.update(saved)
    C = CAL["C_gbps"] * 1e9 / 8 / 1e9                                   # bytes per ns
    res = dict(maxq=r["maxq_kb"], util=r["util"], paused=r["paused"])
    qt = r["qtr"]; ip = max(range(len(qt)), key=lambda i: qt[i][1]); kmin = CAL["kmin_kb"] * 1024
    j = next((k for k in range(ip, len(qt)) if qt[k][1] < kmin), None)
    res["peak_us"] = qt[ip][0] / 1000
    res["drain_rtt"] = (qt[j][0] - qt[ip][0]) / (CAL["rtt0_us"] * 1000) if j is not None and qt[ip][1] >= kmin else 0.0
    res["drain_bound_rtt"] = max(0.0, qt[ip][1] - kmin) / (CAL["C_gbps"] / 8) / (CAL["rtt0_us"] * 1000)
    groups = {}
    for f, fct in zip(cfg, r["fct"]):
        groups.setdefault(f["grp"], []).append((f, fct))
    for g, lst in groups.items():
        tot = sum(f["size_kb"] * 1024 for f, _ in lst)
        fcts = [x for _, x in lst]
        done = all(x is not None for x in fcts)
        if g == "dec":
            ok = [x / 1000 for x in fcts if x is not None]
            res["dec_mean_us"] = st.mean(ok) if ok else float("inf"); res["dec_max_us"] = max(ok) if ok else float("inf")
            res["dec_done"] = len(ok) / len(fcts)
        else:
            cct = max(fcts) if done else float("inf")
            res[f"cct{g}"] = cct / 1000
            res[f"slow{g}"] = cct / (tot / C) if g not in ("A", "B") else cct / 1000
    return res

def show(tag, d):
    print(f"{tag:44s} " + " ".join(f"{k}={v:.3g}" if isinstance(v, float) else f"{k}={v}" for k, v in d.items()), flush=True)

if __name__ == "__main__":
    WL = ["T1-moe16", "T2-ecmp4", "T3-pd", "T4-under", "T5-cross", "T7-small-16", "T7-small-256"]
    which = sys.argv[1] if len(sys.argv) > 1 else "base"
    if which == "base":
        for wl in WL: show(f"base {wl}", run(wl, {}))

    rev10 = lambda t: 10000 if 100000 <= t <= 250000 else 0
    rev40 = lambda t: 40000 if 100000 <= t <= 250000 else 0
    if which == "E0":
        for wl in WL + ["T1-moe128"]:
            for est in ("ls", "ends"): show(f"E0 est={est:4s} {wl}", run(wl, dict(est=est)))
    if which == "D1":
        for wl in ["T1-moe16", "T1-moe128", "T3-pd", "T4-under", "T5-cross"]:
            for ai in ("prior", 16, 128): show(f"D1 ai={ai!s:5s} {wl}", run(wl, dict(ai=ai)))
    if which == "D2":
        for wl, rv, tag in [("T1-moe16", None, ""), ("T3-pd", None, ""), ("T4-under", None, ""),
                            ("T1-moe16", rev10, "+rev10us"), ("T1-moe16", rev40, "+rev40us"), ("T2-ecmp2", rev10, "+rev10us")]:
            for tg in ("kmin", "half_bdp"): show(f"D2 target={tg:8s} {wl}{tag}", run(wl, dict(target=tg), rev=rv))
    if which == "D3":
        for k in (2, 4, 8, 16):
            for pfc in (0.0, 1536.0): show(f"D3 ecmp k={k:2d} pfc={pfc:.0f}", run(f"T2-ecmp{k}", {}, pfc=pfc))
    if which == "D4":
        for wl in ["T2-ecmp4", "T2-ecmp8", "T4-under", "T1-moe16"]:
            for fl in (None, "first_loop", "always"): show(f"D4 floor={fl!s:10s} {wl}", run(wl, dict(floor=fl)))
    if which == "D5":
        for wl in ["T7-small-4", "T7-small-16", "T7-small-64", "T7-small-256", "T1-moe16", "T3-pd"]:
            for s0 in ("A", "B", "C"): show(f"D5 start={s0} {wl}", run(wl, dict(start=s0)))
    if which == "D6":
        for wl in ["T4-under", "T1-moe16", "T1-moe128", "T3-pd", "T7-small-64"]:
            for pb in ("kmax", "kmin"): show(f"D6 probe={pb} {wl}", run(wl, dict(probe=pb)))

    FIN = dict(est="ends", target="kmin", floor=None, start="A", probe="kmin")
    if which == "D1b":
        for wl in ["T1-moe16", "T1-moe128", "T3-pd", "T4-under", "T5-cross", "T2-ecmp8"]:
            for ai in ("prior", 128, 0.001): show(f"D1b ai={ai!s:5s} {wl}", run(wl, dict(FIN, ai=ai)))
    if which == "D1j":   # join fairness on long flows: share of flow0 vs flow1 over the last half
        cfg_saved = None
        for ai in ("prior", 128, 0.001):
            cfg, su = W("T8-join"); saved = dict(m.DEF); m.DEF.update(CAL)
            r = m.run("join", cfg, ctl_name="pronoia_abl", sim_us=su, quiet=True, ctl_kw=dict(FIN, ai=ai))
            m.DEF.clear(); m.DEF.update(saved)
            show(f"D1j ai={ai!s:5s} join", dict(jain2=r["jain_avg2"], util=r["util"], maxq=r["maxq_kb"], rates=str(r["rates"])))
    if which == "D2b":
        for kmin in (800, 400, 200):
            for wl, rv, tag in [("T1-moe16", None, ""), ("T1-moe128", None, ""), ("T3-pd", None, ""), ("T4-under", None, ""),
                                ("T2-ecmp8", None, ""), ("T1-moe16", rev10, "+rev10us"), ("T2-ecmp2", rev10, "+rev10us")]:
                CAL.update(kmin_kb=kmin * 1000 / 1024, kmax_kb=4 * kmin * 1000 / 1024)
                show(f"D2b K_min={kmin}KB {wl}{tag}", run(wl, dict(FIN, ai=128), rev=rv))
        CAL.update(kmin_kb=800000 / 1024, kmax_kb=3200000 / 1024)

    if which == "final":
        for wl in WL + ["T1-moe128", "T2-ecmp8", "T8-join"]:
            cfg, su = W(wl); saved = dict(m.DEF); m.DEF.update(CAL)
            fin = m.run(wl, cfg, ctl_name="pronoia", sim_us=su, quiet=True)
            abl = m.run(wl, cfg, ctl_name="pronoia_abl", sim_us=su, quiet=True, ctl_kw=dict(FIN, ai=0.001))
            m.DEF.clear(); m.DEF.update(saved)
            print(wl, "final == ablation(FIN, a=0.001):", fin["fct"] == abl["fct"] and fin["maxq_kb"] == abl["maxq_kb"])
