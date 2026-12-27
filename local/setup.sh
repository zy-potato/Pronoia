#!/usr/bin/env bash
# Set up the local experiments: clone the platform beside this repository and build two simulators.
#   git clone -b pronoia-closed-loop https://github.com/zy-potato/Pronoia.git ~/SimAI-Pronoia/Pronoia
#   ~/SimAI-Pronoia/Pronoia/local/setup.sh
# Everything stays in the directory that holds this repository (~/SimAI-Pronoia): network-sim/ (SimAI-E2E, SimAI-Sender,
# ns-3), bin/<name>-<commits>/ (simulators; bin/pronoia and bin/oscar link to the current ones), runs/ (results).
# ~/SimAI is never touched; nothing is installed or changed in the system. This script deletes nothing of yours.
# --clock: only bin/pronoia-clock, the final Pronoia + patches/pronoia-clock.patch (local/small_extra.py); nothing else is touched.
# --window-target: the same with patches/pronoia-window-target.patch, bin/pronoia-window-target (local/window_target.py).
# Safe to run again: finished steps are skipped. The first build takes 10-25 minutes, the second a few. --rebuild builds again.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; REPO="$(dirname "$HERE")"; ROOT="$(dirname "$REPO")"
. "$HERE/versions.env"
REBUILD=0; [ "${1:-}" = "--rebuild" ] && REBUILD=1
TRIAL=; case "${1:-}" in --clock|--window-target) TRIAL="pronoia-${1#--}" ;; esac
die() { echo "error: $*" >&2; exit 1; }
case "$ROOT/" in "$HOME/SimAI/"*) die "this repository is inside ~/SimAI; clone it into ~/SimAI-Pronoia instead" ;; esac

missing=""; for t in git cmake g++ make patch python3; do command -v $t >/dev/null || missing="$missing $t"; done
python3 -c "import yaml, numpy" 2>/dev/null || missing="$missing python3-yaml python3-numpy"
[ -z "$missing" ] || die "missing:$missing. Install them yourself, e.g.  sudo apt install git cmake g++ make patch python3-yaml python3-numpy"
free_gb=$(df -BG --output=avail "$ROOT" | tail -1 | tr -dc 0-9)
[ "$free_gb" -ge 15 ] || die "only $free_gb GB free under $ROOT; 15 GB needed (about 40 GB with every full training run)"

E2E="$ROOT/network-sim"; SIMAI="$E2E/SimAI"; NS3="$SIMAI/ns-3-alibabacloud"
if [ -z "$TRIAL" ]; then
if [ ! -d "$E2E/.git" ]; then echo "== cloning SimAI-E2E into $E2E"; git clone -q "$E2E_REPO" "$E2E"; fi
git -C "$E2E" checkout -q "$E2E_COMMIT"
[ -e "$SIMAI/.git" ] || git -C "$E2E" submodule update -q --init SimAI
[ -e "$NS3/.git" ] && [ -e "$SIMAI/SimCCL/.git" ] || git -C "$SIMAI" submodule update -q --init ns-3-alibabacloud SimCCL
for r in "$E2E" "$SIMAI" "$NS3" "$SIMAI/SimCCL"; do git -C "$r" remote set-url --push origin DISABLED; done   # read only here
fi

# memory cap for the build where systemd --user is available
cap() {
  if systemd-run --user --scope -q true 2>/dev/null; then systemd-run --user --scope -q -p MemoryMax=7G -p MemorySwapMax=0 "$@"
  else "$@"; fi
}

# copy every source file that differs into the build tree, to the places SimAI's own build script copies it to
copy_changed() {   # <from directory> <to directory>
  (cd "$1" && find . -type f) | while read -r f; do
    cmp -s "$1/$f" "$2/$f" || { mkdir -p "$2/$(dirname "$f")"; cp "$1/$f" "$2/$f"; }
  done
}
sync_tree() {
  local a="$SIMAI/astra-sim-alibabacloud/astra-sim" f
  copy_changed "$NS3/simulation/src" "$1/src"
  copy_changed "$a" "$1/src/applications/astra-sim"
  for f in "$a"/network_frontend/ns3/*.h "$a/network_frontend/ns3/AstraSimNetwork.cc"; do
    cmp -s "$f" "$1/scratch/$(basename "$f")" || cp "$f" "$1/scratch/"
  done
}

build() {   # <name> <branch> <SimAI commit> <ns-3 commit> [<patch for the ns-3 build tree>]
  local out="$ROOT/bin/$1-$3-$4" log="$ROOT/build-$1.log" id="SimAI-Sender $3 ns-3 $4"
  [ -z "${5:-}" ] || { id="$id + $(basename "$5" .patch) $(sha256sum "$5" | cut -c1-8)"; out="$out-$(sha256sum "$5" | cut -c1-8)"; }
  if [ "$REBUILD" = 1 ] || [ ! -f "$out/VERSION" ]; then
    echo "== building $1: SimAI-Sender $3, ns-3 $4 (branch $2); log $log"
    git -C "$SIMAI" cat-file -e "$3^{commit}" 2>/dev/null || git -C "$SIMAI" fetch -q origin "$2"
    git -C "$NS3" cat-file -e "$4^{commit}" 2>/dev/null || git -C "$NS3" fetch -q origin "$2"
    # a checkout that is already at the commit keeps its branch
    [ "$(git -C "$NS3" rev-parse HEAD)" = "$(git -C "$NS3" rev-parse "$4^{commit}")" ] || git -C "$NS3" checkout -q "$4"
    [ "$(git -C "$SIMAI" rev-parse HEAD)" = "$(git -C "$SIMAI" rev-parse "$3^{commit}")" ] || git -C "$SIMAI" checkout -q "$3"
    local tree="$SIMAI/astra-sim-alibabacloud/extern/network_backend/ns3-interface/simulation" b
    b="$tree/build"
    if [ -f "$ROOT/.built_once" ] && [ -d "$tree/cmake-cache" ]; then   # the tree is built: refresh changed files only
      sync_tree "$tree"
      [ -z "${5:-}" ] || patch -s -p1 -d "$tree" < "$5" || die "the patch $5 does not fit"
      (cd "$tree" && cap ./ns3 build) > "$log" 2>&1 || { tail -20 "$log"; die "build of $1 failed"; }
    else
      [ -z "${5:-}" ] || die "the first build must be one without a patch"
      (cd "$SIMAI" && cap ./scripts/build.sh -c ns3) > "$log" 2>&1 || { tail -20 "$log"; die "build of $1 failed"; }
      touch "$ROOT/.built_once"
    fi
    [ -x "$b/scratch/ns3.36.1-AstraSimNetwork" ] || { tail -20 "$log"; die "no simulator after the build of $1"; }
    mkdir -p "$out"
    cp -L "$b/scratch/ns3.36.1-AstraSimNetwork" "$out/SimAI_simulator"
    cp "$b"/lib/*.so "$out/"
    echo "$id" > "$out/VERSION"
  else
    echo "== $1 is up to date ($(cat "$out/VERSION"))"
  fi
  ln -sfn "$(basename "$out")" "$ROOT/bin/$1"
}
mkdir -p "$ROOT/bin"
if [ -n "$TRIAL" ]; then
  build "$TRIAL" pronoia-closed-loop "$PRONOIA_SIMAI" "$PRONOIA_NS3" "$HERE/patches/$TRIAL.patch"
  sync_tree "$SIMAI/astra-sim-alibabacloud/extern/network_backend/ns3-interface/simulation"     # take the patch out of the build tree again
  exit 0
fi
build pronoia pronoia-closed-loop "$PRONOIA_SIMAI" "$PRONOIA_NS3"
build oscar pronoia-oscar-swift "$OSCAR_SIMAI" "$OSCAR_NS3" "$HERE/patches/oscar-shared-target.patch"
echo "== done. Next:  python3 $HERE/bench.py selftest"
