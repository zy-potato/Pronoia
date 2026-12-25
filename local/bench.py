#!/usr/bin/env python3
"""Local experiments of the closed-loop paper: DCQCN, HPCC, OSCAR and Pronoia. Run local/setup.sh first.

    python3 local/bench.py selftest            is this machine's simulator the same as the cloud's? (about 1 minute)
    python3 local/bench.py run <group> [...]   run a group; run it again after an interruption and it continues
    python3 local/bench.py status              what is finished
    python3 local/bench.py table [<group>]     tables and figure data from what is finished: results/local/ in this repository

Options of run: --jobs N (default: from the cores and the free memory), --seeds 1-5, --only <regular expression on the case name>, --dry-run.
While the algorithm changes (run and table): --debug <directory in bin/> runs Pronoia with that simulator; results go to
rc1-debug-* batches and to results-调试/<directory>/ beside this repository, never to results/local/.
--variant NAME:KEY=VALUE[,KEY=VALUE] (repeatable, only with --debug) adds a Pronoia variant to every scenario of the group.
Simulators: bin/base (DCQCN, HPCC; a fixed copy of the self-tested build, never rebuilt), bin/oscar, bin/pronoia.
Groups:
"""
import argparse, csv, hashlib, importlib.util, json, math, os, re, statistics as st, subprocess, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import yaml

HERE = Path(__file__).resolve().parent
REPO, ROOT = HERE.parent, HERE.parents[1]
E2E, RUNS, OUT = ROOT / "network-sim", ROOT / "runs", REPO / "results/local"
STEPS, FLOWS, DYN = REPO / "simai/experiments/rc1-loop-steps/flows", HERE / "flows", REPO / "simai/experiments/rc1-dyn-n/flows"
TOR, RO51 = "topo/s1/T-ToR_128g", "topo/s1/T-RO51_128g"
IDLE = "workloads/generated/s5/idle_128g/workload.txt"
CONF = {"pronoia": str(REPO / "simai/configs/pronoia.conf"), "dcqcn": "configs/cc/dcqcn.conf", "hpcc": "configs/cc/hpcc.conf",
        "oscar": str(HERE / "ref/oscar.conf")}
ALGOS = ("dcqcn", "hpcc", "oscar", "pronoia")
SITE = {"dcqcn": "base", "hpcc": "base", "oscar": "oscar", "pronoia": "pronoia"}
DEBUG, VARIANTS = "", {}
# 1 once the algorithm is final (local/versions.env); until then no Pronoia run enters rc1-local-* or results/local/
FINAL = re.search(r"^PRONOIA_FINAL=1", (HERE / "versions.env").read_text(), re.M) is not None
# what one run needs (GB, measured in the cloud, rounded up) -> the default number of parallel runs
MEM = {"small": 0.3, "train": 0.5, "scale": 1.0}
THREADS = {"scale": 4}        # threads of one simulation; 1 elsewhere

# ---- groups ---------------------------------------------------------------------------------------------------------
# SEED only picks the ECMP paths. In these scenarios another SEED gives the same run or one of two: they get 15 sets of
# start times with one SEED each; the others get 3 sets of start times with 5 SEEDs. Both give 15 different runs.
ONE_PATH = re.compile(r"inc8x|join4|rtt4|mj-share")
def starts(*scenarios):
    return [f"{s}-j{j}" for s in scenarios for j in range(15 if ONE_PATH.match(s) else 3)]
def seeds_for(case, seeds):
    return list(seeds)[:1] if ONE_PATH.match(case) else list(seeds)
INCAST = starts(*(f"inc{n}{m}m" for n in ("8tor", "16x", "32x") for m in (4, 16)))
CONV = starts("join4", "rtt4", "burst")
CORE = starts("inc8tor4m", "inc16x4m", "inc32x4m") + CONV      # what the ablation runs
NEW = [f"{s}-j{j}" for s in ("inc8x4m", "inc16x4m", "inc32x4m", "inc8x16m", "inc16x16m", "inc32x16m", "join4", "rtt4", "burst", "rev4")
       for j in (3, 4, 5)]
ROBUST = [f"inc{n}x4m-j0" for n in (4, 12, 24, 48, 64, 112)] + ["mj-share", "mj-burst", "dyn-tor-seq", "dyn-tor-ovl"]
ABLATION = {"start1bdp": {"PRONOIA_START": 1}, "onceperloop": {"PRONOIA_ONCE": 1}, "sametarget": {"PRONOIA_P": 0}, "twoloops": {"PRONOIA_LOOPS": 2}}
SENS = {"n6": {"PRONOIA_N": 6}, "n12": {"PRONOIA_N": 12}, "d010": {"PRONOIA_D_FRAC": 0.1}, "d025": {"PRONOIA_D_FRAC": 0.25}}


def cross(cases, algos, variants=None):
    """[(case, algorithm, variant, keys)]"""
    return [(c, a, v, k) for c in cases for a in algos for v, k in ((variants or {"": {}}).items() if a == "pronoia" else {"": {}}.items())]


GROUPS = {
    "incast": ("8, 16, 32 to 1, 4 and 16 MiB", cross(INCAST, ALGOS)),
    "convergence": ("four flows joining, four flows with two RTTs, a burst into a long flow", cross(CONV, ALGOS)),
    "robust": ("other flow counts, two jobs on one link, a flow count that changes by wave", cross(ROBUST, ALGOS)),
    "confirm": ("the recommended version on starts it was not chosen on (use --seeds 6-10)", cross(NEW, ("pronoia",))),
    "tune": ("while the algorithm changes (--debug): the small scenarios of the ablation and one flow against 4 reverse flows",
             cross(CORE + starts("rev4"), ALGOS[2:])),
    "ablation": ("one design point removed at a time, small scenarios", cross(CORE, ("pronoia",), {"": {}, **ABLATION})),
    "train": ("WEAK scaling, DeepSeek-V3 and Llama 3 on 128 GPUs, 1 sequence per GPU, Pronoia", cross(["trm", "trd"], ("pronoia",))),
    "train-oscar-llama": ("Llama 3, OSCAR", cross(["trd"], ("oscar",))),
    "train-base": ("DCQCN and HPCC, both models, again: only for the time of all collectives, the rest is in ref/train-baselines.csv",
                   cross(["trm", "trd"], ("dcqcn", "hpcc"))),
    "scale": ("WEAK scaling, DeepSeek-V3 and Llama 3 on 256 GPUs, 1 sequence per GPU, 4 threads a run", cross(["trm256", "trd256"], ALGOS)),
    "scale512": ("DeepSeek-V3 on 512 GPUs, 4 threads a run (use --seeds 1)", cross(["trm512"], ALGOS)),
    "scale-check": ("HPCC on 128 GPUs with 4 threads, to compare with 1 thread (use --seeds 1)", cross(["trm4t"], ("hpcc",))),
    # strong scaling (user, 2026-12-23): the total training work is fixed, 4, 2, 1 sequences per GPU on 128, 256, 512 GPUs.
    # Everything above is weak scaling: 1 sequence per GPU at every size.
    "strong128": ("STRONG scaling, 128 GPUs, 4 sequences per GPU", cross(["trm-strong128", "trd-strong128"], ALGOS)),
    "strong256": ("STRONG scaling, 256 GPUs, 2 sequences per GPU, 4 threads a run", cross(["trm-strong256", "trd-strong256"], ALGOS)),
    "strong512": ("STRONG scaling, DeepSeek-V3, 512 GPUs, 1 sequence per GPU, 4 threads a run (use --seeds 1-5)", cross(["trm-strong512"], ("pronoia",))),
    "strong512-base": ("STRONG scaling, the baselines on 512 GPUs, 4 threads a run (use --seeds 1-5)", cross(["trm-strong512"], ALGOS[:3])),
    "strong512-all": ("STRONG scaling, DeepSeek-V3, 512 GPUs, 1 sequence per GPU, four algorithms; only for `table`",
                      cross(["trm-strong512"], ALGOS)),
    "strong-ablation": ("STRONG scaling, DeepSeek-V3 on 256 GPUs, ablation variants", cross(["trm-strong256"], ("pronoia",), {"": {}, **ABLATION})),
    "strong-sens": ("STRONG scaling, DeepSeek-V3 on 256 GPUs, both constants around their defaults", cross(["trm-strong256"], ("pronoia",), {"": {}, **SENS})),
}
# names of the result files of the training groups: weak or strong scaling, GPUs
STEM = {"train": "train-weak-128", "scale": "train-weak-256",
        "scale512": "train-weak-512", "strong128": "train-strong-128", "strong256": "train-strong-256", "strong512": "train-strong-512", "strong512-all": "train-strong-512",
        "strong-ablation": "train-strong-256-ablation", "strong-sens": "train-strong-256-sens"}
FIGURES = ("train", "scale", "strong")      # groups with the training figures (flow sizes, queue distribution, busiest ports)
__doc__ += "\n".join(f"  {g:18s} {d}, {sum(len(seeds_for(x[0], range(5))) for x in c)} runs" for g, (d, c) in GROUPS.items())


def is_train(case):
    return re.fullmatch(r"tr[md](\d+t?|-strong\d+)?", case) is not None


def kind_of(group):
    if group.startswith("strong"):
        return "train" if group == "strong128" else "scale"
    return "scale" if group.startswith("scale") else "train" if group.startswith("train") else "small"


def case_name(case, algo, variant):
    return f"{case}-{algo}" + (f"_{variant}" if variant else "")


def settings(case, algo, variant, keys):
    c = {"name": case_name(case, algo, variant), "conf_files": [CONF[algo]]}
    if is_train(case):
        strong = "-strong" in case
        gpus = "128" if case.endswith("t") else case[3:].replace("-strong", "") or "128"
        if case[3:] and case != case[:3] + "-strong128":
            c.update(threads=THREADS["scale"])
        load = gpus if not strong or gpus == "512" else "strong_" + gpus       # 512 GPUs, 1 sequence each: the same load in both
        load = f"{'tr-m' if case.startswith('trm') else 'tr-d'}{'-' if load.startswith('s') else '_'}{load}g"
        c.update(topology=TOR.replace("128", gpus), workload=f"workloads/generated/s3-train/{load}/workload.txt",
                 timeout_s=172800 if case[3:] else 43200,
                 conf={"MON_START": 0, "MON_END": 3000000 if strong else 1000000, "QLEN_MON_INTERVAL": 1, "BW_MON_INTERVAL": 100, "QP_MON_INTERVAL": 1000, **keys})
        return c
    flow = DYN / f"incast-{case}.txt" if case.startswith("dyn") else next(d / f"{case}.txt" for d in (STEPS, FLOWS) if (d / f"{case}.txt").is_file())
    c.update(topology=RO51 if re.match(r"inc8x|rev", case) else TOR, workload=IDLE, flow_file=str(flow), timeout_s=3600,
             conf={"MON_START": 0, "MON_END": 100000, "QLEN_MON_INTERVAL": 1, "BW_MON_INTERVAL": 10, "QP_MON_INTERVAL": 1000, **keys})
    return c


# ---- running --------------------------------------------------------------------------------------------------------
def batch(exp, site):
    found = sorted(RUNS.glob(f"*/*-{exp}-{site}"))
    return found[-1] if found else None


def state(b, name, seed):
    m = b and b / name / f"s{seed}" / "manifest.json"
    if not m or not m.is_file():
        return None
    try:
        return json.loads(m.read_text()).get("status")
    except ValueError:
        return "broken"


def free_gb():
    for l in open("/proc/meminfo"):
        if l.startswith("MemAvailable"):
            return int(l.split()[1]) / 1e6
    return 4.0


def default_jobs(kind):
    n = THREADS.get(kind, 1)
    return max(1, min((os.cpu_count() or 2) // n - (n == 1), int((free_gb() - 1.5) / MEM[kind])))


def seeds_of(text):
    a, _, b = text.partition("-")
    return list(range(int(a), int(b or a) + 1))


def stale(b, cases, build):
    """why finished runs do not belong to the current simulator or parameters, or None"""
    for m in b.glob("*/s*/manifest.json"):          # every run, so that no other version gets into a table
        if not re.fullmatch(r"s\d+", m.parent.name):
            continue
        x = json.loads(m.read_text())["spec"].get("env", {}).get("PN_BUILD")
        if x != build:
            return f"{b} was run with another simulator build ({x}, now {build}): {m.parent}"
    keys = lambda text: {l.split()[0]: " ".join(l.split()[1:]) for l in text.splitlines() if l.startswith("PRONOIA_")}
    for c in cases:
        want = {**keys(Path(c["conf_files"][0]).read_text() if c["conf_files"][0].startswith("/") else ""),
                **{k: str(v) for k, v in c["conf"].items() if k.startswith("PRONOIA_")}}
        for r in (b / c["name"]).glob("s*/run.conf"):
            if re.fullmatch(r"s\d+", r.parent.name) and keys(r.read_text()) != want:
                return f"{b}/*-pronoia* : run with other parameters than simai/configs/pronoia.conf has now (first seen: {r.parent})"
    return None


def runner(exp, site, cases, seeds, jobs, dry):
    """One call of SimAI-E2E's runner for each set of cases that miss the same seeds."""
    simdir = ROOT / "bin" / site
    if not (simdir / "VERSION").is_file():
        sys.exit(f"error: no simulator {simdir}; run local/setup.sh")
    b = batch(exp, site)
    if b and (old := stale(b, cases, (simdir / "VERSION").read_text().strip())):
        sys.exit(f"error: {old}\nmove these away (nothing has to be deleted) and run again")
    missing = defaultdict(list)
    for c in cases:
        s = tuple(x for x in seeds_for(c["name"], seeds) if state(b, c["name"], x) != "finished")
        if s:
            missing[s].append(c["name"])
    todo, n = sum(len(s) * len(n) for s, n in missing.items()), sum(len(seeds_for(c["name"], seeds)) for c in cases)
    print(f"== {exp} on {site}: {n - todo} of {n} runs finished, {todo} to run, {jobs} at a time", flush=True)
    if dry or not todo:
        return
    spec = dict(id=exp, conf_template="configs/base.conf", repeats=5, env=dict(AS_SEND_LAT=3000, PN_BUILD=(simdir / "VERSION").read_text().strip()),
                topology=TOR, workload=IDLE, threads=1, timeout_s=3600, cases=cases)
    path = RUNS / ".specs" / f"{exp}-{site}-{os.getpid()}.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(spec, sort_keys=False))
    env = {**os.environ, "SIMAI_E2E": str(E2E), "LD_LIBRARY_PATH": str(simdir)}
    cap = []
    if subprocess.run(["systemd-run", "--user", "--scope", "-q", "true"], capture_output=True).returncode == 0:
        cap = ["systemd-run", "--user", "--scope", "-q", "-p", f"MemoryMax={max(2, int(free_gb() - 1))}G", "-p", "MemorySwapMax=0"]
    for s, names in missing.items():
        for lo, hi in blocks(s):
            cmd = cap + [sys.executable, str(E2E / "SimAI-exp/tools/run_experiment.py"), exp, "--spec", str(path), "--runs-root", str(RUNS), "--allow-dirty",
                         "--simulator", str(simdir / "SimAI_simulator"), "--tag", site, "--jobs", str(jobs), "--only", ",".join(names),
                         "--repeats", f"{lo}-{hi}", "--force"]
            if b := batch(exp, site):
                cmd += ["--date", b.name[:4]]
            r = subprocess.run(cmd, env=env)
            if r.returncode:
                print(f"note: the runner ended with code {r.returncode}; run the same command again to continue", flush=True)


def blocks(seeds):
    out = []
    for s in sorted(seeds):
        if out and out[-1][1] == s - 1:
            out[-1][1] = s
        else:
            out.append([s, s])
    return out


def plan(group, only=""):
    """{(experiment id, simulator): [case settings]}; training and small scenarios are separate experiments"""
    out = defaultdict(list)
    cases = list(GROUPS[group][1])
    cases += [(c, a, v, k) for c, a, v0, _ in GROUPS[group][1] if a == "pronoia" and not v0 for v, k in VARIANTS.items()]
    for case, algo, variant, keys in cases:
        c = settings(case, algo, variant, keys)
        debug = DEBUG and algo == "pronoia"
        if algo == "pronoia" and not (debug or FINAL):
            continue
        if re.search(only, c["name"]):
            out[f"rc1-{'debug' if debug else 'local'}-{'strong' if '-strong' in case else 'train' if is_train(case) else 'small'}", DEBUG if debug else SITE[algo]].append(c)
    return out


def run(group, a):
    jobs = a.jobs or default_jobs(kind_of(group))
    for (exp, site), cases in plan(group, a.only or "").items():
        runner(exp, site, cases, seeds_of(a.seeds), jobs, a.dry_run)
    if not a.dry_run:
        table(group)


# ---- metrics --------------------------------------------------------------------------------------------------------
def module(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def tools():
    sys.path[:0] = [str(REPO / "simai/analysis"), str(E2E / "SimAI-runs/analysis")]
    import collectives, conv, s5, train_detail
    return conv, s5, collectives, train_detail


def measure(run, case):
    """measured values of one finished run; cached in <run>/metrics.json"""
    cache = run / "metrics.json"
    if cache.is_file() and (not is_train(case) or (run / "detail.json").is_file()):
        return json.loads(cache.read_text())
    conv, s5, coll, detail = tools()
    if not (run / "summary.json").is_file():
        (run / "summary.json").write_text(json.dumps(s5.run_metrics(run)))
    s = json.loads((run / "summary.json").read_text())
    f = conv.fa.flows(run)
    fct = sorted(x["fct"] / 1e6 for x in f)
    m = dict(peak_MB=s["peak_qlen_bytes"] / 1e6, pfc=s["pfc_pauses"])
    if is_train(case):
        # completion time of every collective of every group (analysis/collectives.py), not rank 0's view of its own 16
        m.update(iteration_ms=s["train_end_ns"] / 1e6, fct_p99_ms=fct[math.ceil(0.99 * len(fct)) - 1], fct_mean_ms=st.fmean(fct), **coll.summary(run)[0])
        detail.load(run)            # by flow size, queue length distribution, busiest ports: detail.json, used by train_figures()
    elif re.match(r"join4|rtt4", case):
        c = conv.shared(run)
        # mean rate of every sender over the second half of the time all four send
        r = conv.fa.host_rates(run, [x["src"] for x in f])
        t0 = (max(x["start"] for x in f) + conv.BIN - 1) // conv.BIN * conv.BIN
        t1 = (min(x["end"] for x in f) - conv.WIN) // conv.BIN * conv.BIN
        v = [conv.fa.mean_rate(r[x["src"]], t0 + (t1 - t0) // 2 // conv.BIN * conv.BIN, t1) for x in f]
        m.update(converge_ms=None if c["conv_us"] is None else c["conv_us"] / 1e3, fastest_gbps=max(v), slowest_gbps=min(v), queue_mean_KB=c["q_kb"])
    elif case.startswith("burst"):
        c = conv.burst(run)
        m.update(burst_done_ms=c["burst_ms"], recover_ms=None if math.isnan(c["rec_us"]) else c["rec_us"] / 1e3)
    else:
        m.update(fct_slowest_ms=fct[-1], fct_fastest_ms=fct[0], all_done_ms=(max(x["end"] for x in f) - min(x["start"] for x in f)) / 1e6)
    cache.write_text(json.dumps(m))
    return m


def rows(group):
    """(case, algorithm label, seed, metrics, run directory) of every finished run; metrics are computed in parallel"""
    todo = []
    for (exp, site), cases in plan(group).items():
        b = batch(exp, site)
        if b and (old := stale(b, cases, (ROOT / "bin" / site / "VERSION").read_text().strip())):
            sys.exit(f"error: no table: {old}")
        for c in cases:
            done = sorted(int(r.name[1:]) for r in (b / c["name"]).glob("s*") if re.fullmatch(r"s\d+", r.name)) if b else []
            for seed in seeds_for(c["name"], [x for x in done if state(b, c["name"], x) == "finished"]):
                case, label = re.fullmatch(r"(.+)-((?:dcqcn|hpcc|oscar|pronoia).*)", c["name"]).groups()
                todo.append((case, label, seed, b / c["name"] / f"s{seed}"))
    with ProcessPoolExecutor(default_jobs("train")) as pool:
        for (case, label, seed, r), m in zip(todo, pool.map(measure, [t[3] for t in todo], [t[0] for t in todo])):
            yield case, label, seed, m, r


def mean_ci(v):
    t = {1: 12.71, 2: 4.30, 3: 3.18, 4: 2.78, 9: 2.26, 14: 2.14}
    h = t.get(len(v) - 1, 2.0) * st.stdev(v) / math.sqrt(len(v)) if len(v) > 1 else math.nan    # one run: no interval
    return st.fmean(v), h


def table(group):
    stem = STEM.get(group, group)
    data, series = defaultdict(lambda: defaultdict(list)), []
    raw, one = [], defaultdict(dict)          # one[scenario, metric, (case, seed)][algorithm] = value
    for case, label, seed, m, r in rows(group):
        raw += [[case, label, seed, k, v] for k, v in m.items()]
        scen = re.sub(r"-j\d+$", "", case)
        for k, v in m.items():
            data[scen, label][k].append(v)
            one[scen, k, (case, seed)][label] = v
        if is_train(case):
            series.append((case, label, seed, r))
        if group == "convergence" and seed == 1 and case in ("join4-j0", "rtt4-j0"):
            series.append((case[:-3], label, r))
    if group.startswith("train"):          # stored cloud results of the baselines (they hold no completion times of all collectives)
        with open(HERE / "ref/train-baselines.csv") as f:
            for x in csv.DictReader(f):
                if any(s == x["case"] for s, _ in data):
                    data[x["case"], x["algo"] + " (cloud)"][x["metric"]].append(float(x["value"]))
                    one[x["case"], x["metric"], (x["case"], int(x["seed"]))][x["algo"] + " (cloud)"] = float(x["value"])
    if group == "strong512-all":           # SEED 1 of the baselines ran in the cloud (same settings; on 256 GPUs both gave the same results)
        with open(HERE / "ref/train-512-baselines.csv") as f:
            here = {(a, s) for _, a, s, *_ in raw}
            for x in csv.DictReader(f):
                if (x["algo"], int(x["seed"])) in here:      # run here since: the local result, which holds every metric
                    continue
                v = float(x["value"])
                raw.append(["trm-strong512", x["algo"], int(x["seed"]), x["metric"], v])
                data["trm-strong512", x["algo"]][x["metric"]].append(v)
                one["trm-strong512", x["metric"], ("trm-strong512", int(x["seed"]))][x["algo"]] = v
    if not data:
        print(f"{group}: nothing finished yet")
        return
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / f"{stem}-runs.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["case", "algorithm", "seed", "metric", "value"]); w.writerows(raw)
    with open(OUT / f"{stem}.csv", "w", newline="") as f:      # figure data: one row per bar or point
        w = csv.writer(f); w.writerow(["scenario", "algorithm", "metric", "mean", "ci95", "runs", "runs_without_value"])
        for (scen, label), ms in sorted(data.items()):
            for k, v in ms.items():
                x = [i for i in v if i is not None]
                if x:
                    w.writerow([scen, label, k, *("" if math.isnan(y) else f"{y:.6g}" for y in mean_ci(x)), len(x), len(v) - len(x)])
                else:
                    w.writerow([scen, label, k, "", "", 0, len(v)])
    text = [f"# {stem}: {GROUPS[group][0]}", "", "Mean ± 95% interval over the runs, measured values. “–”: not reached in any run (convergence, recovery) or not measured.", ""]
    for scen in dict.fromkeys(s for s, _ in sorted(data)):
        cols = list(dict.fromkeys(k for (s, _), ms in data.items() if s == scen for k in ms))
        text += [f"## {scen}", "", "| algorithm | runs | " + " | ".join(cols) + " |", "|---" * (len(cols) + 2) + "|"]
        for (s, label), ms in sorted(data.items()):
            if s != scen:
                continue
            cells = []
            for k in cols:
                x = [i for i in ms.get(k, []) if i is not None]
                a, h = mean_ci(x) if x else (None, None)
                cells.append("–" if a is None else f"{a:.4g}" + (f" ± {h:.2g}" if len(x) > 1 else " (1 run)") + (f" ({len(x)} of {len(ms[k])})" if len(x) < len(ms[k]) else ""))
            text.append(f"| {label} | {max(len(v) for v in ms.values())} | " + " | ".join(cells) + " |")
        text.append("")
        diff = defaultdict(lambda: defaultdict(list))
        for (s, k, _), v in one.items():
            if s == scen and v.get("pronoia") is not None:
                for label, x in v.items():
                    if label != "pronoia" and x is not None:
                        diff[label][k].append(x - v["pronoia"])
        if diff:
            text += ["Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:", "",
                     "| algorithm | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
            for label, ms in sorted(diff.items()):
                text.append(f"| {label} | " + " | ".join("–" if not ms.get(k) else ("{:+.4g} ± {:.2g}" if len(ms[k]) > 1 else "{:+.4g} (1 run)").format(*mean_ci(ms[k])) for k in cols) + " |")
            text.append("")
    if group.startswith(FIGURES):
        text += train_figures(stem, series)
    (OUT / f"{stem}.md").write_text("\n".join(text) + "\n")
    if group == "convergence" and series:                    # rate of every sender over time, for the convergence figure
        conv = tools()[0]
        with open(OUT / "convergence-rates.csv", "w", newline="") as f:
            w = csv.writer(f); w.writerow(["scenario", "algorithm", "sender", "time_ms", "gbps"])
            for scen, label, r in series:
                src = [x["src"] for x in conv.fa.flows(r)]
                for s, v in conv.fa.host_rates(r, src).items():
                    w.writerows([scen, label, s, f"{t / 1e6:.3f}", f"{g:.2f}"] for t, g in sorted(v.items()))
    print("\n".join(text))
    print(f"written: {OUT}/{stem}.md, {stem}.csv (figure data), {stem}-runs.csv (every run)")


def train_figures(stem, runs):
    """P99 completion time by flow size, queue length distribution (all runs of an algorithm together) and the busiest ports over time"""
    D = tools()[3]
    by = defaultdict(list)
    for case, label, seed, r in runs:
        by[case, label].append((seed, D.load(r)))
    size = {k: D.by_size([d for _, d in v]) for k, v in by.items()}
    cdf = {k: D.queue_cdf([d for _, d in v]) for k, v in by.items()}
    for x in json.loads((HERE / "ref/train-detail-baselines.json").read_text()):      # stored cloud results of the baselines
        k = x["case"], x["algo"] + " (cloud)"
        if any(c == x["case"] for c, _ in by):
            size[k], cdf[k] = {n: tuple(v) for n, v in x["size"].items()}, D.queue_cdf([x])
    with open(OUT / f"{stem}-by-size.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["case", "algorithm", "flow_size", "flows", "fct_p99_ms", "slowdown_p99"])
        w.writerows([*k, n, c, f"{a:.4f}", f"{b:.3f}"] for k, v in sorted(size.items()) for n, (c, a, b) in v.items())
    with open(OUT / f"{stem}-queue-cdf.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["case", "algorithm", "queue_KB", "share_of_port_time"])
        w.writerows([*k, f"{q / 1e3:.4g}", f"{c:.7f}"] for k, v in sorted(cdf.items()) for q, c in v)
    with open(OUT / f"{stem}-busiest-ports.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["case", "algorithm", "seed", "node", "port", "kind", "time_ms", "queue_KB", "gbps"])
        for (case, label), v in sorted(by.items()):
            for seed, d in v:
                if seed == min(s for s, _ in v):
                    w.writerows([case, label, seed, p["node"], p["port"], p["kind"], f"{(d['window_ns'][0] + (i + 0.5) * p['bin_ns']) / 1e6:.3f}", f"{q / 1e3:.2f}", g]
                                for p in d["busiest"] for i, (q, g) in enumerate(zip(p["queue_bytes"], p["gbps"])))
    text = []
    for case in dict.fromkeys(c for c, _ in sorted(size)):
        names = [n for n in D.SIZE_NAMES + ["all"] if any(n in v for (c, _), v in size.items() if c == case)]
        text += [f"## {case}: P99 completion time by flow size, ms, all runs together (in brackets: P99 slowdown)", "",
                 "| algorithm | " + " | ".join(names) + " |", "|---" * (len(names) + 1) + "|"]
        text += [f"| {l} | " + " | ".join(f"{v[n][1]:.4g} ({v[n][2]:.1f})" if n in v else "–" for n in names) + " |" for (c, l), v in sorted(size.items()) if c == case]
        qs = (.5, .9, .99, .999, .9999)
        text += ["", f"## {case}: queue length of all switch ports, weighted by time, KB", "",
                 "| algorithm | empty | " + " | ".join(f"P{100 * q:g}" for q in qs) + " |", "|---" * (len(qs) + 2) + "|"]
        text += [f"| {l} | {100 * v[0][1]:.1f}% | " + " | ".join(f"{D.at(v, q) / 1e3:.4g}" for q in qs) + " |" for (c, l), v in sorted(cdf.items()) if c == case] + [""]
    return text


def status():
    for g in GROUPS:
        n = done = 0
        for (exp, site), cases in plan(g).items():
            b = batch(exp, site)
            n += sum(len(seeds_for(c["name"], range(5))) for c in cases)
            done += sum(len({p.parent.name for p in (b / c["name"]).glob("s*/manifest.json") if re.fullmatch(r"s\d+", p.parent.name)
                             and state(b, c["name"], int(p.parent.name[1:])) == "finished"}) for c in cases) if b else 0
        print(f"{g:18s} {done:4d} finished, {n} planned with 5 seeds")


# ---- self-test ------------------------------------------------------------------------------------------------------
SELF = [("inc8x4m-j0", "pronoia"), ("inc16x4m-j1", "pronoia"), ("inc32x4m-j0", "pronoia"), ("inc32x16m-j2", "pronoia"), ("join4-j0", "pronoia"),
        ("rtt4-j1", "pronoia"), ("burst-j0", "pronoia"), ("inc16x4m-j0", "dcqcn"), ("inc16x4m-j0", "hpcc"), ("join4-j0", "hpcc"),
        ("inc16x4m-j0", "oscar"), ("join4-j0", "oscar")]


def selftest(a):
    ref = HERE / "ref/selftest"
    todo = defaultdict(list)
    for case, algo in SELF:
        todo[SITE[algo]].append(settings(case, algo, "", {}))
    for site, cases in todo.items():
        runner("rc1-selftest", site, cases, [1], a.jobs or default_jobs("small"), False)
    bad = 0
    for case, algo in SELF:
        name = case_name(case, algo, "")
        b = batch("rc1-selftest", SITE[algo])
        if state(b, name, 1) != "finished":
            print(f"FAIL  {name}: the run did not finish"); bad += 1
            continue
        got = sorted((b / name / "s1/raw/fct.txt").read_text().splitlines())
        want = ref / f"{name}.txt"
        if a.save:
            ref.mkdir(parents=True, exist_ok=True); want.write_text("\n".join(got) + "\n")
            continue
        exp = want.read_text().splitlines()
        if got == exp:
            print(f"same  {name}: {len(got)} flows identical")
        else:
            bad += 1
            d = [abs(int(x.split()[6]) / int(y.split()[6]) - 1) for x, y in zip(got, exp)]
            print(f"DIFF  {name}: {sum(x != y for x, y in zip(got, exp))} of {len(exp)} flows differ, FCT by up to {100 * max(d):.3f} %")
    if a.save:
        print("saved", ref)
    elif bad:
        print(f"\n{bad} of {len(SELF)} cases differ from the cloud. Do not start the long runs; send this output back first.")
        sys.exit(1)
    else:
        print("\nAll cases are identical to the cloud results, flow by flow. The long runs can start.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    q = s.add_parser("selftest"); q.add_argument("--jobs", type=int); q.add_argument("--save", action="store_true", help=argparse.SUPPRESS)
    q = s.add_parser("run"); q.add_argument("group", nargs="+", choices=GROUPS)
    q.add_argument("--jobs", type=int); q.add_argument("--seeds", default="1-5"); q.add_argument("--only"); q.add_argument("--dry-run", action="store_true")
    s.add_parser("status")
    t = s.add_parser("table"); t.add_argument("group", nargs="*")
    for x in (q, t):
        x.add_argument("--debug", default=""); x.add_argument("--variant", action="append", default=[])
    a = p.parse_args()
    global DEBUG, VARIANTS, OUT
    DEBUG = getattr(a, "debug", "")
    if DEBUG:
        OUT = ROOT / "results-调试" / DEBUG
        VARIANTS = {n: dict(kv.split("=") for kv in ks.split(",")) for n, _, ks in (v.partition(":") for v in a.variant)}
    elif getattr(a, "variant", None):
        sys.exit("error: --variant only with --debug")
    if not (E2E / "SimAI-exp/tools/run_experiment.py").is_file():
        sys.exit(f"error: {E2E} is not there; run local/setup.sh first")
    if a.cmd == "selftest":
        selftest(a)
    elif a.cmd == "run":
        for g in a.group:
            run(g, a)
    elif a.cmd == "status":
        status()
    else:
        for g in a.group or GROUPS:
            table(g)


if __name__ == "__main__":
    main()
