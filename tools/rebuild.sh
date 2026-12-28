#!/bin/sh
# geometry -> baked light -> packed assets (about 3 minutes): tools/rebuild.sh <workdir> [rays]
set -e; cd "$(dirname "$0")/.."; W=$1
python3 tools/scene.py raw $W; python3 tools/bake.py $W ${2:-72}; python3 tools/export.py $W public/assets; node tools/pack.mjs public/assets; echo REBUILD DONE
