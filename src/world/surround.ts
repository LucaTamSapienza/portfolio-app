// What the scooter sees around itself: a small cube drawn one side per frame. Walls, sky and tunnel lamps slide
// over the paint because they are really there.
import {
  CubeCamera,
  CubeRenderTarget,
  HalfFloatType,
  LinearFilter,
  LinearMipmapLinearFilter,
  Vector3,
  type PerspectiveCamera,
  type RenderTarget,
} from "three/webgpu";
import type { Stage } from "../core/stage.ts";
import { BIG, CROWNS } from "./sun.ts";

/** A place under a roof. Whoever looks from in there, or from its door, must not see the sky of the street in what shines. */
export interface Indoors {
  /** Whether an eye there looks at this place. */ holds(eye: Vector3): boolean;
  /** Where to paint from. */ readonly heart: Vector3;
}
export const ROOMS = new Set<Indoors>();

export class Surround {
  readonly target: CubeRenderTarget;
  /** The cube is being painted directly: nobody may look into it. Where a sheet stands in between this never happens. */
  blind = false;
  private cam: CubeCamera;
  private face = 0;
  private wait = 0;
  private sheet: RenderTarget | null = null;
  private to = new Vector3();
  /** `rest` frames go by between one side and the next, when the place around it stays the same for that long. */
  constructor(
    readonly stage: Stage,
    readonly size = 128,
    public rest = 0,
  ) {
    this.target = new CubeRenderTarget(size, {
      type: HalfFloatType,
      minFilter: LinearMipmapLinearFilter,
      magFilter: LinearFilter,
      generateMipmaps: true,
    });
    this.cam = new CubeCamera(0.15, 400, this.target);
    this.cam.layers.set(BIG);
    if (stage.tier.lod === 0) this.cam.layers.enable(CROWNS);
    if (stage.webgpu) {
      this.sheet = stage.sheet(size, size);
      stage.renderer.initRenderTarget(this.target);
    }
  }
  /** Sides whose smaller copies are out of date: left to itself three makes those of all six every time. */
  private get fresh(): Set<number> {
    return ((this.stage.renderer.backend as any).get(this.target.texture).mipmapLayers ??= new Set());
  }
  private room: Indoors | null = null;
  private rush = 0;
  /** The eye is in a room, or at its door. */
  get indoors() {
    return !!this.room;
  }
  /** Which room the eye is in, if any. Six sides in a row when that changes: a street must not linger in what shines. */
  private enter() {
    const eye = this.stage.camera?.position;
    let now: Indoors | null = null;
    if (eye) for (const q of ROOMS) if (q.holds(eye)) now = q;
    if (now !== this.room) {
      this.room = now;
      this.rush = 6;
    }
  }
  private aim(at: Vector3) {
    const c = this.cam as any,
      r = this.stage.renderer,
      p = this.room?.heart ?? at;
    if (c.coordinateSystem !== r.coordinateSystem) {
      c.coordinateSystem = r.coordinateSystem;
      c.updateCoordinateSystem();
    }
    this.cam.position.copy(p);
    this.cam.updateMatrixWorld(true);
  }
  private draw(face: number) {
    const c = this.cam.children[face] as PerspectiveCamera;
    if (!this.sheet) {
      this.blind = true;
      this.stage.draw(c, this.target, face);
      this.blind = false;
      return;
    }
    this.stage.draw(c, this.sheet);
    this.fresh.add(face);
    this.stage.renderer.copyTextureToTexture(this.sheet.textures[0], this.target.texture, null, this.to.set(0, 0, face));
  }
  /** One side per call. `brisk`: in a tunnel a lamp goes by every second, and there is little else to draw. */
  update(p: Vector3, brisk = false) {
    this.enter();
    if (this.rush > 0) this.rush--;
    else if (this.wait-- > 0) return;
    this.wait = brisk ? 0 : this.rest;
    this.aim(p);
    this.draw(this.face);
    this.face = (this.face + 1) % 6;
  }
  /** All of it, when the place changes suddenly. */
  all(p: Vector3) {
    this.enter();
    this.rush = 0;
    this.aim(p);
    for (let i = 0; i < 6; i++) this.draw(i);
  }
  dispose() {
    this.target.dispose();
    this.sheet?.dispose();
  }
}
