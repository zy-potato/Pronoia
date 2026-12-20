#!/usr/bin/env bash
# rc1-t5-static: baseline + static C/N start (README), detached; starts after the baseline reruns of rc1-t5-base end.
#   simai/experiments/rc1-t5-static/launch.sh <SimAI-E2E root with INIT_RATE_N>   waits, builds, checks, runs
#   simai/experiments/rc1-t5-static/launch.sh --status | --stop
# Steps, one after the other: 1. deploy/deploy.sh <root> (builds the second checkout; the one the reruns use is not
# touched)  2. deploy/check.sh <root> --infer (the three baselines and the Pronoia fingerprints must be unchanged; a
# failed check stops the chain)  3. deploy/run.sh <root> rc1-t5-static --repeats 5 --tag s1-5 --jobs 2 (240 runs).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
SELF="$HERE/$(basename "$0")"
PIDFILE="$REPO/runs/.static.pid"
WAITFOR="$REPO/runs/.base.pid"
LATEST="$REPO/runs/static-latest.log"
running() { [ -f "$1" ] && kill -0 "$(cat "$1")" 2>/dev/null; }

if [ "${1:-}" = "--status" ]; then
  b="$(ls -d "$REPO"/runs/*/*-rc1-t5-static-s1-5 2>/dev/null | tail -1 || true)"
  if [ -z "$b" ]; then echo "rc1-t5-static: not started"
  else echo "$(basename "$b"): $(grep -l '"status": "finished"' "$b"/*/s*/manifest.json 2>/dev/null | wc -l) finished of $(ls "$b"/*/s*/manifest.json | wc -l)"; fi
  running "$PIDFILE" && echo "== chain running (pid $(cat "$PIDFILE"))" || echo "== chain not running"
  [ -e "$LATEST" ] && tail -n 3 "$LATEST"; exit 0
fi
if [ "${1:-}" = "--stop" ]; then
  running "$PIDFILE" && kill "$(cat "$PIDFILE")" && echo "stopped the chain"
  pkill -TERM -f "run_experiment.py rc1-t5-static" && echo "asked the running batch to stop" || echo "no batch was running"; exit 0
fi

if [ "${RC1_STATIC_DETACHED:-}" = 1 ]; then
  echo $$ >"$PIDFILE"
  while running "$WAITFOR"; do sleep 60; done
  echo "== $(date '+%F %T') baseline reruns ended; build $1"
  "$REPO/deploy/deploy.sh" "$1" || { echo "== STOPPED: build failed"; rm -f "$PIDFILE"; exit 1; }
  echo "== $(date '+%F %T') check.sh --infer"
  "$REPO/deploy/check.sh" "$1" --infer || { echo "== STOPPED: check.sh failed; rc1-t5-static not started"; rm -f "$PIDFILE"; exit 1; }
  echo "== $(date '+%F %T') rc1-t5-static (240 runs)"
  "$REPO/deploy/run.sh" "$1" rc1-t5-static --repeats 5 --tag s1-5 --jobs 2 || { echo "== STOPPED: a run did not finish"; rm -f "$PIDFILE"; exit 1; }
  echo "== $(date '+%F %T') ALL DONE"; rm -f "$PIDFILE"; exit 0
fi

source "$REPO/deploy/lib.sh"
[ -d "${1:-}" ] || die "usage: $0 <SimAI-E2E root with INIT_RATE_N on branch pronoia>"
e2e_root "$1"
running "$PIDFILE" && die "already running (pid $(cat "$PIDFILE"))"
is_deployed || die "$E2E is not on branch pronoia"
pronoia_dirty && die "uncommitted changes to the Pronoia sources in $E2E"
grep -q INIT_RATE_N "$SIMAI/astra-sim-alibabacloud/astra-sim/network_frontend/ns3/common.h" || die "$E2E has no INIT_RATE_N"
python3 "$HERE/gen_spec.py" --check >/dev/null || die "spec.yaml is not the output of gen_spec.py"
LOG="$REPO/runs/static-$(date +%m%d-%H%M%S).log"
ln -sfn "$(basename "$LOG")" "$LATEST"
RC1_STATIC_DETACHED=1 setsid nohup "$SELF" "$E2E" >"$LOG" 2>&1 </dev/null &
say "started in the background (waits for the baseline reruns), log $LOG"
