#!/usr/bin/env bash
# Put Pronoia into a SimAI-E2E checkout and build it:  deploy/deploy.sh [<SimAI-E2E root>] [--no-build]
# Switches SimAI (SimAI-Sender) and SimAI/ns-3-alibabacloud to branch 'pronoia' (fetched from origin if it is not
# there yet) and builds. Nothing is committed to SimAI-E2E itself; deploy/undeploy.sh switches back to the commits
# SimAI-E2E points at. A switch is refused while either checkout has uncommitted changes in tracked files.
source "$(dirname "$0")/lib.sh"
if [ -d "${1:-}" ]; then e2e_root "$1"; shift; else e2e_root ""; fi   # optional first argument: the SimAI-E2E checkout
BUILD=1; [ "${1:-}" = "--no-build" ] && BUILD=0

switch_to_branch() {   # <checkout> <name>
  local d="$1" name="$2"
  if [ "$(git -C "$d" symbolic-ref -q --short HEAD)" = "$BRANCH" ]; then return; fi
  [ -z "$(git -C "$d" status --porcelain --untracked-files=no --ignore-submodules=all)" ] \
    || die "$name has uncommitted changes; commit or stash them before switching to $BRANCH"
  if ! git -C "$d" rev-parse -q --verify "refs/heads/$BRANCH" >/dev/null; then
    git -C "$d" fetch -q origin "$BRANCH:refs/remotes/origin/$BRANCH" || die "no branch $BRANCH in $name or on its origin"
    git -C "$d" branch -q --track "$BRANCH" "origin/$BRANCH"
  fi
  git -C "$d" switch -q "$BRANCH"
}

say "checkouts: $(commits)"
if is_deployed; then
  say "Pronoia is already deployed (branch $BRANCH)"
else
  switch_to_branch "$NS3" ns-3
  switch_to_branch "$SIMAI" SimAI
  say "switched to $BRANCH: $(commits)"
fi
for pair in "$SIMAI $BASE_SIMAI" "$NS3 $BASE_NS3"; do
  set -- $pair
  git -C "$1" merge-base --is-ancestor "$2" HEAD \
    || echo "note: branch $BRANCH in $1 does not contain e2e-main $2; check.sh shows whether the baselines still reproduce" >&2
done

if [ "$BUILD" = 1 ]; then
  say "building: SimAI/scripts/build.sh -c ns3 (MemoryMax=7G)"
  (cd "$SIMAI" && capped_mem 7G ./scripts/build.sh -c ns3)
  binary_current || die "build finished but $SIMAI/bin/SimAI_simulator is older than the Pronoia sources"
  say "built $SIMAI/bin/SimAI_simulator"
fi
say "next: deploy/check.sh $E2E"
