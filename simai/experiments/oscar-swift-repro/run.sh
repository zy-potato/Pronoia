#!/usr/bin/env bash
# OSCAR paper Fig. 9b microburst on SimAI's ns-3 with the ported OSCAR (CC_MODE 13) and Swift (CC_MODE 14), for a
# point-by-point comparison with the authors' simulator (README):
#   simai/experiments/oscar-swift-repro/run.sh <SimAI-E2E root built from branch pronoia-oscar-swift> <out dir>
# Scenario as config/oscar-nsdi26/experiments/fig9b.json: star, 100 Gb/s links of 3 us, 1000 B payload; host 0 -> 15
# long flow (10.508 MB, what it sent in the authors' run), hosts 1, 2 -> 15 600 KB each (4 base BDP) 100 us later.
# OSCAR with fig9b.json's own RateAIRatio 0.0012 and BlsDuration 5 us (OSCAR_AI, OSCAR_TAU_NS); Swift with the
# authors' Swift config (the code's defaults). Target queue: 0.5 x base BDP (Table 4), 76 KB here, 75KB in fig9b.json.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; CONFS="$HERE/../../configs"
E2E="$(cd "$1" && pwd)"; OUT="$(mkdir -p "$2" && cd "$2" && pwd)"
BIN="$E2E/SimAI/bin/SimAI_simulator"
for cc in oscar swift; do
  d="$OUT/$cc"; mkdir -p "$d/monitor"
  # the simulator's conf reader takes no comments: drop them and blank lines, as run_experiment.py does
  { grep -v '^\(PACKET_PAYLOAD_SIZE\|MON_END\|QLEN_MON_INTERVAL\|BW_MON_INTERVAL\|QP_MON_INTERVAL\)' "$E2E/SimAI-exp/configs/base.conf" | grep -v '^\s*\(#\|$\)'
    grep -v '^MIN_RATE' "$CONFS/$cc.conf" | grep -v '^\s*\(#\|$\)'
    cat <<CONF
PACKET_PAYLOAD_SIZE 1000
MIN_RATE 100Mb/s
MON_END 1500
QLEN_MON_INTERVAL 1
BW_MON_INTERVAL 10
QP_MON_INTERVAL 1
SEED 1
$( [ "$cc" = oscar ] && printf 'OSCAR_AI 0.0012\nOSCAR_TAU_NS 5000' )
FLOW_FILE $HERE/flow.txt
TRACE_FILE $d/trace.txt
TRACE_OUTPUT_FILE $d/mix.tr
FCT_OUTPUT_FILE $d/fct.txt
PFC_OUTPUT_FILE $d/monitor/pfc.csv
QLEN_MON_FILE $d/monitor/qlen.csv
BW_MON_FILE $d/monitor/bw.csv
RATE_MON_FILE $d/monitor/rate.csv
CNP_MON_FILE $d/monitor/cnp.csv
PORT_MON_FILE $d/monitor/ports.csv
META_MON_FILE $d/monitor/meta.csv
CONN_OUTPUT_FILE $d/monitor/conn.txt
CONF
  } > "$d/run.conf"
  echo 0 > "$d/trace.txt"
  (cd "$d" && "$BIN" -t 1 -w "$HERE/idle_16g.txt" -n "$HERE/star16" -c "$d/run.conf" > "$d/stdout.log" 2>&1)
  echo "$cc: $(grep -c . "$d/fct.txt") flows finished"
done
