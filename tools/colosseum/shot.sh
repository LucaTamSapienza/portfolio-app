#!/bin/sh
# Checks the types first, so a typo never holds the shared queue.   shot.sh OUTDIR name "query" ...
npx tsc --noEmit || exit 1
exec ${HEAVY:-.lavoro/bin/pesante colosseo-foto --} node tools/colosseum/shot.mjs "$@" 2>&1 | grep -vE "^(pronto|\s|\}|\[\[)" 
