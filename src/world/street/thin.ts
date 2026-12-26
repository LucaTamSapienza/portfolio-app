// An iron bar is as thick as a finger: ten metres away it is thinner than a pixel, and a row of them becomes a dance of dots,
// or, swollen until it can be drawn, a black board. So a row of bars is made of iron only for whoever stands next to it. From
// three metres on it is a pane that knows where its bars are and lets through what they leave free: each pixel takes the exact
// share of iron it covers, and far away that is a grey veil. A bar on its own just never gets thinner than a pixel.
import * as TSL from "three/tsl";
import { carry, grain } from "../../core/grain.ts";

const {
  Fn,
  If,
  abs,
  attribute,
  cameraPosition,
  cameraViewMatrix,
  clamp,
  cos,
  distance,
  dot,
  exp2,
  float,
  floor,
  fract,
  fwidth,
  max,
  min,
  mix,
  mod,
  positionLocal,
  positionPrevious,
  positionWorld,
  round,
  select,
  sin,
  smoothstep,
  step,
  varying,
  vec2,
  vec3,
} = TSL as any;
type N = any;
/** No bar is thicker than twice this. */
const MOST = 0.05,
  THICK = 0.045;
/** How many times a bar may swell. Wire can take more, it stands further apart. */
const SWELL = 1.9,
  WIRE = 3;
/** Pixels as wide as this share of a bar: from the first pair on the pane comes, by the second the iron is gone. While both are there they cover the same pixels. */
const VEIL = [0.2, 0.28] as const,
  IRON = [0.32, 0.42] as const;
/** Everything a vertex knows of its bar, in one whole number that a float can hold: turn and distance from the axis, and what it belongs to. */
const TURNS = 256,
  AWAY = 256;

/** What is known of a vertex: `x`, `z` how far it stands from the axis of its bar, and `kind` 1, or 3 when the bar stands in a row. Or, on the
 *  narrow side of a board, half that side along its normal and a 2. */
export interface Slim {
  x: number;
  z: number;
  kind: 0 | 1 | 2 | 3;
}
const NONE: Slim = { x: 0, z: 0, kind: 0 };
/** A row of equal bars: the axis of the first, the step to the next, how many, their foot and head, how thick they are. */
export interface Paling {
  x: number;
  z: number;
  dx: number;
  dz: number;
  n: number;
  lo: number;
  hi: number;
  w: number;
}
interface Bar {
  x: number;
  z: number;
  lo: number;
  hi: number;
  w: number;
}
/** Bars that stand in a row, one after the other: gates, railings, fences. Fewer than five are just bars. */
function rows(all: Bar[]): Map<Bar, Paling> {
  const out = new Map<Bar, Paling>(),
    like = (a: Bar, b: Bar) => Math.abs(a.w - b.w) < 0.004 && Math.abs(a.lo - b.lo) < 0.03 && Math.abs(a.hi - b.hi) < 0.03,
    left = new Set(all);
  for (const a of all) {
    if (!left.has(a)) continue;
    let near: Bar | null = null,
      far = 0.45;
    for (const b of left) {
      const d = Math.hypot(b.x - a.x, b.z - a.z);
      if (b !== a && d > 0.03 && d < far && like(a, b)) {
        far = d;
        near = b;
      }
    }
    if (!near) continue;
    const dx = near.x - a.x,
      dz = near.z - a.z,
      run = [a],
      step = (from: Bar, k: number) => {
        for (const b of left) if (b !== from && like(a, b) && Math.hypot(b.x - from.x - dx * k, b.z - from.z - dz * k) < 0.004) return b;
      };
    for (let b = step(a, 1); b && run.length < 400; b = step(b, 1)) run.push(b);
    for (let b = step(a, -1); b && run.length < 400; b = step(b, -1)) run.unshift(b);
    if (run.length < 5) continue;
    const e = run[run.length - 1],
      n = run.length,
      p: Paling = {
        x: run[0].x,
        z: run[0].z,
        dx: (e.x - run[0].x) / (n - 1),
        dz: (e.z - run[0].z) / (n - 1),
        n,
        lo: a.lo,
        hi: a.hi,
        w: a.w,
      };
    for (const b of run) {
      out.set(b, p);
      left.delete(b);
    }
  }
  return out;
}

/** Who in a piece is thin and upright, vertex by vertex. Null when nobody is. */
export function bars(pos: Float32Array, nor: Float32Array, idx: ArrayLike<number>): { slim: Slim[]; palings: Paling[] } | null {
  const n = pos.length / 3,
    to = Int32Array.from({ length: n }, (_, i) => i),
    root = (i: number) => {
      while (to[i] !== i) i = to[i] = to[to[i]];
      return i;
    };
  for (let i = 0; i < idx.length; i += 3) {
    const a = root(idx[i]);
    to[root(idx[i + 1])] = a;
    to[root(idx[i + 2])] = a;
  }
  const sheets = new Map<number, { lo: number[]; hi: number[]; n: number; at: number }>();
  for (let i = 0; i < n; i++) {
    const r = root(i),
      p = i * 3;
    let b = sheets.get(r);
    if (!b) sheets.set(r, (b = { lo: [1e9, 1e9, 1e9], hi: [-1e9, -1e9, -1e9], n: 0, at: i }));
    for (let k = 0; k < 3; k++) {
      b.lo[k] = Math.min(b.lo[k], pos[p + k]);
      b.hi[k] = Math.max(b.hi[k], pos[p + k]);
    }
    b.n++;
  }
  // a pipe is one sheet that goes all the way round. A square bar is made of sheets that know nothing of each other: the axis lies half a width behind each, and it is a bar only if they agree
  const axes = new Map<number, [number, number]>(),
    agree = new Map<string, number[]>(),
    sides = new Map<number, [number, number]>();
  for (const [r, { lo, hi, n: many, at }] of sheets) {
    const dx = hi[0] - lo[0],
      dz = hi[2] - lo[2],
      x = (lo[0] + hi[0]) / 2,
      z = (lo[2] + hi[2]) / 2;
    if (hi[1] - lo[1] < 0.24 || Math.max(dx, dz) > THICK) continue;
    if (many > 7 && Math.min(dx, dz) > 0.006) {
      axes.set(r, [x, z]);
      continue;
    }
    const p = at * 3,
      w = Math.hypot(dx, dz),
      l = Math.hypot(nor[p], nor[p + 2]);
    if (many !== 4 || w < 0.004 || l < 1e-3 || Math.abs(nor[p + 1]) > 0.1 * l) continue;
    const ax = x - (nor[p] / l) * w * 0.5,
      az = z - (nor[p + 2] / l) * w * 0.5,
      k = `${Math.round(ax * 400)}_${Math.round(az * 400)}`;
    axes.set(r, [ax, az]);
    sides.set(r, [x - ax, z - az]);
    agree.set(k, [...(agree.get(k) ?? []), r]);
  }
  for (const l of agree.values()) for (const r of l) (l.length < 3 ? axes : sides).delete(r);
  if (!axes.size && !sides.size) return null;
  const known = new Map<string, Bar>(),
    key = ([x, z]: [number, number]) => `${Math.round(x * 400)}_${Math.round(z * 400)}`;
  for (const [r, a] of axes) {
    const { lo, hi } = sheets.get(r)!,
      k = key(a),
      b = known.get(k),
      w = Math.max(hi[0] - lo[0], hi[2] - lo[2]);
    if (b) {
      b.lo = Math.min(b.lo, lo[1]);
      b.hi = Math.max(b.hi, hi[1]);
    } else known.set(k, { x: a[0], z: a[1], lo: lo[1], hi: hi[1], w });
  }
  const row = rows([...known.values()]),
    slim = Array.from({ length: n }, (_, i): Slim => {
      const r = root(i),
        a = axes.get(r),
        b = sides.get(r);
      if (b && !a) return { x: b[0], z: b[1], kind: 2 };
      if (!a) return NONE;
      return { x: pos[i * 3] - a[0], z: pos[i * 3 + 2] - a[1], kind: row.has(known.get(key(a))!) ? 3 : 1 };
    });
  return { slim, palings: [...new Set(row.values())] };
}
/** The same in one number under -1.5, for the second half of `spot`. */
export const slim = ({ x, z, kind }: Slim) =>
  -2 -
  ((((Math.round((Math.atan2(z, x) / (2 * Math.PI)) * TURNS) % TURNS) + TURNS) % TURNS) +
    TURNS * (Math.min(AWAY - 1, Math.round((Math.hypot(x, z) / MOST) * (AWAY - 1))) + AWAY * (kind - 1)));
/** Reads that number back, one piece after the other. */
const read = (code: N) => {
  const k = round(code.add(2).negate()).max(0).toVar(),
    take = (n: number) => {
      const v = mod(k, n).toVar();
      k.assign(floor(k.add(0.5).div(n)));
      return v;
    };
  return {
    turn: take(TURNS).mul((2 * Math.PI) / TURNS),
    r: take(AWAY)
      .mul(MOST / (AWAY - 1))
      .toVar(),
    /* 0 a bar, 1 the side of a board, 2 a bar in a row */ side: k,
  };
};

export const upright = Fn((_: any, b: any) => {
  const code = (attribute("spot", "vec2") as N).y.toVar(),
    at = (positionLocal as N).toVar();
  If(code.lessThan(-1.5), () => {
    const { turn, r, side } = read(code);
    If(abs(side.sub(1)).greaterThan(0.5), () => {
      const out = vec3(cos(turn), 0, sin(turn)).toVar(),
        /* how coarse the picture is there, or how far the bar slides while it is taken */ slid = distance(
          at.xz.sub(cameraPosition.xz).normalize().dot(carry.xz).mul(at.xz.sub(cameraPosition.xz).normalize()),
          carry.xz,
        ),
        pixel = distance(cameraPosition, at).mul(grain).toVar(),
        /* half the diagonal of a square bar one pixel and a bit wide */ alone = clamp(
          pixel.mul(0.78),
          r,
          r.mul(mix(WIRE, SWELL, smoothstep(0.0066, 0.0082, r))),
        );
      at.addAssign(
        out.mul(
          select(
            side.greaterThan(1.5),
            r.mul(smoothstep(IRON[0], IRON[1], max(pixel, slid.mul(0.3)).div(r.mul(Math.SQRT2))).oneMinus()),
            alone,
          ).sub(r),
        ),
      );
    });
  });
  if (b.needsPreviousData()) (positionPrevious as N).assign(at);
  return at;
})() as N;

/** Which way a round bar looks, all in all, to an eye that lies towards `v`: as much to the sun as the half of it that is seen. */
const half = (v: N, sun: N) => {
  const L = vec2(sun.x, sun.z).div(vec2(sun.x, sun.z).length().max(1e-3)).toVar(),
    x = dot(v, L).toVar(),
    c = x.mul(0.1427).add(0.3927).mul(x).add(0.25).clamp(0, 1).toVar(),
    across = vec2(L.y.negate(), L.x).toVar();
  return L.mul(c).add(across.mul(step(0, dot(across, v)).mul(2).sub(1)).mul(float(1).sub(c.mul(c)).sqrt())) as N;
};
/** The pane that stands in for a row of bars: how much iron a pixel holds, and which way that iron looks. `u` runs from bar to bar (0, 1, 2…), `share` is how much of
 *  a step one bar takes, `width` its thickness. A square bar seen from the side shows its flank too; and iron behind iron counts once, so that a fence is never a board. */
export const paling = (u: N, share: N, width: N, flat: N, sun: N) => {
  const e = cameraPosition.xz.sub(positionWorld.xz).toVar(),
    v = e.div(e.length().max(0.01)).toVar(),
    pixel = distance(cameraPosition, positionWorld).mul(grain),
    face = abs(dot(v, flat.xz.div(flat.xz.length().max(1e-3))))
      .max(0.02)
      .toVar();
  // while the shutter is open the bars run past: how much of a step they do is how soft they come out, as in any photograph taken from a scooter. Never so soft that the fence is gone
  const along = vec2(flat.z, flat.x.negate()).toVar(),
    slid = dot(along, carry.xz)
      .sub(
        dot(flat.xz, carry.xz)
          .mul(dot(along, v))
          .div(
            dot(flat.xz, v)
              .abs()
              .max(0.02)
              .mul(dot(flat.xz, v).lessThan(0).select(float(-1), float(1))),
          ),
      )
      .abs()
      .toVar();
  const c = share.mul(float(1).add(float(1).sub(face.mul(face)).max(0).sqrt().div(face))).toVar(),
    span = fwidth(u).mul(1.15).add(slid.mul(share).div(width).mul(0.4).min(0.26)).max(1e-4).toVar(),
    one = c.min(0.999),
    iron = (x: N) => {
      const q = x.add(one.mul(0.5));
      return floor(q)
        .mul(one)
        .add(min(fract(q), one));
    };
  const drawn = iron(u.add(span.mul(0.5)))
      .sub(iron(u.sub(span.mul(0.5))))
      .div(span)
      .clamp(0, 1),
    veil = float(1).sub(exp2(c.mul(-1.3))),
    melt = smoothstep(0.55, 1.5, span),
    n = half(v, sun);
  return {
    alpha: mix(drawn, veil, melt).mul(smoothstep(VEIL[0], VEIL[1], max(pixel, slid.mul(0.3)).div(width))),
    normal: cameraViewMatrix.transformDirection(vec3(n.x, 0, n.y)).normalize(),
  };
};

/** A bar has a side in the sun and one in the shade, and once both fall in one pixel only luck decides which is seen: a
 *  fence would draw arcs of light on itself. So from afar all its sides look the same way, the one that catches as much sun
 *  as the half of a round bar that we see. And the edge of a shutter, a bright thread that breaks into dashes, from afar
 *  looks where its face looks. `sun` points at it. Gives back how much of all this was done: somebody who looks at a bar against
 *  the light sees a hair of sun on its rim, and spread over the whole bar that hair would make a fence of embers. */
export const rounded = (normal: N, sun: N) => {
  const lean = varying(
      Fn(() => {
        const code = (attribute("spot", "vec2") as N).y,
          { turn, r, side } = read(code),
          slight = step(code, -1.5),
          edge = step(abs(side.sub(1)), 0.5).mul(slight);
        return vec3(cos(turn).mul(edge), sin(turn).mul(edge), r.mul(slight));
      })(),
    ) as N,
    r = lean.z,
    merged = float(0).toVar();
  If(r.greaterThan(1e-4), () => {
    const e = vec2(cameraPosition.x.sub(positionWorld.x), cameraPosition.z.sub(positionWorld.z)).toVar(),
      v = e.div(e.length().max(0.01)).toVar(),
      pixel = distance(cameraPosition, positionWorld).mul(grain).toVar(),
      n = vec2(0).toVar(),
      near = float(1).toVar();
    If(dot(lean.xy, lean.xy).greaterThan(0.5), () => {
      const face = vec2(lean.y.negate(), lean.x).toVar();
      n.assign(face.mul(step(0, dot(face, v)).mul(2).sub(1)));
      near.assign(smoothstep(1, 2.4, abs(dot(lean.xy, v)).mul(r).mul(2).div(pixel)));
    }).Else(() => {
      n.assign(half(v, sun));
      near.assign(smoothstep(2, 4.5, r.mul(Math.SQRT2).div(pixel)));
    });
    normal.assign(mix(cameraViewMatrix.transformDirection(vec3(n.x, 0, n.y)), normal, near).normalize());
    merged.assign(near.oneMinus());
  });
  return merged;
};
