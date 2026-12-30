#!/usr/bin/env bash
# Build bin/<name, default stagger>: the final Tally (local/setup.sh) plus sync-group weights and the ideal order, branch group-stagger of SimAI-Sender and ns-3.
# Needs the build tree local/setup.sh left behind. Builds the working tree of network-sim/SimAI as it is.
set -euo pipefail
NAME="${1:-stagger}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; SIMAI="$ROOT/network-sim/SimAI"; NS3="$SIMAI/ns-3-alibabacloud"
TREE="$SIMAI/astra-sim-alibabacloud/extern/network_backend/ns3-interface/simulation"; A="$SIMAI/astra-sim-alibabacloud/astra-sim"
copy_changed() { (cd "$1" && find . -type f) | while read -r f; do cmp -s "$1/$f" "$2/$f" || { mkdir -p "$2/$(dirname "$f")"; cp "$1/$f" "$2/$f"; }; done; }
copy_changed "$NS3/simulation/src" "$TREE/src"
copy_changed "$A" "$TREE/src/applications/astra-sim"
for f in "$A"/network_frontend/ns3/*.h "$A/network_frontend/ns3/AstraSimNetwork.cc"; do cmp -s "$f" "$TREE/scratch/$(basename "$f")" || cp "$f" "$TREE/scratch/"; done
(cd "$TREE" && ./ns3 build) > "$ROOT/build-stagger.log" 2>&1 || { grep -E "error|Error" "$ROOT/build-stagger.log" | head -30; tail -5 "$ROOT/build-stagger.log"; exit 1; }
v="$(git -C "$SIMAI" rev-parse --short HEAD)-$(git -C "$NS3" rev-parse --short HEAD)"
d="$( (git -C "$SIMAI" diff HEAD --ignore-submodules; git -C "$NS3" diff HEAD; cat "$A"/network_frontend/ns3/{prior_oracle,group_weight,ep_barrier}.h) | sha256sum | cut -c1-8)"
out="$ROOT/bin/$NAME-$v-$d"; mkdir -p "$out"
cp -L "$TREE/build/scratch/ns3.36.1-AstraSimNetwork" "$out/SimAI_simulator"; cp "$TREE"/build/lib/*.so "$out/"
echo "stagger SimAI-Sender+ns-3 $v source $d" > "$out/VERSION"; ln -sfn "$(basename "$out")" "$ROOT/bin/$NAME"; cat "$out/VERSION"
