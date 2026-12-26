#!/bin/zsh
# All the trees from nothing, about a minute of work:   tools/blender/trees/build.sh [work dir] [out dir]
# Needs Blender, uv, basisu. Bark photographs (Poly Haven, CC0: pine_bark, bark_platanus, chinese_cedar_bark) as <id>_c|n|r|h.jpg in $BARKS.
# HEAVY is put before whatever wants the graphics card, so heavy jobs can queue.
set -e; cd "${0:A:h}/../../.."; H=tools/blender/trees; T=${1:-.lavoro/tmp/verde}; OUT=${2:-.lavoro/assets/props}; BARKS=${BARKS:-.lavoro/scarichi/verde-cortecce}
BLENDER=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}; py() { uv run -q --with numpy --with scipy --with pillow python "$@" }; b() { ${=HEAVY} $BLENDER -b --factory-startup -P "$@" }
mkdir -p $T $OUT
py $H/species.py $T/trees.npz & py $H/barks.py $BARKS $T & b $H/sprays.py -- $T 48 & wait
py $H/compose.py $T; b $H/far.py -- $T/trees.npz $T 48; py $H/compose.py $T; py $H/assemble.py $T/trees.npz $T/far.json $T/trees.glb; node tools/assets/trees.mjs $T $OUT
