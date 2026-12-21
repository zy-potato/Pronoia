#!/usr/bin/env python3
"""Writes spec.yaml of rc1-t5-ablate2: the closed loop alone (PRONOIA_PRIOR 0, as rc1-t5-ablate) on the E2 scenarios
that rc1-t5-ablate did not cover, so that the figure set "closed loop only vs DCQCN, HPCC, OSCAR, Swift" has every
scenario (user 2026-12-21: fill all, TR-D with all 5 SEEDs). Same inputs, monitors and SEEDs as rc1-t5-fix (E2).

  trd-tor-pronoia_cp2_pr0[-e05]    TR-D x T-ToR, both ECN, SEED 1-5       (10 runs; rings only, B = S: expected identical to E2)
  trm-ro51-pronoia_cp2_pr0[-e05]   TR-M x T-RO51, both ECN, SEED 1        (2 runs; no ECMP)
  mb2rr-ro51-pronoia_pr0[-e05]     IN-128 mb2-rr x T-RO51, both ECN, SEED 1-5 (10 runs)

    python3 simai/experiments/rc1-t5-ablate2/gen_spec.py [--names five|one] [--check]
"""
import importlib.util, sys
from pathlib import Path
here = Path(__file__).parent
_s = importlib.util.spec_from_file_location("fix", here.parent / "rc1-t5-fix" / "gen_spec.py")
fix = importlib.util.module_from_spec(_s)
_s.loader.exec_module(fix)
cs = fix.cases(prior=0, groups=("trd-tor", "trm-ro51", "infer"))
if "--names" in sys.argv:
    one = sys.argv[sys.argv.index("--names") + 1] == "one"
    print(",".join(c["name"] for c in cs if c["name"].startswith("trm-ro51-") == one))
    raise SystemExit(0)
fix.write("rc1-t5-ablate2", cs, check="--check" in sys.argv)
print(len(cs), "cases")
