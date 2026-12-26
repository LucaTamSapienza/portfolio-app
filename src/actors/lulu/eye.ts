// Lulù's eyes: an iris with a live pupil, drawn here and given to the common shader. A shader of their own would cost a
// third of a second of waiting to whoever comes with Safari.
import {
  BufferAttribute,
  DataTexture,
  LinearFilter,
  LinearMipmapLinearFilter,
  RGBAFormat,
  SRGBColorSpace,
  Vector3,
  type BufferGeometry,
  type Texture,
} from "three/webgpu";
import { lerp, smooth } from "../../core/math.ts";
import { solid } from "../../core/matter.ts";

/** The iris reaches this fraction of the polar map (see tools/blender/lulu/iris.py). */
const IRIS = 0.531,
  N = 192;
const lin = (v: number) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4),
  srgb = (v: number) => (v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055);

export class Eye {
  readonly material;
  private px = new Uint8Array(N * N * 4);
  private map: DataTexture;
  private iris: [number, number, number, number, number, number, number][] = [];
  private now = -1;
  constructor(map: Texture, amber = false) {
    const c = document.createElement("canvas");
    c.width = c.height = N;
    const g = c.getContext("2d", { willReadFrequently: true })!;
    g.drawImage(map.image as CanvasImageSource, 0, 0, N, N);
    const src = g.getImageData(0, 0, N, N).data;
    for (let j = 0; j < N; j++)
      for (let i = 0; i < N; i++) {
        const o = (j * N + i) * 4,
          x = (((i + 0.5) / N - 0.5) * 2) / IRIS,
          y = (((j + 0.5) / N - 0.5) * 2) / IRIS,
          r = Math.hypot(x, y);
        this.px.set([src[o], src[o + 1], src[o + 2], 255], o);
        if (r > 1.02) continue;
        // the cornea is a lens: it gathers light on the iris, so an eye is always brighter than the fur around it. The upper lid keeps the top in the shade
        const rim = (smooth(1, 0.82, r) * 0.6 + 0.4) * (smooth(0.85, 0.05, y) * 0.7 + 0.3),
          k = smooth(1.02, 0.98, r),
          raw = [0, 1, 2].map((n) => {
            const v = lin(src[o + n] / 255);
            return lerp(v, Math.min(v ** 1.3 * 1.5, 0.6) * rim, k);
          }),
          l = 0.2126 * raw[0] + 0.7152 * raw[1] + 0.0722 * raw[2],
          [a, b, d] = amber ? [1.75, 0.86, 0.14].map((t, n) => lerp(raw[n], l * t, k)) : raw;
        this.iris.push([o, x, y, a, b, d, k]);
      }
    this.map = new DataTexture(this.px, N, N, RGBAFormat);
    this.map.colorSpace = SRGBColorSpace;
    this.map.magFilter = LinearFilter;
    this.map.minFilter = LinearMipmapLinearFilter;
    this.map.generateMipmaps = true;
    this.map.anisotropy = 4;
    this.material = solid({ map: this.map, rough: 0.05, specular: 1 }, "eye");
    this.pupil = 0.35;
  }
  dispose() {
    this.map.dispose();
  }
  /** 0 is the slit of full sun, 1 the round black well of the night. */
  set pupil(v: number) {
    if (Math.abs(v - this.now) < 0.03) return;
    this.now = v;
    // a cat's pupil closes sideways and keeps most of its height: two arcs that meet in points when it is a slit, a circle when it is open
    // Even at night there is green all around it: a well as wide as the eye is an owl. And what is left of the iris drinks what light there is
    const w = lerp(0.13, 0.55, v),
      h = lerp(0.7, 0.66, v),
      round = smooth(0.35, 0.8, v),
      up = 1 + 0.7 * v;
    for (const [o, x, y, r, g, b, k] of this.iris) {
      const a = Math.abs(x) / w,
        c = Math.abs(y) / h,
        hole = smooth(0.92, 1.06, lerp(a + c * c, Math.hypot(a, c), round)),
        d = lerp(1, (hole * 0.985 + 0.015) * up, k);
      [r, g, b].forEach((c, n) => {
        this.px[o + n] = srgb(Math.min(c * d, 1)) * 255 + 0.5;
      });
    }
    this.map.needsUpdate = true;
  }
}

/** What shines on an eye is the cornea, a smaller ball that sticks out of it: the iris reflects as if it were there. */
export function bulge(g: BufferGeometry) {
  const p = g.attributes.position as BufferAttribute,
    uv = g.attributes.uv as BufferAttribute,
    n = g.attributes.normal as BufferAttribute;
  g.computeBoundingBox();
  const c = g.boundingBox!.getCenter(new Vector3()),
    axis = new Vector3(),
    v = new Vector3(),
    side = new Vector3(),
    at = (i: number) => (Math.hypot(uv.getX(i) - 0.5, uv.getY(i) - 0.5) * 2) / IRIS;
  let front = 0,
    edge = 0;
  for (let i = 1; i < p.count; i++) if (at(i) < at(front)) front = i;
  axis.fromBufferAttribute(p, front).sub(c);
  const R = axis.length();
  axis.normalize();
  const across = (i: number) => {
    v.fromBufferAttribute(p, i).sub(c);
    return side.copy(v).addScaledVector(axis, -v.dot(axis)).length();
  };
  for (let i = 0; i < p.count; i++) if (at(i) < 1) edge = Math.max(edge, across(i));
  const small = Math.max(edge * 1.08, R * 0.62);
  for (let i = 0; i < p.count; i++) {
    const k = smooth(1.12, 0.92, at(i));
    if (k <= 0) continue;
    const r = across(i);
    v.copy(axis)
      .multiplyScalar(Math.sqrt(Math.max(small * small - r * r, 0)))
      .add(side)
      .normalize();
    const o = new Vector3().fromBufferAttribute(n, i).normalize().lerp(v, k).normalize();
    n.setXYZ(i, o.x, o.y, o.z);
  }
  n.needsUpdate = true;
}
