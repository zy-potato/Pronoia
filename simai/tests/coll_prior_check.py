#!/usr/bin/env python3
"""T5: check the prior B that collective messages carry against the definition, computed here from SimCCL's flow dump.

    python3 simai/tests/coll_prior_check.py <run dir> [<run dir> ...]

A run with PRONOIA_TRACE 2 and PRONOIA_COLL_PRIOR 1 or 2 writes every message posted on a collective QP with its size S
and prior B (raw/pronoia_acks.txt: S lines for the message that creates a QP, P lines for later ones). SimCCL dumps
every flow of every collective it generates (raw/ncclFlowModel_detailed_flows.csv: src, dest, flow_size, channel,
chunk, parent flows). Independently of the C++ code (astra-sim Sys::pronoia_prior) this script computes, per flow,
B = the sum of the sizes of the flows of the same collective and step (chunk, depth of the parent chain in its
channel) that enter the same receiver NIC from other servers; 0 for a flow within one server. It then checks, per
(sender, receiver) pair, that the set of (S, B) posted in the run equals the set of (flow size, B) of the dump, and
prints per collective type the size, B and B / S.
Exit status 0 only if every pair matches.
"""
import collections, csv, json, sys
from pathlib import Path


def node(ip):                  # SimAI host address 11.x.y.1 -> node id
    ip -= 0x0b000001
    return (ip >> 16) * 256 + ((ip >> 8) & 0xFF)


def expected(csv_path, gpn):
    flows = collections.defaultdict(dict)   # collective -> (channel, flow id) -> row
    for r in csv.DictReader(open(csv_path)):
        flows[r["collective"]][(int(r["channel_id"]), int(r["flow_id"]))] = r
    want = collections.defaultdict(set)    # (src, dst) -> {(S, B)}
    summary = collections.defaultdict(collections.Counter)
    for name, fl in flows.items():
        depth = {}

        def dep(k):
            if k not in depth:
                ps = [int(x) for x in fl[k]["parent_flow_ids"].split(";") if x]
                depth[k] = max([1 + dep((k[0], p)) for p in ps if (k[0], p) in fl], default=0)
            return depth[k]

        cross = lambda r: int(r["src"]) // gpn != int(r["dest"]) // gpn
        wave = collections.Counter()
        for k, r in fl.items():
            if cross(r):
                wave[(int(r["dest"]), int(r["chunk_id"]), dep(k))] += int(r["flow_size"])
        for k, r in fl.items():
            S = int(r["flow_size"])
            B = wave[(int(r["dest"]), int(r["chunk_id"]), dep(k))] if cross(r) else 0
            want[(int(r["src"]), int(r["dest"]))].add((S, B))
            kind = (name.split("_")[0] if not name.startswith("DP_EP") else "DP_EP", r["op"], r["data_size"])
            summary[kind][(S, B, round(B / S, 3) if B else 0)] += 1
    return want, summary


def main():
    bad = 0
    for run in map(Path, sys.argv[1:]):
        cmd = json.load(open(run / "manifest.json"))["command"]
        gpn = int(open(cmd[cmd.index("-n") + 1]).readline().split()[1])   # topology header: nodes, GPUs per server, ...
        want, summary = expected(run / "raw" / "ncclFlowModel_detailed_flows.csv", gpn)
        got = collections.defaultdict(set)
        posts = collections.Counter()
        for line in open(run / "raw" / "pronoia_acks.txt"):
            v = line.split()
            if v[0] == "S" and len(v) > 12:
                key, S, B = (int(v[2]), node(int(v[3]))), int(v[11]), int(v[12])
            elif v[0] == "P" and len(v) > 7:
                key, S, B = (int(v[2]), node(int(v[3]))), int(v[6]), int(v[7])
            else:
                continue
            got[key].add((S, B))
            posts["with a prior" if B else "without"] += 1
        miss = [(k, sorted(want[k] ^ got[k])[:4]) for k in sorted(set(want) | set(got)) if want[k] != got[k]]
        print(f"{'PASS' if not miss else 'FAIL'} {run}: {len(want)} pairs in the dump, {len(got)} in the run, "
              f"messages posted {dict(posts)}, pairs that differ {len(miss)}")
        for k, d in miss[:5]:
            print("    pair", k, "differs in", d)
        bad += bool(miss)
        print("    collective type (group, op, data size): flows by (S, B, B/S)")
        for kind in sorted(summary):
            print("     ", kind, dict(sorted(summary[kind].items())))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
