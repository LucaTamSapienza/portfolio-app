#!/bin/zsh
# transplant.sh <name> <folder of downloads> <out folder> : a real car on our axes, close up and from across the road. Processor only, about a minute
set -e
H=${0:A:h}; N=$1 SRC=$2 OUT=$3 W=${WORK:-.lavoro/tmp/vehicles}; B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}; mkdir -p $W $OUT
said=$($B -b --factory-startup -P $H/transplant.py -- $N --src $SRC --out $W 2>&1 | grep -E '^(TRIS|GUARD|Trace|  File|[A-Za-z]*Error|Error)' || true); print -r -- $said | cut -c1-600; [[ $said == *TRIS* ]] || exit 1
# how far the shape may move, as a share of the car, near and far. Not how many triangles: gltfpack takes the same share from every material, and the doors, which have few, folded like paper
case $N in five) E=(0.00015 0.001);; round) E=(0.0003 0.0012);; *) E=(0.0015 0.002);; esac
for l in 0 1; do
  o=$OUT/car_$N; [[ $l == 1 ]] && o=${o}_lod1
  r=$(npx -y gltfpack@0.24 -i $W/${N}_$l.glb -o $o.glb -si 0.05 -se $E[l+1] -kn -km -ke -noq -cc -v | grep 'draw calls' | tail -1); print "$o $r $(stat -f %z $o.glb) bytes"
done
$H/whole.sh $OUT/car_$N.glb
