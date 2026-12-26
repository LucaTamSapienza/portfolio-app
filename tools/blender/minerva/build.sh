#!/bin/zsh
# Minerva in her basin, from a scanned head to the files the game loads.
#   tools/blender/minerva/build.sh <head scan.glb> <pencil hands.glb> <09_luca.blend> <work folder> <output folder>
# Both scans are on Sketchfab under CC BY (see CREDITS.md). Luca's closed hand only holds the place of hers while the head is made: the real one comes at the end, from the scan.
# About ten minutes, three of them on the GPU.
set -e
HEAD=$1; HANDS=$2; LUCA=$3; W=$4; OUT=$5; HERE=${0:a:h}
[[ -n "$OUT" ]] || { sed -n 2,5p $0; exit 1; }
BLENDER=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
b() { local s=$1; shift; "$BLENDER" -b --factory-startup -t 6 -P $HERE/$s.py -- "$@"; }
py() { local s=$1; shift; uv run --no-project --with numpy --with scipy --with pillow --with xatlas python $HERE/$s.py "$@"; }
mkdir -p "$W" "$OUT"
b grip "$LUCA" "$W/hand.blend"
b sculpt "$HEAD" "$W/hand.blend" "$W"
py bronze "$W"
b low "$W"
py unfold "$W"
b maps "$W" normal 2048; b maps "$W" marks 2048; b maps "$W" shade 1024
py paint "$W"
for k in sky:48 flood:24 answer:24; do b light "$W" ${k%:*} 2048 ${k#*:}; b light "$W" ${k%:*} 1024 $((${k#*:} * 2)) bronze; done
py sheets "$W" "$OUT"
# the fist: a scanned hand that held a pencil, opened to a spear. It takes the place of the one that came with the body, and has its own four sheets
b hand "$HANDS" "$W" .0095
py plain "$W"
node $HERE/refit.mjs "$OUT/colossus.glb" "$OUT/colossus_far.glb" "$W/bronze.json" "$OUT" "$W/solid.json"
b fist "$W" 1024 8600 gpu
py fist_paint "$W" "$OUT/colossus.json" "$OUT"
# the bronze once more, with every sheet it has now
py bronze_pack "$W" "$OUT"
