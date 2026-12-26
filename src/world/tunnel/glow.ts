// How light settles in a tunnel. The lamps repeat every twelve metres, so one piece is enough: direct light first, then
// a few bounces between tiles, soot and asphalt. It takes a few milliseconds and nothing has to be downloaded.
import { ClampToEdgeWrapping, DataTexture, DataUtils, HalfFloatType, LinearFilter, RedFormat, RepeatWrapping } from "three/webgpu";
import { HALF, MODULE } from "../bore.ts";
import { LAMP_LONG, LAMP_S, LAMP_WIDE, LAMP_Y, LINING, ROUND, SPRING, lining } from "./shape.ts";

const M = 72,
  S = 32;
/** Candela straight down, and how much of it is left at a given cosine: most goes to the road, a little leaks up the vault. */
export const LAMP_POWER = 62,
  lobe = (down: number) => 0.94 * Math.max(0, down) ** 1.7 + 0.06;
interface Patch {
  x: number;
  y: number;
  nx: number;
  ny: number;
  albedo: number;
}

function section(): Patch[] {
  const l = lining(120),
    out: Patch[] = [];
  for (let i = 0; i < M; i++) {
    const p = ((i + 0.5) / M) * ROUND;
    if (p > LINING) {
      out.push({ x: HALF - (p - LINING), y: 0, nx: 0, ny: 1, albedo: 0.09 });
      continue;
    }
    let k = 0;
    while (k < l.length - 2 && l[k + 1].p < p) k++;
    const a = l[k],
      b = l[k + 1],
      f = Math.min(1, Math.max(0, (p - a.p) / (b.p - a.p))),
      y = a.y + (b.y - a.y) * f;
    out.push({
      x: a.x + (b.x - a.x) * f,
      y,
      nx: a.nx + (b.nx - a.nx) * f,
      ny: a.ny + (b.ny - a.ny) * f,
      albedo: y < SPRING + 0.4 ? 0.5 : 0.24,
    });
  }
  return out;
}
/** Irradiance around the section and along one piece, for a white lamp. The two halves of a piece mirror each other. */
export function settle() {
  const P = section(),
    dp = ROUND / M,
    ds = MODULE / S,
    E0 = new Float32Array(M * S),
    total = new Float32Array(M * S),
    R = Math.round(1.4 * S),
    W = 2 * R + 1,
    H = S / 2;
  for (let i = 0; i < M; i++)
    for (let s = 0; s < H; s++) {
      let e = 0;
      const q = P[i],
        z = (s + 0.5) * ds;
      for (let k = -2; k <= 2; k++)
        for (const o of [-0.4, 0, 0.4])
          for (const w of [-0.5, 0.5]) {
            const dx = w * LAMP_WIDE - q.x,
              dy = LAMP_Y - q.y,
              dz = LAMP_S + k * MODULE + o * LAMP_LONG - z,
              d2 = dx * dx + dy * dy + dz * dz,
              d = Math.sqrt(d2),
              cr = (dx * q.nx + dy * q.ny) / d;
            if (cr <= 0) continue;
            e += (lobe(dy / d) * cr * LAMP_POWER) / Math.max(d2, 0.25) / 6;
          }
      E0[i * S + s] = E0[i * S + S - 1 - s] = e;
    }
  // how much of what leaves patch j reaches patch i, for every distance along the tunnel
  const K = new Float32Array(M * M * W);
  for (let i = 0; i < M; i++)
    for (let j = 0; j < M; j++) {
      const a = P[i],
        b = P[j],
        dx = b.x - a.x,
        dy = b.y - a.y,
        ci = dx * a.nx + dy * a.ny,
        cj = -(dx * b.nx + dy * b.ny);
      if (ci > 0 && cj > 0)
        for (let t = -R; t <= R; t++) {
          const dz = t * ds,
            d2 = dx * dx + dy * dy + dz * dz + 0.02;
          K[(i * M + j) * W + t + R] = (ci * cj * dp * ds) / (Math.PI * d2 * d2);
        }
    }
  let now = E0;
  total.set(E0);
  for (let n = 0; n < 3; n++) {
    const next = new Float32Array(M * S);
    for (let i = 0; i < M; i++)
      for (let j = 0; j < M; j++) {
        const r = P[j].albedo,
          o = (i * M + j) * W;
        if (!K[o + R]) continue;
        for (let s = 0; s < H; s++) {
          let e = 0;
          for (let t = 0; t < W; t++) e += K[o + t] * now[j * S + ((s + t - R + 4 * S) % S)];
          next[i * S + s] += e * r;
        }
      }
    for (let i = 0; i < M; i++) for (let s = 0; s < H; s++) next[i * S + S - 1 - s] = next[i * S + s];
    for (let i = 0; i < total.length; i++) total[i] += next[i];
    now = next;
  }
  return { total, direct: E0 };
}
let made: ReturnType<typeof settle> | null = null;
const once = () => (made ??= settle());
/** Light that falls on the road in the middle of a tunnel, on average, for a white lamp. */
export const onRoad = () => {
  const { total } = once();
  let t = 0,
    n = 0;
  for (let i = Math.ceil((LINING / ROUND) * M); i < M; i++)
    for (let s = 0; s < S; s++) {
      t += total[i * S + s];
      n++;
    }
  return t / n;
};
/** Height that decides how fast the lamps of a tunnel are left behind. */
const FADE = 4.2;
/** Share of the row of lamps that a point still sees `d` metres inside the mouth, or outside when it is negative: at the mouth, one half. */
export const row = (d: any) =>
  d
    .div(
      d
        .mul(d)
        .add(FADE * FADE)
        .sqrt(),
    )
    .mul(0.5)
    .add(0.5);
/** The same as a texture: across is along the road, up is around the section. */
export function glowMap() {
  const { total } = once(),
    px = new Uint16Array(M * S);
  for (let i = 0; i < total.length; i++) px[i] = DataUtils.toHalfFloat(total[i]);
  const t = new DataTexture(px, S, M, RedFormat, HalfFloatType);
  t.wrapS = RepeatWrapping;
  t.wrapT = ClampToEdgeWrapping;
  t.minFilter = t.magFilter = LinearFilter;
  t.needsUpdate = true;
  t.userData.shared = true;
  return t;
}
