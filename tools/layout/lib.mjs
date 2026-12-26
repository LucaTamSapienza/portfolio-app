// Turns the compact drawing of a place into the explicit JSON that both the game and Blender read.
// Map convention: x and z in metres, heading 0 looks along +z, and +x is on the rider's LEFT.
import { union, difference } from "polyclip-ts";
import { readFileSync } from "node:fs";

/** What tools/blender/furniture/places.py decided: `turn` moves things that are already here, `add` brings new ones. */
const STREET = JSON.parse(readFileSync(new URL("./street.json", import.meta.url)));
/** How much room the small things take. */
const FOOT = {
  bin: { r: 0.24 },
  sign_no: { r: 0.05 },
  scooter_cover: { box: [0.36, 0.95] },
  chair: { r: 0.28 },
  crate: { r: 0.3 },
  bag: { r: 0.28 },
  dumpster: { box: [0.93, 0.6] },
};

const r2 = (n) => Math.round(n * 100) / 100;
const r3 = (n) => Math.round(n * 1000) / 1000;
const ring = (pts) => [...pts, pts[0]].map(([x, z]) => [r3(x), r3(z)]);

/** Centripetal Catmull-Rom through [x, z, y] points, resampled at an even step. */
export function curve(points, closed = false, step = 1) {
  const P = points.map(([x, z, y = 0]) => [x, z, y]);
  const n = P.length;
  const at = (i) => (closed ? P[(i + n) % n] : i < 0 ? ext(P[0], P[1]) : i >= n ? ext(P[n - 1], P[n - 2]) : P[i]);
  const ext = (a, b) => a.map((v, k) => 2 * v - b[k]);
  const dense = [];
  const segs = closed ? n : n - 1;
  for (let i = 0; i < segs; i++) {
    const [p0, p1, p2, p3] = [at(i - 1), at(i), at(i + 1), at(i + 2)];
    const d = (a, b) => Math.max(1e-4, Math.hypot(a[0] - b[0], a[1] - b[1])) ** 0.5;
    const t0 = 0,
      t1 = t0 + d(p0, p1),
      t2 = t1 + d(p1, p2),
      t3 = t2 + d(p2, p3);
    for (let j = 0; j < 40; j++) {
      const t = t1 + ((t2 - t1) * j) / 40;
      const L = (a, b, ta, tb) => a.map((v, k) => (v * (tb - t) + b[k] * (t - ta)) / (tb - ta));
      const A1 = L(p0, p1, t0, t1),
        A2 = L(p1, p2, t1, t2),
        A3 = L(p2, p3, t2, t3);
      const B1 = L(A1, A2, t0, t2),
        B2 = L(A2, A3, t1, t3);
      dense.push(L(B1, B2, t1, t2));
    }
  }
  dense.push(closed ? P[0] : P[n - 1]);
  const s = [0];
  for (let i = 1; i < dense.length; i++) s.push(s[i - 1] + Math.hypot(dense[i][0] - dense[i - 1][0], dense[i][1] - dense[i - 1][1]));
  const length = s[s.length - 1];
  const count = Math.max(2, Math.round(length / step));
  const out = [];
  for (let i = 0, k = 0; i <= count; i++) {
    const target = (length * i) / count;
    while (k < s.length - 2 && s[k + 1] < target) k++;
    const f = (target - s[k]) / Math.max(1e-6, s[k + 1] - s[k]);
    out.push(dense[k].map((v, c) => v + (dense[k + 1][c] - v) * f));
  }
  return { pts: out, length, step: length / count, closed };
}

/** Position, tangent and left normal at distance s along a sampled curve. */
export function along(c, s, off = 0) {
  const n = c.pts.length - 1;
  let u = s / c.step;
  if (c.closed) u = ((u % n) + n) % n;
  const i = Math.max(0, Math.min(n - 1, Math.floor(u)));
  const f = u - i;
  const a = c.pts[i],
    b = c.pts[i + 1];
  const p0 = c.pts[Math.max(0, i - 1)],
    p1 = c.pts[Math.min(n, i + 2)];
  let tx = p1[0] - p0[0],
    tz = p1[1] - p0[1];
  const l = Math.hypot(tx, tz) || 1;
  tx /= l;
  tz /= l;
  // left of the direction of travel is +x when heading +z
  const nx = tz,
    nz = -tx;
  return {
    x: a[0] + (b[0] - a[0]) * f + nx * off,
    z: a[1] + (b[1] - a[1]) * f + nz * off,
    y: a[2] + (b[2] - a[2]) * f,
    tx,
    tz,
    nx,
    nz,
    yaw: Math.atan2(tx, tz),
  };
}

export function nearestS(c, x, z) {
  let best = Infinity,
    s = 0;
  c.pts.forEach((p, i) => {
    const d = (p[0] - x) ** 2 + (p[1] - z) ** 2;
    if (d < best) {
      best = d;
      s = i * c.step;
    }
  });
  return s;
}

/** The same line with a point every `step` metres. */
const even = (pts, step) => {
  const s = [0];
  for (let i = 1; i < pts.length; i++) s.push(s[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const L = s[s.length - 1],
    n = Math.max(2, Math.round(L / step)),
    out = [];
  for (let i = 0, k = 0; i <= n; i++) {
    const t = (L * i) / n;
    while (k < s.length - 2 && s[k + 1] < t) k++;
    const f = (t - s[k]) / Math.max(1e-6, s[k + 1] - s[k]);
    out.push([pts[k][0] + (pts[k + 1][0] - pts[k][0]) * f, pts[k][1] + (pts[k + 1][1] - pts[k][1]) * f]);
  }
  return out;
};
const turn = (a, p, b) => {
  const x = Math.atan2(b[0] - p[0], b[1] - p[1]) - Math.atan2(p[0] - a[0], p[1] - a[1]);
  return Math.atan2(Math.sin(x), Math.cos(x));
};

const ribbon = (c, wl, wr, s0 = 0, s1 = c.length) => {
  const L = [],
    R = [];
  const n = Math.max(1, Math.ceil((s1 - s0) / 2));
  for (let i = 0; i <= n; i++) {
    const s = s0 + ((s1 - s0) * i) / n;
    const a = along(c, s, wl),
      b = along(c, s, -wr);
    L.push([a.x, a.z]);
    R.push([b.x, b.z]);
  }
  return [ring([...L, ...R.reverse()])];
};

export class Place {
  constructor(name) {
    this.name = name;
    this.curves = {};
    this.out = {
      name,
      sky: {},
      areas: [],
      roads: [],
      buildings: [],
      walls: [],
      props: [],
      markers: {},
      zones: {},
      portals: {},
      route: [],
      colliders: { segments: [], circles: [], boxes: [] },
    };
    this._roads = {};
    this._walks = [];
    this._squares = [];
    this._cuts = [];
    this._heights = [];
    this._extra = [];
  }
  sky(o) {
    Object.assign(this.out.sky, o);
    return this;
  }

  road(id, o) {
    const c = curve(o.pts, o.closed);
    if (o.profile)
      c.pts.forEach((q, i) => {
        q[2] = o.profile(i * c.step, q[2], c.length);
      }); // heights drawn by hand over the same line
    this.curves[id] = c;
    const w = o.width ?? 5,
      wl = o.walkL ?? 0,
      wr = o.walkR ?? 0;
    this._roads[id] = { surface: o.surface ?? "asphalt", poly: ribbon(c, w / 2, w / 2), w, wl, wr };
    if (wl) this._walks.push(ribbon(c, w / 2 + wl, 0));
    if (wr) this._walks.push(ribbon(c, 0, w / 2 + wr));
    c.pts.forEach(([x, z, y]) => this._heights.push([x, z, y]));
    this.out.roads.push({
      id,
      surface: o.surface ?? "asphalt",
      width: w,
      walkL: wl,
      walkR: wr,
      closed: !!o.closed,
      step: r3(c.step),
      pts: c.pts.map(([x, z, y]) => [r3(x), r3(y), r3(z)]),
      ...(o.lines ? { lines: o.lines } : {}),
    });
    return this;
  }
  square(id, surface, poly, y = null) {
    this._squares.push({ id, surface, poly: [ring(poly)] });
    if (y !== null) poly.forEach(([x, z]) => this._heights.push([x, z, y]));
    return this;
  }
  walk(poly) {
    this._walks.push([ring(poly)]);
    return this;
  }
  hole(poly) {
    this._cuts.push([ring(poly)]);
    return this;
  }
  /** What can be seen from here and everybody recognises: tools/blender/street/gen/landmarks.py. */
  landmark(o) {
    (this.out.landmarks ??= []).push(o);
    return this;
  }
  /** Bumps of open land, in metres over the smooth ground. They die out before anything that was built, and at the edge of the plan. */
  relief(f) {
    this._relief = f;
    return this;
  }
  height(points) {
    points.forEach((p) => this._heights.push(p));
    return this;
  }
  /** The last word on the height of open ground: (x, z, y) => y, asked at every point of the grid. */
  mould(f) {
    this._mould = f;
    return this;
  }

  /** A row of buildings along one side of a road. Lots: { w, d, set, gap, style, floors, ... } */
  row(roadId, side, s0, lots, common = {}) {
    const c = this.curves[roadId],
      rd = this._roads[roadId],
      sg = side === "L" ? 1 : -1;
    const edge = rd.w / 2 + (side === "L" ? rd.wl : rd.wr);
    let s = s0;
    lots.forEach((lot, i) => {
      const o = { d: 11, set: 0, gap: 0, floors: 4, ...common, ...lot };
      s += o.gap;
      const a = along(c, s, sg * (edge + o.set)),
        b = along(c, s + o.w, sg * (edge + o.set));
      const mx = (a.nx + b.nx) / 2,
        mz = (a.nz + b.nz) / 2,
        ml = Math.hypot(mx, mz);
      const nx = (sg * mx) / ml,
        nz = (sg * mz) / ml;
      const poly = [
        [a.x, a.z],
        [b.x, b.z],
        [b.x + nx * o.d, b.z + nz * o.d],
        [a.x + nx * o.d, a.z + nz * o.d],
      ];
      this.building({ id: o.id ?? `${roadId}_${side}${this.out.buildings.length}`, poly, ...o });
      s += o.w;
    });
    return s;
  }
  /** poly[0] to poly[1] is the front; other street fronts go in `fronts` as edge indices. */
  building({ poly, w, d, set, gap, ...o }) {
    this.out.buildings.push({
      style: "umbertino",
      floors: 4,
      seed: this.out.buildings.length + 1,
      fronts: [0],
      ...o,
      poly: poly.map(([x, z]) => [r2(x), r2(z)]),
    });
    if (o.solid !== false) poly.forEach((p, i) => this.segment(p, poly[(i + 1) % poly.length]));
    return this;
  }
  wall(o) {
    const pts = o.road ? this.offsetLine(o.road, o.side, o.from, o.to, o.set ?? 0) : o.pts;
    this.out.walls.push({
      style: "garden",
      h: 2,
      ...o,
      pts: pts.map(([x, z]) => [r2(x), r2(z)]),
      road: undefined,
      side: undefined,
      from: undefined,
      to: undefined,
      set: undefined,
    });
    if (o.solid !== false) for (let i = 1; i < pts.length; i++) this.segment(pts[i - 1], pts[i]);
    return this;
  }
  offsetLine(roadId, side, from, to, set) {
    const c = this.curves[roadId],
      rd = this._roads[roadId],
      sg = side === "L" ? 1 : -1;
    const edge = rd.w / 2 + (side === "L" ? rd.wl : rd.wr) + set,
      n = Math.max(1, Math.ceil(Math.abs(to - from) / 4));
    return Array.from({ length: n + 1 }, (_, i) => {
      const p = along(c, from + ((to - from) * i) / n, sg * edge);
      return [p.x, p.z];
    });
  }
  segment(a, b) {
    this.out.colliders.segments.push([r2(a[0]), r2(a[1]), r2(b[0]), r2(b[1])]);
    return this;
  }

  prop(type, x, z, yaw = 0, o = {}) {
    const { r, box, ...rest } = o;
    this.out.props.push({ type, x: r2(x), z: r2(z), yaw: r3(yaw), seed: this.out.props.length + 1, ...rest });
    if (r) this.out.colliders.circles.push([r2(x), r2(z), r]);
    if (box) this.out.colliders.boxes.push([r2(x), r2(z), box[0], box[1], r3(yaw)]);
    return this;
  }
  /** Props repeated along a road, `off` metres from the carriageway edge (positive is outwards). */
  line(type, roadId, side, from, to, every, off, o = {}) {
    const c = this.curves[roadId],
      rd = this._roads[roadId],
      sg = side === "L" ? 1 : -1;
    let k = 0;
    for (let s = from; s <= to; s += every, k++) {
      if (o.skip?.includes(k)) continue;
      const j = o.jitter ? Math.sin(k * 12.9898 + s) * o.jitter : 0;
      const p = along(c, s + j, sg * (rd.w / 2 + off));
      const { skip, jitter, yaw = 0, kinds, ...rest } = o;
      this.prop(kinds ? kinds[k % kinds.length] : type, p.x, p.z, p.yaw + yaw + (sg < 0 ? 0 : 0), rest);
    }
    return this;
  }
  marker(id, x, z, yaw = 0, o = {}) {
    this.out.markers[id] = { x: r2(x), z: r2(z), yaw: r3(yaw), ...o };
    return this;
  }
  markerOn(id, roadId, s, off = 0, o = {}) {
    const p = along(this.curves[roadId], s, off);
    return this.marker(id, p.x, p.z, p.yaw + (o.turn ?? 0), o);
  }
  zone(id, o) {
    this.out.zones[id] = o;
    return this;
  }
  portal(id, roadId, s, dir, o) {
    const p = along(this.curves[roadId], s);
    this.out.portals[id] = { x: r2(p.x), z: r2(p.z), yaw: r3(p.yaw + (dir < 0 ? Math.PI : 0)), ...o };
    return this;
  }
  /** The way through, on the right-hand lane: pieces of roads in order. */
  route(...parts) {
    const pts = [];
    for (const [id, from, to, off = -1.15] of parts) {
      const c = this.curves[id],
        dir = Math.sign(to - from),
        n = Math.max(1, Math.round(Math.abs(to - from) / 2));
      for (let i = 0; i <= n; i++) {
        const p = along(c, from + ((to - from) * i) / n, off * dir);
        pts.push([p.x, p.z]);
      }
    }
    // smooth the joints so the autopilot never sees a corner
    for (let k = 0; k < 6; k++)
      for (let i = 1; i < pts.length - 1; i++) pts[i] = [0, 1].map((c) => pts[i][c] * 0.5 + (pts[i - 1][c] + pts[i + 1][c]) * 0.25);
    this.out.route = pts.map(([x, z]) => [r2(x), r2(z)]);
    return this;
  }

  /** Bends the way through around whatever stands on it, so nobody ever rides into a parked car. */
  clearRoute(room = 1.15) {
    const { segments, circles, boxes } = this.out.colliders,
      walls = [...segments.map((s) => [...s, 0]), ...circles.map(([x, z, r]) => [x, z, x, z, r])];
    for (const [x, z, hx, hz, yaw] of boxes) {
      const s = Math.sin(yaw),
        c = Math.cos(yaw),
        k = (u, v) => [x + u * c + v * s, z - u * s + v * c],
        q = [k(-hx, -hz), k(hx, -hz), k(hx, hz), k(-hx, hz)];
      q.forEach((p, i) => walls.push([...p, ...q[(i + 1) % 4], 0, x, z]));
    }
    // pavements are for people: the wheels keep off them, and inside a corner that means going round it
    const kerbs = this.out.areas.filter((a) => a.surface === "sidewalk"),
      KERB = 0.85,
      within = (r, x, z) => {
        let c = false;
        for (let i = 0, j = r.length - 1; i < r.length; j = i++)
          if (r[i][1] > z !== r[j][1] > z && x < ((r[j][0] - r[i][0]) * (z - r[i][1])) / (r[j][1] - r[i][1]) + r[i][0]) c = !c;
        return c;
      };
    const offKerb = (p) => {
      let best = 9,
        bx = 0,
        bz = 0;
      for (const a of kerbs)
        for (const r of [a.outer, ...a.holes])
          for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
            const [ax, az] = r[j],
              dx = r[i][0] - ax,
              dz = r[i][1] - az,
              t = Math.max(0, Math.min(1, ((p[0] - ax) * dx + (p[1] - az) * dz) / (dx * dx + dz * dz || 1))),
              ox = p[0] - ax - dx * t,
              oz = p[1] - az - dz * t,
              d = Math.hypot(ox, oz);
            if (d < best) {
              best = d;
              bx = ox;
              bz = oz;
            }
          }
      const on = kerbs.some((a) => within(a.outer, ...p) && !a.holes.some((h) => within(h, ...p))),
        lack = on ? KERB + best : KERB - best;
      if (lack <= 0 || best < 1e-6) return;
      const k = ((on ? -1 : 1) * lack * 0.35) / best;
      p[0] += bx * k;
      p[1] += bz * k;
    };
    let pts = even(this.out.route, 1.5);
    const tight = 1 / 9;
    // corners open up first, so a scooter can take them without stopping
    const open = (times) => {
      for (let it = 0; it < times; it++) {
        let worst = 0;
        for (let i = 1; i < pts.length - 1; i++) {
          const [a, p, b] = [pts[i - 1], pts[i], pts[i + 1]],
            l = (Math.hypot(p[0] - a[0], p[1] - a[1]) + Math.hypot(b[0] - p[0], b[1] - p[1])) / 2 || 1,
            t = Math.abs(turn(a, p, b)) / l;
          worst = Math.max(worst, t);
          if (t > tight * 0.8)
            for (let k = Math.max(1, i - 3); k <= Math.min(pts.length - 2, i + 3); k++)
              for (const c of [0, 1]) pts[k][c] += ((pts[k - 1][c] + pts[k + 1][c]) / 2 - pts[k][c]) * 0.5;
        }
        if (worst < tight) break;
        if (it % 40 === 39) pts = even(pts, 1.5);
      }
      pts = even(pts, 1.5);
    };
    open(900);
    const home = pts.map((p) => [...p]);
    for (let it = 0; it < 260; it++) {
      for (let i = 1; i < pts.length - 1; i++) {
        const p = pts[i];
        for (const w of walls) {
          const dx = w[2] - w[0],
            dz = w[3] - w[1],
            l2 = dx * dx + dz * dz,
            f = l2 ? Math.max(0, Math.min(1, ((p[0] - w[0]) * dx + (p[1] - w[1]) * dz) / l2)) : 0;
          let ox = p[0] - w[0] - dx * f,
            oz = p[1] - w[1] - dz * f;
          const d = Math.hypot(ox, oz) || 1e-6,
            lack = room + w[4] - d;
          if (lack <= 0) continue;
          // out of a box always means away from its centre
          if (w.length > 5 && (p[0] - w[5]) * ox + (p[1] - w[6]) * oz < 0) {
            ox = -ox;
            oz = -oz;
          }
          p[0] += (ox / d) * lack * 0.35;
          p[1] += (oz / d) * lack * 0.35;
        }
        offKerb(p);
      }
      if (it < 235)
        for (let i = 1; i < pts.length - 1; i++)
          for (const c of [0, 1]) pts[i][c] += (home[i][c] - pts[i][c]) * 0.01 + ((pts[i - 1][c] + pts[i + 1][c]) / 2 - pts[i][c]) * 0.42;
    }
    this.out.route = pts.map((p) => p.map(r2));
  }

  furnish({ turn = [], add = [] } = {}) {
    const { circles, boxes } = this.out.colliders,
      find = (l, p) => l.findIndex((c) => Math.hypot(c[0] - p.x, c[1] - p.z) < 0.02);
    for (const [i, type, x, z, yaw] of turn) {
      const p = this.out.props[i];
      if (p?.type !== type) throw new Error(`${this.name}: prop ${i} is ${p?.type}, not ${type}`);
      const c = find(circles, p),
        b = find(boxes, p);
      if (c >= 0) circles[c] = [x, z, circles[c][2]];
      if (b >= 0) boxes[b] = [x, z, ...(FOOT[type]?.box ?? boxes[b].slice(2, 4)), yaw];
      Object.assign(p, { x, z, yaw });
    }
    for (const [type, x, z, yaw] of add) this.prop(type, x, z, yaw, FOOT[type]);
  }

  /** Takes away what stood where something else has come to be, once everything has its number. */
  clear(test) {
    this._gone = test;
    return this;
  }

  build() {
    const o = this.out,
      bySurface = {};
    for (const r of Object.values(this._roads)) (bySurface[r.surface] ??= []).push(r.poly);
    for (const s of this._squares) (bySurface[s.surface] ??= []).push(s.poly);
    const cut = this._cuts.length ? union(...this._cuts) : null;
    let taken = null;
    const push = (surface, multi) =>
      multi.forEach((poly) =>
        o.areas.push({
          surface,
          outer: poly[0].slice(0, -1).map((p) => p.map(r3)),
          holes: poly.slice(1).map((h) => h.slice(0, -1).map((p) => p.map(r3))),
        }),
      );
    // earlier surfaces win where two overlap: draw the most precious first
    for (const [surface, polys] of Object.entries(bySurface)) {
      let u = union(...polys);
      if (taken) u = difference(u, taken);
      if (cut) u = difference(u, cut);
      push(surface, u);
      taken = taken ? union(taken, u) : u;
    }
    if (this._walks.length) {
      let w = union(...this._walks);
      if (taken) w = difference(w, taken);
      if (cut) w = difference(w, cut);
      push("sidewalk", w);
    }

    // small things come after the way through: their places were chosen outside it
    this.clearRoute();
    this.furnish(STREET[this.name]);
    if (this._gone)
      for (const p of o.props.filter(this._gone)) {
        o.props.splice(o.props.indexOf(p), 1);
        for (const l of [o.colliders.circles, o.colliders.boxes]) {
          const i = l.findIndex((c) => Math.hypot(c[0] - p.x, c[1] - p.z) < 0.02);
          if (i >= 0) l.splice(i, 1);
        }
      }

    // ground height on a 2 m grid, from the road profiles
    const all = [...this._heights, ...o.buildings.flatMap((b) => b.poly.map((p) => [...p, null]))];
    const pad = 14,
      xs = all.map((p) => p[0]),
      zs = all.map((p) => p[1]);
    const x0 = Math.floor(Math.min(...xs) - pad),
      z0 = Math.floor(Math.min(...zs) - pad),
      step = 2;
    const nx = Math.ceil((Math.max(...xs) + pad - x0) / step) + 1,
      nz = Math.ceil((Math.max(...zs) + pad - z0) / step) + 1;
    const data = [];
    const H = this._heights;
    const flat = H.every((h) => Math.abs(h[2] - H[0][2]) < 1e-3);
    for (let j = 0; j < nz; j++)
      for (let i = 0; i < nx; i++) {
        if (flat) {
          data.push(r3(H[0][2]));
          continue;
        }
        const x = x0 + i * step,
          z = z0 + j * step;
        let sw = 0,
          sy = 0;
        for (const [hx, hz, hy] of H) {
          const d2 = (hx - x) ** 2 + (hz - z) ** 2 + 0.15;
          const w = 1 / d2 ** 2;
          sw += w;
          sy += w * hy;
        }
        data.push(r3(sy / sw));
      }
    if (this._mould)
      for (let j = 0; j < nz; j++)
        for (let i = 0; i < nx; i++) data[j * nx + i] = r3(this._mould(x0 + i * step, z0 + j * step, data[j * nx + i]));
    if (this._relief) {
      const near = (x, z, l, shut) => {
        let m = 1e9;
        for (let i = shut ? 0 : 1, k = l.length; i < k; i++) {
          const a = l[(i + k - 1) % k],
            b = l[i],
            dx = b[0] - a[0],
            dz = b[1] - a[1],
            t = Math.max(0, Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz || 1)));
          m = Math.min(m, Math.hypot(a[0] + dx * t - x, a[1] + dz * t - z));
        }
        return m;
      };
      const inside = (x, z, l) => {
        let c = false;
        for (let i = 0, j = l.length - 1; i < l.length; j = i++)
          if (l[i][1] > z !== l[j][1] > z && x < ((l[j][0] - l[i][0]) * (z - l[i][1])) / (l[j][1] - l[i][1]) + l[i][0]) c = !c;
        return c;
      };
      const solid = [
        ...o.areas.map((a) => [a.outer, true]),
        ...o.buildings.map((b) => [b.poly, true]),
        ...o.walls.map((w) => [w.pts, false]),
      ];
      for (let j = 0; j < nz; j++)
        for (let i = 0; i < nx; i++) {
          const x = x0 + i * step,
            z = z0 + j * step,
            up = this._relief(x, z);
          if (!up) continue;
          let d = Math.min(i, j, nx - 1 - i, nz - 1 - j) * step + 1.2;
          for (const [l, shut] of solid) d = Math.min(d, shut && inside(x, z, l) ? 0 : near(x, z, l, shut));
          const k = Math.max(0, Math.min(1, (d - 1.2) / 5));
          data[j * nx + i] = r3(data[j * nx + i] + up * k * k * (3 - 2 * k));
        }
    }
    o.height = { x0, z0, step, nx, nz, data };
    o.bounds = [x0, z0, x0 + (nx - 1) * step, z0 + (nz - 1) * step];
    const y = (x, z) => sampleHeight(o.height, x, z);
    o.buildings.forEach((b) => {
      b.y = r2(Math.min(...b.poly.map((p) => y(...p))));
    });
    o.props.forEach((p) => {
      p.y ??= r2(y(p.x, p.z));
    });
    Object.values(o.markers).forEach((m) => {
      m.y ??= r2(y(m.x, m.z));
    });
    Object.values(o.portals).forEach((m) => {
      m.y ??= r2(y(m.x, m.z));
    });
    return o;
  }
}

export function sampleHeight(h, x, z) {
  const u = Math.max(0, Math.min(h.nx - 1.001, (x - h.x0) / h.step)),
    v = Math.max(0, Math.min(h.nz - 1.001, (z - h.z0) / h.step));
  const i = Math.floor(u),
    j = Math.floor(v),
    f = u - i,
    g = v - j,
    at = (a, b) => h.data[b * h.nx + a];
  return (at(i, j) * (1 - f) + at(i + 1, j) * f) * (1 - g) + (at(i, j + 1) * (1 - f) + at(i + 1, j + 1) * f) * g;
}
