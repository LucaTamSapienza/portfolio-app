#!/bin/zsh
# build.sh <symphony|tweet|old|maxi|car name> <lod> <texture size> <triangles to draw> <out.glb>
# Model, pack the atlas, bake, weather, export, simplify. Every step is a short separate process, so on a shared
# machine the GPU ones can go through a queue: QUEUE="path/to/queue name --" build.sh ...
# FROM=compose starts again from the bakes, when only dirt or colours changed.
set -e
N=$1 L=$2 S=$3 WANT=$4 OUT=$5
H=${0:A:h}; W=${WORK:-.lavoro/tmp/vehicles}; K=${N}_$L; B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
mkdir -p $W ${OUT:h}
run() { perl -e 'alarm 85; exec @ARGV' "$@" 2>&1 | grep -E '^(TRIS|ISL|PACK|BAKED|COMP|GLB|Trace|  File|[A-Za-z]*Error|Error)' || true; }
case $N in symphony|tweet) MAKE=scooter.py;; old|maxi) MAKE=parked.py;; *) MAKE=car.py;; esac
[[ $FROM == compose ]] || {
run $B -b --factory-startup -P $H/$MAKE -- $N --lod $L --save $W/$K.blend
run $B -b $W/$K.blend -P $H/atlas.py -- pack $W/${K}_p.blend --size $S
for m in id pos nor ao; do ${=QUEUE} $H/step.sh $B -b $W/${K}_p.blend -P $H/atlas.py -- bake $W/bake_$K $m --size $S | grep -E "BAKED|rror|File"; done
}
run $B -b $W/${K}_p.blend -P $H/atlas.py -- compose $W/bake_$K $W/${K}_c.blend --size $S --seed $(( $(cksum <<< $N | cut -d' ' -f1) % 97 ))
run $B -b $W/${K}_c.blend -P $H/export.py -- $W/$K.glb --lod $L
# the budget is what gets drawn, repeated wheels included; simplification does not land exactly, so aim twice
pack() { npx -y gltfpack@0.24 -i $W/$K.glb -o $OUT -si $1 -kn -km -ke -noq -v | grep 'draw calls' | tail -1; }
drawn() { sed -E 's/.*, ([0-9]+) triangles.*/\1/' <<< "$1"; }
share() { awk -v w=$WANT -v h=$1 -v k=$2 'BEGIN { s = k * w / h; printf "%.4f", (s > 1 ? 1 : s) }'; }
R=$(pack 1); KEEP=1.0000
for i in 1 2; do D=$(drawn "$R"); (( D > WANT )) && { KEEP=$(share $D $KEEP); R=$(pack $KEEP); }; done
print "$R" "(keep $KEEP)"
[[ $MAKE == car.py && $L == 0 ]] && $H/whole.sh $OUT
ls -la $OUT | awk '{print $5, $NF}'
