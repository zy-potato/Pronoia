#!/usr/bin/env python3
"""Batch-by-batch comparison of the SimAI implementation with the reference implementation (src/reference/pronoia.py).

    python3 simai/tests/ref_vs_trace.py <run dir> [<run dir> ...] [--tol 1e-9] [--show 5]

A run with PRONOIA_TRACE 2 writes every ACK as HandleAckPronoia receives it, every flow start (rate, batch reference)
and every post to an existing QP (since T5 with the message's S and prior B, and the rate, batch reference and wave
end after it; raw/pronoia_acks.txt), and one line per closed batch (raw/pronoia_trace.txt). This test
feeds each flow's ACKs, in order, to a fresh reference object started with the same rate and batch reference, and
checks that the reference closes its batches at exactly the same ACKs and computes the same d, r, rho, u and new rate
R (relative tolerance --tol; the simulator keeps R as an integer bit/s, the reference as a float). It checks the
control law and its batch formation, not the frontend's prior (the start rate is taken from the trace); for a message
posted with a prior (T5) it checks the restart rate C S / B and the wave's end against the reference.
Exit status 0 only if every batch of every flow matches.
"""
import argparse, collections, math, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src" / "reference"))
from pronoia import Pronoia  # noqa: E402

COLS = "now node dip sport n n_ecn x1 y1 x2 y2 b0 cap d r rho_raw rho T u inc R_old R p ai win".split()  # win since T5
MTU = 4096  # PRONOIA_WIRE 1: the whole data-packet header (PPP 14, IPv4 20, UDP 8, SeqTs 8 + 2) per 4096 B payload:
            # 52 B with PRONOIA_TX_TS 1 (default since T5), 60 B with the send time in the packet (TX_TS 0, older runs)


def conf(run):
    out = {}
    for line in open(run / "run.conf"):
        x = line.split()
        if x:
            out[x[0]] = x[1:]
    return out


def ecn_at(c, key, C):
    m = c[key]
    vals = dict(zip(m[1::2], m[2::2]))
    return float(vals[str(int(C))])


def rate(s):
    v, unit = float("".join(ch for ch in s if ch.isdigit() or ch == ".")), s.lstrip("0123456789.")
    return v * {"Gb/s": 1e9, "Mb/s": 1e6, "Kb/s": 1e3, "b/s": 1}[unit]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", type=Path, nargs="+")
    ap.add_argument("--tol", type=float, default=1e-9)
    ap.add_argument("--show", type=int, default=5)
    ap.add_argument("--nic-rate", type=float, default=400e9, help="the hosts' NIC rate: SimAI sets K_min/K_max/P_max of "
                    "every QP from the ECN maps at this rate (rate2kmin[nic_rate]), also for NVLink QPs")
    ap.add_argument("--parts", type=int, default=1, help="check the flows in this many passes (memory of large runs)")
    a = ap.parse_args()
    bad_all = 0
    for run, part in [(r, k) for r in a.runs for k in range(a.parts)]:
        mine = lambda key: (key[0] * 7919 + key[1] * 104729 + key[2]) % a.parts == part
        c = conf(run)
        # the values in effect: printed by the simulator since T4 (defaults 29 and 1); older runs: the keys, default 0
        fair, owd = int(c.get("PRONOIA_FAIR", ["0"])[0]), int(c.get("PRONOIA_OWD", ["0"])[0])
        for line in open(run / "raw" / "stdout.log"):
            if line.startswith("Pronoia: PRONOIA_FAIR "):
                fair, owd = int(line.split()[2]), int(line.split()[4])
        wire = int(c.get("PRONOIA_WIRE", ["1"])[0])
        coll = int(c.get("PRONOIA_COLL_PRIOR", ["0"])[0])   # T5: what a collective message's prior does (2: with M)
        assert wire == 1, "the test assumes PRONOIA_WIRE 1"
        # T5 fix plan A: the sender keeps its send times (PRONOIA_TX_TS 1, 52 B of headers); runs from before A carried
        # them in the packet (60 B). The value in effect is printed since A ("... PRONOIA_TX_TS 1")
        tx_ts = 0
        for line in open(run / "raw" / "stdout.log"):
            if line.startswith("Pronoia: PRONOIA_FAIR ") and "PRONOIA_TX_TS" in line:
                tx_ts = int(line.split()[6])
        HDR = 52 if tx_ts else 60
        abl = 0                                          # T5 P1: PRONOIA_ABL, printed since M1
        for line in open(run / "raw" / "stdout.log"):
            if line.startswith("Pronoia: PRONOIA_FAIR ") and "PRONOIA_ABL" in line:
                abl = int(line.split()[12])
        win = int(c.get("PRONOIA_WIN", ["0"])[0])           # T5 fix plan C1: the window, checked per batch
        r_min = rate(c["MIN_RATE"][0])
        net_rtt = None
        for line in open(run / "raw" / "stdout.log"):
            if line.startswith("maxRtt="):
                net_rtt = float(line.split()[0].split("=")[1])
        trace = collections.defaultdict(list)
        with open(run / "raw" / "pronoia_trace.txt") as fh:
            next(fh)
            for line in fh:
                v = line.split()
                key = (int(v[1]), int(v[2]), int(v[3]))
                if not mine(key):
                    continue
                # only what is compared (now, d, r, rho, u, R): a large run has millions of batches
                trace[key].append((float(v[0]), float(v[12]), float(v[13]), float(v[15]),
                                   float(v[17]), float(v[20]), int(v[23]) if len(v) > 23 else 0))
        flows = {}       # key -> (Pronoia, index of the next trace row)
        pending = {}     # key -> time at which SimAI closed a batch that the reference has not closed (yet)
        stats = collections.Counter()
        shown = 0
        worst = collections.defaultdict(float)

        def fail(msg):
            nonlocal shown
            stats["mismatch"] += 1
            if shown < a.show:
                print("   ", msg)
                shown += 1

        with open(run / "raw" / "pronoia_acks.txt") as fh:
            for line in fh:
                v = line.split()
                if v[0] == "#":
                    continue
                key = (int(v[2]), int(v[3]), int(v[4]))
                if not mine(key):
                    continue
                now = int(v[1])
                if v[0] == "S":
                    R0, b0, C, rtt0 = float(v[5]), int(v[6]), float(v[7]), float(v[8])
                    fwd0 = int(v[10]) if len(v) > 10 else None   # forward base delay (PRONOIA_OWD 1, since T4)
                    assert not owd or fwd0, f"{run}: PRONOIA_OWD 1 but the trace has no forward base delay (older build)"
                    if key in flows:
                        stats["restarted"] += 1
                    nic = a.nic_rate
                    p = Pronoia(C, rtt0, ecn_at(c, "KMIN_MAP", nic) * 1000, ecn_at(c, "KMAX_MAP", nic) * 1000,
                                ecn_at(c, "PMAX_MAP", nic), MTU + HDR, r_min=r_min, fair=fair, net_rtt=net_rtt,
                                owd=bool(owd), fwd0=fwd0, hdr=HDR, win=win, abl=abl)
                    p.start(now, MTU)            # sets the state; rate and batch reference from the trace:
                    p.R, p.b0 = R0, b0
                    if len(v) > 9:
                        p.t_dl = int(v[9]) or None   # fair 29: the wave's ideal end
                    flows[key] = [p, flows[key][1] if key in flows else 0]
                    stats["flows"] += 1
                    continue
                if key not in flows:
                    stats["no start"] += 1
                    continue
                p, i = flows[key]
                rows = trace[key]
                if key in pending and pending[key] != now:   # SimAI closed a batch at an earlier time, the reference did not
                    del pending[key]
                    fail(f"{key} t={rows[i][0]:.0f}: SimAI closed a batch, the reference did not")
                    flows[key][1] = i = i + 1
                if v[0] == "P":
                    if len(v) <= 5:                  # before T5: only posts to an idle QP, no prior
                        p.on_post(now, True)
                        continue
                    idle, S, B = v[5] == "1", int(v[6]), int(v[7])
                    out = p.on_post(now, idle, S, B if B else None, pace=coll == 2)
                    R, b0, t_dl = float(v[8]), int(v[9]), int(v[10])
                    if B:
                        stats["posts with a prior"] += 1
                        # the restart rate C S / B and the wave's end are the reference's own; SimAI keeps the rate as
                        # an integer bit/s and the end as integer ns
                        if out is not None and abs(out - R) > 1.0 + 1e-9 * R:
                            fail(f"{key} t={now}: restart rate SimAI {R:.9g} ref {out:.9g}")
                        if abs((p.t_dl or 0) - t_dl) > 1.0:
                            fail(f"{key} t={now}: wave end SimAI {t_dl} ref {p.t_dl}")
                        if out is not None:
                            stats["restarts"] += 1
                            p.R, p.b0 = R, b0       # as at a start: the exact values from the trace
                        p.t_dl = t_dl or None
                    continue
                ts, ecn, acked = int(v[5]), int(v[6]), int(v[7])
                wirebytes = acked + -(-acked // MTU) * HDR
                stats["acks"] += 1
                rx = now - int(v[8])             # rev = now - receiver time (-1 when unknown: then owd must be 0)
                assert not owd or int(v[8]) >= 0
                out = p.on_ack(now, ts, rx, ecn, wirebytes, int(v[9]) if len(v) > 9 else None, rtt=now - ts)
                if out is None:
                    # SimAI closed a batch at this time: the reference must close it at an ACK of the same time
                    # (several ACKs can arrive in the same nanosecond); decided at the next ACK of another time
                    if i < len(rows) and rows[i][0] == now:
                        pending[key] = now
                    continue
                pending.pop(key, None)
                stats["batches"] += 1
                if i >= len(rows) or rows[i][0] != now:
                    fail(f"{key} t={now}: the reference closed a batch, SimAI did not (next SimAI batch at "
                         f"{rows[i][0] if i < len(rows) else 'none'})")
                    continue
                row, got = rows[i], p.decided
                flows[key][1] = i + 1
                ok = True
                row = dict(zip(("now", "d", "r", "rho", "u", "R", "win"), row))
                if got.get("win") is not None:            # integer bytes on both sides, from R as a double (truncation)
                    stats["windows"] += 1
                    if abs(row["win"] - got["win"]) > 1:
                        ok = False
                for name in ("d", "r", "rho", "u", "R"):
                    x, y = row[name], got[name]
                    err = abs(x - y) / max(abs(x), abs(y), 1e-300) if name != "d" else abs(x - y) / max(abs(x), 1.0)
                    worst[name] = max(worst[name], err)
                    # the trace prints %.1f / %.6g / %.6f: compare at the printed precision
                    prec = {"d": 0.05 / max(abs(x), 1.0) + a.tol, "r": 5e-6, "rho": 5e-6 / max(abs(x), 1e-9) + a.tol,
                            "u": 5e-6 / max(abs(x), 1e-9) + a.tol, "R": 5e-6}[name]
                    if err > prec:
                        ok = False
                if not ok:
                    fail(f"{key} t={now}: " + ", ".join(f"{n} SimAI {row[n]:.9g} ref {got[n]:.9g}" for n in ("d", "r", "rho", "u", "R"))
                         + (f", win SimAI {row['win']} ref {got['win']}" if got.get("win") is not None else ""))
                else:
                    stats["matched"] += 1
        for key in pending:
            fail(f"{key}: SimAI closed a batch at the flow's last ACK time, the reference did not")
        left = sum(len(trace[k]) - flows[k][1] for k in flows if k in trace) - len(pending)
        stats["SimAI batches not reached"] = left
        good = stats["mismatch"] == 0 and left == 0 and stats["batches"] > 0
        bad_all += not good
        print(f"{'PASS' if good else 'FAIL'} {run}{f' part {part + 1}/{a.parts}' if a.parts > 1 else ''}  fair {fair}  owd {owd}  " + "  ".join(f"{k} {v}" for k, v in stats.items())
              + "  worst rel. diff " + " ".join(f"{k} {v:.1e}" for k, v in worst.items()))
    sys.exit(1 if bad_all else 0)


if __name__ == "__main__":
    main()
