#!/bin/bash
# The same nine cameras, size, clock and settings every time, then the same measurements.
# usage: tools/phase.sh shots <before|after> [outroot]     nine 1920x1080 frames + real depth pass of hero
#        tools/phase.sh eye   <before|after> [outroot]     eye.py v3 on all nine (hero with depth, hero and others with regions)
set -e; cd "$(dirname "$0")/.."; T=$2; O=${3:-.}; V=(hero front quarter back side high low inside princess)
if [ "$1" = shots ]; then
  mkdir -p $O/shots_$T $O/depth_$T
  node tools/shoot.mjs $O/shots_$T hero,quarter,back,side 1920 1080 & A=$!
  node tools/shoot.mjs $O/shots_$T front,high,low,inside,princess 1920 1080 & B=$!
  wait $A; wait $B
  R=""; [ "$T" = after ] && R="--range=depth_before/depth_range.json"
  node tools/shoot.mjs $O/depth_$T hero 1920 1080 --depth $R; rm -f $O/depth_$T/hero.png
elif [ "$1" = extra ]; then                    # close-ups, geometry counts, run-time counts of the present build
  mkdir -p $O/shots_x_$T $O/eye_$T; node tools/shoot.mjs $O/shots_x_$T x 1280 720 --views=tools/closeups.js & A=$!; node tools/runcheck.mjs $O/eye_$T/runcheck.json & B=$!; python3 tools/geocheck.py $PWD/tools $(realpath $O/eye_$T)/geocheck.json; wait $A; wait $B
else
  mkdir -p $O/eye_$T; one() { local v=$1 a=(); [ -f eye_regions/$v.json ] && a=(--regions eye_regions/$v.json); [ $v = hero ] && { python3 eye.py $O/shots_$T/hero.png --depth $O/depth_$T/hero_depth.png "${a[@]}" --out $O/eye_$T > /dev/null; return; }; python3 eye.py $O/shots_$T/$v.png "${a[@]}" --out $O/eye_$T/views/$v > /dev/null; }
  for v in "${V[@]}"; do one $v & [ $(jobs -r | wc -l) -ge 4 ] && wait -n; done; wait; find $O/eye_$T/views -name '*.png' -delete
  python3 tools/eye_depth_bands.py $O/shots_$T/hero.png $O/depth_$T/hero_depth.png $O/eye_$T/depth_bands.json
  python3 tools/eye_mirror_pair.py $O/shots_$T $O/eye_$T/mirror_pair.json
  python3 tools/eye_region_lab.py $O/shots_$T $O/eye_$T/region_lab.json
  python3 tools/eye_region_lab.py $O/shots_$T $O/eye_$T/region_extra.json extra
  [ -d $O/shots_x_$T ] && python3 tools/eye_region_lab.py $O/shots_x_$T $O/eye_$T/closeups.json extra
  python3 -c "import json,sys; r=json.load(open('$O/eye_$T/report.json')); print('depth reliable:',r['depth']['reliable'],r['depth'].get('note'))"
fi
