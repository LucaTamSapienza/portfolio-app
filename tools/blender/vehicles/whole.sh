#!/bin/zsh
# whole.sh car.glb... : unpacks copies and asks whole.py whether every wheel can be seen whole
H=${0:A:h}; W=$(mktemp -d); B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
for f in $@; do npx -y gltfpack@0.24 -i $f -o $W/${f:t} -noq -kn -km -ke > /dev/null || exit 1; done
$B -b --factory-startup -P $H/whole.py -- $W/*.glb 2>&1 | grep -E '^(WHOLE|Trace|  File|[A-Za-z]*Error)'; exit ${pipestatus[1]}
