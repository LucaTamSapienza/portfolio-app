#!/bin/sh
# Python with the few libraries the generator needs, pinned, without installing anything in the project.
export PYTHONPATH="$(dirname "$0")"
exec uv run -q --no-project --with numpy==2.5.5 --with scipy==1.18.1 --with shapely==2.2.0 --with pillow==13.0.0 --with mapbox-earcut --with fast-simplification==0.2.0 python "$@"
