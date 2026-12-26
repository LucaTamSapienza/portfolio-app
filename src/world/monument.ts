// The Colosseum set in its place: its light falls on the street and on whoever rides by, it lies in the puddles and slides over the paint.
import { Color, Vector3, type BufferAttribute, type Matrix3, type Mesh } from "three/webgpu";
import { tintOf, type Look, type Soft } from "../core/matter.ts";
import type { Game } from "../game.ts";
import { loadColosseum } from "./colosseum.ts";
import { HaloSheet } from "./halo.ts";
import type { Place } from "./place.ts";
import { stopped } from "./street/light.ts";

const MIX = new Color();
/** How much of the light around an edge of the scooter gives back: warm, as from the arches. */
const EDGE = new Color(0.11, 0.085, 0.06);
/** The stretch of ground where its lamps are felt. */
const YARD: [number, number, number, number] = [-150, -30, 150, 180];
/** How high the light of an arch seems to hang for whoever stands on the road, how much of it he stops (the arches at its sides give the rest), and how wide it is a metre away. */
const HANGS = 5.4,
  STOPS = 0.88,
  WIDE = 0.05;

/** Two corners of each parapet are broken off (gen/parapet.py), and the light in there was baked inside the plain slab behind: black. The coping is made whole
 *  again, every point of the gap from the same line of the stone at its two sides, with their light. */
function mend(p: Place) {
  const level = p.level;
  if (!level) return;
  for (const w of p.plan.walls) {
    if (w.style !== "travertine" || w.h < 0.6) continue;
    const P = w.pts,
      S = [0];
    for (let i = 1; i < P.length; i++) S.push(S[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]));
    const all = S[S.length - 1],
      half = (w.thick ?? 0.45) / 2;
    for (const at of [all * 0.31 + 1.7, all * 0.74 + 0.6]) {
      let i = 0;
      while (i < S.length - 2 && S[i + 1] <= at) i++;
      const l = S[i + 1] - S[i],
        tx = (P[i + 1][0] - P[i][0]) / l,
        tz = (P[i + 1][1] - P[i][1]) / l,
        cx = P[i][0] + tx * (at - S[i]),
        cz = P[i][1] + tz * (at - S[i]);
      level.root.traverse((o) => {
        const m = o as Mesh;
        if (!m.isMesh || !/^farbrail/.test(m.name)) return;
        const g = m.geometry,
          q = g.attributes.position as BufferAttribute,
          n = g.attributes.normal as BufferAttribute,
          u = g.attributes.spot as BufferAttribute,
          near: { k: number; s: number; y: number }[] = [];
        let top = -99;
        for (let k = 0; k < q.count; k++) {
          const x = q.getX(k) - cx,
            z = q.getZ(k) - cz,
            s = x * tx + z * tz;
          if (Math.abs(s) > 1.7 || Math.abs(x * tz - z * tx) > half + 0.25) continue;
          const y = q.getY(k);
          near.push({ k, s, y });
          if (Math.abs(s) < 0.2) top = Math.max(top, y);
        }
        // the lid is the last hand of it; along the lid the light runs one way on its sheet, across it the other
        const lid = near.filter((v) => v.y > top - 0.24);
        if (lid.length < 20) return;
        let a = 0,
          b = 0;
        for (const v of lid)
          for (const e of lid.slice(0, 40)) {
            const d = Math.abs(v.s - e.s);
            if (d < 0.5) continue;
            a += Math.abs(u.getX(v.k) - u.getX(e.k));
            b += Math.abs(u.getY(v.k) - u.getY(e.k));
          }
        const line = (k: number) => (a > b ? u.getY(k) : u.getX(k));
        const left = lid.filter((v) => v.s < -0.95),
          right = lid.filter((v) => v.s > 0.95),
          pick = (l: typeof lid, k: number) => {
            let best = -1,
              d = 0.0012;
            for (const e of l) {
              const c = Math.abs(line(e.k) - line(k));
              if (c < d) {
                d = c;
                best = e.k;
              }
            }
            return best;
          };
        for (const v of lid) {
          if (Math.abs(v.s) > 0.9) continue;
          const A = pick(left, v.k),
            B = pick(right, v.k);
          if (A < 0 || B < 0) continue;
          const along = (k: number) => (q.getX(k) - cx) * tx + (q.getZ(k) - cz) * tz,
            t = (v.s - along(A)) / (along(B) - along(A)),
            mix = (x: number, y: number) => x + (y - x) * t,
            from = t < 0.5 ? A : B;
          const x = mix(q.getX(A), q.getX(B)),
            y = mix(q.getY(A), q.getY(B)),
            z = mix(q.getZ(A), q.getZ(B));
          if (Math.hypot(x - q.getX(v.k), y - q.getY(v.k), z - q.getZ(v.k)) < 0.028) continue;
          q.setXYZ(v.k, x, y, z);
          n.setXYZ(v.k, n.getX(from), n.getY(from), n.getZ(from));
          u.setXY(v.k, u.getX(from), u.getY(from));
        }
        q.needsUpdate = n.needsUpdate = u.needsUpdate = true;
      });
    }
  }
}

export async function monument(g: Game, p: Place): Promise<boolean> {
  if (!(await g.assets.has("colosseum/colosseum.json"))) return false;
  mend(p);
  const water = () => (g.mirror && (g.mirror.on.value as number) > 0 ? g.mirror.y : null),
    C = await loadColosseum({ ktx2: g.assets.ktx2, kit: g.kit, camera: g.rig.camera, light: g.stage.tier.lod === 1, water });
  C.lamp.value = 1.25;
  const fine = g.stage.tier.lod !== 1,
    halo = new HaloSheet(g.stage.renderer, C.pool, YARD, C.cool.value, fine ? 1280 : 640, fine ? 896 : 448, C.facade);
  if (p.level) p.level.light.halo = halo;
  const K = C.knobs,
    was = new Float32Array(C.levels.length).fill(-1),
    v = new Vector3();
  let rest = 0,
    force = 0;
  p.watch.push(() => {
    C.update(0);
    if (rest-- > 0) return;
    const now = C.lamp.value + K.fans.value + K.throws.value + K.veil.value;
    if (Math.abs(now - force) > 0.02) (was.fill(-1), (force = now));
    for (let i = 0; i < was.length; i++)
      if (Math.abs(was[i] - C.levels[i]) > 2e-3) {
        was.set(C.levels);
        halo.draw();
        rest = 1;
        return;
      }
  });
  // Whoever stands in that light throws a shadow away from it: people, posts, barriers, whoever rides past. The wall is an ellipse, and the light comes straight out of it
  const toward = new Vector3(),
    reach = fine ? 56 : 36;
  stopped.value = STOPS;
  p.watch.push((x, z) => {
    const b = C.bayNear(x, z),
      [q] = [C.bayAt(b.i + 1), C.bayAt(b.i - 1)].sort((a, c) => Math.hypot(a.x - x, a.z - z) - Math.hypot(c.x - x, c.z - z)),
      ex = q.x - b.x,
      ez = q.z - b.z,
      t = Math.min(0.5, Math.max(0, ((x - b.x) * ex + (z - b.z) * ez) / (ex * ex + ez * ez)));
    const nx = b.nx + (q.nx - b.nx) * t,
      nz = b.nz + (q.nz - b.nz) * t,
      n = Math.hypot(nx, nz),
      away = ((x - b.x) * nx + (z - b.z) * nz) / n,
      e = Math.min(0.8, Math.max(0.3, Math.atan2(HANGS, away + 2)));
    g.air.shadow.flood(toward.set((-nx / n) * Math.cos(e), Math.sin(e), (-nz / n) * Math.cos(e)), reach, WIDE);
  });
  // whoever stands about by the arches is lit by them too, and keeps the light of the street underneath
  const base = new WeakMap<Soft, Matrix3[]>(),
    twelve = Array.from({ length: 12 }, () => new Color()),
    P = new Vector3();
  let last = 0;
  const crowd = () =>
    p.root.traverse((o) => {
      const s = o.userData.soft as Soft | undefined;
      if (!s || !(o as Mesh).isMesh) return;
      const e = o.matrixWorld.elements,
        b = C.bayNear(e[12], e[14]);
      if ((e[12] - b.x) * b.nx + (e[14] - b.z) * b.nz > 40) return;
      let own = base.get(s);
      if (!own) base.set(s, (own = s.at.map((m) => m.clone())));
      P.set(e[12], s.y, e[14]);
      for (const c of twelve) c.setRGB(0, 0, 0);
      p.lamps!(P.x, P.y, P.z, twelve);
      twelve.forEach((c, i) => {
        const m = own[Math.floor(i / 3)].elements,
          k = (i % 3) * 3;
        tintOf(s, i, m[k] + c.r, m[k + 1] + c.g, m[k + 2] + c.b);
      });
    });
  p.watch.push(() => {
    const t = performance.now();
    if (t - last > 320) {
      last = t;
      crowd();
    }
  });
  const add = (out: Color[], o: number, x: number, y: number, z: number) => {
    C.shine(x, y, z, v).multiplyScalar(C.lamp.value);
    const w = MIX.copy(C.warm.value).lerp(C.cool.value, 0.6),
      side = (i: number, e: number) => {
        if (e > 0) {
          const c = out[o + i];
          c.r += w.r * e;
          c.g += w.g * e;
          c.b += w.b * e;
        }
      };
    side(0, v.x);
    side(1, -v.x);
    side(2, v.y);
    side(3, v.y * 0.18);
    side(4, v.z);
    side(5, -v.z); // a little comes back from the ground
  };
  p.lamps = (x, y, z, out) => {
    add(out, 0, x, y + 0.6, z);
    add(out, 6, x, y + 3, z);
  };
  // Against a lit monument a black scooter is a hole in the picture: a hair of that light runs along every edge that turns away from
  // the eye, seat, fairing and tyres, as it already does on cloth. Not on glass, nor on the veil of a wheel that turns: they are all edge
  const lined = new Map<Look, Color | undefined>(),
    edge = new Color();
  let ridden: unknown = null;
  const bare = () => {
    lined.forEach((c, l) => (l.fuzz = c));
    lined.clear();
  };
  p.watch.push(() => {
    // from behind both its sides are seen edge on, and the hair of light would be a coat of cream paint
    const b = g.rider.body.root,
      m = b.matrixWorld.elements,
      c = g.rig.camera.position,
      x = c.x - m[12],
      z = c.z - m[14],
      across = (x * m[10] - z * m[8]) / (Math.hypot(x, z) * Math.hypot(m[8], m[10]) || 1);
    edge.copy(EDGE).multiplyScalar(0.06 + 0.94 * across ** 4);
    if (ridden === b) return;
    ridden = b;
    bare();
    b.traverse((o) => {
      for (const m of [(o as Mesh).material ?? []].flat()) {
        const l = m.userData.look as Look | undefined;
        if (l && !lined.has(l) && /^(atlas|paint)$/.test(m.name)) {
          lined.set(l, l.fuzz);
          l.fuzz = edge;
        }
      }
    });
  });
  p.leave.push(() => {
    bare();
    stopped.value = 0;
    halo.dispose();
    C.dispose();
  });
  p.colosseum = C;
  p.root.add(C.root);
  return true;
}
