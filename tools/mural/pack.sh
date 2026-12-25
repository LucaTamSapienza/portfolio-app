#!/bin/sh
# From the brush to the game: paints the three pictures and compresses them. Run it from the root of the repository.
#   PY="uv run -q --python 3.12 --with skia-python --with numpy --with shapely --with pillow --with scipy --with opencv-python-headless python"
#   tools/mural/pack.sh tmpdir outdir [quality]
set -e
T=$1; O=$2; Q=${3:-146}; PY=${PY:-"uv run -q --python 3.12 --with skia-python --with numpy --with shapely --with pillow --with scipy --with opencv-python-headless python"}; mkdir -p "$T" "$O"
[ -n "$KEEP" ] || { for i in 1 2 3; do $PY tools/mural/wall.py make "$T" $i & done; wait; }
$PY tools/mural/relief.py "$T/relief.png"
for i in 1 2 3; do
  basisu -ktx2 -etc1s -q "$Q" -comp_level 1 -srgb -mipmap -file "$T/art_$i.png" -output_file "$O/art_$i.ktx2" > /dev/null
  basisu -ktx2 -etc1s -q 128 -comp_level 1 -srgb -file "$T/under_$i.png" -output_file "$O/under_$i.ktx2" > /dev/null
  basisu -ktx2 -uastc -uastc_level 1 -uastc_rdo_l 3 -linear -mipmap -file "$T/when_$i.png" -output_file "$O/order_$i.ktx2" > /dev/null
done
basisu -ktx2 -etc1s -q 200 -comp_level 1 -linear -mipmap -file "$T/relief.png" -output_file "$O/relief.ktx2" > /dev/null
ls -l "$O" | awk '{ s += $5; print $5, $9 } END { print s / 1e6, "MB" }'
# the CVs in the rain
$PY tools/mural/papers.py "$T"
basisu -ktx2 -etc1s -q 130 -comp_level 1 -srgb -mipmap -file "$T/papers.png" -output_file "$O/papers.ktx2" > /dev/null
basisu -ktx2 -etc1s -q 128 -comp_level 1 -linear -mipmap -file "$T/papers_orm.png" -output_file "$O/papers_orm.ktx2" > /dev/null
ls -l "$O" | grep papers | awk '{ print $5, $9 }'
