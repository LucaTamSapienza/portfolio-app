// Tiles laid in metres, without a visible tile, and the bumps that go with them.
import * as TSL from "three/tsl";

const {
  abs,
  clamp,
  cross,
  dFdx,
  dFdy,
  dot,
  floor,
  fract,
  inverseSqrt,
  max,
  mix,
  normalViewGeometry,
  normalize,
  positionView,
  sin,
  smoothstep,
  texture,
  vec2,
  vec3,
} = TSL as any;
type N = any;
export const LUMA = vec3(0.2126, 0.7152, 0.0722);
/** Slow noise in four channels. */
export type Macro = (p: N) => N;
export interface Tile {
  /** Colour with height in alpha, and normal in red and alpha. */ c: N;
  n: N;
  /** Metres one tile covers. */ size: N;
  /** Roughness: base, how much the colour and the height change it. */ rough: N;
}

/** Colour, height and normal of a surface at `p` metres. Two shifted copies are blended by slow noise, so no eye finds the tile. */
export function lay(t: Tile, p: N, macro: Macro | null) {
  const q = p.mul(vec2(1, -1)).div(t.size).toVar();
  let col: N, nrm: N;
  if (macro) {
    const k = macro(q.mul(0.13)).r.mul(8).toVar(),
      i = floor(k),
      f = fract(k),
      a = sin(vec2(3, 7).mul(i)).toVar(),
      b = sin(vec2(3, 7).mul(i.add(1))).toVar(),
      dx = dFdx(q).toVar(),
      dy = dFdy(q).toVar();
    const A = texture(t.c, q.add(a)).grad(dx, dy).toVar(),
      B = texture(t.c, q.add(b)).grad(dx, dy).toVar(),
      w = smoothstep(0.2, 0.8, f.sub(A.a.sub(B.a).mul(0.4))).toVar();
    col = mix(A, B, w);
    nrm = mix(texture(t.n, q.add(a)).grad(dx, dy).ra, texture(t.n, q.add(b)).grad(dx, dy).ra, w);
  } else {
    col = texture(t.c, q);
    nrm = texture(t.n, q).ra;
  }
  col = col.toVar();
  const xy = nrm.mul(2).sub(1).toVar(),
    lum = dot(col.rgb, LUMA);
  return {
    col: col.rgb as N,
    h: col.a as N,
    n: xy as N,
    rough: clamp(t.rough.x.add(lum.mul(t.rough.y)).add(col.a.mul(t.rough.z)), 0.05, 1) as N,
  };
}
/** Tangent-space bump, with the frame taken from how `p` runs over the surface. */
export function bump(xy: N, p: N, amount: N = 1): N {
  const dp1 = dFdx(positionView),
    dp2 = dFdy(positionView),
    d1 = dFdx(p),
    d2 = dFdy(p),
    Ng = normalViewGeometry,
    a = cross(dp2, Ng),
    b = cross(Ng, dp1),
    T = a.mul(d1.x).add(b.mul(d2.x)),
    B = a.mul(d1.y).add(b.mul(d2.y)),
    k = inverseSqrt(max(max(dot(T, T), dot(B, B)), 1e-20));
  return normalize(
    T.mul(k)
      .mul(xy.x.mul(amount))
      .add(B.mul(k).mul(xy.y.mul(amount)))
      .add(Ng),
  );
}
/** The same dice for the same cell, always. */
export const dice = (cell: N, k: number | N = 0): N => fract(sin(dot(cell, vec2(12.9, 78.2)).add(k)).mul(43758.5));
/** Width of a pixel over `p`. */
export const pixels = (p: N): N => abs(dFdx(p)).add(abs(dFdy(p)));
