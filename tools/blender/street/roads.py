"""The painting of the roads alone, for a level that is already there: no geometry, no light. roads.py <place> <level.json> <out dir>"""

import json, sys
from pathlib import Path
from gen.ground import painting, save_road
from gen.plan import Plan

if __name__ == "__main__":
    place, level, out = sys.argv[1], json.loads(Path(sys.argv[2]).read_text()), Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    save_road(painting(Plan(place), [tuple(r) for r in level["road"]["strips"]]), out)
