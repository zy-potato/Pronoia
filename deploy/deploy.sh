#!/usr/bin/env bash
# Put Pronoia into a SimAI-E2E checkout and build it:  deploy/deploy.sh [<SimAI-E2E root>] [--no-build]
# Applies the two patches to the working trees of SimAI (SimAI-Sender) and SimAI/ns-3-alibabacloud. Nothing is
# committed and nothing is added to SimAI-E2E itself; deploy/undeploy.sh takes the patches out again.
source "$(dirname "$0")/lib.sh"
if [ -d "${1:-}" ]; then e2e_root "$1"; shift; else e2e_root ""; fi   # optional first argument: the SimAI-E2E checkout
BUILD=1; [ "${1:-}" = "--no-build" ] && BUILD=0

say "checkouts: $(commits)"
say "patches validated on: SimAI-E2E $TESTED_E2E  SimAI-Sender $TESTED_SIMAI  ns-3 $TESTED_NS3"
if [ "$(git -C "$SIMAI" rev-parse --short=7 HEAD)" != "$TESTED_SIMAI" ] || [ "$(git -C "$NS3" rev-parse --short=7 HEAD)" != "$TESTED_NS3" ]; then
  echo "note: SimAI or ns-3 is not at the validated commit; the patches are applied only if they apply cleanly," \
       "and deploy/check.sh then shows whether the baselines and Pronoia still reproduce" >&2
fi

if is_deployed; then
  say "Pronoia is already deployed in this checkout"
else
  git -C "$NS3" apply --whitespace=nowarn --check "$PATCH_NS3" || die "the ns-3 patch does not apply to $NS3 (uncommitted changes in the same files?); nothing was changed"
  git -C "$SIMAI" apply --whitespace=nowarn --check "$PATCH_SIMAI" || die "the SimAI patch does not apply to $SIMAI; nothing was changed"
  git -C "$NS3" apply --whitespace=nowarn "$PATCH_NS3"
  git -C "$SIMAI" apply --whitespace=nowarn "$PATCH_SIMAI"
  say "patches applied (uncommitted):"
  git -C "$NS3" status --short -- simulation/src/point-to-point/model | sed 's/^/   ns-3  /'
  git -C "$SIMAI" status --short -- astra-sim-alibabacloud/astra-sim | sed 's/^/   SimAI /'
fi

if [ "$BUILD" = 1 ]; then
  say "building: SimAI/scripts/build.sh -c ns3 (MemoryMax=7G)"
  (cd "$SIMAI" && capped_mem 7G ./scripts/build.sh -c ns3)
  binary_current || die "build finished but $SIMAI/bin/SimAI_simulator is older than the patched sources"
  say "built $SIMAI/bin/SimAI_simulator"
fi
say "next: deploy/check.sh $E2E"
