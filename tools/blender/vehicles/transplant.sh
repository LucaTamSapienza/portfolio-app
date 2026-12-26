#!/bin/zsh
# transplant.sh <name> <folder of downloads> <out folder> : a real car on our axes, close up and from across the road. Processor only, about a minute
set -e
H=${0:A:h}; N=$1 SRC=$2 OUT=$3 W=${WORK:-.lavoro/tmp/vehicles}; B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}; mkdir -p $W $OUT
said=$($B -b --factory-startup -P $H/transplant.py -- $N --src $SRC --out $W 2>&1 | grep -E '^(TRIS|GUARD|Trace|  File|[A-Za-z]*Error|Error)' || true); print -r -- $said | cut -c1-600; [[ $said == *TRIS* ]] || exit 1
pack() { npx -y gltfpack@0.24 -i $1 -o $2 -si $3 ${=4} -kn -km -ke -noq -cc -v | grep 'draw calls' | tail -1; }
for l in 0 1; do
  want=${${:-"${NEAR:-30000} ${FAR:-8000}"}[(w)$((l + 1))]}; o=$OUT/car_$N; [[ $l == 1 ]] && o=${o}_lod1
  how=''; [[ $l == 1 ]] && how='-se 0.02'
  s=1; for i in 1 2 3; do r=$(pack $W/${N}_$l.glb $o.glb $s "$how"); d=$(sed -E 's/.*, ([0-9]+) triangles.*/\1/' <<< "$r"); (( d <= want * 1.05 )) && break; s=$(awk -v s=$s -v w=$want -v d=$d 'BEGIN { printf "%.4f", s * w / d }'); done
  print "$o $r keep $s $(stat -f %z $o.glb) bytes"
done
$H/whole.sh $OUT/car_$N.glb
