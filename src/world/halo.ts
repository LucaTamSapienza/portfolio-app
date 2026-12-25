// Light of lamps that come and go, thrown on the street: drawn from above on a small sheet, read by whatever lies or stands there.
import { HalfFloatType, LinearFilter, MeshBasicNodeMaterial, QuadMesh, RenderTarget, Vector4, type Color, type Vector2, type Texture, type WebGPURenderer } from "three/webgpu";
import * as TSL from "three/tsl";

const { uv, vec2, vec4 } = TSL as any;
type N = any;
/** How a finished place reads it: `(x, z) * at.zw + at.xy` is the point of the picture. */
export interface Halo { map: Texture; at: Vector4; tint: Color; /** Lamps all alike: height in the world and light one metre away. With this the walls are lit too. */ lamp?: Vector2 }

export class HaloSheet implements Halo {
  readonly at: Vector4; lamp?: Vector2; private target: RenderTarget; private quad: QuadMesh;
  /** `light(xz)` is the irradiance on level ground, without its colour. `box`: x0, z0, x1, z1 in metres. */
  constructor(private renderer: WebGPURenderer, light: (xz: N) => N, [x0, z0, x1, z1]: [number, number, number, number], readonly tint: Color, w = 512, h = 256) {
    this.target = new RenderTarget(w, h, { type: HalfFloatType, depthBuffer: false, minFilter: LinearFilter, magFilter: LinearFilter, generateMipmaps: false });
    this.at = new Vector4(-x0 / (x1 - x0), -z0 / (z1 - z0), 1 / (x1 - x0), 1 / (z1 - z0));
    const m = new MeshBasicNodeMaterial(); m.name = "halo"; (m as any).fragmentNode = vec4(light((uv() as N).mul(vec2(x1 - x0, z1 - z0)).add(vec2(x0, z0))), 0, 0, 1); this.quad = new QuadMesh(m);
  }
  get map() { return this.target.texture; }
  /** Whenever a lamp has changed. */
  draw() { const r = this.renderer, t = r.getRenderTarget(), m = r.getMRT(); r.setMRT(null); r.setRenderTarget(this.target); this.quad.render(r); r.setRenderTarget(t); r.setMRT(m); }
  dispose() { this.target.dispose(); (this.quad.material as any).dispose(); }
}
