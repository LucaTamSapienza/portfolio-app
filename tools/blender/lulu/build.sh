#!/bin/zsh
# Lulù from nothing to GLB, about two minutes. Run from the root of the repository:
#   tools/blender/lulu/build.sh <sphynx.glb> <curious.glb> <folder with her photographs> <work dir> <out dir> [first step]
# Steps: sources volume skin uv coat dress clips pack far collar. Give one to start from there when only the later ones changed.
# The first two arguments are the models listed in CREDITS.md. PY needs numpy scipy scikit-image trimesh libigl pillow rtree.
set -e
SPHYNX=$1; CURIOUS=$2; PHOTOS=$3; W=$4; OUT=$5; FROM=${6:-sources}
BL=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}; PY=${PY:-python3}; T=tools/blender/lulu
mkdir -p $W/coat $OUT
steps=(sources volume skin uv coat dress clips pack far collar); go=0
bl() { $BL -b --factory-startup -P $T/$1 -- ${@:2} 2>&1 | grep -E "Error|line [0-9]|^(RIG|UV|DRESS|POSE|SIMPLE)" || true }
for s in $steps; do
  [[ $s == $FROM ]] && go=1; [[ $go == 0 ]] && continue
  echo "== $s"
  case $s in
    sources) bl dump_sources.py $SPHYNX $CURIOUS $W; $PY $T/parts.py $W; $PY $T/measures.py $W ;;
    volume) $PY $T/head_volume.py $W/curious_parts.npz $W/head_sdf.npz; $PY $T/compose.py $W; $PY $T/stitch.py $W; bl simplify.py $W 9000 $W/low.npz ;;
    skin) $PY $T/skin.py $W $W/low.npz $W/skin.npz; bl rig.py $SPHYNX $W/skin.npz $W/rig.blend ;;
    uv) bl uv.py $W/rig.blend $W/skin.npz $W/uv.blend; $PY $T/texels.py $W/uv_uv.npz $W/skin.npz $W 2048 ;;
    coat) $PY $T/paint.py $W $PHOTOS $W/coat 2048; $PY $T/iris.py $W/coat/iris.png 512 ;;
    dress) bl dress.py $W/uv.blend $W/skin.npz $W/coat.npz $W/coat $W/lulu.blend ;;
    clips) bl poses.py $W/lulu.blend $W/lulu_act.blend; bl export.py $W/lulu_act.blend $W/raw.glb ;;
    pack) node tools/assets/lulu.mjs $W/raw.glb $OUT/lulu.glb; node tools/assets/lulu.mjs $W/raw.glb $OUT/lulu_lod1.glb 1024 8000 ;;
    far) bl far.py $W/lulu_act.blend $W/coat/coat_tip.png $W/coat   # what she is from the saddle, and the gold out of what she is up close
      node tools/assets/lulu_coat.mjs $OUT/lulu.glb $W/coat/coat_near.png $W/coat/coat_far.png $OUT/lulu.glb
      node tools/assets/lulu_coat.mjs $OUT/lulu_lod1.glb $W/coat/coat_near.png $W/coat/coat_far.png $OUT/lulu_lod1.glb 1024 ;;
    collar) for f in lulu lulu_lod1; do node tools/assets/lulu_collar.mjs $OUT/$f.glb $OUT/$f.glb check; done ;;   # once only: it cuts the fur
  esac
done
