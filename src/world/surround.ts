// What the scooter sees around itself: a small cube drawn one side per frame. Walls, sky and tunnel lamps slide
// over the paint because they are really there.
import { CubeCamera, CubeRenderTarget, HalfFloatType, LinearFilter, LinearMipmapLinearFilter, Node, Vector3, type PerspectiveCamera, type RenderTarget } from "three/webgpu";
import * as TSL from "three/tsl";
import type { Stage } from "../core/stage.ts";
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
  private cam: CubeCamera; private face = 0; private wait = 0; private sheet: RenderTarget | null = null; private to = new Vector3();
  /** `rest` frames go by between one side and the next. */
  constructor(readonly stage: Stage, readonly size = 128, readonly rest = 0) {
    this.target = new CubeRenderTarget(size, { type: HalfFloatType, minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter, generateMipmaps: true });
    this.cam = new CubeCamera(0.15, 400, this.target); this.cam.layers.set(STATIC); if (stage.webgpu) { this.sheet = stage.sheet(size, size); stage.renderer.initRenderTarget(this.target); } this.node = new LiveEnvironment(this.target.texture, Math.log2(size), this.gain);
  }
  private aim(p: Vector3) { const c = this.cam as any, r = this.stage.renderer; if (c.coordinateSystem !== r.coordinateSystem) { c.coordinateSystem = r.coordinateSystem; c.updateCoordinateSystem(); } this.cam.position.copy(p); this.cam.updateMatrixWorld(true); }
  private draw(face: number) { const c = this.cam.children[face] as PerspectiveCamera; if (!this.sheet) { this.stage.draw(c, this.target, face); return; } this.stage.draw(c, this.sheet); this.stage.renderer.copyTextureToTexture(this.sheet.textures[0], this.target.texture, null, this.to.set(0, 0, face)); }
  /** One side per call. */
  update(p: Vector3) { if (this.wait-- > 0) return; this.wait = this.rest; this.aim(p); this.draw(this.face); this.face = (this.face + 1) % 6; }
  /** All of it, when the place changes suddenly. */
  all(p: Vector3) { this.aim(p); for (let i = 0; i < 6; i++) this.draw(i); }
  dispose() { this.target.dispose(); this.sheet?.dispose(); }
}
