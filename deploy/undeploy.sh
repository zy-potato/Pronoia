#!/usr/bin/env bash
# Take Pronoia out of a SimAI-E2E checkout:  deploy/undeploy.sh [<SimAI-E2E root>] [--build]
# Reverses the two patches; SimAI and ns-3 are then exactly as before deploy.sh. With --build, rebuilds the simulator
# (the baselines give identical results with or without Pronoia, but the runner then sees a current binary).
source "$(dirname "$0")/lib.sh"
if [ -d "${1:-}" ]; then e2e_root "$1"; shift; else e2e_root ""; fi   # optional first argument: the SimAI-E2E checkout
if is_deployed; then
  git -C "$SIMAI" apply --whitespace=nowarn -R "$PATCH_SIMAI"
  git -C "$NS3" apply --whitespace=nowarn -R "$PATCH_NS3"
  say "patches removed"
elif git -C "$NS3" apply --whitespace=nowarn -R --check "$PATCH_NS3" 2>/dev/null || git -C "$SIMAI" apply --whitespace=nowarn -R --check "$PATCH_SIMAI" 2>/dev/null; then
  die "only one of the two patches is in place; check git status in $SIMAI and $NS3"
else
  say "Pronoia is not deployed in this checkout"
fi
say "git status of the two checkouts (should list nothing that deploy.sh changed):"
git -C "$NS3" status --short | sed 's/^/   ns-3  /'
git -C "$SIMAI" status --short | grep -v ' ns-3-alibabacloud$' | sed 's/^/   SimAI /' || true
if [ "${1:-}" = "--build" ]; then (cd "$SIMAI" && capped_mem 7G ./scripts/build.sh -c ns3); fi
