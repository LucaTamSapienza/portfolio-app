// Light of lamps that come and go, thrown on the street: drawn from above on a small sheet, read by whatever lies or stands there.
import {
  DoubleSide,
  HalfFloatType,
  LinearFilter,
  Mesh,
  MeshBasicNodeMaterial,
  OrthographicCamera,
  PlaneGeometry,
  QuadMesh,
  RenderTarget,
  Vector4,
  type Color,
  type Vector2,
  type Texture,
  type WebGPURenderer,
} from "three/webgpu";
import * as TSL from "three/tsl";

const { uv, varying, vec2, vec4 } = TSL as any;
type N = any;
/** How a finished place reads it: `(x, z) * at.zw + at.xy` is the point of the picture. */
export interface Halo {
  map: Texture;
  at: Vector4;
  tint: Color;
  /** Lamps all alike: height in the world and light one metre away. With this the walls are lit too. */ lamp?: Vector2;
}

const EYE = new OrthographicCamera(-1, 1, 1, -1, -1, 1);

export class HaloSheet implements Halo {
  readonly at: Vector4;
  lamp?: Vector2;
  private target: RenderTarget;
  private quad: Mesh;
  /** `light(xz)` is the irradiance on level ground, without its colour: alone it is the fourth number of the sheet. `far(xz)` adds to it, and says in y and z how much comes sideways, towards +x and +z. `box`: x0, z0, x1, z1 in metres. `each`: it changes within a stride, and is reckoned at every point. */
  constructor(
    private renderer: WebGPURenderer,
    light: (xz: N) => N,
    [x0, z0, x1, z1]: [number, number, number, number],
    readonly tint: Color,
    w = 512,
    h = 256,
    far?: (xz: N) => N,
    each = false,
  ) {
    this.target = new RenderTarget(w, h, {
      type: HalfFloatType,
      depthBuffer: false,
      minFilter: LinearFilter,
      magFilter: LinearFilter,
      generateMipmaps: false,
    });
    this.at = new Vector4(-x0 / (x1 - x0), -z0 / (z1 - z0), 1 / (x1 - x0), 1 / (z1 - z0));
    const m = new MeshBasicNodeMaterial(),
      at = (uv() as N).mul(vec2(x1 - x0, z1 - z0)).add(vec2(x0, z0)),
      near = light(at);
    m.name = "halo";
    m.side = DoubleSide;
    // light from far away changes slowly: it is reckoned at the corners of a grid
    if (far) {
      const f = each ? far(at) : varying(far(at));
      (m as any).fragmentNode = vec4(near.add(f.x), f.y, f.z, near);
    } else (m as any).fragmentNode = vec4(near, 0, 0, near);
    // the usual triangle of a full screen has three corners and no more: a grid is a plain mesh. A picture counts its rows from the top
    if (far && !each) {
      const g = new PlaneGeometry(2, 2, 72, 54),
        t = g.attributes.uv;
      for (let i = 0; i < t.count; i++) t.setY(i, 1 - t.getY(i));
      this.quad = new Mesh(g, m);
      this.quad.frustumCulled = false;
    } else this.quad = new QuadMesh(m);
  }
  get map() {
    return this.target.texture;
  }
  /** Whenever a lamp has changed. */
  draw() {
    const r = this.renderer,
      t = r.getRenderTarget(),
      m = r.getMRT();
    r.setMRT(null);
    r.setRenderTarget(this.target);
    this.quad instanceof QuadMesh ? this.quad.render(r) : r.render(this.quad, EYE);
    r.setRenderTarget(t);
    r.setMRT(m);
  }
  dispose() {
    this.target.dispose();
    if (!(this.quad instanceof QuadMesh)) this.quad.geometry.dispose();
    (this.quad.material as any).dispose();
  }
}
