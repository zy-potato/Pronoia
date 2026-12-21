#!/usr/bin/env bash
# rc1-t5-ablate2 detached: waits for a pid file (the chain before it), then --tag five (SEED 1-5) and --tag ro51-s1, --jobs 1.
#   simai/experiments/rc1-t5-ablate2/launch.sh <SimAI-E2E root on branch pronoia> <pid file to wait for> | --status
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; REPO="$(cd "$HERE/../../.." && pwd)"; SELF="$HERE/$(basename "$0")"
PIDFILE="$REPO/runs/.ablate2.pid"; LATEST="$REPO/runs/ablate2-latest.log"
running() { [ -f "$1" ] && kill -0 "$(cat "$1")" 2>/dev/null; }
if [ "${1:-}" = "--status" ]; then
  for t in five ro51-s1; do
    b="$(ls -d "$REPO"/runs/2*/*-rc1-t5-ablate2-$t 2>/dev/null | tail -1 || true)"
    [ -z "$b" ] && { echo "$t: not started"; continue; }
    echo "$t: $(basename "$b"): $(grep -l '"status": "finished"' "$b"/*/s*/manifest.json 2>/dev/null | wc -l) finished of $(ls "$b"/*/s*/manifest.json | wc -l)"
  done
  running "$PIDFILE" && echo "== chain running (pid $(cat "$PIDFILE"))" || echo "== chain not running"; exit 0
fi
if [ "${RC1_AB2_DETACHED:-}" = 1 ]; then
  echo $$ >"$PIDFILE"
  while running "$2"; do sleep 60; done
  echo "== $(date '+%F %T') rc1-t5-ablate2"
  "$REPO/deploy/run.sh" "$1" rc1-t5-ablate2 --only "$(python3 "$HERE/gen_spec.py" --names five)" --repeats 5 --tag five --jobs 1 || { echo "== STOPPED"; rm -f "$PIDFILE"; exit 1; }
  "$REPO/deploy/run.sh" "$1" rc1-t5-ablate2 --only "$(python3 "$HERE/gen_spec.py" --names one)" --repeats 1 --tag ro51-s1 --jobs 1 || { echo "== STOPPED"; rm -f "$PIDFILE"; exit 1; }
  echo "== $(date '+%F %T') ALL DONE"; rm -f "$PIDFILE"; exit 0
fi
source "$REPO/deploy/lib.sh"; e2e_root "$1"
python3 "$HERE/gen_spec.py" --check >/dev/null || die "spec.yaml is not the output of gen_spec.py"
LOG="$REPO/runs/ablate2-$(date +%m%d-%H%M%S).log"; ln -sfn "$(basename "$LOG")" "$LATEST"
RC1_AB2_DETACHED=1 setsid nohup "$SELF" "$E2E" "$2" >"$LOG" 2>&1 </dev/null &
say "started in the background (waits for $2), log $LOG"
