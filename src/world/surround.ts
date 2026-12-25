// What the scooter sees around itself: a small cube drawn one side per frame. Walls, sky and tunnel lamps slide
// over the paint because they are really there.
import { CubeCamera, CubeRenderTarget, HalfFloatType, LinearFilter, LinearMipmapLinearFilter, Vector3, type PerspectiveCamera, type RenderTarget } from "three/webgpu";
import type { Stage } from "../core/stage.ts";
import { BIG, STATIC } from "./sun.ts";

export class Surround {
  readonly target: CubeRenderTarget;
  /** The cube is being painted directly: nobody may look into it. Where a sheet stands in between this never happens. */
  blind = false;
  private cam: CubeCamera; private face = 0; private wait = 0; private sheet: RenderTarget | null = null; private to = new Vector3();
  /** `rest` frames go by between one side and the next. */
  constructor(readonly stage: Stage, readonly size = 128, public rest = 0) {
    this.target = new CubeRenderTarget(size, { type: HalfFloatType, minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter, generateMipmaps: true });
    this.cam = new CubeCamera(0.15, 400, this.target); this.cam.layers.set(stage.tier.lod === 1 ? BIG : STATIC); if (stage.webgpu) { this.sheet = stage.sheet(size, size); stage.renderer.initRenderTarget(this.target); }
  }
  private aim(p: Vector3) { const c = this.cam as any, r = this.stage.renderer; if (c.coordinateSystem !== r.coordinateSystem) { c.coordinateSystem = r.coordinateSystem; c.updateCoordinateSystem(); } this.cam.position.copy(p); this.cam.updateMatrixWorld(true); }
  private draw(face: number) { const c = this.cam.children[face] as PerspectiveCamera; if (!this.sheet) { this.blind = true; this.stage.draw(c, this.target, face); this.blind = false; return; } this.stage.draw(c, this.sheet); this.stage.renderer.copyTextureToTexture(this.sheet.textures[0], this.target.texture, null, this.to.set(0, 0, face)); }
  /** One side per call. */
  update(p: Vector3) { if (this.wait-- > 0) return; this.wait = this.rest; this.aim(p); this.draw(this.face); this.face = (this.face + 1) % 6; }
  /** All of it, when the place changes suddenly. */
  all(p: Vector3) { this.aim(p); for (let i = 0; i < 6; i++) this.draw(i); }
  dispose() { this.target.dispose(); this.sheet?.dispose(); }
}
