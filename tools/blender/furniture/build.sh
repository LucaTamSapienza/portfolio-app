#!/bin/zsh
# build.sh <out folder>     every step is a short separate process; the one on the graphics card can go through a queue:
# QUEUE="path/to/queue name --" build.sh .lavoro/assets/props          FROM=paint starts again from the bake, when only dirt changed
set -e
H=${0:A:h}; W=${WORK:-.lavoro/tmp/furniture}; B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}; S=${SIZE:-2048}; mkdir -p $W $1
say() { grep -E '^(TRIS|PACK|RASTER|BUILT|BAKED|COVER|PAINT|SHEETS|GLB|Trace|  File|[A-Za-z]*Error|Error)' || true; }
[[ -f $W/cover.npz ]] || nice $B -b -t 6 --factory-startup -P $H/cover.py -- ${SCOOTER:-.lavoro/assets/vehicles/scooter_lod1.glb} $W/cover.npz 2>&1 | say
[[ $FROM == paint ]] || { nice $B -b -t 4 --factory-startup -P $H/build.py -- $W --size $S 2>&1 | say; ${=QUEUE} $B -b $W/scene.blend -P $H/ao.py -- $W --size $S 2>&1 | say; }
nice $H/../street/uvrun.sh $H/paint.py $W 2>&1 | say
[[ $FROM == paint || -z $PREVIEW ]] || exit 0
[[ -n $PREVIEW ]] || nice $H/../street/uvrun.sh $H/glb.py $W $1 2>&1 | say
