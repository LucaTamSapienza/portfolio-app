#!/bin/sh
# build.sh <wardrobe> <luca.blend> <out.bin>
# The whole crowd again, bodies, dog and moves, into the one file the game reads. Under half a minute, no graphics card needed.
# <wardrobe>: `clothes/` and `hair/` of the MakeHuman system assets (CC0, makehumancommunity.org, "makehuman_system_assets_cc0.zip").
# BLENDER_USER_RESOURCES must point to where the MPFB add-on is installed. WORK is the folder for what lies in between.
set -e
H=$(cd "$(dirname "$0")" && pwd) W=${WORK:-.lavoro/tmp/folk} B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
mkdir -p "$W/cast" "$W/moves"
run() { "$B" -b --factory-startup -P "$@" 2>&1 | grep -E "CAST.*lod 0|MOVE|Error|line [0-9]" || true; }
# four at a time: each group of bodies is a short Blender of its own
for g in "man woman youth" "jacket lady" "big girl elder" "suit runner tourist"; do run "$H/cast.py" -- "$1" "$W/cast" $g & done; wait
run "$H/dog.py" -- "$W/cast" "$W/moves"
run "$H/moves.py" -- "$2" "$W/moves"
PYTHONPATH="$H" uv run -q --with numpy --with pillow python "$H/pack.py" "$W/cast" "$W/moves" "$3"
