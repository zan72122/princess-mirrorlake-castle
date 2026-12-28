#!/bin/sh
# terrain data -> meshes, trees -> packed assets
set -e; cd "$(dirname "$0")"; W=$1
python3 terrain.py $W ../public/assets/land; python3 terrain.py trees $W ../public/assets/land & python3 terrain.py mesh $W; wait
cd ..; python3 tools/export.py $W public/assets; node tools/pack.mjs public/assets; echo REGEN DONE
