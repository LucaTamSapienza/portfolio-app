#!/bin/sh
# Python with the few libraries the sculptor needs, pinned, without installing anything in the project.
export PYTHONPATH="$(dirname "$0")" NUMBA_CACHE_DIR="${TMPDIR:-/tmp}/colosseum-numba" NUMBA_NUM_THREADS="${THREADS:-5}"
exec uv run -q --no-project --with numpy --with numba==0.68.1 --with scipy --with scikit-image==0.26.0 --with xatlas --with fast-simplification --with pillow python "$@"
