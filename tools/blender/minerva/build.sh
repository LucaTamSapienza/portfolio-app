#!/bin/zsh
# The head of Minerva, from the scan to the files the game loads.
#   tools/blender/minerva/build.sh <scan.glb> <work folder> <output folder>
# The scan is on Sketchfab under CC BY (see CREDITS.md). About 12 minutes, one minute of it on the GPU.
set -e
SCAN=$1; W=$2; OUT=$3; HERE=${0:a:h}
[[ -n "$SCAN" && -n "$W" && -n "$OUT" ]] || { sed -n 2,4p $0; exit 1; }
BLENDER=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
b() { local s=$1; shift; "$BLENDER" -b --factory-startup -t 6 -P $HERE/$s.py -- "$@"; }
mkdir -p "$W" "$OUT"
b sculpt "$SCAN" "$W"
b low "$W" 28000 5000
uv run --with xatlas --with numpy python $HERE/unfold.py "$W"
b maps "$W" normal 2048; b maps "$W" marks 2048; b maps "$W" shade 1024
uv run --with numpy --with scipy --with pillow python $HERE/paint.py "$W"
b light "$W" sky 2048 72; b light "$W" flood 2048 24; b light "$W" answer 2048 32
uv run --with numpy --with scipy --with pillow --with fast-simplification python $HERE/sheets.py "$W" "$OUT"
