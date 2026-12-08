#!/bin/bash
# usage (4 cores, 14 GB): WORKERS=2 THREADS=2 MINMEM=5000 STAGGER=45 src/farm.sh <story_dir> [chunks_per_shot] [shots...]
# Renders final frames in parallel; resumable (existing frames are skipped, finished chunks are marked done).
# Starts are serialised and staggered so scene-build memory peaks don't overlap; a chunk that gets killed
# (out of memory) is retried in the next pass, until every chunk has finished (max 8 passes).
cd "$(dirname "$0")/.."
SD=$1; N=${2:-3}; shift 2
SHOTS="$@"
[ -z "$SHOTS" ] && SHOTS=$(grep -oE "^def s[0-9]+\(" $SD/shots.py | sed 's/def //;s/(//')
# HQ defaults: real (sharp, clean) sun shadows at 3 samples, rendered at 810x1440
export EE_SAMPLES=${EE_SAMPLES:-3} EE_GI=${EE_GI:-AMBIENT_OCCLUSION_ONLY} EE_SUNANGLE=${EE_SUNANGLE:-0.2} EE_SHADOW=${EE_SHADOW:-1} \
       EE_STEPS=${EE_STEPS:-1} EE_RES=${EE_RES:-150} SD N
[ -n "$EE_NOSHADOW" ] && export EE_NOSHADOW
export EE_PERSIST=${EE_PERSIST:-0}
export TH=${THREADS:-2} MINMEM=${MINMEM:-6000} STAGGER=${STAGGER:-40}
export LP_NUM_THREADS=${LP_NUM_THREADS:-$TH}  # software GL threads per worker (avoid oversubscribing the CPU)
mkdir -p $SD/frames/logs $SD/frames/done
job() {
  s=$1; k=$2
  [ -e $SD/frames/done/${s}_$k ] && return 0
  exec 9>$SD/frames/.startlock
  flock 9
  while [ "$(free -m | awk '/Mem:/{print $7}')" -lt "$MINMEM" ]; do sleep 5; done
  /opt/blender/blender-4.2.23-linux-x64/blender -b -t $TH -P $SD/shots.py -- $s final $SD/frames $k/$N > $SD/frames/logs/${s}_$k.log 2>&1 9>&- &
  pid=$!
  sleep $STAGGER
  flock -u 9; exec 9>&-
  wait $pid; rc=$?
  find $SD/frames/$s -name "*.png" -size 0 -delete 2>/dev/null
  if [ $rc -eq 0 ] && grep -q "^Blender quit" $SD/frames/logs/${s}_$k.log && ! grep -q Traceback $SD/frames/logs/${s}_$k.log; then
    touch $SD/frames/done/${s}_$k; st=ok
  else st=FAIL; fi
  echo "$st $s $k rc=$rc saved=$(grep -c '^Saved' $SD/frames/logs/${s}_$k.log) err=$(grep -c Traceback $SD/frames/logs/${s}_$k.log) $(date +%T)"
}
export -f job
for pass in 1 2 3 4 5 6 7 8; do
  find $SD/frames -name "*.png" -size 0 -delete 2>/dev/null
  todo=0
  for s in $SHOTS; do for k in $(seq 0 $((N-1))); do [ -e $SD/frames/done/${s}_$k ] || { echo "$s $k"; todo=1; }; done; done > $SD/frames/.todo
  [ -s $SD/frames/.todo ] || break
  echo "pass $pass: $(wc -l < $SD/frames/.todo) chunks"
  xargs -P ${WORKERS:-2} -L 1 bash -c 'job $0 $1' < $SD/frames/.todo
done
find $SD/frames -name "*.png" -size 0 -delete 2>/dev/null
left=$(for s in $SHOTS; do for k in $(seq 0 $((N-1))); do [ -e $SD/frames/done/${s}_$k ] || echo x; done; done | wc -l)
echo "FARM COMPLETE unfinished_chunks=$left"
