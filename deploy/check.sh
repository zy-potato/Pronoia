#!/usr/bin/env bash
# Check a deployment before using its results:  deploy/check.sh [<SimAI-E2E root>] [--infer]
#   1. the build carries Pronoia and is current
#   2. SimAI-E2E's determinism test against its saved reference (DCQCN, TIMELY, HPCC; 1 and 8 threads)
#   3. three incast baselines rerun = SimAI-E2E's p0-s5-incast summaries (the branch must not touch other CC modes)
#   4. two Pronoia incast runs = the validated results (sha256 of the sorted fct.txt, deploy/expected.txt)
#   --infer adds mb2-rr-pronoia-e05 (about 3 minutes; needs the S5 inference flows generated, see docs/deploy.md)
source "$(dirname "$0")/lib.sh"
if [ -d "${1:-}" ]; then e2e_root "$1"; shift; else e2e_root ""; fi   # optional first argument: the SimAI-E2E checkout
INFER=0; [ "${1:-}" = "--infer" ] && INFER=1
FAIL=0
say "1/4 deployment: $(commits)"
is_deployed || die "Pronoia is not deployed (branch $BRANCH); run deploy/deploy.sh $E2E"
binary_current || die "the simulator is older than the Pronoia sources; run deploy/deploy.sh $E2E"
echo "   deployed, simulator current"

say "2/4 determinism.py --compare determinism-ref.txt"
DET="$(mktemp -d)"                                   # determinism.py wants an output directory that does not exist yet
if python3 "$E2E/SimAI-exp/tests/regress/determinism.py" "$DET/out" --compare "$E2E/SimAI-exp/tests/regress/determinism-ref.txt"; then
  echo "   PASS"; else echo "   FAIL"; FAIL=1; fi
rm -rf "$DET"

say "3/4 + 4/4 incast: baselines vs p0-s5-incast, Pronoia vs the validated runs"
TAG="check-$(date +%H%M%S)"
CASES="tor-n16-4m-dcqcn,ro51-n8-4m-hpcc,tor-n32-4m-timely,tor-n64-4m-pronoia,ro51-n8-16m-pronoia-e05"
"$REPO/deploy/run.sh" "$E2E" rc1-pronoia-incast --only "$CASES" --repeats 1 --tag "$TAG" || FAIL=1
BATCHES=("$(ls -d "$REPO"/runs/*/*-rc1-pronoia-incast-"$TAG" | tail -1)")
if [ "$INFER" = 1 ]; then
  [ -f "$E2E/SimAI-exp/workloads/generated/s5/in-mb2/flow.txt" ] || die "no S5 inference flows; generate them: SimAI-exp/workloads/generated/s5/make.sh"
  "$REPO/deploy/run.sh" "$E2E" rc1-pronoia-infer --only mb2-rr-pronoia-e05 --repeats 1 --tag "$TAG" || FAIL=1
  BATCHES+=("$(ls -d "$REPO"/runs/*/*-rc1-pronoia-infer-"$TAG" | tail -1)")
fi
while read -r case want; do
  case "$case" in ""|"#"*) continue ;; esac
  run=""
  for b in "${BATCHES[@]}"; do [ -d "$b/$case/s1" ] && run="$b/$case/s1"; done
  [ -n "$run" ] || continue                       # not run this time (inference without --infer)
  got="$(python3 "$REPO/simai/analysis/rc1_pronoia.py" --fct-hash "$run" | cut -d' ' -f1)"
  if [ "$got" = "$want" ]; then echo "   $case: identical to the validated run"
  else echo "   $case: DIFFERENT (fct sha $got, validated $want)"; FAIL=1; fi
done < "$REPO/deploy/expected.txt"

if [ "$FAIL" = 0 ]; then say "all checks passed"
else say "some checks FAILED: do not use results from this deployment before finding out why (docs/deploy.md, section 5)"; exit 1; fi
