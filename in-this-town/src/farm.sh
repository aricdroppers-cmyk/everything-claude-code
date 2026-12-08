#!/bin/bash
# usage: WORKERS=2 THREADS=2 MINMEM=6000 src/farm.sh <story_dir> [chunks_per_shot] [shots...]
# Renders final frames in parallel; resumable (existing frames are skipped). Runs two passes to pick up killed chunks.
cd "$(dirname "$0")/.."
SD=$1; N=${2:-3}; shift 2
SHOTS="$@"
[ -z "$SHOTS" ] && SHOTS=$(grep -oE "^def s[0-9]+\(" $SD/shots.py | sed 's/def //;s/(//')
# HQ defaults: real (sharp, clean) sun shadows at 3 samples, rendered at 810x1440
export EE_SAMPLES=${EE_SAMPLES:-3} EE_GI=${EE_GI:-AMBIENT_OCCLUSION_ONLY} EE_SUNANGLE=${EE_SUNANGLE:-0.2} EE_SHADOW=${EE_SHADOW:-1} \
       EE_STEPS=${EE_STEPS:-1} EE_RES=${EE_RES:-150} SD N
[ -n "$EE_NOSHADOW" ] && export EE_NOSHADOW
export TH=${THREADS:-2} MINMEM=${MINMEM:-6000}
export LP_NUM_THREADS=${LP_NUM_THREADS:-$TH}  # software GL threads per worker (avoid oversubscribing the CPU)
mkdir -p $SD/frames/logs
job() {
  s=$1; k=$2
  sleep $((RANDOM % 5))
  while [ "$(free -m | awk '/Mem:/{print $7}')" -lt "$MINMEM" ]; do sleep 7; done
  /opt/blender/blender-4.2.23-linux-x64/blender -b -t $TH -P $SD/shots.py -- $s final $SD/frames $k/$N > $SD/frames/logs/${s}_$k.log 2>&1
  echo "done $s $k saved=$(grep -c '^Saved' $SD/frames/logs/${s}_$k.log) err=$(grep -c Traceback $SD/frames/logs/${s}_$k.log)"
}
export -f job
for pass in 1 2; do
  find $SD/frames -name "*.png" -size 0 -delete 2>/dev/null
  for s in $SHOTS; do for k in $(seq 0 $((N-1))); do echo "$s $k"; done; done | xargs -P ${WORKERS:-2} -L 1 bash -c 'job $0 $1'
done
find $SD/frames -name "*.png" -size 0 -delete 2>/dev/null
echo FARM COMPLETE
