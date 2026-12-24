// How whoever moves is lit: six colours of soft light read from the place, the live cube for reflections, the sun as everybody else.
import { Color, EnvironmentNode, MeshPhysicalNodeMaterial, MeshStandardNodeMaterial, Vector2, type Material, type Object3D, type Mesh } from "three/webgpu";
import * as TSL from "three/tsl";
import { damp } from "../core/math.ts";
import type { LevelInfo } from "../world/level.ts";
import type { Surround } from "../world/surround.ts";

const { clamp, int, mix, normalWorld, positionWorld, uniform, uniformArray, vec3 } = TSL as any;
type N = any;

/** Reflections only: the diffuse part of the surroundings comes from the six colours. */
class Reflection extends EnvironmentNode {
  setup(b: any) { const c = b.context, keep = c.irradiance; c.irradiance = vec3(0).toVar(); const out = super.setup(b); c.irradiance = keep; return out; }
}

/** Where the six colours are read from: a finished place, or a guess made from its hour. */
export interface SoftLight { info: LevelInfo["probes"]; data: Uint32Array }

export class ActorLight {
  /** +x -x +y -y +z -z near the ground, then the same higher up. */
  private now = Array.from({ length: 12 }, () => new Color()); private want = Array.from({ length: 12 }, () => new Color());
  private cube = uniformArray(this.now, "color"); private heights = uniform(new Vector2(0.6, 3)); private floor = uniform(0);
  private made = new Map<Material, Material>();
  readonly ambient: N;
  /** A bounce card for whoever the picture is about: soft light only. */
  readonly card = uniform(1.7);
  constructor(readonly surround: Surround) {
    const n = normalWorld, w = n.mul(n), k = clamp(positionWorld.y.sub(this.floor).sub(this.heights.x).div(this.heights.y.sub(this.heights.x)), 0, 1);
    const side = (v: N, i: number) => mix(this.cube.element(v.greaterThan(0).select(int(i), int(i + 1))), this.cube.element(v.greaterThan(0).select(int(i + 6), int(i + 7))), k);
    this.ambient = side(n.x, 0).mul(w.x).add(side(n.y, 2).mul(w.y)).add(side(n.z, 4).mul(w.z));
  }

  /** The same material, lit the way actors are. */
  adopt<T extends Material>(m: T, tweak?: (m: MeshPhysicalNodeMaterial) => void): MeshStandardNodeMaterial {
    let out = this.made.get(m) as MeshStandardNodeMaterial | undefined; if (out) return out;
    if ((m as any).isNodeMaterial) out = m as any; else { out = (m as any).isMeshPhysicalMaterial ? new MeshPhysicalNodeMaterial() : new MeshStandardNodeMaterial(); for (const k in m) if (k !== "uuid" && k !== "id" && k !== "type") (out as any)[k] = (m as any)[k]; }
    (out as any).lightMapNode = this.ambient; (out as any).setupEnvironment = () => new Reflection(this.surround.node); tweak?.(out as MeshPhysicalNodeMaterial); this.made.set(m, out!); this.made.set(out!, out!); return out!;
  }
  /** The same, for somebody small and dark who has to be seen. */
  favour(o: Object3D) { o.traverse((c) => { const m = (c as Mesh).material as any; if (m?.isNodeMaterial && m.lightMapNode === this.ambient) m.lightMapNode = this.ambient.mul(this.card); }); }
  dress(o: Object3D, tweak?: (m: MeshPhysicalNodeMaterial, name: string) => void) { o.traverse((c) => { const q = c as Mesh; if (!q.isMesh) return; q.material = Array.isArray(q.material) ? q.material.map((m) => this.adopt(m, (x) => tweak?.(x, m.name))) : this.adopt(q.material, (x) => tweak?.(x, (q.material as Material).name)); q.castShadow = q.receiveShadow = !(q.material as Material).transparent; }); }

  /** Reads the place at a point. Places still in grey have a hemisphere light instead, so here they give nothing. */
  update(dt: number, soft: SoftLight | null, x: number, z: number, y: number, open: number, snap = false) {
    this.floor.value = y; const W = this.want, t = 1 - open;
    if (soft) { const [a, b] = soft.info.heights; this.heights.value.set(a, b); sample(soft, x, z, W); } else for (const w of W) w.setRGB(0, 0, 0);
    // orange concrete on every side once inside
    for (let i = 0; i < 12; i++) { const c = i % 6, k = (c === 2 ? 0.9 : c === 3 ? 0.5 : 0.62) * t, w = W[i], n = this.now[i]; w.setRGB(w.r * open + 0.62 * k, w.g * open + 0.3 * k, w.b * open + 0.11 * k); if (snap) n.copy(w); else n.setRGB(damp(n.r, w.r, 9, dt), damp(n.g, w.g, 9, dt), damp(n.b, w.b, 9, dt)); }
  }
}

const at = (d: Uint32Array, i: number, w: number, out: Color) => { const v = d[i], e = 2 ** ((v >>> 27) - 24) * w; out.r += (v & 511) * e; out.g += ((v >>> 9) & 511) * e; out.b += ((v >>> 18) & 511) * e; };
function sample({ info: p, data }: SoftLight, x: number, z: number, out: Color[]) {
  const u = Math.min(Math.max((x - p.x0) / p.step, 0), p.nx - 1.001), v = Math.min(Math.max((z - p.z0) / p.step, 0), p.nz - 1.001), i = Math.floor(u), j = Math.floor(v), f = u - i, g = v - j, layer = p.nx * p.nz;
  for (let k = 0; k < 12; k++) { const c = out[k].setRGB(0, 0, 0), o = k * layer; at(data, o + j * p.nx + i, (1 - f) * (1 - g), c); at(data, o + j * p.nx + i + 1, f * (1 - g), c); at(data, o + (j + 1) * p.nx + i, (1 - f) * g, c); at(data, o + (j + 1) * p.nx + i + 1, f * g, c); }
}
