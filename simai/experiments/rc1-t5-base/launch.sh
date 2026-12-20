#!/usr/bin/env bash
# rc1-t5-base: the baseline reruns for E2 (README), detached; starts after the E2/E3' chain of rc1-t5-fix/launch.sh ends.
#   simai/experiments/rc1-t5-base/launch.sh [<SimAI-E2E root>]   dry-runs, then waits for E2/E3' and runs four batches
#   simai/experiments/rc1-t5-base/launch.sh --status | --stop
# Batches, one after the other, --jobs 1: 1. --tag paper (30 runs)  2. --tag ro51-s1 (6, SEED 1)  3. --tag infer (30)
# 4. --tag e05 (30). A batch with a run that did not finish stops the chain (CLAUDE.md rule 4).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
SELF="$HERE/$(basename "$0")"
PIDFILE="$REPO/runs/.base.pid"
WAITFOR="$REPO/runs/.e2e3.pid"
LATEST="$REPO/runs/base-latest.log"
running() { [ -f "$1" ] && kill -0 "$(cat "$1")" 2>/dev/null; }
LABELS=("paper (30 runs)" "ro51-s1 (6 runs)" "infer (30 runs)" "e05 (30 runs)")
STEPS=("--only $(python3 "$HERE/gen_spec.py" --names paper) --repeats 5 --tag paper"
       "--only $(python3 "$HERE/gen_spec.py" --names ro51) --repeats 1 --tag ro51-s1"
       "--only $(python3 "$HERE/gen_spec.py" --names infer) --repeats 5 --tag infer"
       "--only $(python3 "$HERE/gen_spec.py" --names e05) --repeats 5 --tag e05")

if [ "${1:-}" = "--status" ]; then
  for t in paper ro51-s1 infer e05; do
    b="$(ls -d "$REPO"/runs/*/*-rc1-t5-base-$t 2>/dev/null | tail -1 || true)"
    if [ -z "$b" ]; then echo "$t: not started"; continue; fi
    echo "$t: $(basename "$b"): $(grep -l '"status": "finished"' "$b"/*/s*/manifest.json 2>/dev/null | wc -l) finished of $(ls "$b"/*/s*/manifest.json | wc -l)"
  done
  running "$PIDFILE" && echo "== chain running (pid $(cat "$PIDFILE"))" || echo "== chain not running"
  [ -e "$LATEST" ] && tail -n 3 "$LATEST"; exit 0
fi
if [ "${1:-}" = "--stop" ]; then
  running "$PIDFILE" && kill "$(cat "$PIDFILE")" && echo "stopped the chain"
  pkill -TERM -f "run_experiment.py rc1-t5-base" && echo "asked the running batch to stop" || echo "no batch was running"; exit 0
fi

if [ "${RC1_BASE_DETACHED:-}" = 1 ]; then
  echo $$ >"$PIDFILE"
  while running "$WAITFOR"; do sleep 60; done
  echo "== $(date '+%F %T') E2/E3' chain ended; start rc1-t5-base on $(hostname), --jobs 1"
  for i in 0 1 2 3; do
    echo "== $(date '+%F %T') rc1-t5-base ${LABELS[$i]}"
    if ! "$REPO/deploy/run.sh" "$1" rc1-t5-base ${STEPS[$i]} --jobs 1; then
      echo "== $(date '+%F %T') STOPPED in ${LABELS[$i]}: a run did not finish; later batches not started"; rm -f "$PIDFILE"; exit 1
    fi
  done
  echo "== $(date '+%F %T') ALL DONE"; rm -f "$PIDFILE"; exit 0
fi

source "$REPO/deploy/lib.sh"
if [ -d "${1:-}" ]; then e2e_root "$1"; else e2e_root ""; fi
running "$PIDFILE" && die "already running (pid $(cat "$PIDFILE"))"
python3 "$HERE/gen_spec.py" --check >/dev/null || die "spec.yaml is not the output of gen_spec.py"
for i in 0 1 2 3; do
  out="$("$REPO/deploy/run.sh" "$E2E" rc1-t5-base ${STEPS[$i]} --jobs 1 --dry-run 2>&1)" || { echo "$out" >&2; die "dry run failed: ${LABELS[$i]}"; }
  grep -qE "^(exists|cannot join)" <<<"$out" && die "runs of today are in the way: ${LABELS[$i]}"
  say "dry run ok: ${LABELS[$i]}: $(grep -c '^new ' <<<"$out") new runs"
done
LOG="$REPO/runs/base-$(date +%m%d-%H%M%S).log"
ln -sfn "$(basename "$LOG")" "$LATEST"
RC1_BASE_DETACHED=1 setsid nohup "$SELF" "$E2E" >"$LOG" 2>&1 </dev/null &
say "started in the background (waits for the E2/E3' chain), log $LOG"
