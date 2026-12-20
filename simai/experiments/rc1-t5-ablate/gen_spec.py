#!/usr/bin/env python3
"""Writes spec.yaml of rc1-t5-ablate: E3' (prior ablation) of reports/2026-12-19-t5-prune-plan.md section 4, the
design of E3 in reports/2026-12-18-t5-fix-plan.md section 6 (plan D): module one switched off (PRONOIA_PRIOR 0:
R0 = C, no pace cap; PRONOIA_COLL_PRIOR then counts as 0) on the final control law (SimAI-Sender 8687415, ns-3 668fb9a).

  TR-mu  inc<N>x<S>m-<topo>-pronoia_pr0[-e05]   the 12 cases of p0-s5-incast, both ECN, SEED 1-5   (120 runs)
  train  trm-tor-pronoia_cp2_pr0[-e05]          TR-M x T-ToR, both ECN, SEED 1-5                   (10 runs)

The "with prior" group is rc1-t5-fix (E2): same cases with the prior on, same inputs, monitors and SEEDs; the only
difference in run.conf is PRONOIA_PRIOR 0 (PRONOIA_COLL_PRIOR 2 is kept so that nothing else differs).

    python3 simai/experiments/rc1-t5-ablate/gen_spec.py [--check]
"""
import importlib.util, sys
from pathlib import Path
here = Path(__file__).parent
_s = importlib.util.spec_from_file_location("fix", here.parent / "rc1-t5-fix" / "gen_spec.py")
fix = importlib.util.module_from_spec(_s)
_s.loader.exec_module(fix)
cs = fix.cases(prior=0, groups=("incast", "trm-tor"))
fix.write("rc1-t5-ablate", cs, check="--check" in sys.argv)
print(len(cs), "cases x 5 SEEDs =", len(cs) * 5, "runs")
