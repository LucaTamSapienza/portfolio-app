// What makes a tube of blue a pair of jeans: the cloth that is too much when a leg bends, and the seam down its side. The folds that fell on him were ironed on
// their way to so few points; the big ones are put back here, where denim on a scooter always has them: a fan from the hip, and another from behind the knee.
import { BufferAttribute, Vector3, type Material, type Object3D, type SkinnedMesh } from "three/webgpu";
import { clamp, smooth } from "../../core/math.ts";
import { More } from "./wrist.ts";

/** From and to: how far down the leg (0 hip, 1 knee, 1.5 half a calf) and where around it in degrees (0 in front, 90 outside, 180 behind); then how high and how wide, millimetres. */
const FOLDS = [
  [0.05, -8, 0.2, 118, 12, 13],
  [0.15, -28, 0.36, 104, 11, 13],
  [0.29, -34, 0.53, 76, 7, 12],
  [1.0, 158, 0.6, 62, 11, 13],
  [0.9, 178, 0.44, 108, 8, 14],
  [1.07, 142, 0.81, 34, 6, 11],
  [1.1, 160, 1.26, 52, 5, 11],
  [1.2, 184, 1.42, 78, 4.5, 12],
] as const;
const HIP = [0.111, 0.988, -0.005] as const,
  KNEE = [0.152, 0.542, 0.03] as const,
  FOOT = [0.198, 0.1, 0.016] as const,
  THIGH = HIP[1] - KNEE[1];
/** The same for whoever stands: denim cut long lies on the shoe and gives way three or four times above it, sags behind the knee that is not carrying him, and is pulled from the hip that is. */
const STANDS: readonly (readonly [number, number, number, number, number, number])[] = [
  [1.87, -75, 1.8, 92, 16.0, 15],
  [1.81, 55, 1.735, 218, 14.5, 14],
  [1.735, -65, 1.665, 74, 14.5, 15],
  [1.63, 108, 1.7, 238, 11.0, 14],
  [1.55, -45, 1.615, 62, 9.5, 14],
  [0.96, 118, 1.05, 214, 13.5, 15],
  [1.14, 236, 1.07, 138, 13.0, 14],
  [0.9, -34, 1.0, 52, 10.0, 14],
  [0.05, 6, 0.24, 86, 10.0, 13],
  [0.15, -24, 0.33, 58, 8.5, 13],
];
/** The middle of the leg at a height, in the pose the clothes hang in when nobody wears them. */
const core = (y: number, c: 0 | 2) => {
  const [a, b] = y > KNEE[1] ? [KNEE, HIP] : [FOOT, KNEE],
    k = clamp((y - a[1]) / (b[1] - a[1]), 0, 1);
  return a[c] + (b[c] - a[c]) * k;
};

/** Metres out, at a place on the leg. `m` keeps the folds of one leg from being those of the other. */
function high(s: number, a: number, m: number, folds: readonly (readonly [number, number, number, number, number, number])[]) {
  let h = 0;
  for (const [i, [s0, a0, s1, a1, up, wide]] of folds.entries()) {
    const sway = m * 0.035 * Math.sin(i * 2.4 + 1),
      R = 0.095,
      ax = ((a0 * Math.PI) / 180) * R,
      ay = (s0 + sway) * THIGH,
      bx = ((a1 * Math.PI) / 180) * R,
      by = (s1 + sway) * THIGH,
      dx = bx - ax,
      dy = by - ay,
      l2 = dx * dx + dy * dy,
      x = a * R,
      y = s * THIGH,
      t = ((x - ax) * dx + (y - ay) * dy) / l2;
    if (t < -0.12 || t > 1.12) continue;
    // a fold bows a little, is tall where it is pinched and dies out at the other end; next to it the cloth sinks
    const l = Math.sqrt(l2),
      off = ((x - ax) * dy - (y - ay) * dx) / l + 0.009 * Math.sin(Math.PI * clamp(t, 0, 1)) * (i % 2 ? 1 : -1),
      w = (wide / 1000) * (0.8 + 0.5 * clamp(t, 0, 1)),
      q = off / w;
    h +=
      (up / 1000) *
      smooth(-0.1, 0.12, t) *
      smooth(1.1, 0.4, t) *
      (Math.exp(-q * q) - 0.55 * Math.exp(-((q - 1.75) ** 2)) - 0.3 * Math.exp(-((q + 1.8) ** 2)));
  }
  return h;
}

const jeans = (o: Object3D, f: (m: SkinnedMesh) => void) =>
  o.traverse((c) => {
    const m = c as SkinnedMesh;
    if (m.isSkinnedMesh && /^denim/.test((m.material as Material).name)) f(m);
  });

/** `k`: how much of the folds. In the saddle or on his feet, by the name of the cloth. */
export function creases(o: Object3D, k = 1) {
  jeans(o, (m) => {
    const name = (m.material as Material).name,
      stands = name === "denim_walk";
    if (name !== "denim" && !stands) return;
    const deep = stands ? 88 : 48;
    /* how dark a hollow is, for its depth */ const folds = stands ? STANDS : FOLDS,
      low = stands ? 0.112 : 0.2,
      g = m.geometry,
      p = g.attributes.position,
      n = g.attributes.normal as BufferAttribute,
      tone = g.attributes.color as BufferAttribute,
      v = new Vector3(),
      at = new Vector3(),
      out = new Vector3(),
      e = 0.004;
    for (let i = 0; i < p.count; i++) {
      const y = p.getY(i);
      if (y > 1.0 || y < low) continue;
      const side = p.getX(i) > 0 ? 1 : -1,
        x = p.getX(i) * side - core(y, 0),
        z = p.getZ(i) - core(y, 2),
        r = Math.hypot(x, z);
      if (r < 0.02) continue;
      const here = (dy: number, da: number) => {
          const a = Math.atan2(x, z) + da;
          return high((HIP[1] - y - dy) / THIGH, a < -Math.PI * 0.6 ? a + 2 * Math.PI : a, side, folds);
        },
        h = here(0, 0) * k,
        fade = smooth(1.0, 0.95, y) * smooth(low, low + (stands ? 0.03 : 0.08), y) * smooth(-0.35, 0.1, x / r);
      if (!fade) continue;
      const along = ((here(e, 0) - here(-e, 0)) / (2 * e)) * k * fade,
        round = ((here(0, e / r) - here(0, -e / r)) / (2 * e)) * k * fade;
      out.set((x / r) * side, 0, z / r);
      at.set((z / r) * side, 0, -x / r);
      p.setXYZ(i, p.getX(i) + out.x * h * fade, y, p.getZ(i) + out.z * h * fade);
      v.set(n.getX(i), n.getY(i), n.getZ(i));
      v.y -= along;
      v.addScaledVector(at, -round).normalize();
      n.setXYZ(i, v.x, v.y, v.z);
      const d = 0.9 * clamp(1 + h * fade * deep, 0.52, 1.12);
      /* in the shade of a street nothing but this tells a fold from a tube */ for (let c = 0; c < 3; c++)
        tone.setComponent(i, c, Math.min(1, tone.getComponent(i, c) * d));
    }
    p.needsUpdate = n.needsUpdate = tone.needsUpdate = true;
  });
}

/** The jeans ended with the ankle, like those of a boy who has grown: a shoe under them looked put there. They come down a finger more, over the heel behind and on the
 *  laces in front, and wherever the shoe is in the way the cloth goes around it. */
export function hems(o: Object3D) {
  const A = 40,
    H = 0.006,
    wide = new Float32Array(A * 24),
    turn = (x: number, z: number) => (Math.atan2(x, z) / (2 * Math.PI) + 0.5) * A;
  o.traverse((c) => {
    const m = c as SkinnedMesh;
    if (!m.isSkinnedMesh || !/^sneaker/.test((m.material as Material).name)) return;
    const p = m.geometry.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const y = p.getY(i),
        x = p.getX(i) - FOOT[0],
        z = p.getZ(i) - FOOT[2];
      if (p.getX(i) < 0 || y > 0.143) continue;
      const a = Math.floor(turn(x, z)) % A,
        r = Math.hypot(x, z);
      for (let h = Math.max(0, Math.floor(y / H) - 1); h <= Math.floor(y / H) + 1 && h < 24; h++)
        for (const q of [a, (a + 1) % A, (a + A - 1) % A]) wide[h * A + q] = Math.max(wide[h * A + q], r);
    }
  });
  jeans(o, (m) => {
    if (!/^denim(_walk)?$/.test((m.material as Material).name)) return;
    const p = m.geometry.attributes.position as BufferAttribute;
    for (let i = 0; i < p.count; i++) {
      const y = p.getY(i);
      if (y > 0.21) continue;
      const side = p.getX(i) > 0 ? 1 : -1,
        x = p.getX(i) * side - FOOT[0],
        z = p.getZ(i) - FOOT[2],
        r = Math.hypot(x, z) || 1e-4,
        behind = smooth(0.4, -0.6, z / r),
        low = y - (0.01 + 0.018 * behind) * smooth(0.21, 0.112, y),
        t = turn(x, z),
        a = Math.floor(t) % A,
        f = t - Math.floor(t),
        h = Math.min(23, Math.max(0, Math.floor(low / H)));
      const shoe = wide[h * A + a] * (1 - f) + wide[h * A + ((a + 1) % A)] * f,
        out = low > 0.14 ? r : Math.max(r, Math.min(shoe + 0.005, r + 0.03)),
        to = r + (out - r) * smooth(0.15, 0.122, low);
      p.setXYZ(i, (FOOT[0] + (x / r) * to) * side, low, FOOT[2] + (z / r) * to);
    }
    ironed(m);
    // the iron pulls the cloth in at the heel, and a heel that lifts came out through it
    for (let i = 0; i < p.count; i++) {
      const y = p.getY(i);
      if (y > 0.17) continue;
      const side = p.getX(i) > 0 ? 1 : -1,
        x = p.getX(i) * side - FOOT[0],
        z = p.getZ(i) - FOOT[2],
        r = Math.hypot(x, z) || 1e-4,
        t = turn(x, z),
        a = Math.floor(t) % A,
        f = t - Math.floor(t),
        H0 = clamp(Math.floor(y / H), 0, 23),
        shoe = Math.max(
          ...[H0, Math.max(0, H0 - 1), Math.max(0, H0 - 2), Math.max(0, H0 - 3)].map(
            (h) => wide[h * A + a] * (1 - f) + wide[h * A + ((a + 1) % A)] * f,
          ),
        ),
        back = smooth(0.1, -0.5, z / r),
        to = r + clamp(shoe + 0.004 + 0.004 * back - r, 0, 0.016) * back * smooth(0.17, 0.14, y);
      p.setX(i, (FOOT[0] + (x / r) * to) * side);
      p.setZ(i, FOOT[2] + (z / r) * to);
    }
    p.needsUpdate = true;
  });
}
/** Pushed point by point, on so coarse a cloth, the hem came out torn. A hem is sewn: its edge is one calm line, so the last hand of the leg is passed under the iron
 *  a few times, the edge along itself and the rest with what is around it. The bones that pull it are evened out with it. */
function ironed(m: SkinnedMesh, times = 5) {
  const g = m.geometry,
    P = g.attributes.position as BufferAttribute,
    J = g.attributes.skinIndex as BufferAttribute,
    W = g.attributes.skinWeight as BufferAttribute,
    I = g.index!.array,
    one = new Map<string, number>(),
    of = new Int32Array(P.count).fill(-1),
    top = 0.2;
  for (let i = 0; i < P.count; i++) {
    if (P.getY(i) > top) continue;
    const k = `${Math.round(P.getX(i) * 5e3)},${Math.round(P.getY(i) * 5e3)},${Math.round(P.getZ(i) * 5e3)}`;
    if (!one.has(k)) one.set(k, i);
    of[i] = one.get(k)!;
  }
  const edges = new Map<string, [number, number, number]>();
  for (let t = 0; t < I.length; t += 3)
    for (const [a, b] of [
      [I[t], I[t + 1]],
      [I[t + 1], I[t + 2]],
      [I[t + 2], I[t]],
    ]) {
      const u = of[a],
        v = of[b];
      if (u < 0 || v < 0 || u === v) continue;
      const k = u < v ? `${u},${v}` : `${v},${u}`,
        e = edges.get(k);
      if (e) e[2]++;
      else edges.set(k, [u, v, 1]);
    }
  const near = new Map<number, number[]>(),
    rim = new Map<number, number[]>(),
    join = (q: Map<number, number[]>, a: number, b: number) => {
      (q.get(a) ?? q.set(a, []).get(a)!).push(b);
      (q.get(b) ?? q.set(b, []).get(b)!).push(a);
    };
  for (const [a, b, n] of edges.values()) {
    join(near, a, b);
    if (n === 1) join(rim, a, b);
  }
  // twelve numbers a point: where it is, and how much of each bone it listens to
  const bones = [
      ...new Set([...near.keys()].flatMap((i) => [0, 1, 2, 3].filter((c) => W.getComponent(i, c) > 0).map((c) => J.getComponent(i, c)))),
    ],
    N = 3 + bones.length;
  let now = new Map<number, Float64Array>();
  for (const i of near.keys()) {
    const q = new Float64Array(N);
    q[0] = P.getX(i);
    q[1] = P.getY(i);
    q[2] = P.getZ(i);
    for (let c = 0; c < 4; c++) {
      const b = bones.indexOf(J.getComponent(i, c));
      if (b >= 0) q[3 + b] += W.getComponent(i, c);
    }
    now.set(i, q);
  }
  for (let n = 0; n < times; n++) {
    const next = new Map<number, Float64Array>();
    for (const [i, q] of now) {
      const k = 0.6 * smooth(0.185, 0.14, q[1]),
        by = rim.get(i) ?? near.get(i)!,
        to = q.slice();
      if (k > 0)
        for (let c = 0; c < N; c++) {
          let s = 0;
          for (const j of by) s += now.get(j)![c];
          to[c] = q[c] + (s / by.length - q[c]) * k;
        }
      next.set(i, to);
    }
    now = next;
  }
  for (let i = 0; i < P.count; i++) {
    const q = of[i] < 0 ? null : now.get(of[i]);
    if (!q || P.getY(i) > 0.185) continue;
    P.setXYZ(i, q[0], q[1], q[2]);
    const w = bones
        .map((b, c) => [b, q[3 + c]] as const)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 4),
      sum = w.reduce((a, b) => a + b[1], 0) || 1;
    for (let c = 0; c < 4; c++) {
      J.setComponent(i, c, w[c]?.[0] ?? 0);
      W.setComponent(i, c, (w[c]?.[1] ?? 0) / sum);
    }
  }
  J.needsUpdate = W.needsUpdate = true;
}

/** Two edges of cloth folded into each other from the pocket to the hem: a welt eight millimetres wide, along the outside of each leg. */
export function welts(o: Object3D) {
  jeans(o, (m) => {
    const g = m.geometry,
      P = g.attributes.position as BufferAttribute,
      Q = g.attributes.normal as BufferAttribute,
      I = g.index!.array,
      T = g.morphAttributes.position?.[0] as BufferAttribute | undefined,
      more = new More(g),
      first = P.count,
      rows = P.count > 2500 ? 56 : 14,
      A = (94 * Math.PI) / 180,
      from = 0.93,
      to = 0.115;
    if (g.boundingBox === null) g.computeBoundingBox();
    if (g.boundingBox!.max.y > 1.3) return;
    for (const side of [1, -1]) {
      const c = new Vector3(),
        d = new Vector3(Math.sin(A) * side, 0, Math.cos(A)),
        hits: ({ r: number; n: Vector3; like: number } | null)[] = Array.from({ length: rows + 1 }, () => null),
        a = new Vector3(),
        b = new Vector3(),
        e = new Vector3(),
        f = new Vector3();
      for (let t = 0; t < I.length; t += 3) {
        a.fromBufferAttribute(P, I[t]);
        if (a.x * side < 0.05) continue;
        b.fromBufferAttribute(P, I[t + 1]);
        e.fromBufferAttribute(P, I[t + 2]);
        const lo = Math.min(a.y, b.y, e.y),
          hi = Math.max(a.y, b.y, e.y);
        for (
          let j = Math.max(0, Math.ceil(((from - hi) / (from - to)) * rows));
          j <= Math.min(rows, Math.floor(((from - lo) / (from - to)) * rows));
          j++
        ) {
          const y = from + (to - from) * (j / rows);
          c.set(core(y, 0) * side, y, core(y, 2));
          const u = b.clone().sub(a),
            v = e.clone().sub(a),
            q = d.clone().cross(v),
            det = u.dot(q);
          if (Math.abs(det) < 1e-12) continue;
          f.subVectors(c, a);
          const s = f.dot(q) / det;
          if (s < -1e-3 || s > 1.001) continue;
          const w = f.cross(u),
            t2 = d.dot(w) / det;
          if (t2 < -1e-3 || s + t2 > 1.001) continue;
          const r = v.dot(w) / det;
          if (r > 0.02 && r > (hits[j]?.r ?? 0)) {
            const k = [1 - s - t2, s, t2],
              like = I[t + k.indexOf(Math.max(...k))],
              n = new Vector3();
            for (let z = 0; z < 3; z++) n.addScaledVector(new Vector3().fromBufferAttribute(Q, I[t + z]), k[z]);
            hits[j] = { r, n: n.normalize(), like };
          }
        }
      }
      const spine = hits.map((h, j) => {
          const y = from + (to - from) * (j / rows);
          return h && { at: new Vector3(core(y, 0) * side, y, core(y, 2)).addScaledVector(d, h.r), n: h.n, like: h.like };
        }),
        W = [
          [-0.0056, -0.0012, 0.42],
          [-0.0036, 0.0011, 0.92],
          [0.0002, 0.0017, 1],
          [0.0032, 0.0011, 0.92],
          [0.0044, -0.0012, 0.3],
        ] as const;
      let was: number[] | null = null,
        had: Vector3 | null = null;
      spine.forEach((q, j) => {
        if (!q || (had && had.distanceTo(q.at) > 0.035)) {
          was = null;
          had = q?.at ?? null;
          return;
        }
        const next = spine[j + 1]?.at ?? q.at,
          prev = spine[j - 1]?.at ?? q.at,
          long = next.clone().sub(prev).normalize(),
          over = new Vector3().crossVectors(long, q.n).normalize();
        const row = W.map(([x, h, s], i) => {
          const up = q.n
              .clone()
              .addScaledVector(over, i === 0 ? -0.8 : i === 4 ? 0.8 : (i - 2) * 0.35)
              .normalize(),
            t = T ? new Vector3().fromBufferAttribute(T, q.like) : null;
          return more.add(q.like, q.at.clone().addScaledVector(over, x).addScaledVector(q.n, h), up, s, null, null, t);
        });
        if (was) for (let i = 0; i < W.length - 1; i++) more.idx.push(was[i], row[i], was[i + 1], was[i + 1], row[i], row[i + 1]);
        was = row;
        had = q.at;
      });
    }
    // which way round: asked of the first face
    if (more.idx.length) {
      const at = (i: number) => more.at[i - first],
        [i, j, k] = more.idx,
        n = at(j)
          .clone()
          .sub(at(i))
          .cross(at(k).clone().sub(at(i)));
      if (n.dot(more.out[i - first]) < 0)
        for (let t = 0; t < more.idx.length; t += 3) [more.idx[t + 1], more.idx[t + 2]] = [more.idx[t + 2], more.idx[t + 1]];
    }
    g.userData.sewn = { first, like: more.like.slice() };
    more.done();
  });
}
