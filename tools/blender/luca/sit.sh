#!/bin/zsh
# What Luca wears on the wall at the Colosseum, about eight minutes. Run from the root of the repository:
#   LUCA_DESK=<desk> tools/blender/luca/sit.sh <out dir> [first step]
# Steps: cut fall sew bake paint act. It wants a desk of its own, because its shirt is cut shorter than the one he rides in: copy
# 01_body.blend and 05_props.blend there from the desk of clothes.sh, and the textures of `paint` into its tex folder.
# Pose, stone and cat are in seat.py. Cloth falls on the processor; only `bake` wants the graphics card.
set -e
OUT=$1; FROM=${2:-cut}; D=${LUCA_DESK:?a desk of its own}; S=tools/blender/luca; T=.lavoro/tmp/$D; export LUCA_DESK=$D
BL=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}; mkdir -p $OUT $T/raw $T/tex; go=0
bl() { $BL -b -t ${TH:-5} --factory-startup -P $S/$1 -- ${@:2} 2>&1 | grep -E "Error|line [0-9]|^(CHESS|FOLDS|THIN|MAP|FOLLOW|TRIANGLES)" || true }
for s in cut fall sew bake paint act; do
  [[ $s == $FROM ]] && go=1; [[ $go == 0 ]] && continue
  echo "== $s"
  case $s in
    cut) bl 02_patterns.py --cell .0095 --knit .0075 --short .07 ;;
    fall) bl 03_sim.py --pose sit --only jeans --end 90; for p in sit pet; do bl 03_sim.py --pose $p --only polo --end 105 --bend 4 & done; wait ;;
    sew) for p in sit pet; do bl 06_dress.py --pose $p & done; wait ;;
    bake) bl 07_bake.py --set sit --what normal --samples 4 --reach .2; bl 07_bake.py --set sit --what ao --samples 32 --reach .25 ;;
    paint) uv run -q --with numpy --with pillow python $S/maps.py cloth .lavoro/blend/$D $T/maps $T/texsit sit; cp $T/texsit/sit_*.png $T/tex/ ;;
    act) for l in 0 1; do bl 11_seat.py --lod $l & done; wait; node tools/assets/luca.mjs $T/raw/sit.glb $OUT/luca_sit.glb 1024; node tools/assets/luca.mjs $T/raw/sit_lod1.glb $OUT/luca_sit_lod1.glb 512 ;;
  esac
done
