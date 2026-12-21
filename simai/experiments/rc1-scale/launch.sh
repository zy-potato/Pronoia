#!/usr/bin/env bash
# rc1-scale, detached:  simai/experiments/rc1-scale/launch.sh <SimAI-E2E root built from pronoia> <pid file to wait for>
# After the pid file's process ends: the timing run trm-tor512-pronoia_cp2 (SEED 1). Pid runs/.scale.pid.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; REPO="$(cd "$HERE/../../.." && pwd)"; SELF="$HERE/$(basename "$0")"
PIDFILE="$REPO/runs/.scale.pid"
running() { [ -f "$1" ] && kill -0 "$(cat "$1")" 2>/dev/null; }
if [ "${RC1_SCALE_DETACHED:-}" = 1 ]; then
  echo $$ >"$PIDFILE"
  step() { echo "== $(date "+%F %T") rc1-scale $2"; "$REPO/deploy/run.sh" "$1" rc1-scale --only "$2" --repeats "$3" --tag "$4" --jobs 1 \
      || { echo "== STOPPED in $2"; rm -f "$PIDFILE"; exit 1; }; }
  while running "$W"; do sleep 60; done
  step "$E" trm-tor512-pronoia_cp2 1 timing
  echo "== $(date '+%F %T') ALL DONE"; rm -f "$PIDFILE"; exit 0
fi
LOG="$REPO/runs/scale-$(date +%m%d-%H%M%S).log"
E="$1" W="$2" RC1_SCALE_DETACHED=1 setsid nohup "$SELF" >"$LOG" 2>&1 </dev/null &
echo "== started in the background, log $LOG"
