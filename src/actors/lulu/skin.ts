// The skin of a pose that bones alone tear. With her paws on the edge of the bag her chest folded into slabs, in every frame of the ride.
// The posed surface is ironed until the folds are gone, then the relief she was modelled with is laid back on it (delta mush, after
// Mancewicz and others, 2014). It is measured once and kept as another shape of the body at rest, so it goes on following the bones.
import { BufferAttribute, Matrix4, Vector3, type BufferGeometry, type SkinnedMesh } from "three/webgpu";

type V = Float32Array;
/** Rounds of ironing on the full model, how far each goes, and what keeps the inverse of a bent joint from exploding. */
const ROUNDS = 30,
  STEP = 0.6,
  FIRM = 0.0006,
  FULL = 9000;

/** A copy of a shape whose points can be written. */
export function loose(g: BufferGeometry): BufferGeometry {
  const c = g.clone();
  for (const [k, size] of [
    ["position", 3],
    ["normal", 3],
    ["tangent", 4],
  ] as const) {
    const a = c.attributes[k];
    if (a) c.setAttribute(k, new BufferAttribute(floats(a, size), size));
  }
  return c;
}
const floats = (a: BufferGeometry["attributes"][string], size: number) => {
  const o = new Float32Array(a.count * size);
  for (let i = 0; i < a.count; i++) for (let j = 0; j < size; j++) o[i * size + j] = a.getComponent(i, j);
  return o;
};

export class Skin {
  private flat: [string, V, V][] = [];
  private done = false;
  private k = 0;
  /** What is seen, and the plain body that casts her shadow. */
  constructor(
    private body: SkinnedMesh,
    private shade: BufferGeometry,
  ) {}
  /** True once the pose has been measured. */
  get ready() {
    return this.done;
  }

  /** Learns the shape that belongs to the pose she is in now. */
  learn() {
    const { body } = this,
      g = body.geometry,
      count = g.attributes.position.count,
      rest = floats(g.attributes.position, 3),
      normal = floats(g.attributes.normal, 3),
      hair = floats(g.attributes.tangent, 4),
      si = g.attributes.skinIndex,
      sw = g.attributes.skinWeight,
      bones = body.skeleton.bones;
    body.skeleton.update();
    // what the bones do to every point: three rows of a matrix
    const each = bones.map(
        (_, b) =>
          new Matrix4()
            .fromArray(body.skeleton.boneMatrices!, b * 16)
            .premultiply(body.bindMatrixInverse)
            .multiply(body.bindMatrix).elements,
      ),
      S = new Float32Array(count * 9),
      posed = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      let all = 0;
      for (let j = 0; j < 4; j++) all += sw.getComponent(i, j);
      const x = rest[i * 3],
        y = rest[i * 3 + 1],
        z = rest[i * 3 + 2];
      for (let j = 0; j < 4; j++) {
        const w = sw.getComponent(i, j) / all;
        if (!w) continue;
        const m = each[si.getComponent(i, j)];
        for (let r = 0; r < 3; r++) {
          for (let c = 0; c < 3; c++) S[i * 9 + r * 3 + c] += w * m[c * 4 + r];
          posed[i * 3 + r] += w * (m[r] * x + m[4 + r] * y + m[8 + r] * z + m[12 + r]);
        }
      }
    }
    // points that share a place are one: the seams of the drawing are not seams of the skin
    const ids = new Map<number, number>(),
      who = new Uint32Array(count);
    for (let i = 0; i < count; i++) {
      const key =
        (Math.round(rest[i * 3] * 1e5) + 65536) * 2 ** 34 +
        (Math.round(rest[i * 3 + 1] * 1e5) + 65536) * 2 ** 17 +
        Math.round(rest[i * 3 + 2] * 1e5) +
        65536;
      let id = ids.get(key);
      if (id === undefined) ids.set(key, (id = ids.size));
      who[i] = id;
    }
    const n = ids.size,
      one = (from: V) => {
        const o = new Float32Array(n * 3);
        for (let i = 0; i < count; i++) for (let c = 0; c < 3; c++) o[who[i] * 3 + c] = from[i * 3 + c];
        return o;
      },
      I = g.index!,
      tri: number[] = [];
    for (let i = 0; i < I.count; i += 3) {
      const a = who[I.getX(i)],
        b = who[I.getX(i + 1)],
        c = who[I.getX(i + 2)];
      if (a !== b && b !== c && a !== c) tri.push(a, b, c);
    }
    const T = Uint32Array.from(tri),
      round = Math.max(4, Math.round((ROUNDS * n) / FULL)),
      a = one(rest),
      b = one(posed),
      sa = iron(a, T, round),
      sb = iron(b, T, round),
      turned = turns(sa, sb, T),
      shape = rest.slice(),
      up = normal.slice(),
      comb = hair.slice(),
      inv = new Float32Array(9),
      v = new Float32Array(3);
    for (let i = 0; i < count; i++) {
      const p = who[i] * 3,
        Q = turned.subarray(who[i] * 9, who[i] * 9 + 9);
      undo(S, i * 9, inv);
      const dx = a[p] - sa[p],
        dy = a[p + 1] - sa[p + 1],
        dz = a[p + 2] - sa[p + 2];
      for (let r = 0; r < 3; r++) v[r] = sb[p + r] + Q[r * 3] * dx + Q[r * 3 + 1] * dy + Q[r * 3 + 2] * dz - posed[i * 3 + r];
      for (let r = 0; r < 3; r++) shape[i * 3 + r] += inv[r * 3] * v[0] + inv[r * 3 + 1] * v[1] + inv[r * 3 + 2] * v[2];
      for (const [from, to, size] of [
        [normal, up, 3],
        [hair, comb, 4],
      ] as const) {
        const x = from[i * size],
          y = from[i * size + 1],
          z = from[i * size + 2];
        for (let r = 0; r < 3; r++) v[r] = Q[r * 3] * x + Q[r * 3 + 1] * y + Q[r * 3 + 2] * z;
        const X = inv[0] * v[0] + inv[1] * v[1] + inv[2] * v[2],
          Y = inv[3] * v[0] + inv[4] * v[1] + inv[5] * v[2],
          Z = inv[6] * v[0] + inv[7] * v[1] + inv[8] * v[2],
          l = Math.hypot(X, Y, Z) || 1;
        to[i * size] = X / l;
        to[i * size + 1] = Y / l;
        to[i * size + 2] = Z / l;
      }
    }
    this.flat = [
      ["position", rest, shape],
      ["normal", normal, up],
      ["tangent", hair, comb],
    ];
    this.done = true;
  }
  /** 0 as she was modelled, 1 as the pose wants her. */
  wear(k: number) {
    if (!this.done || k === this.k || (Math.abs(k - this.k) < 0.004 && k > 0 && k < 1)) return;
    this.k = k;
    for (const [name, from, to] of this.flat)
      for (const g of name === "position" ? [this.body.geometry, this.shade] : [this.body.geometry]) {
        const live = g.attributes[name] as BufferAttribute,
          o = live.array as V;
        for (let i = 0; i < o.length; i++) o[i] = from[i] + (to[i] - from[i]) * k;
        live.needsUpdate = true;
      }
  }
}

/** Every point goes towards the middle of its neighbours, again and again. */
function iron(from: V, T: Uint32Array, rounds: number, z = 3): V {
  const x = from.slice(),
    n = x.length / z,
    sum = new Float32Array(x.length),
    near = new Float32Array(n);
  for (const i of T) near[i] += 2;
  for (let k = 0; k < rounds; k++) {
    sum.fill(0);
    for (let t = 0; t < T.length; t += 3) {
      const a = T[t] * z,
        b = T[t + 1] * z,
        c = T[t + 2] * z;
      for (let j = 0; j < z; j++) {
        const p = x[a + j],
          q = x[b + j],
          r = x[c + j];
        sum[a + j] += q + r;
        sum[b + j] += p + r;
        sum[c + j] += p + q;
      }
    }
    for (let i = 0; i < n; i++) if (near[i]) for (let j = 0; j < z; j++) x[i * z + j] += STEP * (sum[i * z + j] / near[i] - x[i * z + j]);
  }
  return x;
}
/** How every point turned from one surface to the other, agreed with its neighbours: one edge that shrank to nothing left a nick. By rows. */
function turns(from: V, to: V, T: Uint32Array): V {
  const a = frames(from, T),
    b = frames(to, T),
    n = a.length / 9;
  let q: V = new Float32Array(a.length);
  for (let f = 0; f < a.length; f += 9)
    for (let r = 0; r < 3; r++)
      for (let c = 0; c < 3; c++) q[f + r * 3 + c] = b[f + r] * a[f + c] + b[f + 3 + r] * a[f + 3 + c] + b[f + 6 + r] * a[f + 6 + c];
  q = iron(q, T, 5, 9);
  const x = new Vector3(),
    y = new Vector3(),
    z = new Vector3();
  for (let i = 0; i < n; i++) {
    x.fromArray(q, i * 9).normalize();
    y.fromArray(q, i * 9 + 3);
    z.crossVectors(x, y).normalize();
    y.crossVectors(z, x);
    x.toArray(q, i * 9);
    y.toArray(q, i * 9 + 3);
    z.toArray(q, i * 9 + 6);
  }
  return q;
}
/** Three axes for every point: out of the skin, towards a neighbour, and across. By columns. */
function frames(x: V, T: Uint32Array): V {
  const n = x.length / 3,
    o = new Float32Array(n * 9),
    near = new Uint32Array(n);
  for (let t = 0; t < T.length; t += 3) {
    near[T[t]] = T[t + 1];
    near[T[t + 1]] = T[t + 2];
    near[T[t + 2]] = T[t];
  }
  for (let t = 0; t < T.length; t += 3) {
    const [a, b, c] = [T[t] * 3, T[t + 1] * 3, T[t + 2] * 3],
      ux = x[b] - x[a],
      uy = x[b + 1] - x[a + 1],
      uz = x[b + 2] - x[a + 2],
      vx = x[c] - x[a],
      vy = x[c + 1] - x[a + 1],
      vz = x[c + 2] - x[a + 2],
      nx = uy * vz - uz * vy,
      ny = uz * vx - ux * vz,
      nz = ux * vy - uy * vx;
    for (const i of [a, b, c]) {
      o[i * 3] += nx;
      o[i * 3 + 1] += ny;
      o[i * 3 + 2] += nz;
    }
  }
  for (let i = 0; i < n; i++) {
    const f = i * 9,
      l = Math.hypot(o[f], o[f + 1], o[f + 2]) || 1,
      nx = (o[f] /= l),
      ny = (o[f + 1] /= l),
      nz = (o[f + 2] /= l),
      q = near[i] * 3;
    let ex = x[q] - x[i * 3],
      ey = x[q + 1] - x[i * 3 + 1],
      ez = x[q + 2] - x[i * 3 + 2];
    const d = ex * nx + ey * ny + ez * nz;
    ex -= d * nx;
    ey -= d * ny;
    ez -= d * nz;
    const m = Math.hypot(ex, ey, ez) || 1;
    ex /= m;
    ey /= m;
    ez /= m;
    o[f + 3] = ex;
    o[f + 4] = ey;
    o[f + 5] = ez;
    o[f + 6] = ny * ez - nz * ey;
    o[f + 7] = nz * ex - nx * ez;
    o[f + 8] = nx * ey - ny * ex;
  }
  return o;
}
/** The way back through what the bones do, by rows. A joint bent in two has none, and the nearest one is taken. */
function undo(S: V, s: number, out: V) {
  // (StS + e)^-1 St
  const [a, b, c, d, e, f, g, h, i] = [S[s], S[s + 1], S[s + 2], S[s + 3], S[s + 4], S[s + 5], S[s + 6], S[s + 7], S[s + 8]],
    xx = a * a + d * d + g * g + FIRM,
    xy = a * b + d * e + g * h,
    xz = a * c + d * f + g * i,
    yy = b * b + e * e + h * h + FIRM,
    yz = b * c + e * f + h * i,
    zz = c * c + f * f + i * i + FIRM;
  const A = yy * zz - yz * yz,
    B = xz * yz - xy * zz,
    C = xy * yz - xz * yy,
    D = 1 / (xx * A + xy * B + xz * C),
    E = (xx * zz - xz * xz) * D,
    F = (xy * xz - xx * yz) * D,
    G = (xx * yy - xy * xy) * D,
    p = A * D,
    q = B * D,
    r = C * D;
  out[0] = p * a + q * b + r * c;
  out[1] = p * d + q * e + r * f;
  out[2] = p * g + q * h + r * i;
  out[3] = q * a + E * b + F * c;
  out[4] = q * d + E * e + F * f;
  out[5] = q * g + E * h + F * i;
  out[6] = r * a + F * b + G * c;
  out[7] = r * d + F * e + G * f;
  out[8] = r * g + F * h + G * i;
}
