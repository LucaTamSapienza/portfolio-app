// The street upside down: what puddles, wet cobbles and the basin show. The place is drawn a second time from below the
// ground, only while there is something wet to look at.
import { LinearFilter, LinearMipmapLinearFilter, Matrix4, PerspectiveCamera, Plane, Vector2, Vector3, Vector4, WebGPUCoordinateSystem, type RenderTarget } from "three/webgpu";
import * as TSL from "three/tsl";
import type { Stage } from "../core/stage.ts";
import { DRY, MIRRORED, MOVING } from "./sun.ts";

const { cameraPosition, clamp, float, fract, dot, interleavedGradientNoise, length, log2, max, min, positionWorld, screenCoordinate, screenSize, screenUV, sin, smoothstep, texture, time, uniform, vec2, vec3 } = TSL as any;
type N = any;

export class Mirror {
  readonly target: RenderTarget;
  /** 1 while the picture is fresh. */
  readonly on = uniform(0);
  /** Height of the water. */
  y = 0; private level = uniform(0);
  private cam = new PerspectiveCamera(); private map: N; private size = new Vector2(); private plane = new Plane(); private clip = new Vector4(); private q = new Vector4(); private at = new Vector3(); private up = new Vector3(0, 1, 0); private to = new Vector3(); private rot = new Matrix4();
  constructor(readonly stage: Stage, public scale: number) { this.target = stage.sheet(4, 4, { generateMipmaps: true, minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter }); this.cam.layers.set(stage.tier.lod === 1 ? DRY : MIRRORED); if (stage.tier.lod === 1) this.cam.layers.enable(MOVING); this.cam.matrixAutoUpdate = true; this.map = texture(this.target.textures[0]); }

  /** Light that comes back from a wet surface: `slope` is how much the water leans in x and z, `rough` smears it towards the eye as real roads do. */
  see(slope: N, rough: N): N {
    const far = length(cameraPosition.sub(positionWorld)), base = vec2(screenUV.x, screenUV.y.oneMinus()), lean = slope.mul(clamp(float(9).div(far.add(3)), 0.15, 1.4));
    // on a road that is only damp a lamp is not a spot but a streak that comes all the way to the feet of who looks: low light spreads up and down, hardly sideways
    const r = rough.mul(rough), spread = r.mul(0.95).toVar(), level = clamp(log2(max(r.mul(screenSize.y).mul(this.scale * 0.06), 1)), 0, 3.6), n = interleavedGradientNoise(screenCoordinate.xy.add(fract(time.mul(7.13)).mul(61))).toVar(); let sum: N = vec3(0), all = 0;
    for (let i = 0; i < 6; i++) { const w = 1 - Math.abs(i - 2.2) / 5, k = n.add(i).div(6).sub(0.42); all += w; sum = sum.add(min(this.map.sample(clamp(base.add(lean).add(vec2(sin(n.mul(40).add(i * 2.1)).mul(spread).mul(0.055), k.mul(spread))), 0.002, 0.998)).level(level).rgb, vec3(9)).mul(w)); }
    // a mirror is true at its own height only: up a slope it would show things where they are not
    return sum.div(all).mul(this.on).mul(smoothstep(0.5, 0.12, positionWorld.y.sub(this.level).abs()));
  }

  /** Draws the reflected world. Call it before the picture, with the camera already in place. */
  render(camera: PerspectiveCamera) {
    const r = this.stage.renderer, c = this.cam, h = this.y; r.getDrawingBufferSize(this.size); const w = Math.max(2, Math.round(this.size.x * this.scale)), t = Math.max(2, Math.round(this.size.y * this.scale)); if (this.target.width !== w || this.target.height !== t) this.target.setSize(w, t);
    if (camera.position.y < h + 0.05) { this.on.value = 0; return; } this.level.value = h;
    const flip = (v: Vector3) => v.setY(2 * h - v.y); this.rot.extractRotation(camera.matrixWorld);
    this.at.setFromMatrixPosition(camera.matrixWorld); this.to.set(0, 0, -1).applyMatrix4(this.rot).add(this.at); flip(this.to); flip(this.at);
    c.coordinateSystem = camera.coordinateSystem; c.position.copy(this.at); this.up.set(0, 1, 0).applyMatrix4(this.rot); c.up.set(this.up.x, -this.up.y, this.up.z).negate(); c.lookAt(this.to); c.near = camera.near; c.far = 420; c.updateMatrixWorld(); c.projectionMatrix.copy(camera.projectionMatrix);
    // everything under the water stays out of the picture (Lengyel, Oblique View Frustum)
    const P = c.projectionMatrix.elements, L = this.clip; this.plane.setFromNormalAndCoplanarPoint(new Vector3(0, 1, 0), new Vector3(0, h - 0.02, 0)).applyMatrix4(c.matrixWorldInverse); L.set(this.plane.normal.x, this.plane.normal.y, this.plane.normal.z, this.plane.constant);
    this.q.set((Math.sign(L.x) + P[8]) / P[0], (Math.sign(L.y) + P[9]) / P[5], -1, (1 + P[10]) / P[14]); L.multiplyScalar(1 / L.dot(this.q)); P[2] = L.x; P[6] = L.y; P[10] = r.coordinateSystem === WebGPUCoordinateSystem ? L.z : L.z + 1; P[14] = L.w; c.projectionMatrixInverse.copy(c.projectionMatrix).invert();
    this.stage.draw(c, this.target); this.on.value = 1;
  }
  dispose() { this.target.dispose(); }
}

/** Rings where drops land, as a slope. Two sizes of cells so that nobody sees the grid. */
export function rings(power: N): N {
  const cell = (size: number, seed: number): N => {
    const p = positionWorld.xz.div(size).add(seed), i = p.floor(), f = fract(p), h = fract(sin(vec3(dot(i, vec2(127.1, 311.7)), dot(i, vec2(269.5, 183.3)), dot(i, vec2(419.2, 371.9)))).mul(43758.5453)), t = fract(time.mul(1.15).add(h.z)), d = f.sub(h.xy.mul(0.5).add(0.25)), l = length(d).max(1e-3), edge = l.sub(t.mul(0.42));
    return d.div(l).mul(sin(edge.mul(62))).mul(clamp(float(1).sub(edge.abs().mul(9)), 0, 1)).mul(t.oneMinus()).mul(h.z.lessThan(power).select(1, 0));
  };
  return cell(0.31, 0).add(cell(0.23, 17.3)).mul(0.11);
}
