// What Luca wears, up close: the weave comes from small tiles laid in metres, the folds from the baked maps.
import { Color, Matrix4, RepeatWrapping, TextureLoader, type BufferAttribute, type Mesh, type Object3D, type SkinnedMesh, type Texture, Vector3 } from "three/webgpu";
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

const SUM = new Vector3();
/** Cloth that fell on a bent knee balloons when the leg goes straight: another fall brings it back to the leg. Written here
 *  and not by the graphics card, which would want a shader for every mesh that changes shape. */
export class Fold {
  private at: Float32Array; private by: Float32Array; private n: Int16Array; private nby: Float32Array | null; private now = 0;
  private constructor(private pos: BufferAttribute, private nor: BufferAttribute, by: BufferAttribute, nby?: BufferAttribute) {
    const list = (a: BufferAttribute) => { const o = new Float32Array(a.count * 3); for (let i = 0; i < a.count; i++) { o[i * 3] = a.getX(i); o[i * 3 + 1] = a.getY(i); o[i * 3 + 2] = a.getZ(i); } return o; };
    this.at = new Float32Array(pos.array); this.by = list(by); this.n = new Int16Array(nor.array as Int16Array); this.nby = nby ? list(nby) : null;
  }
  /** Takes the changing shapes of a dressed model in its own hands. */
  static take(o: Object3D, iron = false) {
    const out: Fold[] = []; o.traverse((c) => { const m = c as Mesh, g = m.geometry; if (!m.isMesh || !g.morphAttributes.position?.length) return; out.push(new Fold(g.attributes.position as BufferAttribute, g.attributes.normal as BufferAttribute, g.morphAttributes.position[0] as BufferAttribute, g.morphAttributes.normal?.[0] as BufferAttribute | undefined)); if (iron) out[out.length - 1].iron(m as SkinnedMesh); g.morphAttributes = {}; m.updateMorphTargets(); }); return out;
  }
  /** Two layers of denim that were pressed into each other behind the bent knee do not come apart by themselves when the leg goes straight: one stays
   *  outside like a torn flap. The straight shape is ironed there, and looks where its new triangles look. */
  private iron(m: SkinnedMesh) {
    const { at, by, nby } = this, I = m.geometry.index, S = m.skeleton, k = S?.bones.findIndex((b) => b.name === "calf_l") ?? -1; if (!I || !nby || k < 0) return;
    const knee = new Vector3().setFromMatrixPosition(S.boneInverses[k].clone().invert()), N = at.length / 3, all = new Map<string, number>(), id = new Int32Array(N), x: Vector3[] = [], heat: number[] = [];
    for (let i = 0; i < N; i++) { const o = i * 3, key = `${Math.round(at[o] * 2e4)},${Math.round(at[o + 1] * 2e4)},${Math.round(at[o + 2] * 2e4)}`; let q = all.get(key); if (q === undefined) { all.set(key, (q = x.length)); const p = new Vector3(at[o] + by[o], at[o + 1] + by[o + 1], at[o + 2] + by[o + 2]); x.push(p); heat.push(Math.hypot(by[o], by[o + 1], by[o + 2]) < 1e-5 ? 0 : smooth(0.24, 0.12, Math.abs(p.y - knee.y)) * smooth(0.16, 0.12, Math.abs(p.x - knee.x))); } id[i] = q; }
    if (!heat.some((h) => h > 0)) return; const near = x.map(() => new Set<number>()); for (let i = 0; i < I.count; i += 3) { const [a, b, c] = [id[I.getX(i)], id[I.getX(i + 1)], id[I.getX(i + 2)]]; near[a].add(b).add(c); near[b].add(a).add(c); near[c].add(a).add(b); }
    for (let t = 0; t < 26; t++) { const old = x.map((p) => p.clone()); near.forEach((l, i) => { if (!heat[i] || !l.size) return; SUM.set(0, 0, 0); for (const j of l) SUM.add(old[j]); x[i].lerp(SUM.divideScalar(l.size), (t % 2 ? -0.42 : 0.5) * heat[i]); }); } // in and out: the creases go, the leg keeps its width
    const n = x.map(() => new Vector3()), e = new Vector3(), f = new Vector3(); for (let i = 0; i < I.count; i += 3) { const [a, b, c] = [id[I.getX(i)], id[I.getX(i + 1)], id[I.getX(i + 2)]]; e.subVectors(x[b], x[a]).cross(f.subVectors(x[c], x[a])); n[a].add(e); n[b].add(e); n[c].add(e); }
    for (let i = 0; i < N; i++) { const q = id[i], h = Math.min(1, heat[q] * 3); if (!h) continue; const o = i * 3; n[q].normalize(); for (let c = 0; c < 3; c++) { by[o + c] = x[q].getComponent(c) - at[o + c]; const rest = this.n[i * 4 + c] / 32767; nby[o + c] += (n[q].getComponent(c) - rest - nby[o + c]) * h; } }
  }
  /** 0 as it fell, 1 all the way to the other shape. */
  set(k: number) {
    if (Math.abs(k - this.now) < 0.004) return; this.now = k; const p = this.pos.array as Float32Array, { at, by, n, nby } = this; for (let i = 0; i < p.length; i++) p[i] = at[i] + by[i] * k; this.pos.needsUpdate = true;
    if (nby) { const q = this.nor.array as Int16Array; for (let i = 0, j = 0; j < nby.length; i += 4, j += 3) for (let c = 0; c < 3; c++) q[i + c] = Math.max(-32767, Math.min(32767, n[i + c] + nby[j + c] * k * 32767)); this.nor.needsUpdate = true; }
  }
}
