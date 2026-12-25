#!/bin/sh
# bake.sh DIR samples pass [pass ...]   one short job: each pass takes a few seconds
D=$1; N=$2; shift 2; HERE=$(dirname "$0"); BL=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
for p in "$@"; do case $p in inside|probes_inside) n=32;; probes*) n=$((N * 8));; lamps) n=$((N * 2));; *) n=$N;; esac; "$BL" -b --factory-startup -P "$HERE/bake.py" -- "$D" "$p" "$n" 2>&1 | grep -E "^BAKE|Error|Traceback|line "; done
