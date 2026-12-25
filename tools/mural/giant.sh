#!/bin/sh
# Lulù on her wall, from the brush to the game. Run it from the root of the repository:   tools/mural/giant.sh tmpdir outdir [quality]
set -e
T=$1; O=$2; Q=${3:-150}; PY=${PY:-"uv run -q --python 3.12 --with skia-python --with numpy --with shapely --with pillow --with scipy --with opencv-python-headless python"}; mkdir -p "$T" "$O"
[ -n "$KEEP" ] || $PY tools/mural/giant.py make "$T"
basisu -ktx2 -etc1s -q "$Q" -comp_level 1 -srgb -mipmap -file "$T/giant.png" -output_file "$O/giant.ktx2" > /dev/null
basisu -ktx2 -etc1s -q 128 -comp_level 1 -linear -mipmap -file "$T/giant_order.png" -output_file "$O/giant_order.ktx2" > /dev/null
basisu -ktx2 -uastc -uastc_level 1 -uastc_rdo_l 2 -srgb -mipmap -file "$T/giant_eye.png" -output_file "$O/giant_eye.ktx2" > /dev/null
ls -l "$O" | grep giant | awk '{ s += $5; print $5, $9 } END { print s / 1e6, "MB" }'
