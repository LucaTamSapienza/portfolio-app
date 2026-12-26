// Where frames do not add up (phones) an outline has four looks per pixel and nothing else. These two make the most of them.
import { VaryingNode } from "three/webgpu";
import * as TSL from "three/tsl";

const { float, luminance, max, min, select, textureLoad, textureSize, uv, vec2 } = TSL as any;
type N = any;

let done = false;
/** The outline has four looks per pixel but the colour has one, taken in the middle. On an edge the middle may well be off the triangle, and what is read there
 *  (the next patch of a picture, a point behind the surface) was a row of dark dots around everybody. This has every value read where the triangle is. */
export function inside() {
  if (done) return;
  done = true;
  const p = (VaryingNode as any).prototype,
    was = p.setupVarying;
  p.setupVarying = function (b: N) {
    if (this.interpolationType === null && !/int|uvec|ivec/.test(this.getNodeType(b))) this.setInterpolation("perspective", "centroid");
    return was.call(this, b);
  };
}

/** Four looks averaged as light are not four looks averaged as picture: a dark twig on a bright sky keeps its steps. This finds which way an edge runs and blends along it
 *  (FXAA, the short version), on light squeezed between 0 and 1. It gives back exposed light. */
export function along(t: N, exposure: N): N {
  const px = float(1)
      .div(vec2(textureSize(textureLoad(t))))
      .toVar(),
    squeeze = (c: N) => {
      const e = max(c, 0).mul(exposure).toVar();
      return e.div(luminance(e).add(1)).sqrt();
    };
  const tap = (at: N) => squeeze(t.sample(uv().add(at.mul(px))).level(float(0)).rgb).toVar(),
    m = tap(vec2(0, 0)),
    nw = tap(vec2(-1, -1)),
    ne = tap(vec2(1, -1)),
    sw = tap(vec2(-1, 1)),
    se = tap(vec2(1, 1));
  const L = (c: N) => luminance(c).toVar(),
    lm = L(m),
    a = L(nw),
    b = L(ne),
    c = L(sw),
    d = L(se),
    lo = min(lm, min(min(a, b), min(c, d))).toVar(),
    hi = max(lm, max(max(a, b), max(c, d))).toVar();
  const way = vec2(c.add(d).sub(a.add(b)), a.add(c).sub(b.add(d))).toVar(),
    little = a
      .add(b)
      .add(c)
      .add(d)
      .mul(0.03125)
      .max(1 / 128),
    dir = way.div(min(way.x.abs(), way.y.abs()).add(little)).clamp(-8, 8).toVar();
  const near = tap(dir.mul(-1 / 6))
      .add(tap(dir.mul(1 / 6)))
      .mul(0.5)
      .toVar(),
    wide = near
      .mul(0.5)
      .add(
        tap(dir.mul(-0.5))
          .add(tap(dir.mul(0.5)))
          .mul(0.25),
      )
      .toVar(),
    lw = L(wide);
  const s = select(hi.sub(lo).lessThan(max(hi.mul(0.1), 0.03)), m, select(lw.lessThan(lo).or(lw.greaterThan(hi)), near, wide)).toVar(),
    q = s.mul(s).toVar();
  return q.div(max(luminance(q).oneMinus(), 0.02));
}
