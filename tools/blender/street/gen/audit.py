"""What a mason would never do. Every front of every place says here where its openings, slabs, pipes and boxes are, and the
street is not built until none of these is true: a door onto the void, a slab cut under a door, a balcony nobody can step out
on, a box hung across a corner, an opening or a pipe."""
import numpy as np

SIDE, FLUSH = .28, .10      # how far a slab goes past its door on each side, and how far their floors may differ

class Front:
    """One side of a building in its own metres: `u` along the wall, `y` the height. Whoever builds it writes down what it is made of."""
    def open(s, S, name, w, ground):
        s.name, s.w, s.ground = name, w, ground; s.levels, s.slabs, s.trims, s.pipes, s.hung, s.queue, s.voids = [], [], [], [], [], [], []; S.fronts.append(s); return s
    def note(s, build, u, y, scale=1.0, name=""):
        """Pieces that take room on a wall carry it with them: `reach` = (left, right, foot, head), `role` = trim, pipe or box."""
        r = getattr(build, "reach", None)
        if r is None: return
        k = np.broadcast_to(np.asarray(scale, float), 3); box = (u + r[0] * k[0], u + r[1] * k[0], y + r[2] * k[1], y + r[3] * k[1]); {"trim": s.trims, "pipe": s.pipes}.get(getattr(build, "role", "box"), s.hung).append((*box, name))
    def bars(s): return [h[:4] for h in s.holes] + [t[:4] for t in s.trims] + [p[:4] for p in s.pipes]
    def free(s, box, room=.0, others=True): a, b, c, d = box; return a >= .04 and b <= s.w - .04 and not any(a - room < q[1] and b + room > q[0] and c - room < q[3] and d + room > q[2] for q in s.bars() + ([h[:4] for h in s.hung] if others else []))
    def hang(s, name, build, u, y, o=0.0, **k): k.setdefault("seed", float(s.S.rng.random())); s.queue.append((name, build, u, y, o, k))
    def settle(s):
        """Once the pipes and the frames are there, every box slides along the wall to the nearest place that is free, or is not hung at all."""
        for name, build, u, y, o, k in s.queue:
            r = build.reach
            for d in sorted(np.arange(-1.5, 1.51, .06), key=abs):
                if s.free((u + d + r[0], u + d + r[1], y + r[2], y + r[3]), .05): s.part(name, build, u + d, y, o, **k); break
        s.queue = []

def reach(l, r, lo, hi, role="box"):
    def mark(f): f.reach, f.role = (l, r, lo, hi), role; return f
    return mark

def faults(fronts):
    out = []
    for f in fronts:
        doors = [h for h in f.holes if any(abs(h[2] - l) < .13 for l in f.levels) and h[2] > f.ground + 1.6]
        for h in doors:
            under = [s for s in f.slabs if abs(s[2] - h[2]) < FLUSH and s[0] < h[1] and s[1] > h[0]]
            if not under: out.append(f"{f.name}: the door at u {h[0]:.2f}, height {h[2]:.2f} opens onto the void")
            elif not any(s[0] <= h[0] - SIDE and s[1] >= h[1] + SIDE for s in under): out.append(f"{f.name}: the slab at {under[0][0]:.2f}..{under[0][1]:.2f} does not pass the door {h[0]:.2f}..{h[1]:.2f}, height {h[2]:.2f}")
        for s in f.slabs:
            if not any(abs(s[2] - h[2]) < FLUSH and s[0] < h[0] and s[1] > h[1] for h in doors): out.append(f"{f.name}: nobody can step out on the balcony {s[0]:.2f}..{s[1]:.2f}, height {s[2]:.2f}")
        for v in f.voids:      # where there is no wall, whatever was meant for the wall floats
            for q in f.bars():
                if q[0] < v[1] - .01 and q[1] > v[0] + .01 and q[2] < v[3] - .01 and q[3] > v[2] + .01: out.append(f"{f.name}: something at u {q[0]:.2f}..{q[1]:.2f}, height {q[2]:.2f} hangs where the wall is open")
        for b in f.hung:
            if b[0] < 0 or b[1] > f.w: out.append(f"{f.name}: {b[4]} hangs over the corner, u {b[0]:.2f}..{b[1]:.2f} of {f.w:.2f}")
            for q in f.bars():
                if b[0] < q[1] - .005 and b[1] > q[0] + .005 and b[2] < q[3] - .005 and b[3] > q[2] + .005: out.append(f"{f.name}: {b[4]} at u {b[0]:.2f}, height {b[2]:.2f} straddles something {q[0]:.2f}..{q[1]:.2f}"); break
    return out
def wires(S):
    """A wire starts from something and ends at something, and between the two it sags."""
    from shapely.geometry import Polygon, Point
    out = []; walls = [Polygon(b["poly"]) for b in S.plan.d["buildings"]]; name = lambda p: "%.1f, %.1f, %.1f" % tuple(p)
    for A, B, sag in S.wires:
        L = float(np.linalg.norm(B - A))
        if not .008 * L <= sag <= .06 * L: out.append(f"wire from {name(A)}: {sag:.2f} m of belly over {L:.1f}")
        for e in (A, B):
            pole = any(np.hypot(e[0] - p[0], e[2] - p[2]) < .2 and e[1] < p[1] + .1 for p in S.poles); hook = any(np.linalg.norm(e - h) < .3 for h in S.hooks)
            if not pole and not hook: out.append(f"wire: the end at {name(e)} is tied to nothing")
            if hook and min(w.exterior.distance(Point(e[0], e[2])) for w in walls) > .35: out.append(f"wire: the hook at {name(e)} is not on a wall")
    return out
def check(S):
    bad = faults(S.fronts) + wires(S); print(f"wires: {len(S.wires)}, hooks: {len(S.hooks)}"); print(f"audit: {len(S.fronts)} fronts, {sum(len(f.slabs) for f in S.fronts)} balconies, {sum(len(f.hung) for f in S.fronts)} boxes, {len(bad)} faults")
    if bad: raise SystemExit("\n".join(bad[:60]))
