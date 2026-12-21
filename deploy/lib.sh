# Shared by deploy.sh, undeploy.sh, run.sh, check.sh. Source it; do not run it.
set -euo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# Pronoia's C++ code lives on branch 'pronoia' of the forks SimAI-Sender (SimAI/) and ns-3-alibabacloud-e2e
# (SimAI/ns-3-alibabacloud/) (user decision 2026-12-17; until then src/simai/patches/). e2e-main stays untouched.
BRANCH="${PRONOIA_BRANCH:-pronoia}"   # PRONOIA_BRANCH: run from another branch of the forks (rc1-oscar-swift: the review branch, user 2026-12-21)
# e2e-main commits merged into the branch (FIX-033, 2026-12-18; SimAI-E2E BASE_E2E points at them)
BASE_E2E=bf94a61
BASE_SIMAI=a8ba6ac
BASE_NS3=52fe1cb
# the files the branch changes (binary_current; docs/code-map.md lists what each one does)
PN_FILES_NS3="simulation/src/point-to-point/model/rdma-hw.cc simulation/src/point-to-point/model/rdma-hw.h simulation/src/point-to-point/model/rdma-queue-pair.h simulation/src/point-to-point/model/qbb-header.cc simulation/src/point-to-point/model/qbb-header.h simulation/src/network/utils/custom-header.cc simulation/src/network/utils/custom-header.h"
PN_FILES_SIMAI="astra-sim-alibabacloud/astra-sim/network_frontend/ns3/common.h astra-sim-alibabacloud/astra-sim/network_frontend/ns3/entry.h astra-sim-alibabacloud/astra-sim/system/Sys.cc astra-sim-alibabacloud/astra-sim/system/Sys.hh astra-sim-alibabacloud/astra-sim/system/AstraNetworkAPI.hh astra-sim-alibabacloud/astra-sim/system/collective/NcclFlowModel.cc astra-sim-alibabacloud/astra-sim/system/collective/NcclFlowModel.hh"

die() { echo "error: $*" >&2; exit 1; }
say() { echo "== $*"; }

# usage: e2e_root <arg or empty>  -> sets E2E, SIMAI, NS3
e2e_root() {
  # SimAI-E2E checkout: the argument, else $SIMAI_E2E, else network-sim beside this repository (~/research/projects/SimAI-Pronoia/network-sim)
  E2E="${1:-${SIMAI_E2E:-}}"
  if [ -z "$E2E" ] && [ -d "$(dirname "$REPO")/network-sim" ]; then E2E="$(dirname "$REPO")/network-sim"; fi
  [ -n "$E2E" ] || die "no SimAI-E2E checkout: put it at $(dirname "$REPO")/network-sim, give it as the first argument, or set SIMAI_E2E"
  E2E="$(cd "$E2E" && pwd)" || die "no such directory: $1"
  SIMAI="$E2E/SimAI"; NS3="$SIMAI/ns-3-alibabacloud"
  [ -f "$E2E/SimAI-exp/tools/run_experiment.py" ] || die "$E2E is not a SimAI-E2E checkout (no SimAI-exp/tools/run_experiment.py)"
  [ -d "$SIMAI/.git" ] || [ -f "$SIMAI/.git" ] || die "$SIMAI is not a git checkout (git submodule update --init --recursive)"
  [ -d "$NS3/.git" ] || [ -f "$NS3/.git" ] || die "$NS3 is not a git checkout (git submodule update --init --recursive)"
  export SIMAI_E2E="$E2E"
}

# deployed: SimAI and ns-3 both on branch pronoia
is_deployed() {
  [ "$(git -C "$SIMAI" symbolic-ref -q --short HEAD)" = "$BRANCH" ] && [ "$(git -C "$NS3" symbolic-ref -q --short HEAD)" = "$BRANCH" ]
}

# uncommitted changes to the branch's files (a run from them is not reproducible from a commit)
pronoia_dirty() {
  [ -n "$(git -C "$NS3" status --porcelain -- $PN_FILES_NS3)$(git -C "$SIMAI" status --porcelain -- $PN_FILES_SIMAI)" ]
}

commits() {
  local b; b() { git -C "$1" symbolic-ref -q --short HEAD || echo detached; }
  echo "SimAI-E2E $(git -C "$E2E" rev-parse --short=7 HEAD)  SimAI-Sender $(b "$SIMAI") $(git -C "$SIMAI" rev-parse --short=7 HEAD)  ns-3 $(b "$NS3") $(git -C "$NS3" rev-parse --short=7 HEAD)$(pronoia_dirty && echo '  (uncommitted Pronoia changes)' || true)"
}

# the simulator binary is at least as new as every source file the branch changes
binary_current() {
  local bin="$SIMAI/bin/SimAI_simulator" f
  [ -x "$bin" ] || return 1
  for f in $(for x in $PN_FILES_NS3; do echo "$NS3/$x"; done) $(for x in $PN_FILES_SIMAI; do echo "$SIMAI/$x"; done); do
    [ "$bin" -nt "$f" ] || return 1
  done
}

# SimAI-E2E CLAUDE.md rule 4: simulations run under MemoryMax=6G, builds under 7G, swap off (never ulimit -v)
capped_mem() {
  local mem="$1"; shift
  if command -v systemd-run >/dev/null && systemd-run --user --scope -q true 2>/dev/null; then
    systemd-run --user --scope -q -p MemoryMax="$mem" -p MemorySwapMax=0 "$@"
  else
    echo "warning: systemd-run --user is not available; running without the $mem memory cap" >&2
    "$@"
  fi
}
capped() { capped_mem 6G "$@"; }
