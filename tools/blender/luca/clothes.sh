#!/bin/zsh
# Luca's clothes from the paper patterns to the GLB, about ten minutes. Run from the root of the repository, after 01, 04 and 05:
#   LUCA_DESK=<desk> tools/blender/luca/clothes.sh <out dir> [first step]
# Steps: cut fall sew bake paint act pack. Cloth falls on the processor; only `bake` wants the graphics card.
# LUCA_DESK is the folder under .lavoro/blend, .lavoro/tmp and .lavoro/foto where it all happens: use your own.
set -e
OUT=$1; FROM=${2:-cut}; D=${LUCA_DESK:-luca}; S=tools/blender/luca; T=.lavoro/tmp/$D; export LUCA_DESK=$D
BL=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}; mkdir -p $OUT $T/raw; go=0
bl() { $BL -b -t ${TH:-4} --factory-startup -P $S/$1 -- ${@:2} 2>&1 | grep -E "Error|line [0-9]|^(CHESS|FOLDS|THIN|MAP)" || true }
for s in cut fall sew bake paint act pack; do
  [[ $s == $FROM ]] && go=1; [[ $go == 0 ]] && continue
  echo "== $s"
  case $s in
    cut) bl 02_patterns.py ;;
    fall) for p in ride walk; do (bl 03_sim.py --pose $p --only jeans --end 90; bl 03_sim.py --pose $p --only polo --end 100) & done; wait ;;
    sew) bl 06_dress.py --pose ride; bl 06_dress.py --pose walk ;;
    bake) for p in ride walk; do bl 07_bake.py --set $p --what normal; bl 07_bake.py --set $p --what ao --samples 32; bl 07_bake.py --set $p --what vertex --objects harness,buttons --samples 32; done ;;
    paint) py=(uv run -q --with numpy --with pillow python $S/maps.py); $py cloth .lavoro/blend/$D $T/maps $T/tex ride walk; $py pack .lavoro/blend/$D $T/maps $T/tex ;;
    act) bl 08_assemble.py; bl 08_assemble.py --what pack; bl 09_actions.py; for w in luca lod1 pack pack_lod1; do bl 10_export.py --what $w; done ;;
    pack) for w in luca:luca:2048 lod1:luca_lod1:1024 pack:backpack:2048 pack_lod1:backpack_lod1:512; do q=(${(s.:.)w}); node tools/assets/luca.mjs $T/raw/$q[1].glb $OUT/$q[2].glb $q[3]; done ;;
  esac
done
