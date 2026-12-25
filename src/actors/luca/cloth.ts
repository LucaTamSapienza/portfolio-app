// What Luca wears, up close: the weave comes from small tiles laid in metres, the folds from the baked maps.
import { Color, DoubleSide, MeshStandardNodeMaterial, RepeatWrapping, TextureLoader, type Mesh, type Object3D, type Texture } from "three/webgpu";
import * as TSL from "three/tsl";
import { underSky, type Look } from "../../core/matter.ts";

const { faceDirection, normalView } = TSL as any;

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
  backpack_fabric: { cloth: "ballistic", size: 0.024, relief: 0.8, thread: 0.5 },
  strap: { cloth: "webbing", size: 0.02, relief: 0.8, thread: 0.4 },
  strap_pad: { cloth: "ballistic", size: 0.024, relief: 0.7, thread: 0.4 },
  sneaker: { cloth: "leather", size: 0.23, relief: 0.35, thread: 0.12 },
};

/** Finishes one material. The names come from the model: walk versions of a cloth only differ in their baked folds. */
export const tailor = (f: Fabrics | null) => (l: Look, name: string) => {
  const kind = name.replace(/_(walk|ride)$/, ""), w = WEAVES[kind];
  if (w && f) { l.weave = f[w.cloth]; l.weaves = METRES / w.size; l.relief = w.relief; l.thread = w.thread; if (w.fuzz) l.fuzz = new Color(w.fuzz).multiplyScalar(0.6); }
  // Cloth is a coarse grid with fine light on it: where the sun grazes, its own triangles would show up as a chessboard of
  // shadow. Asking for the shadow a finger above the cloth hides them.
  if (kind === "denim" || kind === "knit") l.lift = 0.012;
  if (kind === "helmet_shell") { l.coat = 0.55; l.coatRough = 0.18; } if (kind === "visor") { l.opacity = 0.2; l.rough = 0.04; } if (kind === "eye") l.rough = 0.12; if (kind === "skin") l.specular = 0.7;
};

/** Hair keeps a shader of its own: locks cut out of a texture, all of them shining like the skull under them. */
export function hairdresser(o: Object3D) {
  let m: MeshStandardNodeMaterial | null = null;
  o.traverse((c) => {
    const q = c as Mesh, s = q.material as any; if (!q.isMesh || !/^hair/.test(s?.name)) return;
    if (!m) { m = underSky(new MeshStandardNodeMaterial({ map: s.map, color: s.color, roughness: 0.62, alphaTest: 0.55, side: DoubleSide, shadowSide: DoubleSide })); m.name = "hair"; m.alphaToCoverage = true; (m as any).normalNode = normalView.mul(faceDirection); m.userData.look = {}; }
    q.material = m;
  });
}
