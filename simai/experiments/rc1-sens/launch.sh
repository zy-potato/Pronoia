#!/usr/bin/env bash
# rc1-sens, detached:  simai/experiments/rc1-sens/launch.sh <SimAI-E2E root built from pronoia (dc6a382 / 9457538)> <pid file to wait for before the training runs>
# small (270 runs, --jobs 1) at once; train (9 runs, SEED 1, --jobs 1) after the pid file's process ends. Pid runs/.sens.pid.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; REPO="$(cd "$HERE/../../.." && pwd)"; SELF="$HERE/$(basename "$0")"
PIDFILE="$REPO/runs/.sens.pid"
running() { [ -f "$1" ] && kill -0 "$(cat "$1")" 2>/dev/null; }
if [ "${RC1_SENS_DETACHED:-}" = 1 ]; then
  echo $$ >"$PIDFILE"
  step() { echo "== $(date "+%F %T") rc1-sens $2"; "$REPO/deploy/run.sh" "$1" rc1-sens --only "$(python3 "$HERE/gen_spec.py" --names "$2")" --repeats "$3" --tag "$4" --jobs 1 \
      || { echo "== STOPPED in $2"; rm -f "$PIDFILE"; exit 1; }; }
  step "$E" small 5 small
  while running "$W"; do sleep 60; done
  step "$E" train 1 train-s1
  echo "== $(date '+%F %T') ALL DONE"; rm -f "$PIDFILE"; exit 0
fi
LOG="$REPO/runs/sens-$(date +%m%d-%H%M%S).log"
E="$1" W="$2" RC1_SENS_DETACHED=1 setsid nohup "$SELF" >"$LOG" 2>&1 </dev/null &
echo "== started in the background, log $LOG"
