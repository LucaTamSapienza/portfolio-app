// What Luca wears, up close: the weave comes from small tiles laid in metres, the folds from the baked maps.
import { DoubleSide, RepeatWrapping, TextureLoader, type MeshPhysicalNodeMaterial, type Texture } from "three/webgpu";
import * as TSL from "three/tsl";

const { Fn, dFdx, dFdy, faceDirection, normalView, normalWorldGeometry, positionView, positionWorld, texture, uv, vec3 } = TSL as any;
type N = any;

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

/** cloth: which tile. size: metres one tile covers. bump, thread: strength of its relief and of its light and dark. at: UV set laid in metres. */
interface Weave { cloth: FabricName; size: number; bump: number; thread: number; at: number; sheen?: [number, number, number]; sheenRoughness?: number }
export const WEAVES: Record<string, Weave> = {
  knit: { cloth: "knit", size: 0.032, bump: 0.8, thread: 0.45, at: 0, sheen: [0.008, 0.012, 0.03], sheenRoughness: 0.45 },
  denim: { cloth: "denim", size: 0.02, bump: 0.75, thread: 0.35, at: 0, sheen: [0.012, 0.014, 0.016], sheenRoughness: 0.55 },
  backpack_fabric: { cloth: "ballistic", size: 0.024, bump: 0.8, thread: 0.5, at: 0 },
  strap: { cloth: "webbing", size: 0.02, bump: 0.8, thread: 0.4, at: 0 },
  strap_pad: { cloth: "ballistic", size: 0.024, bump: 0.7, thread: 0.4, at: 0 },
  sneaker: { cloth: "leather", size: 0.23, bump: 0.35, thread: 0.12, at: 0 },
};

/** Directions of growing u and v on the surface, for whichever UV set the map was painted in. three only knows the first one. */
const frame = (at: N) => {
  const n = normalView, q0 = dFdx(positionView), q1 = dFdy(positionView), a = dFdx(at), b = dFdy(at), q1p = q1.cross(n), q0p = n.cross(q0);
  const t = q1p.mul(a.x).add(q0p.mul(b.x)), s = q1p.mul(a.y).add(q0p.mul(b.y)), d = t.dot(t).max(s.dot(s)).max(1e-20).inverseSqrt();
  return [t.mul(d), s.mul(d)];
};

/** Finishes one material. The names come from the model: walk versions of a cloth only differ in their baked folds. */
export function tailor(m: MeshPhysicalNodeMaterial, name: string, f: Fabrics | null) {
  const kind = name.replace(/_(walk|ride)$/, ""), w = WEAVES[kind], any = m as any;
  if (w && f) {
    const lay = uv(w.at).mul(METRES / w.size), tile = texture(f[w.cloth], lay), map = m.normalMap;
    // Read here and not through the shared material nodes, which only follow the first UV set.
    const painted = (t: Texture | null) => (t ? texture(t, uv(t.channel)) : null), base = painted(m.map), tint = vec3(m.color.r, m.color.g, m.color.b), rough = painted(m.roughnessMap), ao = painted(m.aoMap);
    any.colorNode = (base ? base.rgb.mul(tint) : tint).mul(tile.b.mul(2 * w.thread).add(1 - w.thread));
    if (rough) any.roughnessNode = rough.g.mul(m.roughness); if (ao) any.aoNode = ao.r;
    any.normalNode = Fn(() => {
      const [t, s] = frame(uv(w.at)), d = tile.xy.sub(0.5).mul(2 * w.bump); // painted with v going up, glTF counts it down
      let n: N = normalView.add(t.mul(d.x)).sub(s.mul(d.y));
      if (map) { const b = texture(map, uv(map.channel)).xyz.mul(2).sub(1), [T, S] = map.channel === w.at ? [t, s] : frame(uv(map.channel)); n = n.add(normalView.mul(b.z.sub(1))).add(T.mul(b.x)).sub(S.mul(b.y)); }
      return n.normalize();
    })();
    if (w.sheen) { any.sheenNode = vec3(...w.sheen); any.sheenRoughness = w.sheenRoughness; }
  }
  // Cloth is a coarse grid with fine light on it: where the sun grazes, its own triangles would show up as a chessboard of
  // shadow. Asking for the shadow a finger above the cloth hides them.
  if (kind === "denim" || kind === "knit") any.receivedShadowPositionNode = positionWorld.add(normalWorldGeometry.mul(0.012));
  if (kind === "helmet_shell") { m.clearcoat = 0.55; m.clearcoatRoughness = 0.18; }
  if (kind === "visor") { m.transparent = true; m.depthWrite = false; m.side = DoubleSide; m.opacity = 0.2; m.roughness = 0.04; }
  if (kind === "hair") { m.side = DoubleSide; m.transparent = false; m.alphaTest = 0.55; m.alphaToCoverage = true; m.roughness = 0.62; m.specularIntensity = 0.45; any.normalNode = normalView.mul(faceDirection); } // every lock shines like the skull under it, whichever side it shows
  if (kind === "eye") m.roughness = 0.12;
  if (kind === "skin") { m.sheen = 0; m.specularIntensity = 0.7; }
  return m;
}
