#!/usr/bin/env python3
"""Regenerate src/simai/pronoia_core.cc from the patched sources of a deployed checkout (CLAUDE.md rule 8).

    python3 src/simai/make_core.py [<SimAI-E2E root>]      (default: ../network-sim beside this repository)

Each section is cut from the patched file between two markers (first line containing `start`, through the first
following line containing `end`) and printed with its file and line numbers.
"""
import subprocess, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
E2E = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO.parent / "network-sim"
SIMAI = E2E / "SimAI"
NS3 = SIMAI / "ns-3-alibabacloud"
MODEL = "ns-3-alibabacloud/simulation/src/point-to-point/model/"
FRONT = "astra-sim-alibabacloud/astra-sim/network_frontend/ns3/"

# (title, file relative to SimAI/, start marker, end marker, occurrence of start[, lines kept after the end marker])
SECTIONS = [
    ("1. Per-QP state", MODEL + "rdma-queue-pair.h", "struct {  // Pronoia (CC_MODE 12)", "} pn;", 1),
    ("2. Prior table and Pronoia members (declarations)", MODEL + "rdma-hw.h", "// prior: (sip, dip, sport) -> B",
     "double PronoiaEcnCap(", 1),
    ("3. Start: rate from the prior, initial state (RdmaHw::AddQueuePair)", MODEL + "rdma-hw.cc",
     "}else if (m_cc_mode == 12){", "qp->pn.r_bar = qp->pn.rho_bar = 0;", 1),
    ("4. Persistent QP: a message posted to a QP that had sent everything (RdmaHw::PostMessage)", MODEL + "rdma-hw.cc",
     "if (m_cc_mode == 12 && qp->snd_nxt >= qp->m_size)", "qp->pn.t_post = Simulator::Now()", 1),
    ("5. ACK dispatch (RdmaHw::ReceiveAck)", MODEL + "rdma-hw.cc", "}else if (m_cc_mode == 12){", "HandleAckPronoia(qp, p, ch);", 2),
    ("6. The control law (RdmaHw::PronoiaEcnCap, RdmaHw::HandleAckPronoia)", MODEL + "rdma-hw.cc",
     " * Pronoia (CC_MODE 12). Notation", "	s.wire = 0;", 1),
    ("7. Frontend: echo send timestamps in ACKs (as TIMELY)", FRONT + "common.h", "if (cc_mode == 7 || cc_mode == 12)",
     "if (cc_mode == 7 || cc_mode == 12)", 1),
    ("8. Frontend: ECN configuration of the receiver's switch port and the PRONOIA_* keys -> RdmaHw", FRONT + "common.h",
     "if (cc_mode == 12) {  // Pronoia: ECN config", "rdmaHw->SetAttribute(\"PronoiaWire\"", 1, 1),
    ("8b. Frontend: the PRONOIA_* keys (stage 3-4: fair-convergence candidates, input fixes, trace; 0 = as first deployed)",
     FRONT + "common.h", "if (pronoia_wire > 1 ||", "std::cout << \"Pronoia fair-convergence candidate", 1),
    ("9. Frontend: the prior B of each injected flow", FRONT + "entry.h", "// Pronoia prior for injected flows",
     "k.second == INT64_MIN ? f.size : wave[k];", 1),
]


def cut(path, start, end, occ, extra=0):
    lines = (SIMAI / path).read_text().splitlines()
    hits = [i for i, l in enumerate(lines) if start in l]
    if len(hits) < occ:
        sys.exit(f"{path}: marker not found: {start}")
    i = hits[occ - 1]
    if path.endswith("rdma-hw.cc") and start.startswith(" * Pronoia"):
        i -= 1                                     # include the opening /*** line of the comment block
    j = next(k for k in range(i, len(lines)) if end in lines[k]) + extra
    return i + 1, j + 1, lines[i:j + 1]


def main():
    ns3 = subprocess.run(["git", "-C", str(NS3), "rev-parse", "--short=7", "HEAD"], capture_output=True, text=True).stdout.strip()
    sim = subprocess.run(["git", "-C", str(SIMAI), "rev-parse", "--short=7", "HEAD"], capture_output=True, text=True).stdout.strip()
    out = ["// Pronoia in SimAI: every line the patches add that belongs to the algorithm, gathered here for reading.",
           "// Generated from the patched sources by src/simai/make_core.py; the authoritative, deployable form is",
           f"// src/simai/patches/*.patch (ns-3-alibabacloud-e2e {ns3}, SimAI-Sender {sim}). This file is not compiled.",
           "// Same structure in Python: src/reference/pronoia.py", ""]
    for title, path, *where in SECTIONS:
        a, b, body = cut(path, *where)
        out += [f"// ==== {title}", f"// {path}, lines {a}-{b} after the patch"] + body + [""]
    (REPO / "src/simai/pronoia_core.cc").write_text("\n".join(out).rstrip("\n") + "\n")
    print("wrote src/simai/pronoia_core.cc")


if __name__ == "__main__":
    main()
