#!/usr/bin/env bash
# Take Pronoia out of a SimAI-E2E checkout:  deploy/undeploy.sh [<SimAI-E2E root>] [--build]
# Switches SimAI and ns-3 back to the commits SimAI-E2E points at (detached, as `git submodule update` leaves them);
# the pronoia branches stay. With --build, rebuilds the simulator (the baselines give identical results with or
# without Pronoia, but the runner then sees a current binary).
source "$(dirname "$0")/lib.sh"
if [ -d "${1:-}" ]; then e2e_root "$1"; shift; else e2e_root ""; fi   # optional first argument: the SimAI-E2E checkout
if [ "$(git -C "$SIMAI" symbolic-ref -q --short HEAD)" = "$BRANCH" ] || [ "$(git -C "$NS3" symbolic-ref -q --short HEAD)" = "$BRANCH" ]; then
  pronoia_dirty && die "uncommitted Pronoia changes on $BRANCH; commit them first"
  git -C "$E2E" submodule update -q --recursive -- SimAI || die "git submodule update failed in $E2E"
  say "switched back: $(commits)"
else
  say "Pronoia is not deployed in this checkout"
fi
if [ "${1:-}" = "--build" ]; then (cd "$SIMAI" && capped_mem 7G ./scripts/build.sh -c ns3); fi
