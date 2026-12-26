#!/bin/sh
# Her drawings, her neck and her build, on both versions: coat.sh <lulu_act.blend> <coat_tip.png> <folder of the two files as they are> <work> <out>
set -e; B=/Applications/Blender.app/Contents/MacOS/Blender; mkdir -p "$4" "$5"
[ -n "$KEEP" ] || $B -b --factory-startup -P tools/blender/lulu/far.py -- "$1" "$2" "$4" 2>&1 | grep -E "Error|line [0-9]|COAT"
for f in lulu lulu_lod1; do
  [ $f = lulu ] && px=2048 || px=1024
  node tools/assets/lulu_coat.mjs "$3/$f.glb" "$4/coat_near.png" "$4/coat_far.png" "$4/$f.glb" $px
  node tools/assets/lulu_neck.mjs "$4/$f.glb" "$4/$f.glb"; node tools/assets/lulu_shape.mjs "$4/$f.glb" "$5/$f.glb"; rm "$4/$f.glb"
done
