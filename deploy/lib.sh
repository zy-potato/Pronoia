# Shared by deploy.sh, undeploy.sh, run.sh, check.sh. Source it; do not run it.
set -euo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PATCH_NS3="$REPO/src/simai/patches/ns-3-alibabacloud-e2e.patch"
PATCH_SIMAI="$REPO/src/simai/patches/SimAI-Sender.patch"
# commits the patches were made and validated on (2026-12-17)
TESTED_E2E=ce98963
TESTED_SIMAI=d855c03
TESTED_NS3=2d84199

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

# deployed: both patches are in the working trees
is_deployed() {
  git -C "$NS3" apply --whitespace=nowarn -R --check "$PATCH_NS3" 2>/dev/null && git -C "$SIMAI" apply --whitespace=nowarn -R --check "$PATCH_SIMAI" 2>/dev/null
}

commits() {
  echo "SimAI-E2E $(git -C "$E2E" rev-parse --short=7 HEAD)  SimAI-Sender $(git -C "$SIMAI" rev-parse --short=7 HEAD)  ns-3 $(git -C "$NS3" rev-parse --short=7 HEAD)"
}

# the simulator binary is at least as new as every source file the patches touch
binary_current() {
  local bin="$SIMAI/bin/SimAI_simulator" f
  [ -x "$bin" ] || return 1
  for f in "$NS3"/simulation/src/point-to-point/model/rdma-hw.cc "$NS3"/simulation/src/point-to-point/model/rdma-hw.h \
           "$NS3"/simulation/src/point-to-point/model/rdma-queue-pair.h \
           "$SIMAI"/astra-sim-alibabacloud/astra-sim/network_frontend/ns3/common.h \
           "$SIMAI"/astra-sim-alibabacloud/astra-sim/network_frontend/ns3/entry.h; do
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
