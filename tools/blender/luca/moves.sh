#!/bin/zsh
# Some of his moves again, in models that are finished: moves.sh <clips, with commas> <folder of the models> <out> <model.glb ...>    LUCA_DESK: a desk with 09_luca.blend
set -e; C=$1; IN=$2; OUT=$3; shift 3; D=${LUCA_DESK:?a desk}; export LUCA_DESK=$D; R=$PWD/.lavoro/tmp/$D/raw; mkdir -p $R $OUT; B=/Applications/Blender.app/Contents/MacOS/Blender
for s in "09_actions.py -- --from 09_luca --only $C" "13_clips.py -- --only $C --out $R/moves.glb"; do $B -b -t 6 --factory-startup -P tools/blender/luca/${=s} 2>&1 | grep -E "Error|line [0-9]" || true; done
for m in $@; do node tools/assets/clips.mjs $IN/$m $R/moves.glb $R/$m | tail -1; mv $R/$m $OUT/$m; done
