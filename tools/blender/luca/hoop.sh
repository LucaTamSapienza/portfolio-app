#!/bin/zsh
# What Luca wears while he throws the ball in the office, about ten minutes, nearly all of it the shirt that falls. Run from the root of the repository:
#   LUCA_DESK=<desk> tools/blender/luca/hoop.sh <out dir> [first step]
# Steps: cut fall sew act. The desk is one of its own, as for sit.sh: 01_body.blend, 05_props and 09_luca.blend copied from the desk of clothes.sh.
# Poses and moments are in shot.py (the game has the same moments in src/actors/luca/body.ts, SHOT). Everything runs on the processor.
set -e
OUT=$1; FROM=${2:-cut}; D=${LUCA_DESK:?a desk of its own}; S=tools/blender/luca; T=.lavoro/tmp/$D; export LUCA_DESK=$D
BL=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}; mkdir -p $OUT $T/raw; go=0
bl() { $BL -b -t ${TH:-5} --factory-startup -P $S/$1 -- ${@:2} 2>&1 | grep -E "Error|line [0-9]|^(CHESS|HEM|THIN|FOLLOW|ALONE|TRIANGLES)" || true }
for s in cut fall sew act; do
  [[ $s == $FROM ]] && go=1; [[ $go == 0 ]] && continue
  echo "== $s"
  case $s in
    cut) bl 02_patterns.py --cell .0095 --knit .0078 --short .05 ;;
    fall) bl 03_sim.py --pose hoop --only jeans; bl 03_sim.py --pose hoop --only polo --bend 3 ;;
    sew) for p in aim free end rest; do bl 06_dress.py --pose hoop_$p & done; wait ;;
    act) for l in 0 1; do bl 14_hoop.py --lod $l & done; wait; for l in "" _lod1; do node tools/assets/luca.mjs $T/raw/hoop$l.glb $OUT/luca_hoop$l.glb 1024; done ;;
  esac
done
