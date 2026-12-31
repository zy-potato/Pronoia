#!/usr/bin/env python3
"""Staggering sync groups that share a link (branch group-stagger): micro-benchmark on packets.

    python3 local/stagger.py run   [--cases a,b] [--var a,b] [--seeds 1-3] [--jobs N]
    python3 local/stagger.py table [...]

Two leaf switches joined by one 400 Gb/s uplink (through a spine, base RTT 8.324 us as in T-ToR across racks). Every sync group has
one server on each side, 8 NICs each; in a round every NIC sends SIZE to its partner on the other side, both directions. The group waits
for all of its flows (barrier), computes Z, then the next round. Z is given in units of W, the time one group needs alone.
"""
import argparse, csv, json, re, statistics as st, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench as b

GEN = b.RUNS / "stagger-inputs"
SIZE = int(14.27 * 2**20)                      # dispatch of weak 128, DeepSeek-V3
PAY, HDR = 4096, 52
def wire(size): return size + ((size - 1) // PAY + 1) * HDR
W = 8 * wire(SIZE) * 8 / 400e9                 # s

# case: groups, Z / W, rounds, own uplink for every group, compute hidden (overlap), offset of group g in W, start jitter (us)
CASE = {
    "m1": dict(z=1.0), "m2": dict(z=2.0), "m3": dict(z=0.5), "m4": dict(z=3.0, g=4),
    "c1": dict(z=1.0, own=1), "c2": dict(z=1.5, overlap=1), "c2b": dict(z=1.0, overlap=1), "c3": dict(z=0.0), "c4": dict(z=1.0, off=1.0),
    "m1j": dict(z=1.0, jit=50), "c5": dict(z=2.0, g=4, overlap=1), "c5b": dict(z=3.0, g=4, overlap=1),
}
FCFS = dict(PRIOR_POLICY=12)
OURS = dict(GROUP_WEIGHT=1)
VAR = {                                        # Tally with ...
    "tally": {}, "start": dict(PRIOR_MODE=1, **FCFS), "start5": dict(PRIOR_MODE=5, **FCFS), "change": dict(PRIOR_MODE=4, **FCFS), "ideal": dict(PRIOR_MODE=3, **FCFS),
    "ours": OURS, "id": dict(GROUP_WEIGHT=2, GROUP_BASE=1, GROUP_ROT=0), "prog": dict(GROUP_WEIGHT=3, GROUP_BASE=0.25),
    "queue": dict(PRIORITY_SCHED=1),           # Tally unchanged, group g in switch priority 1 + g
    # what the library can give, late or wrong
    "hash4": dict(GROUP_HASH=4, **OURS), "hash8": dict(GROUP_HASH=8, **OURS),
    "late1": dict(GROUP_LATE=1, **OURS), "late4": dict(GROUP_LATE=4, **OURS),
    "delay100us": dict(GROUP_DELAY_NS=100000, **OURS), "delay1ms": dict(GROUP_DELAY_NS=1000000, **OURS), "delay10ms": dict(GROUP_DELAY_NS=10000000, **OURS),
    "err5": dict(GROUP_ERR=0.05, **OURS), "err20": dict(GROUP_ERR=0.2, **OURS), "err100": dict(GROUP_ERR=1, **OURS),
    "size2": dict(GROUP_SIZE_F=2, **OURS), "sizehalf": dict(GROUP_SIZE_F=0.5, **OURS), "size0": dict(GROUP_SIZE_F=0, **OURS),
    # the design: a place in line by (operation, group), one notice per finished operation (GROUP_WEIGHT 4)
    "line": dict(GROUP_WEIGHT=4), "line-norestart": dict(GROUP_WEIGHT=4, GROUP_RESTART=0),
    **{f"line-{n}": dict(GROUP_WEIGHT=4, GROUP_DELAY_NS=int(d * 1000)) for n, d in (("10us", 10), ("100us", 100), ("1ms", 1000), ("3ms", 3000), ("10ms", 10000))},
    "line-real": dict(GROUP_WEIGHT=4, GROUP_DELAY_NS=50000, GROUP_JITTER_NS=50000),      # 50-100 us, different at every server
    "line-jit1ms": dict(GROUP_WEIGHT=4, GROUP_DELAY_NS=50000, GROUP_JITTER_NS=1000000),
    "line-loss10": dict(GROUP_WEIGHT=4, GROUP_DELAY_NS=50000, GROUP_LOSS=0.1), "line-loss100": dict(GROUP_WEIGHT=4, GROUP_LOSS=1),
    "line-err5": dict(GROUP_WEIGHT=4, GROUP_DELAY_NS=50000, GROUP_ERR=0.05), "line-err20": dict(GROUP_WEIGHT=4, GROUP_DELAY_NS=50000, GROUP_ERR=0.2),
    "line-shift1": dict(GROUP_WEIGHT=4, GROUP_DELAY_NS=50000, GROUP_SHIFT=1),
    # the same order without touching the congestion control: post late (5, 6) or a switch priority per operation (7)
    "wait": dict(GROUP_WEIGHT=5, GROUP_DELAY_NS=50000, GROUP_JITTER_NS=50000), "wait0": dict(GROUP_WEIGHT=5),
    "waitbegun": dict(GROUP_WEIGHT=6, GROUP_DELAY_NS=50000), "class7": dict(GROUP_WEIGHT=7, PRIORITY_SCHED=1),
    # collectives that are no All-to-All go in the last class. class7 leaves them in class 3, so with more than two groups they overtake groups 3 and 4
    "class7last": dict(GROUP_WEIGHT=7, PRIORITY_SCHED=1, COLL_PG=7),
    "wait-1ms": dict(GROUP_WEIGHT=5, GROUP_DELAY_NS=1000000),
    "dcqcn": "dcqcn", "hpcc": "hpcc", "oscar": "oscar",
}
MAIN = ["tally", "start", "change", "ideal", "line", "line-real", "ours", "id", "prog", "queue", "dcqcn", "hpcc", "oscar"]
ROUNDS = 8


def topology(groups, own):
    servers, gpus, pods = 2 * groups, 16 * groups, groups if own else 1
    n0 = gpus + servers                        # switches: leaf left, spine, leaf right of every pod
    lines = [f"{gpus + servers + 3 * pods} 8 {servers} {3 * pods} {gpus * 2 + 2 * pods} H100", " ".join(str(gpus + i) for i in range(servers + 3 * pods))]
    lines += [f"{i} {gpus + i // 8} 2880Gbps 0.000025ms 0" for i in range(gpus)]
    for i in range(gpus):
        s = i // 8                             # servers 2g (left) and 2g + 1 (right)
        lines.append(f"{i} {n0 + 3 * (s // 2 if own else 0) + 2 * (s % 2)} 400Gbps 0.001ms 0")
    for p in range(pods):
        lines += [f"{n0 + 3 * p} {n0 + 3 * p + 1} 400Gbps 0.001ms 0", f"{n0 + 3 * p + 1} {n0 + 3 * p + 2} 400Gbps 0.001ms 0"]
    return "\n".join(lines) + "\n"


def flows(c, prio, seed):
    """the DAG and the group file"""
    import random
    rng = random.Random(seed)
    out, grp, last = [], [], {}
    z = round(c["z"] * W * 1e9)
    def add(src, dst, pg, size, start, deps, delay):
        out.append(f"{len(out)} {src} {dst} {pg} 100 {size} {start:.9f} {len(deps)}{''.join(f' {d}' for d in deps)} {delay}")
        return len(out) - 1
    for r in range(ROUNDS):
        for g in range(c["g"]):
            off = 10e-6 + c.get("off", 0) * g * W
            root = 16 * g
            if c.get("overlap"):               # computation and transfer begin together; the next round waits for both
                ready = [last[g]] if r else []
                comp = add(root, root, 3, 0, 0 if r else off + z / 1e9, ready, z if r else 0)
            else:
                ready = [add(root, root, 3, 0, 0 if r else off + z / 1e9, [last[g]] if r else [], z if r else 0)]
                comp = None
            ids = []
            for i in range(8):
                for s, d in ((root + i, root + 8 + i), (root + 8 + i, root + i)):
                    j = round(rng.random() * c.get("jit", 0.1) * 1000)
                    ids.append(add(s, d, 1 + g if prio else 3, SIZE, 0 if ready else off + j / 1e9, ready, j if ready else 0))
                    grp.append(f"{ids[-1]} {g} {r}")
            last[g] = add(root, root, 3, 0, 0, ids + ([comp] if comp is not None else []), 0)
    return f"DAG {len(out)}\n" + "\n".join(out) + "\n", "\n".join(grp) + "\n"


def write(p, text):
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.is_file() or p.read_text() != text:
        p.write_text(text)
    return str(p)


def spec(case, var, seed):
    c = {"g": 2, **CASE[case]}
    v = VAR[var]
    algo, keys = (v, {}) if isinstance(v, str) else ("pronoia", v)
    dag, grp = flows(c, var == "queue", seed)
    d = GEN / f"{case}-{'q-' if var == 'queue' else ''}s{seed}"
    gpus = 16 * c["g"]
    idle = f"HYBRID_TRANSFORMER_FWD_IN_BCKWD model_parallel_NPU_group: 8 ep: 1 pp: 1 vpp: 8 ga: 1 all_gpus: {gpus} checkpoints: 0 checkpoint_initiates: 0\n1\nidle     -1 1  NONE   0      1       NONE 0        1      NONE   0      1 \n"
    conf = {"MON_START": 0, "MON_END": 200000, "QLEN_MON_INTERVAL": 1, "BW_MON_INTERVAL": 100, "QP_MON_INTERVAL": 1000, **keys}
    if any(k.startswith(("GROUP", "PRIOR_")) for k in keys):
        conf.update(GROUP_FILE=write(d / "groups.txt", grp), GROUP_SEED=seed)
    return dict(name=f"{case}-{var}-j{seed}", conf_files=[b.CONF[algo]], topology=write(GEN / f"topo-g{c['g']}{'-own' if c.get('own') else ''}", topology(c["g"], c.get("own"))),
                workload=write(GEN / f"idle-{gpus}", idle), flow_file=write(d / "flows.txt", dag), timeout_s=3600, conf=conf)


def site(var):
    return "oscar" if var == "oscar" else "stagger3" if var.startswith("line") else "stagger5" if var.startswith("class7") else "stagger4" if var.startswith("wait") else "stagger6" if var == "start5" else SITE


def measure(a):
    case, var, seed = a
    bt = b.batch("rc1-stagger", site(var))
    r = bt and bt / f"{case}-{var}-j{seed}" / "s1"
    if not r or b.state(bt, f"{case}-{var}-j{seed}", 1) != "finished":
        return a, None
    cache = r / "stagger.json"
    if cache.is_file():
        return a, json.loads(cache.read_text())
    c = {"g": 2, **CASE[case]}
    f = [l.split() for l in open(r / "raw/fct.txt")]
    by = {}
    for x in f:
        g = (int(x[0], 16) >> 8 & 0xffff) // 16
        by.setdefault(g, []).append((int(x[5]), int(x[5]) + int(x[6])))
    m = dict(end_ms=max(e for v in by.values() for _, e in v) / 1e6, transfer_ms={}, ends_ms={})
    for g, v in sorted((str(k), v) for k, v in by.items()):            # rounds of a group do not overlap: 16 flows each
        v.sort()
        rs = [v[i:i + 16] for i in range(0, len(v), 16)]
        m["transfer_ms"][g] = [round((max(e for _, e in x) - min(s for s, _ in x)) / 1e6, 4) for x in rs]
        m["ends_ms"][g] = [round(max(e for _, e in x) / 1e6, 4) for x in rs]
    nodes = 18 * c["g"]                        # switch ids begin here
    q, tot, last_t = {}, {}, None
    peak = peak_total = 0
    qsum, end = 0, m["end_ms"] * 1e6
    with open(r / "raw/monitor/qlen.csv") as h:
        for x in csv.DictReader(h):
            t, n, by_ = int(x["time_ns"]), int(x["node"]), int(x["port_bytes"])
            k = (t, n)
            if x["queue"] is not None and (t, n, x["port"]) not in q:
                q[t, n, x["port"]] = by_
                tot[k] = tot.get(k, 0) + by_
    # the uplink of the left leaf: the port with the largest mean
    s = {}
    for (t, n, p), v in q.items():
        s.setdefault((n, p), []).append(v)
    ticks = end / 1000
    m.update(queue_mean_KB=max((sum(v) / ticks for v in s.values()), default=0) / 1e3, queue_peak_KB=max((max(v) for v in s.values()), default=0) / 1e3,
             buffer_peak_KB=max(tot.values(), default=0) / 1e3)
    m["pfc"] = sum(1 for l in open(r / "raw/monitor/pfc.csv") if l.rstrip().endswith(",1"))
    cache.write_text(json.dumps(m))
    return a, m


def table(cases, vs, seeds):
    with ProcessPoolExecutor(4) as p:
        data = {k: m for k, m in p.map(measure, [(c, v, s) for c in cases for v in vs for s in seeds]) if m}
    print("| case | variant | runs | total ms (all runs) | against Tally | mean transfer of a round, by group (ms) | queue mean / peak KB | switch buffer peak KB | PFC |\n|---|---|---|---|---|---|---|---|---|")
    for c in cases:
        for v in vs:
            ms = [(s, data[c, v, s]) for s in seeds if (c, v, s) in data]
            if not ms:
                continue
            d = [100 * (m["end_ms"] / data[c, "tally", s]["end_ms"] - 1) for s, m in ms if (c, "tally", s) in data]
            tr = [st.fmean(x for _, m in ms for x in m["transfer_ms"][g]) for g in ms[0][1]["transfer_ms"]]
            print(f"| {c} | {v} | {len(ms)} | {', '.join('%.2f' % m['end_ms'] for _, m in ms)} | {'%+.1f%%' % st.fmean(d) if d else '–'} | "
                  f"{', '.join('%.2f' % x for x in tr)} | {st.fmean(m['queue_mean_KB'] for _, m in ms):.0f} / {max(m['queue_peak_KB'] for _, m in ms):.0f} | "
                  f"{max(m['buffer_peak_KB'] for _, m in ms):.0f} | {sum(m['pfc'] for _, m in ms)} |")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("run", "table"))
    ap.add_argument("--cases", default=",".join(CASE))
    ap.add_argument("--var", default=",".join(MAIN))
    ap.add_argument("--seeds", default="1-3")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--site", default="stagger")
    a = ap.parse_args()
    SITE, vs, cases, seeds = a.site, a.var.split(","), a.cases.split(","), b.seeds_of(a.seeds)
    if a.what == "table":
        table(cases, vs, seeds)
    else:
        for s in dict.fromkeys(site(v) for v in vs):
            b.runner("rc1-stagger", s, [spec(c, v, k) for c in cases for v in vs if site(v) == s for k in seeds], [1], a.jobs, False)
