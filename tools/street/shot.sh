#!/bin/sh
# Checks the types first, so a typo never holds the shared queue.   shot.sh OUTDIR name "query" ...
npx tsc --noEmit || exit 1
exec ${HEAVY:-.lavoro/bin/pesante strade --} node tools/street/shot.mjs "$@" 2>&1 | grep -vE "^(pronto|\s|\}|\[\[)" 
