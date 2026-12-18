#!/usr/bin/env bash
# stress_race.sh <run dir of a finished run> <binary> <count> <threads> <parallel> <out dir>
# Reruns the run's config <count> times (outputs in <out dir>/i/), each capped at 60 s; prints how many timed out.
RUN=$1; BIN=$2; N=$3; T=$4; PAR=$5; OUT=$6
mkdir -p $OUT
CMD=$(python3 -c "import json,sys; m=json.load(open(sys.argv[1])); c=m['command']; print(c[c.index('-w')+1], c[c.index('-n')+1])" $RUN/manifest.json)
read W NT <<< "$CMD"
one() {
  i=$1; d=$OUT/$i; mkdir -p $d/monitor
  sed "s#$RUN/raw/#$d/#g" $RUN/run.conf > $d/run.conf
  ln -sf $(readlink -f $RUN/raw/flow.txt) $d/flow.txt
  cd $d && AS_SEND_LAT=3000 timeout 60 systemd-run --user --scope -q -p MemoryMax=1G -p MemorySwapMax=0 $BIN -t $T -w $W -n $NT -c $d/run.conf > out.log 2>&1
  rc=$?; echo "$i $rc $(wc -l < fct.txt)" >> $OUT/results.txt
  [ $rc = 0 ] && rm -rf $d/monitor $d/mix.tr
}
export -f one; export RUN BIN T OUT W NT
seq 1 $N | xargs -P $PAR -I{} bash -c 'one {}'
echo "runs $(wc -l < $OUT/results.txt)  nonzero exit: $(awk '$2!=0' $OUT/results.txt | wc -l)"
awk '$2!=0' $OUT/results.txt
