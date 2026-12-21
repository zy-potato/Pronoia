#!/usr/bin/env python3
"""E2 (rc1-t5-fix) and E3' (rc1-t5-ablate) figures and tables: the final control law against DCQCN, TIMELY and HPCC
(SimAI-E2E's 5-SEED baseline batches), and the prior ablation. Every figure is written in Chinese and in English.

    python3 simai/analysis/e2_figs.py --e2 <rc1-t5-fix s1-5 batch> --e2ro51 <rc1-t5-fix ro51-s1 batch>
        --e3 <rc1-t5-ablate batch> [--base <extra baseline batch> ...] [--out results/simai/2026-12-20-e2-e3]

Sources (all SimAI): Pronoia = the E2 / E3' batches above (summary.json from rc1_pronoia.py; per-collective CCT,
FCT and per-request TTFT/TPOT from raw/, which stays on the machine that ran them). Baselines = SimAI-E2E
SimAI-runs/202612/1212-p0-s5-train, 1213-p0-s5-incast, 1213-p0-s5-infer (HPCC-paper ECN) and this repository's
1218-rc1-pronoia-base05 (0.5 BDP ECN: incast, mb2-rr); summaries only, so per-collective CCT, FCT and CDFs have
baselines only when --base names batches that kept raw/.
Bars: mean over the SEEDs, error bars the 95 % confidence interval (Student t). Times are actual times.
TR-mu ideal: n-1 flows at line rate after one flow alone, 52 B headers (Pronoia since T5 A and DCQCN); computed here
from fct.txt, not taken from summary.json (rc1_pronoia.py run_hdr falls back to 60 B on the converged build).
"""
import argparse, collections, csv, json, math, os, statistics, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

REPO = Path(__file__).resolve().parents[2]
E2E = Path(os.environ.get("SIMAI_E2E", REPO.parent / "network-sim"))
sys.path.insert(0, str(REPO / "simai" / "analysis"))
sys.path.insert(0, str(E2E / "SimAI-runs" / "analysis"))
import t5_train                      # noqa: E402  per-collective CCT (SimAI's total comm per layer and pass)
import infer_metrics as IM           # noqa: E402  TTFT / TPOT / KV definitions of SimAI-E2E

LINE_BPS, PAYLOAD, HDR = 400e9, 4096, 52
CCS = ["dcqcn", "timely", "hpcc", "pronoia"]
STYLE = {  # SimAI-E2E s5_figures.py for the baselines; Pronoia added in the same low-saturation + hatch scheme
    "dcqcn": dict(facecolor="#E8F1FB", edgecolor="#3B6FB6", hatch="//"),
    "timely": dict(facecolor="#FDEFE3", edgecolor="#C97A3D", hatch=".."),
    "hpcc": dict(facecolor="#E7F4EA", edgecolor="#3F8F5A", hatch="xx"),
    "pronoia": dict(facecolor="#F7E1EA", edgecolor="#A8325E", hatch="\\\\"),
    "noprior": dict(facecolor="#EEEAF6", edgecolor="#5E4B99", hatch="--"),
    # rc1-t5-static: the baseline's colour, solid fill (same hue, start rate C/N set by hand)
    "dcqcn_cn": dict(facecolor="#9DBCE3", edgecolor="#3B6FB6", hatch="//"),
    "hpcc_cn": dict(facecolor="#A6D3B2", edgecolor="#3F8F5A", hatch="xx"),
}
LINE = {"dcqcn": "#3B6FB6", "timely": "#C97A3D", "hpcc": "#3F8F5A", "pronoia": "#A8325E", "noprior": "#5E4B99",
        "dcqcn_cn": "#3B6FB6", "hpcc_cn": "#3F8F5A"}
DASH = {"dcqcn": (0, (4, 2)), "timely": (0, (1, 1.5)), "hpcc": (0, (6, 2, 1, 2)), "pronoia": "-", "noprior": (0, (3, 1, 1, 1))}
T95 = {2: 12.706, 3: 4.303, 4: 3.182, 5: 2.776, 6: 2.571, 7: 2.447, 8: 2.365, 9: 2.306, 10: 2.262}

L = {
    "zh": dict(dcqcn="DCQCN", timely="TIMELY", hpcc="HPCC", pronoia="Pronoia", noprior="Pronoia（无先验）", dcqcn_cn="DCQCN + 静态 C/N", hpcc_cn="HPCC + 静态 C/N",
               static_title="TR-μ：基线加静态 C/N 起步（5 SEED）",
               iter="迭代时间（ms）", peak="交换机队列峰值（MB）", pfc="PFC 暂停帧数", pfc_log="PFC 暂停帧数（+1，对数刻度）",
               paper="HPCC 论文 ECN", peak_s="队列峰值（MB）", pfc_s="PFC（+1）", e05="0.5 BDP ECN", cct="集合通信完成时间（ms）", makespan="完成时间（ms）",
               ideal="理想（线速）", slow="FCT 减速比", size="流大小", ttft="TTFT（ms）", tpot="TPOT（ms）",
               kv="KV 传输时间（ms）", cdf="累积比例", mean="均值", p99="P99", p50="P50", wg="权重梯度", ig="输入梯度",
               fwd="前向", total="通信总时长（ms）", exposed="未掩盖", on="有先验", off="无先验", case="用例",
               train_title="训练：Pronoia 与三种基线（T-ToR / T-RO51，HPCC 论文 ECN，5 SEED）",
               comm_title="训练：各列通信时长（5 SEED）", cct_title="训练：按集合通信类型的完成时间（Pronoia）",
               fct_title="训练：按流大小的 FCT 减速比（Pronoia，5 SEED 合并）", infer_title="推理 IN-128 mb2-rr（T-RO51，5 SEED）",
               cdf_title="推理：TTFT 与 TPOT 的分布（5 SEED 合并）", incast_title="TR-μ：N 打 1（5 SEED）",
               e3_title="先验消融（E3′）：有先验与无先验", no_base="基线无原始数据，未绘出"),
    "en": dict(dcqcn="DCQCN", timely="TIMELY", hpcc="HPCC", pronoia="Pronoia", noprior="Pronoia (no prior)", dcqcn_cn="DCQCN + static C/N", hpcc_cn="HPCC + static C/N",
               static_title="TR-μ: baselines with a static C/N start (5 SEEDs)",
               iter="Iteration time (ms)", peak="Peak switch queue (MB)", pfc="PFC pause frames",
               pfc_log="PFC pause frames (+1, log)", peak_s="Peak queue (MB)", pfc_s="PFC (+1)", paper="HPCC-paper ECN", e05="0.5 BDP ECN",
               cct="Collective completion time (ms)", makespan="Completion time (ms)", ideal="Ideal (line rate)",
               slow="FCT slowdown", size="Flow size", ttft="TTFT (ms)", tpot="TPOT (ms)", kv="KV transfer time (ms)",
               cdf="CDF", mean="Mean", p99="P99", p50="P50", wg="Weight grad.", ig="Input grad.", fwd="Forward",
               total="Communication time (ms)", exposed="exposed", on="Prior on", off="Prior off", case="Case",
               train_title="Training: Pronoia vs. three baselines (T-ToR / T-RO51, HPCC-paper ECN, 5 SEEDs)",
               comm_title="Training: communication time per column (5 SEEDs)",
               cct_title="Training: completion time per collective type (Pronoia)",
               fct_title="Training: FCT slowdown by flow size (Pronoia, 5 SEEDs pooled)",
               infer_title="Inference IN-128 mb2-rr (T-RO51, 5 SEEDs)", cdf_title="Inference: TTFT and TPOT distribution (5 SEEDs pooled)",
               incast_title="TR-μ: N-to-1 incast (5 SEEDs)", e3_title="Prior ablation (E3′): prior on vs. off",
               no_base="no raw baseline data"),
}
SCEN = {"zh": {"trm-tor": "TR-M\nT-ToR", "trd-tor": "TR-D\nT-ToR", "trm-ro51": "TR-M\nT-RO51"},
        "en": {"trm-tor": "TR-M\nT-ToR", "trd-tor": "TR-D\nT-ToR", "trm-ro51": "TR-M\nT-RO51"}}
COLL = {"ALLTOALL_EP": "EP All-to-All", "ALLGATHER": "DP AllGather", "REDUCESCATTER": "DP ReduceScatter",
        "ALLGATHER_DP_EP": "DP_EP AllGather", "REDUCESCATTER_DP_EP": "DP_EP ReduceScatter"}
SIZE_BINS = [(0, 1), (1, 4), (4, 16), (16, 64), (64, 1e9)]   # MiB


def setup(lang):
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": (["Noto Sans CJK SC", "DejaVu Sans"] if lang == "zh" else ["DejaVu Sans", "Noto Sans CJK SC"]),
        "axes.unicode_minus": False, "font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8, "legend.fontsize": 7.5,
        "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "axes.edgecolor": "#333333", "axes.linewidth": 0.8,
        "xtick.direction": "in", "ytick.direction": "in", "hatch.linewidth": 0.6, "pdf.fonttype": 42, "ps.fonttype": 42,
        "savefig.facecolor": "white"})


def style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.yaxis.grid(True, color="#EBEBEB", lw=0.6)
    ax.set_axisbelow(True)


def save(fig, out, name):
    out.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(out / f"{name}.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)


def ci(v):
    v = [x for x in v if x is not None and not (isinstance(x, float) and math.isnan(x))]
    if not v:
        return float("nan"), 0.0, 0
    m = statistics.mean(v)
    return m, (T95.get(len(v), 1.96) * statistics.stdev(v) / math.sqrt(len(v)) if len(v) > 1 else 0.0), len(v)


# ------------------------------------------------------------------ loading
def summaries(batch):
    """{case: [summary dicts over SEEDs]} of finished runs"""
    out = collections.defaultdict(list)
    for p in sorted(Path(batch).glob("*/s*/summary.json")):
        s = json.loads(p.read_text())
        if s.get("status") == "finished":
            s["_run"] = p.parent
            out[p.parent.parent.name].append(s)
    return out


def incast_extra(run):
    """makespan and the 52 B line-rate ideal from fct.txt (Pronoia's own runs)"""
    fct = [l.split() for l in open(run / "raw" / "fct.txt")]
    n, size = len(fct), int(fct[0][4])
    single = sum(int(x[7]) for x in fct) / n
    wire = size + -(-size // PAYLOAD) * HDR
    span = max(int(x[5]) + int(x[6]) for x in fct) - min(int(x[5]) for x in fct)
    return span, single + (n - 1) * wire * 8 / LINE_BPS * 1e9


class Data:
    def __init__(self, a):
        self.pn = {**summaries(a.e2), **summaries(a.e2ro51)}
        self.np = summaries(a.e3) if a.e3 else {}
        self.st = summaries(a.static) if a.static else {}     # rc1-t5-static
        r = E2E / "SimAI-runs" / "202612"
        self.b_train, self.b_inc, self.b_inf = summaries(r / "1212-p0-s5-train"), summaries(r / "1213-p0-s5-incast"), summaries(r / "1213-p0-s5-infer")
        self.b05 = summaries(REPO / "runs" / "202612" / "1218-rc1-pronoia-base05")
        self.extra = {}
        for b in a.base or []:
            self.extra.update(summaries(b))

    # case name of every (kind, scenario, ecn, cc)
    def train(self, scen, ecn, cc):
        if cc == "pronoia":
            return self.pn.get(f"{scen}-pronoia_cp2{ecn}", [])
        if cc == "noprior":
            return self.np.get(f"{scen}-pronoia_cp2_pr0{ecn}", [])
        if f"{scen}-{cc}{ecn}" in self.extra:          # rc1-t5-base reruns (raw kept; the only 0.5 BDP training baselines)
            return self.extra[f"{scen}-{cc}{ecn}"]
        name = f"{scen.replace('-tor', '-tor-ecmp')}-{cc}" if scen.endswith("-tor") else f"{scen}-{cc}"
        return self.b_train.get(name, []) if not ecn else []

    def incast(self, topo, n, size, ecn, cc):
        if cc == "pronoia":
            return self.pn.get(f"inc{n}x{size}m-{topo}-pronoia{ecn}", [])
        if cc == "noprior":
            return self.np.get(f"inc{n}x{size}m-{topo}-pronoia_pr0{ecn}", [])
        if cc.endswith("_cn"):
            return self.st.get(f"inc{n}x{size}m-{topo}-{cc}{ecn}", [])
        name = f"{topo}-n{n}-{size}m-{cc}"
        return (self.b05.get(name + "-e05", []) if ecn else self.b_inc.get(name, []))

    def infer(self, ecn, cc):
        if cc == "pronoia":
            return self.pn.get(f"mb2rr-ro51-pronoia{ecn}", [])
        if f"mb2rr-ro51-{cc}{ecn}" in self.extra:
            return self.extra[f"mb2rr-ro51-{cc}{ecn}"]
        return self.b05.get(f"mb2-rr-{cc}-e05", []) if ecn else self.b_inf.get(f"mb2-rr-{cc}", [])

    def raw_runs(self, runs):
        return [s["_run"] for s in runs if (s["_run"] / "raw" / "fct.txt").is_file()]

    def base_raw(self, kind, scen, ecn, cc):
        """baseline runs with raw/ from --base batches (case names as SimAI-E2E's or this repository's)"""
        names = {"train": [f"{scen}-{cc}{ecn}", f"{scen.replace('-tor', '-tor-ecmp')}-{cc}{ecn}"],
                 "infer": [f"mb2-rr-{cc}{ecn}", f"mb2rr-ro51-{cc}{ecn}"]}[kind]
        for n in names:
            if n in self.extra:
                return self.raw_runs(self.extra[n])
        return []


def stat(runs, f):
    return ci([f(s) for s in runs])


# ------------------------------------------------------------------ figures
def bars(ax, groups, series, get, lab, ylabel, log=False):
    """grouped bars: groups x series; get(group, series) -> (mean, ci, n)"""
    style(ax)
    if not series or not groups:
        return
    w = 0.8 / len(series)
    for j, s in enumerate(series):
        for i, g in enumerate(groups):
            m, e, n = get(g, s)
            if n == 0 or math.isnan(m):
                continue
            ax.bar(i + (j - (len(series) - 1) / 2) * w, m + (1 if log else 0), w * 0.92, yerr=e if e else None,
                   capsize=1.8, error_kw=dict(lw=0.6, ecolor="#303030"), lw=0.6, **STYLE[s])
    ax.set_xticks(range(len(groups)))
    ax.set_ylabel(ylabel)
    if log:
        ax.set_yscale("log")
    style(ax)


def legend(fig, series, lab, ncol=None, y=1.0):
    if not series:
        return
    fig.legend(handles=[Patch(label=lab[s], lw=0.6, **STYLE[s]) for s in series], loc="lower center",
               bbox_to_anchor=(0.5, y), ncol=ncol or len(series), frameon=False, handlelength=2.2)


def fig_train(d, lang, out, table):
    lab, sc = L[lang], SCEN[lang]
    scens = ["trm-tor", "trd-tor", "trm-ro51"]
    fig, axs = plt.subplots(1, 3, figsize=(7.16, 2.3), constrained_layout=True)
    for ax, (key, f, yl, log) in zip(axs, [
            ("iter", lambda s: s.get("train_end_ns", 0) / 1e6, lab["iter"], False),
            ("peak", lambda s: s["peak_qlen_bytes"] / 1e6, lab["peak"], False),
            ("pfc", lambda s: s["pfc_pauses"], lab["pfc_log"], True)]):
        bars(ax, scens, CCS, lambda g, c: stat(d.train(g, "", c), f), lab, yl, log)
        ax.set_xticklabels([sc[g] for g in scens], fontsize=7)
        if key == "iter":
            lo = min(stat(d.train(g, "", c), f)[0] for g in scens for c in CCS if d.train(g, "", c))
            ax.set_ylim(lo * 0.6, None)
        for g in scens:
            for c in CCS + ["noprior"]:
                for ecn in ("", "-e05"):
                    m, e, n = stat(d.train(g, ecn, c), f)
                    if n:
                        table.append(["train", g, ecn or "paper", c, key, f"{m:.6g}", f"{e:.3g}", n])
    legend(fig, CCS, lab)
    save(fig, out, "train_overview")
    # 0.5 BDP: Pronoia alone (no baseline batch yet, E4)
    fig, axs = plt.subplots(1, 3, figsize=(7.16, 2.1), constrained_layout=True)
    for ax, (f, yl, log) in zip(axs, [(lambda s: s.get("train_end_ns", 0) / 1e6, lab["iter"], False),
                                      (lambda s: s["peak_qlen_bytes"] / 1e6, lab["peak"], False),
                                      (lambda s: s["pfc_pauses"], lab["pfc_log"], True)]):
        bars(ax, scens, ["pronoia"], lambda g, c: stat(d.train(g, "-e05", c), f), lab, yl, log)
        ax.set_xticklabels([sc[g] for g in scens], fontsize=7)
        ax.set_title(lab["e05"] + (" — Pronoia" if lang == "en" else "，仅 Pronoia"), fontsize=7.5)
    save(fig, out, "train_e05_pronoia")


def fig_comm(d, lang, out, table):
    lab, sc = L[lang], SCEN[lang]
    scens = ["trm-tor", "trd-tor"]
    fig, axs = plt.subplots(1, 2, figsize=(7.16, 2.3), constrained_layout=True)
    cols = ["fwd", "ig", "wg"]
    for ax, g in zip(axs, scens):
        get = lambda col, c: stat(d.train(g, "", c), lambda s: s["collectives_by_column"][col]["total_us"] / 1e3)
        bars(ax, cols, CCS, get, lab, lab["total"])
        ax.set_xticklabels([lab[c] for c in cols])
        ax.set_title(sc[g])
        for col in cols:
            for c in CCS:
                for k in ("total_us", "exposed_us"):
                    m, e, n = stat(d.train(g, "", c), lambda s: s["collectives_by_column"][col][k] / 1e3)
                    if n:
                        table.append(["train", g, "paper", c, f"comm_{col}_{k[:-3]}_ms", f"{m:.6g}", f"{e:.3g}", n])
    legend(fig, CCS, lab)
    save(fig, out, "train_comm_columns")


def cct_types(runs):
    """{type: [per-run mean CCT ms]} from raw/ncclFlowModel_EndToEnd.csv"""
    out = collections.defaultdict(list)
    for r in runs:
        for t, v in t5_train.metrics(r)["cct"].items():
            out[t].append(statistics.mean(v))
    return out


def fig_cct(d, lang, out, table):
    lab, sc = L[lang], SCEN[lang]
    panels = [("trm-tor", ""), ("trm-tor", "-e05"), ("trd-tor", ""), ("trd-tor", "-e05")]
    fig, axs = plt.subplots(1, 4, figsize=(7.16, 2.4), constrained_layout=True)
    shown = set()
    for ax, (g, ecn) in zip(axs, panels):
        series = {c: cct_types(d.raw_runs(d.train(g, ecn, c)) if c in ("pronoia", "noprior") else d.base_raw("train", g, ecn, c))
                  for c in CCS + (["noprior"] if g == "trm-tor" else [])}
        series = {c: v for c, v in series.items() if v}
        shown |= set(series)
        types = sorted({t for v in series.values() for t in v})
        bars(ax, types, list(series), lambda t, c: ci(series[c].get(t, [])), lab, lab["cct"] if ax is axs[0] else "")
        ax.set_xticklabels([COLL.get(t, t) for t in types], rotation=35, ha="right", fontsize=6.5)
        ax.set_title(f"{sc[g]}\n{lab['paper'] if not ecn else lab['e05']}", fontsize=7.5)
        for c, v in series.items():
            for t, x in v.items():
                m, e, n = ci(x)
                table.append(["train", g, ecn or "paper", c, f"cct_{t}_ms", f"{m:.6g}", f"{e:.3g}", n])
    legend(fig, [c for c in CCS + ["noprior"] if c in shown], lab)
    save(fig, out, "train_cct_by_type")


def fct_bins(runs):
    """{bin index: [slowdowns]} pooled over runs; slowdown = FCT / the flow's standalone FCT (fct.txt column 8)"""
    out = collections.defaultdict(list)
    for r in runs:
        for line in open(r / "raw" / "fct.txt"):
            x = line.split()
            size, dur, alone = int(x[4]) / 2 ** 20, int(x[6]), int(x[7])
            if alone > 0:
                b = next(i for i, (lo, hi) in enumerate(SIZE_BINS) if lo <= size < hi)
                out[b].append(dur / alone)
    return out


def pct(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, int(round(p / 100 * (len(v) - 1))))] if v else float("nan")


def fig_fct(d, lang, out, table):
    lab, sc = L[lang], SCEN[lang]
    names = ["<1", "1–4", "4–16", "16–64", "≥64"]
    fig, axs = plt.subplots(1, 2, figsize=(7.16, 2.3), constrained_layout=True)
    handles = {}
    for ax, g in zip(axs, ["trm-tor", "trd-tor"]):
        for c in CCS + ["noprior"]:
            for ecn, mk in (("", "o"), ("-e05", "s")):
                runs = (d.raw_runs(d.train(g, ecn, c)) if c in ("pronoia", "noprior") else d.base_raw("train", g, ecn, c))
                if not runs:
                    continue
                bins = fct_bins(runs)
                xs = sorted(bins)
                for p, ls in ((50, DASH[c]), (99, DASH[c])):
                    ys = [pct(bins[b], p) for b in xs]
                    h, = ax.plot(xs, ys, ls=ls, marker=mk, ms=3, lw=1.0 if p == 50 else 1.6, color=LINE[c],
                                 mfc="white" if p == 50 else LINE[c])
                    handles[f"{lab[c]}, {lab['paper'] if not ecn else lab['e05']}, {lab['p%d' % p]}"] = h
                    for b, y in zip(xs, ys):
                        table.append(["train", g, ecn or "paper", c, f"fct_slowdown_p{p}_{names[b]}MiB", f"{y:.6g}", "", len(bins[b])])
        ax.set_xticks(range(len(names)))
        ax.set_xticklabels(names)
        ax.set_xlabel(lab["size"] + "（MiB）" if lang == "zh" else lab["size"] + " (MiB)")
        ax.set_ylabel(lab["slow"])
        ax.set_yscale("log")
        ax.set_title(sc[g])
        style(ax)
    fig.legend(list(handles.values()), list(handles), loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2,
               frameon=False, fontsize=6.5)
    save(fig, out, "train_fct_by_size")


def fig_infer(d, lang, out, table):
    lab = L[lang]
    keys = [("ttft_ns", "ttft"), ("tpot_ns", "tpot"), ("kv_fct_ns", "kv")]
    fig, axs = plt.subplots(2, 3, figsize=(7.16, 3.6), constrained_layout=True)
    for row, ecn in enumerate(("", "-e05")):
        for col, (k, name) in enumerate(keys):
            ax = axs[row][col]
            get = lambda stt, c: stat(d.infer(ecn, c), lambda s: s["infer"][k][stt] / 1e6)
            bars(ax, ["mean", "p99"], CCS, get, lab, lab[name])
            ax.set_xticklabels([lab["mean"], lab["p99"]])
            ax.set_title(lab["paper"] if not ecn else lab["e05"], fontsize=7.5)
            for stt in ("mean", "p99"):
                for c in CCS:
                    m, e, n = get(stt, c)
                    if n:
                        table.append(["infer", "mb2rr-ro51", ecn or "paper", c, f"{name}_{stt}_ms", f"{m:.6g}", f"{e:.3g}", n])
    legend(fig, CCS, lab)
    save(fig, out, "infer_ttft_tpot_kv")


def infer_lists(runs):
    """per-request TTFT and per-step TPOT (ms), pooled, with SimAI-E2E's definitions (infer_metrics.metrics)"""
    ttft, tpot = [], []
    for r in runs:
        man = json.loads((r / "manifest.json").read_text())
        gen = Path(man["flow_file"]).parent
        res = {}
        orig = IM.percentile
        try:
            def grab(v, p):         # infer_metrics summarises the lists; keep them
                res.setdefault("lists", []).append(list(v))
                return orig(v, p)
            IM.percentile = grab
            IM.metrics(gen, r / "raw")
        finally:
            IM.percentile = orig
        lists = res["lists"]       # kv_fct (p50, p99), kv_slow (p50, p99), ttft (p50, p99), tpot (p50, p99)
        ttft += [x / 1e6 for x in lists[4]]
        tpot += [x / 1e6 for x in lists[6]]
    return ttft, tpot


def fig_cdf(d, lang, out):
    lab = L[lang]
    fig, axs = plt.subplots(1, 2, figsize=(7.16, 2.3), constrained_layout=True)
    handles = {}
    for c in CCS:
        for ecn in ("", "-e05"):
            runs = d.raw_runs(d.infer(ecn, c)) if c == "pronoia" else d.base_raw("infer", "", ecn, c)
            if not runs:
                continue
            for ax, v in zip(axs, infer_lists(runs)):
                v = sorted(v)
                h, = ax.step(v, [(i + 1) / len(v) for i in range(len(v))], where="post", color=LINE[c],
                             ls=DASH[c] if not ecn else (0, (1, 1)), lw=1.2)
                handles[f"{lab[c]}, {lab['paper'] if not ecn else lab['e05']}"] = h
    for ax, name in zip(axs, ("ttft", "tpot")):
        ax.set_xlabel(lab[name])
        ax.set_ylabel(lab["cdf"])
        ax.set_ylim(0, 1.02)
        style(ax)
    fig.legend(list(handles.values()), list(handles), loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4, frameon=False)
    save(fig, out, "infer_cdf")


def fig_incast(d, lang, out, table, series=CCS, name="incast", ecns=("", "-e05")):
    lab = L[lang]
    cases = [("ro51", n, s) for s in (4, 16) for n in (4, 8, 15)] + [("tor", n, s) for s in (4, 16) for n in (16, 32, 64)]
    clab = [f"{'R' if t == 'ro51' else 'T'}{n}×{s}M" for t, n, s in cases]
    fig, axs = plt.subplots(len(ecns) * 3, 1, figsize=(7.16, 2.0 * len(ecns) * 3 / 1.6), constrained_layout=True, sharex=True)
    for e_i, ecn in enumerate(ecns):
        for k, (key, yl, log) in enumerate([("makespan", lab["makespan"], False), ("peak", lab["peak_s"], False),
                                            ("pfc", lab["pfc_s"], True)]):
            ax = axs[e_i * 3 + k]

            def get(case, c, key=key):
                runs = d.incast(*case, ecn, c)
                if key == "makespan":
                    vals = [incast_extra(s["_run"])[0] / 1e6 if (s["_run"] / "raw/fct.txt").is_file() else s["makespan_ns"] / 1e6
                            for s in runs]
                    return ci(vals)
                return stat(runs, (lambda s: s["peak_qlen_bytes"] / 1e6) if key == "peak" else (lambda s: s["pfc_pauses"]))
            bars(ax, cases, series, get, lab, yl, log)
            if key == "makespan":   # ideal: 52 B headers, from Pronoia's fct.txt (topology only)
                for i, case in enumerate(cases):
                    pr = [s for s in d.incast(*case, ecn, "pronoia") if (s["_run"] / "raw/fct.txt").is_file()]
                    if pr:
                        ideal = incast_extra(pr[0]["_run"])[1] / 1e6
                        ax.hlines(ideal, i - 0.42, i + 0.42, color="#303030", lw=1.0)
                ax.set_yscale("log")
                ax.set_ylim(0.15, None)
            if key == "peak":
                ax.set_yscale("log")
                ax.set_ylim(0.01, None)
            if k == 0:
                ax.set_title(lab["paper"] if not ecn else lab["e05"], fontsize=7.5, loc="left")
            for case, cl in zip(cases, clab):
                for c in series:
                    m, e, n = get(case, c)
                    if n:
                        table.append(["incast", cl, ecn or "paper", c, key, f"{m:.6g}", f"{e:.3g}", n])
    axs[-1].set_xticklabels(clab, rotation=0, fontsize=6.5)
    fig.align_ylabels(axs)
    handles = [Patch(label=lab[s], lw=0.6, **STYLE[s]) for s in series]
    handles.append(plt.Line2D([], [], color="#303030", lw=1.0, label=lab["ideal"]))
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=len(handles), frameon=False)
    save(fig, out, name)


def fig_e3(d, lang, out, table):
    lab = L[lang]
    if not d.np:
        return
    fig_incast(d, lang, out, table, series=["pronoia", "noprior"], name="e3_incast")
    fig, axs = plt.subplots(1, 4, figsize=(7.16, 2.2), constrained_layout=True)
    ecns = ["", "-e05"]
    for ax, (key, f, yl, log) in zip(axs[:3], [
            ("iter", lambda s: s.get("train_end_ns", 0) / 1e6, lab["iter"], False),
            ("peak", lambda s: s["peak_qlen_bytes"] / 1e6, lab["peak"], False),
            ("pfc", lambda s: s["pfc_pauses"], lab["pfc_log"], True)]):
        bars(ax, ecns, ["pronoia", "noprior"], lambda e, c: stat(d.train("trm-tor", e, c), f), lab, yl, log)
        ax.set_xticklabels([lab["paper"], lab["e05"]], fontsize=6.5)
        if key == "iter":
            vals = [stat(d.train("trm-tor", e, c), f)[0] for e in ecns for c in ("pronoia", "noprior")]
            ax.set_ylim(min(vals) * 0.97, max(vals) * 1.02)
    ser = {c: cct_types(d.raw_runs(d.train("trm-tor", "", c))) for c in ("pronoia", "noprior")}
    types = sorted({t for v in ser.values() for t in v})
    bars(axs[3], types, ["pronoia", "noprior"], lambda t, c: ci(ser[c].get(t, [])), lab, lab["cct"])
    axs[3].set_xticklabels([COLL.get(t, t) for t in types], rotation=35, ha="right", fontsize=6)
    axs[3].set_title("TR-M × T-ToR, " + lab["paper"], fontsize=7)
    legend(fig, ["pronoia", "noprior"], lab)
    save(fig, out, "e3_train")


def fig_static(d, lang, out, table):
    if d.st:
        fig_incast(d, lang, out, table, series=["dcqcn", "dcqcn_cn", "hpcc", "hpcc_cn", "pronoia"], name="static_incast")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--e2", required=True)
    ap.add_argument("--e2ro51", required=True)
    ap.add_argument("--e3")
    ap.add_argument("--base", nargs="*")
    ap.add_argument("--static", help="rc1-t5-static batch (baselines with INIT_RATE_N = N)")
    ap.add_argument("--out", default=str(REPO / "results" / "simai" / "2026-12-20-e2-e3"))
    a = ap.parse_args()
    d = Data(a)
    out = Path(a.out)
    for lang in ("zh", "en"):
        setup(lang)
        table = []
        fo = out / "figures" / lang
        for f in (fig_train, fig_comm, fig_cct, fig_fct, fig_infer, fig_incast, fig_e3, fig_static):
            f(d, lang, fo, table)
        fig_cdf(d, lang, fo)
        print("wrote", fo)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "metrics.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["kind", "scenario", "ecn", "cc", "metric", "mean", "ci95", "n"])
        w.writerows(dict.fromkeys(tuple(r) for r in table))
    print("wrote", out / "metrics.csv", len(table), "rows")


if __name__ == "__main__":
    main()
