// What everything but the street is made of: people, scooters, cars, lamps, papers, furniture. Three shaders for all of
// it (solid, lacquered, see-through), and a look for each thing. See core/family.ts for why.
import {
  BufferAttribute, BufferGeometry, Color, DoubleSide, Group, LightingNode, Matrix3, MeshPhysicalNodeMaterial, Mesh, MeshStandardNodeMaterial, SRGBColorSpace, Vector3, type Light, type Material, type Object3D, type Texture,
} from "three/webgpu";
import * as TSL from "three/tsl";
import { glint } from "./bulbs.ts";
import { BLACK, FLAT, GREY, WHITE, cubeSlot, knob, pixel, slot } from "./family.ts";

const {
  attribute, cameraWorldMatrix, clamp, clearcoatNormalView, clearcoatRoughness, cubeTexture, dFdx, dFdy, diffuseColor, dot, float, Fn, If, lights, log2, max, metalness, min, mix, negateOnBackSide, normalView, normalViewGeometry, normalWorld, normalWorldGeometry, positionView, positionViewDirection, positionWorld, property, roughness, select, sin, specularColor, specularColorBlended, specularF90, texture, time, uniform, uv, varying, vec2, vec3, vec4,
} = TSL as any;
type N = any;

export interface Look {
  map?: Texture | null; /** Shade, roughness and metal in the three channels. */ orm?: Texture | null; normal?: Texture | null; bump?: number; rough?: number; metal?: number; /** The texture hides some soft light in its red channel. */ ao?: number;
  /** UV set of the two kinds of maps. */ set?: number; setN?: number;
  /** A tile of cloth: normal in red and green, light and dark of the thread in blue. */ weave?: Texture | null; /** Tiles for one unit of UV. */ weaves?: number; relief?: number; thread?: number; /** Light caught by loose fibres on the edge. */ fuzz?: Color;
  /** How much it shines by itself with its own colours, and how much it answers to light. */ shine?: number; lit?: number; /** Light of a lamp, read at every frame. */ glow?: Vector3; opacity?: number;
  specular?: number; /** Lacquer over the paint. */ coat?: number; coatRough?: number; /** Metres above the surface where shadows are read: hides the grid of coarse cloth. */ lift?: number;
  /** Light of three lamps baked in the three channels, second UV set, and the colour of each lamp now. */ bake?: Texture | null; bulbs?: Matrix3; /** How much the light of the second lamp, and its own shine, dances as light does when moving water throws it back. */ ripple?: number;
  /** More soft light than its due, for somebody small and dark who has to be seen. */ card?: number;
}
/** Six colours of light at two heights above `y`: [+x -x +y], [-y +z -z] below, the same above. */
export interface Soft { y: number; at: [Matrix3, Matrix3, Matrix3, Matrix3]; low: number; high: number }
export const softly = (): Soft => ({ y: 0, at: [new Matrix3(), new Matrix3(), new Matrix3(), new Matrix3()], low: 0.6, high: 3 });
/** Writes colour `i` of the twelve. */
export const tintOf = (s: Soft, i: number, r: number, g: number, b: number) => { const e = s.at[Math.floor(i / 3)].elements, k = (i % 3) * 3; e[k] = r; e[k + 1] = g; e[k + 2] = b; };

/** Sharp where a surface is smooth, blurred where it is rough: smaller pictures of the same cube. */
class Around extends LightingNode {
  constructor(readonly cube: N, readonly mips: number) { super(); }
  private see(dir: N, r: N): N { const d = dir.toVar(); return cubeTexture(this.cube, d, max(float(this.mips - 1).add(log2(max(r, 0.004)).mul(1.2)), 0)).rgb.add(glint(d, r)); }
  setup(b: any): any {
    const ray = (r: N, n: N) => r.pow(4).mix(positionViewDirection.negate().reflect(n), n).normalize().transformDirection(cameraWorldMatrix); b.context.radiance.addAssign(this.see(ray(roughness, normalView), roughness));
    const coat = b.context.lightingModel.clearcoatRadiance; if (coat) coat.addAssign(this.see(ray(clearcoatRoughness, clearcoatNormalView), clearcoatRoughness)); return undefined;
  }
}

/** Everything the three shaders share, made once the lights and the live cube exist. */
let world: { around: N; lit: N; soft: N } | null = null;
/** What whoever has no light of its own is lit by: read around the rider at every frame. */
export const here = softly();
/** The moon is too weak for a street with lamps, but it draws an edge on a shoulder: only people, animals and what they ride get it. `from`: where it comes from. */
export const moonlight = { colour: uniform(new Color(0, 0, 0)) as N, from: uniform(new Vector3(0, 1, 0)) as N };
/** `blind`: true while the cube itself is being painted, where nobody can look into it. */
export function setLights(sources: Light[], cube: Texture, size: number, blind: () => boolean) {
  const side = (i: number, k: 0 | 1) => knob(new Matrix3(), (_, o) => ((o.userData.soft as Soft | undefined) ?? here).at[i * 2 + k]), own = (f: (s: Soft) => number) => knob(0, (_, o) => f((o.userData.soft as Soft | undefined) ?? here));
  const lo = [side(0, 0), side(0, 1)], hi = [side(1, 0), side(1, 1)], y = own((s) => s.y), low = own((s) => s.low), high = own((s) => s.high), k = clamp((positionWorld as N).y.sub(y).sub(low).div(high.sub(low)), 0, 1), n = normalWorld as N, w = n.mul(n);
  const pick = (m: N[]) => select(n.x.greaterThan(0), m[0].element(0), m[0].element(1)).mul(w.x).add(select(n.y.greaterThan(0), m[0].element(2), m[1].element(0)).mul(w.y)).add(select(n.z.greaterThan(0), m[1].element(1), m[1].element(2)).mul(w.z));
  const live = cubeSlot(() => (blind() ? null : cube)), silver = moonlight.colour.mul(max(dot(n, moonlight.from), 0)); world = { around: () => new Around(live, Math.log2(size)), lit: lights(sources), soft: mix(pick(lo), pick(hi), k).add(silver).mul(knob(1, (l: Look) => l.card)) };
}
/** Six colours of soft light for materials that write their own shader: fur, eyes. */
export const softLight = (): N => world!.soft;
/** Dresses any node material in the light of the place: soft light, the live cube, the sun and the lamps. */
export function underSky<T extends Material>(m: T): T { const a = m as any; a.lightMapNode = world!.soft; a.lightsNode = world!.lit; a.setupEnvironment = () => world!.around(); return m; }

const number = (k: keyof Look, d: number) => knob(d, (l: Look) => l[k]);
/** Directions of growing u and v on the surface, for whichever UV set. three only knows the first one. */
const frame = (at: N, n: N) => {
  const q0 = dFdx(positionView), q1 = dFdy(positionView), a = dFdx(at), b = dFdy(at), q1p = q1.cross(n), q0p = n.cross(q0), t = q1p.mul(a.x).add(q0p.mul(b.x)), s = q1p.mul(a.y).add(q0p.mul(b.y)), d = t.dot(t).max(s.dot(s)).max(1e-20).inverseSqrt();
  return [t.mul(d).toVar(), s.mul(d).toVar()];
};
const GOLD = pixel(255, 255, 255);
/** Light thrown up by water: bright threads that join, part and slide, longer across than up. 1 on average. */
const dancing = (much: N): N => Fn(() => {
  const k = float(1).toVar(); If(much.greaterThan(0), () => {
    const w = positionWorld as N, q = vec2(w.x.mul(2.1).add(w.z.mul(0.9)), w.y.mul(1.5).sub(w.z.mul(1.7))).toVar(), t = time.mul(0.9).toVar(); q.addAssign(sin(q.yx.mul(1.3).add(vec2(t, t.mul(-0.83)))).mul(0.8)); q.addAssign(sin(q.yx.mul(2.1).sub(vec2(t.mul(1.27), t.mul(-0.61)))).mul(0.42)); q.addAssign(sin(q.yx.mul(3.7).add(vec2(t.mul(0.7), t.mul(1.9)))).mul(0.16));
    const a = sin(q.x.mul(1.6)).add(sin(q.y.mul(1.9))).mul(0.5).abs().oneMinus(), b = sin(q.x.mul(0.9).add(q.y).add(t.mul(0.5))).abs().oneMinus(); k.assign(mix(float(1), a.pow(7).mul(1.9).add(b.pow(5).mul(0.7)).add(0.42), much));
  }); return k;
})();
let graph: Record<string, N> | null = null;
function nodes() {
  if (graph) return graph;
  const map = slot((l: Look) => l.map, WHITE), orm = slot((l: Look) => l.orm, GOLD), normal = slot((l: Look) => l.normal, FLAT), weave = slot((l: Look) => l.weave, GREY), bake = slot((l: Look) => l.bake, BLACK);
  const tint = knob(new Color(1, 1, 1), (_, o, m) => o.userData.tint ?? (m as any).color), glow = knob(new Vector3(), (l: Look, _, m) => l.glow ?? GLOW.setFromColor((m as any).emissive ?? NONE).multiplyScalar((m as any).emissiveIntensity ?? 1)), bulbs = knob(new Matrix3().multiplyScalar(0), (l: Look) => l.bulbs);
  const rough = property("float", "MatterRough") as N, metal = property("float", "MatterMetal") as N, bump = property("vec3", "MatterNormal") as N, shade = property("float", "MatterShade") as N, light = property("vec3", "MatterGlow") as N;
  const a = varying(uv()) as N, b = varying(attribute("uv1", "vec2")) as N, colour = varying(attribute("color", "vec4")) as N, dance = property("float", "MatterDance") as N;
  const paint = Fn(() => { // `userData.fast`: how many times the pictures of a thing are halved because it turns too quickly to be read
    const at = mix(a, b, number("set", 0)).toVar(), atN = mix(a, b, number("setN", 0)).toVar(), fast = knob(0, (_, q) => q.userData.fast), c = texture(map, at).bias(fast).toVar(), o = texture(orm, at).bias(fast).toVar(), lay = a.mul(number("weaves", 1)).toVar(), w = texture(weave, lay).toVar(), thread = number("thread", 0), relief = number("relief", 0), k = number("bump", 1), n = texture(normal, atN).bias(fast).xyz.mul(2).sub(1).toVar(), d = w.xy.sub(0.5).mul(relief.mul(2)).toVar();
    const base = c.rgb.mul(tint).mul(colour.rgb).mul(w.b.mul(thread.mul(2)).add(thread.oneMinus())).toVar(), up = negateOnBackSide(normalViewGeometry).toVar(), [T, S] = frame(atN, up), [t, s] = frame(a, up); // painted with v going up, glTF counts it down
    bump.assign(up.mul(max(n.z, 0.05)).add(T.mul(n.x.mul(k))).sub(S.mul(n.y.mul(k))).add(t.mul(d.x)).sub(s.mul(d.y)).normalize());
    rough.assign(clamp(o.g.mul(number("rough", 1)), 0.02, 1)); metal.assign(o.b.mul(number("metal", 0))); shade.assign(mix(float(1), o.r, number("ao", 0)));
    const edge = clamp(dot(bump, positionViewDirection), 0, 1).oneMinus().pow(3); dance.assign(dancing(number("ripple", 0))); light.assign(glow.add(base.mul(number("shine", 0)).mul(dance)).add(world!.soft.mul(knob(new Color(0, 0, 0), (l: Look) => l.fuzz)).mul(edge)));
    return vec4(base.mul(number("lit", 1)), c.a.mul(number("opacity", 1)).mul(colour.a)); // the fourth colour of a vertex is how much of it there is: `arrange` fills it, only who writes it by hand uses it
  });
  const three = texture(bake, b).rgb, soft = mix(world!.soft, bulbs.mul(three.mul(vec3(1, dance, 1))), knob(0, (l: Look) => (l.bake ? 1 : 0)));
  return (graph = {
    colorNode: paint(), roughnessNode: rough, metalnessNode: metal, normalNode: bump, aoNode: shade, emissiveNode: light, lightMapNode: soft, lightsNode: world!.lit, receivedShadowPositionNode: (positionWorld as N).add((normalWorldGeometry as N).mul(number("lift", 0))),
    specular: number("specular", 1), coat: number("coat", 1), coatRough: number("coatRough", 0.05),
  });
}
const GLOW = new Vector3(), NONE = new Color(0, 0, 0);

class Solid extends MeshStandardNodeMaterial {
  setupEnvironment(): any { return world!.around(); }
  setupSpecular() { const s = nodes().specular; specularColor.assign(vec3(0.04).mul(s)); specularColorBlended.assign(mix(vec3(0.04).mul(s), diffuseColor.rgb, metalness)); specularF90.assign(mix(min(s, 1), 1, metalness)); }
}
class Lacquer extends MeshPhysicalNodeMaterial { setupEnvironment(): any { return world!.around(); } }

/** A material that opaque things share. Colour and emission are the usual properties, the rest is its look. */
export function solid(look: Look & { color?: Color | number } = {}, name = "solid"): MeshStandardNodeMaterial { const g = nodes(), m = new Solid(); dressUp(m, g, look, name); m.side = DoubleSide; return m; }
/** The same under a coat of lacquer: cars, helmets. */
export function lacquer(look: Look & { color?: Color | number } = {}, name = "paint"): MeshPhysicalNodeMaterial { const g = nodes(), m = new Lacquer(); dressUp(m, g, look, name); m.side = DoubleSide; m.clearcoatNode = g.coat; m.clearcoatRoughnessNode = g.coatRough; return m; }
/** The same, seen through: windows, lenses, writing without paper, stains on the ground. It always lies on top of what is right behind it. */
export function clear(look: Look & { color?: Color | number } = {}, name = "glass"): MeshStandardNodeMaterial { const m = solid(look, name); m.transparent = true; m.depthWrite = false; (m as any).forceSinglePass = true; m.polygonOffset = true; m.polygonOffsetFactor = -3; m.polygonOffsetUnits = -6; return m; }
function dressUp(m: any, g: Record<string, N>, { color, ...look }: Look & { color?: Color | number }, name: string) {
  for (const k in g) if (/Node$/.test(k)) m[k] = g[k]; m.name = name; m.userData.look = look; m.metalness = 1; m.roughness = 1; m.vertexColors = false; m.shadowSide = DoubleSide; if (color !== undefined) m.color = new Color(color);
}

/** One of each, with nothing on: enough to have their shaders ready before the first model is here. */
export function samples() {
  const g = new Group(), t = arrange(new BufferGeometry().setAttribute("position", new BufferAttribute(new Float32Array(9), 3)));
  for (const m of [lacquer(), solid(), clear()]) { const o = new Mesh(t, m); o.receiveShadow = true; g.add(o); } return g;
}

const LACQUERED = /^(paint|helmet_shell)$/, THROUGH = /^(glass|visor)/;
/** A material that came with a model, as one of the three. */
export function matter(src: Material, tweak?: (look: Look, m: MeshStandardNodeMaterial) => void): MeshStandardNodeMaterial {
  const s = src as any, maps = [s.map, s.roughnessMap ?? s.metalnessMap ?? s.aoMap, s.normalMap] as (Texture | null)[]; if (maps[0]) maps[0].colorSpace = SRGBColorSpace;
  const look: Look = { map: maps[0], orm: maps[1], normal: maps[2], bump: Math.abs(s.normalScale?.x ?? 1), rough: s.roughness ?? 1, metal: s.metalness ?? 0, ao: s.aoMap ? 1 : 0, set: maps[0]?.channel ?? maps[1]?.channel ?? 0, setN: maps[2]?.channel ?? 0, opacity: s.opacity ?? 1 };
  const m = LACQUERED.test(s.name) ? lacquer(look, s.name) : s.transparent || THROUGH.test(s.name) ? clear(look, s.name) : solid(look, s.name); m.color.copy(s.color ?? WHITEST); if (s.emissive) { m.emissive.copy(s.emissive); m.emissiveIntensity = s.emissiveIntensity ?? 1; }
  tweak?.(m.userData.look, m as MeshStandardNodeMaterial); return m as MeshStandardNodeMaterial;
}
const WHITEST = new Color(1, 1, 1);

/** The same data in the same shape on every geometry, or the graphics card would want a shader for each arrangement. */
export function arrange(g: BufferGeometry): BufferGeometry {
  // a clone shares this drawer with the shape it comes from: written in place, the mark would lie about the original, and the second visit would get it bare
  if (g.userData.arranged) return g; g.userData = { ...g.userData, arranged: true }; const n = g.attributes.position.count, a = g.attributes as Record<string, BufferAttribute>;
  const floats = (k: string, size: number, fallback = 0) => { const s = a[k], out = new Float32Array(n * size).fill(fallback); if (s && s.array instanceof Float32Array && !s.normalized && s.itemSize === size && !(s as any).isInterleavedBufferAttribute) return s; if (s) for (let i = 0; i < n; i++) { out[i * size] = s.getX(i); out[i * size + 1] = s.getY(i); if (size > 2) out[i * size + 2] = s.getZ(i); } return new BufferAttribute(out, size); };
  const norm = new Int16Array(n * 4); if (a.normal) for (let i = 0; i < n; i++) { norm[i * 4] = a.normal.getX(i) * 32767; norm[i * 4 + 1] = a.normal.getY(i) * 32767; norm[i * 4 + 2] = a.normal.getZ(i) * 32767; }
  const col = new Uint8Array(n * 4).fill(255); if (a.color) for (let i = 0; i < n; i++) { col[i * 4] = a.color.getX(i) * 255 + 0.5; col[i * 4 + 1] = a.color.getY(i) * 255 + 0.5; col[i * 4 + 2] = a.color.getZ(i) * 255 + 0.5; }
  const next: Record<string, BufferAttribute> = { position: floats("position", 3), normal: new BufferAttribute(norm, 4, true), uv: floats("uv", 2), uv1: floats("uv1", 2), color: new BufferAttribute(col, 4, true) };
  // a shape that never changes is not a morph, and it would bring its own shader along
  const m = g.morphAttributes.position; if (m && m.every((t) => t.array.every((v) => Math.abs(v) < 1e-5))) g.morphAttributes = {};
  if (a.skinIndex) { next.skinIndex = a.skinIndex; next.skinWeight = a.skinWeight; } for (const k of Object.keys(a)) if (!next[k]) g.deleteAttribute(k); for (const k in next) g.setAttribute(k, next[k]); return g;
}
/** Every mesh of a model, in one of the three shaders. */
export function outfit(o: Object3D, tweak?: (look: Look, name: string, m: MeshStandardNodeMaterial) => void, made = new Map<Material, MeshStandardNodeMaterial>()) {
  o.traverse((c) => {
    const q = c as Mesh; if (!q.isMesh) return; const src = q.material as Material; if (!src.userData.look) { let m = made.get(src); if (!m) made.set(src, (m = matter(src, (l, x) => tweak?.(l, src.name, x)))); arrange(q.geometry); q.updateMorphTargets(); q.material = m; }
    q.receiveShadow = true; q.castShadow = !(q.material as Material).transparent;
  });
}
