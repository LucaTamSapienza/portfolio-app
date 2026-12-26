"""Where the small life of the street goes, and which way the big pieces look:  python3 places.py OUT.json TURNS.json
OUT: {place: [{type, x, z, yaw}]}, new objects only. TURNS: the props already in the plans that need another yaw, or a step aside.
Everything is checked against roads, walls, buildings, other props and the way through; a bad spot stops the script."""

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
NAMES = ("borgata", "sanlorenzo", "martes", "minerva", "colosseo")
PLAN = {n: json.load(open(ROOT / f"src/world/layouts/{n}.json")) for n in NAMES}
SIZE = {
    "bin": 0.24,
    "sign_no": 0.06,
    "scooter_cover": 0.42,
    "chair": 0.30,
    "crate": 0.28,
    "bag": 0.30,
    "dumpster": 0.60,
    "nasone": 0.30,
    "lamp": 0.1,
    "lamp_wall": 0.1,
    "car": 0.9,
    "scooters": 1.2,
    "van": 1.1,
    "ape": 0.8,
}
r2 = lambda v: round(v, 2)


def seg(p, a, b):
    dx, dz = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / (dx * dx + dz * dz or 1)))
    q = (a[0] + dx * t, a[1] + dz * t)
    return math.dist(p, q), q


def line(p, pts, closed=False):
    pts = list(pts) + ([pts[0]] if closed else [])
    return min((seg(p, a, b) + (i,) for i, (a, b) in enumerate(zip(pts, pts[1:]))), key=lambda t: t[0])


def inside(p, poly):
    r = False
    for a, b in zip(poly, poly[1:] + poly[:1]):
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]:
            r = not r
    return r


flat = lambda road: [(q[0], q[2]) for q in road["pts"]]


def nearest_road(d, p):
    """Distance from the edge of the closest carriageway, and the yaw that looks at it."""
    best = min(((line(p, flat(r))[0] - r["width"] / 2, line(p, flat(r))[1]) for r in d["roads"]), key=lambda t: t[0])
    q = best[1]
    return best[0], math.atan2(q[0] - p[0], q[1] - p[1])


def along(d, road, s, side, off):
    """A point s metres down a road, off metres outside its edge; side +1 is the left of who rides."""
    r = next(r for r in d["roads"] if r["id"] == road)
    P = flat(r)
    k = 0
    while k < len(P) - 2 and s > math.dist(P[k], P[k + 1]):
        s -= math.dist(P[k], P[k + 1])
        k += 1
    a, b = P[k], P[k + 1]
    l = math.dist(a, b)
    t = s / l
    h = math.atan2(b[0] - a[0], b[1] - a[1])
    e = side * (r["width"] / 2 + off)
    return a[0] + (b[0] - a[0]) * t + math.cos(h) * e, a[1] + (b[1] - a[1]) * t - math.sin(h) * e, h


NEW = {n: [] for n in NAMES}


def put(n, t, x, z, yaw):
    d = PLAN[n]
    p = (x, z)
    R = SIZE[t]
    bad = []
    e = nearest_road(d, p)[0]
    if e < R - 0.02:
        bad.append(f"on the road by {R - e:.2f}")
    if min(line(p, [tuple(q) for q in d["route"]])[0], 99) < 1.0 + R:
        bad.append("in the way")
    for b in d["buildings"]:
        if b["style"] != "viaduct" and (inside(p, b["poly"]) or line(p, b["poly"], True)[0] < min(R, 0.22)):
            bad.append("inside " + b.get("id", "?"))
    for w in d["walls"]:
        if len(w["pts"]) > 1 and line(p, w["pts"])[0] < min(R, 0.26) + (w.get("thick") or 0.25) / 2:
            bad.append(f"in a wall ({w['style']})")
    for q in d["props"]:
        k = q["type"].split("_")[0] if q["type"] not in SIZE else q["type"]
        if math.dist(p, (q["x"], q["z"])) < R + SIZE.get(k, 0.15) * (0.8 if k in ("car", "van") else 1):
            bad.append("into " + q["type"])
    for q in NEW[n]:
        if math.dist(p, (q["x"], q["z"])) < (R + SIZE[q["type"]]) * 0.7:
            bad.append("into new " + q["type"])
    if bad:
        print("BAD", n, t, r2(x), r2(z), bad)
    NEW[n].append({"type": t, "x": r2(x), "z": r2(z), "yaw": round(math.atan2(math.sin(yaw), math.cos(yaw)), 3)})
    return not bad


def by(n, road, side, *items):
    """items: (type, s, off, turn). Turn 0 looks at the road, pi/2 more looks back at who arrives."""
    for t, s, off, turn in items:
        x, z, h = along(PLAN[n], road, s, side, off)
        put(n, t, x, z, h - side * math.pi / 2 + turn)


H = math.pi / 2
# edge of the city: one bin, one sign, home has its chair outside, the containers have company
by(
    "borgata",
    "main",
    -1,
    ("sign_no", 37, 0.72, -H),
    ("bin", 88, 0.62, 0.1),
    ("scooter_cover", 124, 0.50, H + 0.06),
    ("bag", 71, 0.60, 0.4),
    ("sign_no", 250, 0.55, -H),
)
put("borgata", "chair", 13.55, 95.1, -1.25)
put("borgata", "crate", 13.95, 96.6, -1.5)
put("borgata", "bag", -8.72, 177.0, 0.3)
put("borgata", "bag", -8.95, 177.62, 2.0)
# San Lorenzo: shops on one side, everything the students leave behind
by(
    "sanlorenzo",
    "scalo",
    1,
    ("sign_no", 82, 0.32, H),
    ("chair", 104.2, 1.72, 0.25),
    ("crate", 103.0, 1.82, 0.08),
    ("crate", 114.6, 1.80, -0.1),
    ("bin", 97.5, 0.42, 0.2),
    ("scooter_cover", 124.5, 1.45, H - 0.05),
    ("bag", 119.2, 1.80, 0.7),
    ("bag", 119.75, 1.72, 2.4),
)
by(
    "sanlorenzo",
    "volsci",
    -1,
    ("bin", 47, 0.42, 0),
    ("chair", 66.5, 1.70, -0.3),
    ("chair", 67.6, 1.72, 0.35),
    ("crate", 71, 1.80, 0.05),
    ("bag", 85, 1.72, 1.0),
    ("sign_no", 92, 0.32, -H),
    ("scooter_cover", 104, 1.40, H + 0.04),
    ("bin", 118, 0.42, 0.3),
)
put("sanlorenzo", "bag", 19.55, 8.55, 0.5)
put("sanlorenzo", "bag", 22.45, 9.1, 1.8)
put("sanlorenzo", "crate", 16.55, 8.6, 0.4)
# the avenue of the office
by("martes", "viale", 1, ("sign_no", 78, 0.34, H), ("bin", 128, 0.45, 0), ("sign_no", 210, 0.34, H), ("bag", 128.7, 0.50, 1.1))
by("martes", "viale", -1, ("bin", 156, 0.55, 0), ("scooter_cover", 233, 0.75, H + 0.05))
# the campus is tidy
by("minerva", "viale", 1, ("bin", 70, 0.5, 0), ("bin", 96, 0.5, 0))
by("minerva", "viale", -1, ("bin", 84, 0.5, 0), ("sign_no", 62, 0.36, -H))
put("minerva", "bin", 22, 145.9, math.pi)
put("minerva", "bin", -22, 145.9, math.pi)
# the terrace in front of the Colosseum
put("colosseo", "bin", 14.2, 160.0, 0.0)
put("colosseo", "bin", -15.2, 160.0, 0.0)

TURN = {n: [] for n in NAMES}
for n in NAMES:
    d = PLAN[n]
    for i, q in enumerate(d["props"]):
        t = q["type"]
        x, z, yaw = q["x"], q["z"], q["yaw"]
        edge, face = nearest_road(d, (x, z))
        why = None
        if t == "lamp":
            yaw, why = face, "arm over the road"
        elif t == "pole":
            yaw, why = q["yaw"] + math.pi, "the trunk leans away from the road, the wires stay where they are"
        elif t == "bollard":
            yaw, why = q["seed"] * 2.399, "it leans: every one its own way"
        elif t == "traffic_light":
            yaw, why = math.pi, "looks at who arrives"
        elif t == "dumpster":
            yaw, why = 0.08, "back to the wall"
            if n == "borgata":  # they stood on the asphalt: up on the pavement, the lid towards the road
                road = next(r for r in d["roads"] if r["id"] == "main")
                _, c, k = line((x, z), flat(road))
                a, b = flat(road)[k], flat(road)[k + 1]
                h = math.atan2(b[0] - a[0], b[1] - a[1])
                e = road["width"] / 2 + 0.68
                x, z, yaw, why = (
                    c[0] - math.cos(h) * e,
                    c[1] + math.sin(h) * e,
                    h + math.pi / 2 + (0.05 if q["seed"] % 2 else -0.07),
                    "off the asphalt, opens towards the road",
                )
        elif t == "nasone" and n == "sanlorenzo":
            z, why = 55.95, "it stood on the cobbles of the road, now on the pavement"
        elif t == "lamp_wall":
            fronts = [b["poly"] for b in d["buildings"] if b["style"] != "viaduct"]
            along_ = (math.cos(face), -math.sin(face))
            why = "plate on the plaster"
            for k in sorted(
                (k * 0.5 for k in range(-12, 13)), key=abs
            ):  # some hung in the air past the last house: slide them back to a wall
                p = (x + along_[0] * k, z + along_[1] * k)
                w = min((line(p, P, True) for P in fronts), key=lambda t: t[0])
                if w[0] < 0.75 and all(math.dist(w[1], c) > 0.9 for P in fronts for c in P):
                    break
            yaw = nearest_road(d, p)[1]
            x, z = w[1][0] + math.sin(yaw) * 0.72, w[1][1] + math.cos(yaw) * 0.72
        if why:
            TURN[n].append(
                {"index": i, "type": t, "x": r2(x), "z": r2(z), "yaw": round(math.atan2(math.sin(yaw), math.cos(yaw)), 3), "why": why}
            )
json.dump(NEW, open(sys.argv[1], "w"), indent=1)
json.dump(TURN, open(sys.argv[2], "w"), indent=1)
print({n: len(v) for n, v in NEW.items()}, {n: len(v) for n, v in TURN.items()})
[print(n, q) for n in NAMES for q in TURN[n] if q["type"] == "lamp_wall"]
