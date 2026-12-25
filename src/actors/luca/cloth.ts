// What Luca wears, up close: the weave comes from small tiles laid in metres, the folds from the baked maps.
import { Color, Matrix4, RepeatWrapping, TextureLoader, type BufferAttribute, type Mesh, type Object3D, type SkinnedMesh, type Texture } from "three/webgpu";
import { clamp, smooth } from "../../core/math.ts";
import type { Look } from "../../core/matter.ts";
import { crop } from "./hair.ts";

/** One tile of cloth: normal in red and green, brightness of the thread in blue. */
export type FabricName = "knit" | "denim" | "ballistic" | "webbing" | "leather";
export type Fabrics = Record<FabricName, Texture>;
export async function loadFabrics(base = "/assets/tex/fabric/", anisotropy = 8): Promise<Fabrics> {
  const load = new TextureLoader(), names: FabricName[] = ["knit", "denim", "ballistic", "webbing", "leather"];
  return Object.fromEntries(await Promise.all(names.map(async (n) => {
    const t = await load.loadAsync(`${base}${n}.webp`); t.flipY = false; t.wrapS = t.wrapT = RepeatWrapping; t.anisotropy = anisotropy; t.name = n; return [n, t];
  }))) as Fabrics;
}

/** What one unit of the first UV set measures: the packer squeezes four metres into it. */
const METRES = 4;
/** cloth: which tile. size: metres one tile covers. relief, thread: strength of its bumps and of its light and dark. */
interface Weave { cloth: FabricName; size: number; relief: number; thread: number; fuzz?: number }
const WEAVES: Record<string, Weave> = {
  knit: { cloth: "knit", size: 0.032, relief: 0.8, thread: 0.45, fuzz: 0x0b1024 },
  denim: { cloth: "denim", size: 0.02, relief: 0.75, thread: 0.35, fuzz: 0x111417 },
  backpack_fabric: { cloth: "ballistic", size: 0.024, relief: 1.15, thread: 0.6 },
  strap: { cloth: "webbing", size: 0.02, relief: 0.8, thread: 0.4 },
  strap_pad: { cloth: "ballistic", size: 0.024, relief: 0.7, thread: 0.4 },
  sneaker: { cloth: "leather", size: 0.23, relief: 0.35, thread: 0.12 },
};

/** Finishes one material. The names come from the model: walk versions of a cloth only differ in their baked folds. */
export const tailor = (f: Fabrics | null) => (l: Look, name: string) => {
  const kind = name.replace(/_(walk|ride|sit)$/, ""), w = WEAVES[kind];
  if (w && f) { l.weave = f[w.cloth]; l.weaves = METRES / w.size; l.relief = w.relief; l.thread = w.thread; if (w.fuzz) l.fuzz = new Color(w.fuzz).multiplyScalar(0.6); }
  // Cloth is a coarse grid with fine light on it: where the sun grazes, its own triangles would show up as a chessboard of
  // shadow. Asking for the shadow a finger above the cloth hides them.
  // The folds of the knit are deeper than that, and a fold that shades its neighbour on so coarse a map is a stain.
  if (kind === "denim") l.lift = 0.012; if (kind === "knit") l.lift = 0.024;
  // Matt wool and matt nylon: with the shine of plastic a black cloth is grey as soon as the sun comes out.
  if (kind === "knit") l.specular = 0.45; if (kind === "backpack_fabric" || kind === "strap_pad" || kind === "strap") l.specular = 0.32;
  if (kind === "helmet_shell") { l.coat = 0.55; l.coatRough = 0.18; } if (kind === "visor") { l.opacity = 0.2; l.rough = 0.04; } if (kind === "eye") l.rough = 0.12; if (kind === "skin") l.specular = 0.7;
};

/** Hair follows the head and nothing else, so it hangs from it instead of being bent bone by bone. What it is made of is in hair.ts. */
export function hairdresser(o: Object3D, layers: number) {
  const locks: SkinnedMesh[] = []; o.traverse((c) => { const q = c as SkinnedMesh; if (q.isSkinnedMesh && /^hair/.test((q.material as any)?.name)) locks.push(q); }); const body = o.getObjectByName("body") as SkinnedMesh, all = locks.find((q) => q.name === "hair")!;
  const grown = locks.map((q) => { const g = q.geometry, w = g.attributes.skinWeight, k = [w.getX(0), w.getY(0), w.getZ(0), w.getW(0)], j = g.attributes.skinIndex, i = [j.getX(0), j.getY(0), j.getZ(0), j.getW(0)][k.indexOf(Math.max(...k))]; return [q, q.skeleton.bones[i], crop(body, q, all, new Matrix4().multiplyMatrices(q.skeleton.boneInverses[i], q.bindMatrix), layers)] as const; });
  for (const [q, bone, h] of grown) { q.removeFromParent(); q.geometry.dispose(); bone.add(h); }
}

/** Two wide legs side by side in the same light are a skirt: where one looks at the other, and at the hem of the shirt, it is dark. */
export function legs(o: Object3D) {
  o.traverse((c) => {
    const m = c as Mesh; if (!m.isMesh || !/^denim_walk/.test((m.material as any).name)) return; const g = m.geometry, p = g.attributes.position, n = g.attributes.normal, k = g.attributes.color as BufferAttribute;
    for (let i = 0; i < p.count; i++) { const y = p.getY(i); if (y > 0.93) continue; const side = p.getX(i) > 0 ? 1 : -1, inward = clamp(-n.getX(i) * side, 0, 1), x = Math.abs(p.getX(i)), d = (1 - 0.82 * smooth(0.18, 0.8, inward) * smooth(0.13, 0.05, x) * smooth(0.12, 0.4, y)) * (1 - 0.8 * smooth(0.045, 0.012, x) * smooth(0.88, 0.78, y)); k.setXYZ(i, k.getX(i) * d, k.getY(i) * d, k.getZ(i) * d); } k.needsUpdate = true;
  });
}

/** Cloth that fell on a bent knee balloons when the leg goes straight: another fall brings it back to the leg. Written here
 *  and not by the graphics card, which would want a shader for every mesh that changes shape. */
export class Fold {
  private at: Float32Array; private by: Float32Array; private n: Int16Array; private nby: Float32Array | null; private now = 0;
  private constructor(private pos: BufferAttribute, private nor: BufferAttribute, by: BufferAttribute, nby?: BufferAttribute) {
    const list = (a: BufferAttribute) => { const o = new Float32Array(a.count * 3); for (let i = 0; i < a.count; i++) { o[i * 3] = a.getX(i); o[i * 3 + 1] = a.getY(i); o[i * 3 + 2] = a.getZ(i); } return o; };
    this.at = new Float32Array(pos.array); this.by = list(by); this.n = new Int16Array(nor.array as Int16Array); this.nby = nby ? list(nby) : null;
  }
  /** Takes the changing shapes of a dressed model in its own hands. */
  static take(o: Object3D) {
    const out: Fold[] = []; o.traverse((c) => { const m = c as Mesh, g = m.geometry; if (!m.isMesh || !g.morphAttributes.position?.length) return; out.push(new Fold(g.attributes.position as BufferAttribute, g.attributes.normal as BufferAttribute, g.morphAttributes.position[0] as BufferAttribute, g.morphAttributes.normal?.[0] as BufferAttribute | undefined)); g.morphAttributes = {}; m.updateMorphTargets(); }); return out;
  }
  /** 0 as it fell, 1 all the way to the other shape. */
  set(k: number) {
    if (Math.abs(k - this.now) < 0.004) return; this.now = k; const p = this.pos.array as Float32Array, { at, by, n, nby } = this; for (let i = 0; i < p.length; i++) p[i] = at[i] + by[i] * k; this.pos.needsUpdate = true;
    if (nby) { const q = this.nor.array as Int16Array; for (let i = 0, j = 0; j < nby.length; i += 4, j += 3) for (let c = 0; c < 3; c++) q[i + c] = Math.max(-32767, Math.min(32767, n[i + c] + nby[j + c] * k * 32767)); this.nor.needsUpdate = true; }
  }
}
