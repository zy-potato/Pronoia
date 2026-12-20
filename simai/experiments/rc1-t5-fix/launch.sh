#!/usr/bin/env bash
# E2 (rc1-t5-fix) and then E3' (rc1-t5-ablate) on the final control law, detached from the terminal, so the batches
# keep running after the shell, the SSH session or Claude Code ends (HANDOFF: batches over 2 h need setsid nohup).
#
#   simai/experiments/rc1-t5-fix/launch.sh [<SimAI-E2E root>]   checks, dry-runs, starts in the background, returns
#   simai/experiments/rc1-t5-fix/launch.sh --status             progress of the three batches and the end of the log
#   simai/experiments/rc1-t5-fix/launch.sh --stop               stops the chain and the running batch
#
# Three batches, one after the other, every run --jobs 1 (training rule; one 6 GB memory cap for the runner):
#   1. rc1-t5-fix --tag s1-5     30 cases x SEED 1-5 = 150 runs  (TR-mu, mb2rr, TR-M x T-ToR, TR-D x T-ToR)
#   2. rc1-t5-fix --tag ro51-s1   2 cases x SEED 1   =   2 runs  (TR-M x T-RO51: no ECMP, one SEED)
#   3. rc1-t5-ablate              26 cases x SEED 1-5 = 130 runs  (PRONOIA_PRIOR 0: TR-mu, TR-M x T-ToR)
# A batch that ends with a failed run stops the chain (CLAUDE.md rule 4: stop at the first error).
# This script only reads the code checkouts: it does not build, switch branches or commit.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
SELF="$HERE/$(basename "$0")"
EXPECT_SIMAI=8687415b12cfe057351bb4e5f42c3f6b8cbf5eac   # branch pronoia after the T5 code convergence (HANDOFF 2026-12-19)
EXPECT_NS3=668fb9abb6a1969552ab0a8d3b4d8655a5f38060
LATEST="$REPO/runs/e2e3-latest.log"   # symlink to the log of the last launch (runs/**/*.log is not committed)
PIDFILE="$REPO/runs/.e2e3.pid"
running() { [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; }

if [ "${1:-}" = "--status" ]; then
  python3 - "$REPO" <<'PY'
import collections, json, sys
from pathlib import Path
repo = Path(sys.argv[1])
for label, pat in (("E2 s1-5", "*-rc1-t5-fix-s1-5"), ("E2 ro51-s1", "*-rc1-t5-fix-ro51-s1"), ("E3'", "*-rc1-t5-ablate")):
    batches = sorted(repo.glob(f"runs/*/{pat}"))
    if not batches:
        print(f"{label:<11} not started"); continue
    b = batches[-1]
    st = collections.Counter(json.loads(p.read_text()).get("status") for p in b.glob("*/s*/manifest.json"))
    ended = sum(v for k, v in st.items() if k not in ("prepared", "running"))
    print(f"{label:<11} {b.name}: {ended}/{sum(st.values())} ended  (" + ", ".join(f"{k} {v}" for k, v in sorted(st.items())) + ")")
PY
  if running; then echo "== chain running (pid $(cat "$PIDFILE"))"; else echo "== chain not running"; fi
  if [ -e "$LATEST" ]; then echo "== $(readlink -f "$LATEST"):"; tail -n 4 "$LATEST"; fi
  exit 0
fi

if [ "${1:-}" = "--stop" ]; then
  if running; then kill "$(cat "$PIDFILE")"; echo "stopped the chain (pid $(cat "$PIDFILE"))"; fi
  pkill -TERM -f "run_experiment.py rc1-t5-(fix|ablate)" && echo "asked the running batch to stop (its runs end as 'interrupted')" || echo "no batch was running"
  exit 0
fi

FIVE="$(python3 "$HERE/gen_spec.py" --names five)"
ONE="$(python3 "$HERE/gen_spec.py" --names one)"
LABELS=("E2 rc1-t5-fix --tag s1-5 (150 runs)" "E2 rc1-t5-fix --tag ro51-s1 (2 runs)" "E3' rc1-t5-ablate (130 runs)")
STEPS=("rc1-t5-fix --only $FIVE --repeats 5 --tag s1-5"
       "rc1-t5-fix --only $ONE --repeats 1 --tag ro51-s1"
       "rc1-t5-ablate --repeats 5")

if [ "${PRONOIA_E2E3_DETACHED:-}" = 1 ]; then
  # ---- detached part: the three batches in order ----
  echo $$ >"$PIDFILE"
  echo "== $(date '+%F %T') start on $(hostname): E2 then E3', --jobs 1"
  for i in 0 1 2; do
    echo "== $(date '+%F %T') ${LABELS[$i]}"
    if ! "$REPO/deploy/run.sh" "$1" ${STEPS[$i]} --jobs 1; then
      echo "== $(date '+%F %T') STOPPED in ${LABELS[$i]}: a run did not finish (status lines above); later batches not started"
      rm -f "$PIDFILE"; exit 1
    fi
  done
  echo "== $(date '+%F %T') ALL DONE"
  rm -f "$PIDFILE"; exit 0
fi

# ---- checks before anything starts (all read-only) ----
source "$REPO/deploy/lib.sh"
if [ -d "${1:-}" ]; then e2e_root "$1"; else e2e_root ""; fi
running && die "the chain is already running (pid $(cat "$PIDFILE")); see --status"
is_deployed || die "Pronoia is not deployed in $E2E; run deploy/deploy.sh first"
[ "$(git -C "$SIMAI" rev-parse HEAD)" = "$EXPECT_SIMAI" ] \
  || die "SimAI is at $(git -C "$SIMAI" rev-parse --short HEAD), expected ${EXPECT_SIMAI:0:7} (branch pronoia after the code convergence)"
[ "$(git -C "$NS3" rev-parse HEAD)" = "$EXPECT_NS3" ] \
  || die "ns-3 is at $(git -C "$NS3" rev-parse --short HEAD), expected ${EXPECT_NS3:0:7} (branch pronoia after the code convergence)"
pronoia_dirty && die "uncommitted changes to the Pronoia sources in $SIMAI or $NS3"
binary_current || die "the simulator is older than the Pronoia sources; run deploy/deploy.sh"
python3 "$HERE/gen_spec.py" --check >/dev/null || die "rc1-t5-fix/spec.yaml is not the output of its gen_spec.py"
python3 "$REPO/simai/experiments/rc1-t5-ablate/gen_spec.py" --check >/dev/null || die "rc1-t5-ablate/spec.yaml is not the output of its gen_spec.py"
[ -z "$(git -C "$REPO" status --porcelain --untracked-files=no)" ] \
  || echo "warning: the Pronoia repository has uncommitted changes (recorded in pronoia-deploy.json)" >&2
if pgrep -f "run_experiment.py" >/dev/null; then pgrep -af "run_experiment.py" >&2; die "another experiment is running; start after it ends"; fi
free_gb=$(( $(df -Pk "$REPO/runs" | awk 'NR==2 {print $4}') / 1024 / 1024 ))
[ "$free_gb" -ge 20 ] || die "only $free_gb GB free under $REPO/runs; the three batches write about 10 GB"
say "commits: $(commits)"
for i in 0 1 2; do   # the runner's dry run: every input file exists and no batch of today is in the way
  out="$("$REPO/deploy/run.sh" "$E2E" ${STEPS[$i]} --jobs 1 --dry-run 2>&1)" || { echo "$out" >&2; die "dry run failed: ${LABELS[$i]}"; }
  if grep -qE "^(exists|cannot join)" <<<"$out"; then
    grep -E "^(exists|cannot join)" <<<"$out" | head -5 >&2; die "runs of today are in the way: ${LABELS[$i]}"
  fi
  say "dry run ok: ${LABELS[$i]}: $(grep -c '^new ' <<<"$out") new runs"
done
LOG="$REPO/runs/e2e3-$(date +%m%d-%H%M%S).log"
ln -sfn "$(basename "$LOG")" "$LATEST"
PRONOIA_E2E3_DETACHED=1 setsid nohup "$SELF" "$E2E" >"$LOG" 2>&1 </dev/null &
say "started in the background, log $LOG"
say "progress: $SELF --status    follow: tail -f $LATEST    stop: $SELF --stop"
