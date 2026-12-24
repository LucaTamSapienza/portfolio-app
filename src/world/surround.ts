// What the scooter sees around itself: a small cube drawn one side per frame. Walls, sky and tunnel lamps slide
// over the paint because they are really there.
import { CubeCamera, CubeRenderTarget, HalfFloatType, LinearFilter, LinearMipmapLinearFilter, Node, PerspectiveCamera, Vector3, type Scene, type WebGPURenderer } from "three/webgpu";
import * as TSL from "three/tsl";
import { STATIC } from "./sun.ts";

const { cubeTexture, float, log2, max, reflectVector, roughness, uniform } = TSL as any;
type N = any;

/** The cube as an environment. Rougher surfaces read smaller mips, so nothing has to be blurred by hand. */
class LiveEnvironment extends (Node as any) {
  static get type() { return "LiveEnvironment"; }
  map: N; mips: number; gain: N;
  constructor(map: N, mips: number, gain: N) { super("vec3"); this.map = map; this.mips = mips; this.gain = gain; }
  setup(b: any): any {
    const c = b.context, dir = c.getUV ? c.getUV(this, b) : reflectVector, r = c.getTextureLevel ? c.getTextureLevel(this) : roughness;
    const level = max(float(this.mips - 1).add(log2(max(r, 0.004)).mul(1.2)), 0);
    return cubeTexture(this.map, dir, level).rgb.mul(this.gain);
  }
}

export class Surround {
  readonly target: CubeRenderTarget; readonly node: N; readonly gain = uniform(1);
  private cam: CubeCamera; private face = 0; private wait = 0;
  /** `rest` frames go by between one side and the next. */
  constructor(readonly size = 128, readonly rest = 0) {
    this.target = new CubeRenderTarget(size, { type: HalfFloatType, minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter, generateMipmaps: true });
    this.cam = new CubeCamera(0.15, 400, this.target); this.cam.layers.set(STATIC); this.node = new LiveEnvironment(this.target.texture, Math.log2(size), this.gain);
  }
  private aim(r: WebGPURenderer, p: Vector3) { const c = this.cam as any; if (c.coordinateSystem !== r.coordinateSystem) { c.coordinateSystem = r.coordinateSystem; c.updateCoordinateSystem(); } this.cam.position.copy(p); this.cam.updateMatrixWorld(true); }
  private draw(r: WebGPURenderer, scene: Scene, face: number) { const mrt = r.getMRT(), t = r.getRenderTarget(); r.setMRT(null); r.setRenderTarget(this.target, face); r.render(scene, this.cam.children[face] as PerspectiveCamera); r.setRenderTarget(t); r.setMRT(mrt); }
  /** One side per call. */
  update(r: WebGPURenderer, scene: Scene, p: Vector3) { if (this.wait-- > 0) return; this.wait = this.rest; this.aim(r, p); this.draw(r, scene, this.face); this.face = (this.face + 1) % 6; }
  /** All of it, when the place changes suddenly. */
  all(r: WebGPURenderer, scene: Scene, p: Vector3) { this.aim(r, p); for (let i = 0; i < 6; i++) this.draw(r, scene, i); }
  dispose() { this.target.dispose(); }
}
