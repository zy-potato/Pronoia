#!/usr/bin/env bash
# rc1-oscar-swift: OSCAR and Swift (25 / 6.25 us) on the approved groups, from the review branch build; detached.
#   simai/experiments/rc1-oscar-swift/launch.sh <SimAI-E2E root built from pronoia-oscar-swift> <pid file to wait for>
#   simai/experiments/rc1-oscar-swift/launch.sh --status | --stop
# Batches, one after the other: incast (TR-mu, 360 runs, --jobs 2), trm-tor (30), trd-tor (30), trm-ro51 (6, SEED 1), infer (30),
# all --jobs 1 but incast. A batch with a run that did not finish stops the chain.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
SELF="$HERE/$(basename "$0")"
PIDFILE="$REPO/runs/.oscar-swift.pid"
LATEST="$REPO/runs/oscar-swift-latest.log"
export PRONOIA_BRANCH=pronoia-oscar-swift
running() { [ -f "$1" ] && kill -0 "$(cat "$1")" 2>/dev/null; }
if [ "${1:-}" = "--status" ]; then
  for t in incast trm-tor trd-tor trm-ro51-s1 infer; do
    b="$(ls -d "$REPO"/runs/2*/*-rc1-oscar-swift-$t 2>/dev/null | tail -1 || true)"
    [ -z "$b" ] && { echo "$t: not started"; continue; }
    echo "$t: $(basename "$b"): $(grep -l '"status": "finished"' "$b"/*/s*/manifest.json 2>/dev/null | wc -l) finished of $(ls "$b"/*/s*/manifest.json | wc -l)"
  done
  running "$PIDFILE" && echo "== chain running (pid $(cat "$PIDFILE"))" || echo "== chain not running"
  [ -e "$LATEST" ] && tail -n 2 "$LATEST"; exit 0
fi
if [ "${1:-}" = "--stop" ]; then
  running "$PIDFILE" && kill "$(cat "$PIDFILE")"; pkill -TERM -f "run_experiment.py rc1-oscar-swift" || true; exit 0
fi
if [ "${RC1_OS_DETACHED:-}" = 1 ]; then
  echo $$ >"$PIDFILE"
  while running "$2"; do sleep 60; done
  echo "== $(date '+%F %T') start rc1-oscar-swift from branch $PRONOIA_BRANCH"
  step() {  # <group> <repeats> <tag> <jobs>
    echo "== $(date '+%F %T') rc1-oscar-swift $1"
    "$REPO/deploy/run.sh" "$E" rc1-oscar-swift --only "$(python3 "$HERE/gen_spec.py" --names "$1")" --repeats "$2" --tag "$3" --jobs "$4" \
      || { echo "== STOPPED in $1"; rm -f "$PIDFILE"; exit 1; }
  }
  E="$1"
  step incast 5 incast 2
  step trm-tor 5 trm-tor 1
  step trd-tor 5 trd-tor 1
  step trm-ro51 1 trm-ro51-s1 1
  step infer 5 infer 1
  echo "== $(date '+%F %T') ALL DONE"; rm -f "$PIDFILE"; exit 0
fi
source "$REPO/deploy/lib.sh"
e2e_root "$1"
is_deployed || die "$E2E is not on branch $BRANCH"
pronoia_dirty && die "uncommitted changes to the sources in $E2E"
binary_current || die "the simulator in $E2E is older than its sources"
python3 "$HERE/gen_spec.py" --check >/dev/null || die "spec.yaml is not the output of gen_spec.py"
LOG="$REPO/runs/oscar-swift-$(date +%m%d-%H%M%S).log"; mkdir -p "$REPO/runs"
ln -sfn "$(basename "$LOG")" "$LATEST"
RC1_OS_DETACHED=1 setsid nohup "$SELF" "$E2E" "$2" >"$LOG" 2>&1 </dev/null &
say "started in the background (waits for $2), log $LOG"
