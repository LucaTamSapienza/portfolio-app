// What the streets are made of. One register (materials.json) names the surfaces for Blender and for the game;
// here they become shaders: tiles that never repeat, water that ran down for sixty years, rain on demand.
import { DoubleSide, EnvironmentNode, MeshSSSNodeMaterial, MeshStandardNodeMaterial, RepeatWrapping, SRGBColorSpace, type Texture } from "three/webgpu";
import * as TSL from "three/tsl";
import type { KTX2Loader } from "three/addons/loaders/KTX2Loader.js";
import register from "./materials.json";

// node types do not survive generic helpers like these: the shader compiler is the one that checks them
const {
  attribute, cameraPosition, clamp, cross, dFdx, dFdy, dot, float, floor, fract, int, inverseSqrt, ivec2, max, mix, mod, normalView, normalWorld, normalize, positionView, positionWorld,
  round, sin, smoothstep, texture, textureLoad, uniform, uv, varying, vec2, vec3, vec4,
} = TSL as any;

type N = any;
interface SetInfo { src: string; res: number; size: number; mean: number[]; rough: number[]; neutral?: boolean }
interface MatInfo { set?: string; tinted?: boolean; gain?: number }
export const SETS = register.sets as unknown as Record<string, SetInfo>;
export const MATERIALS = register.materials as Record<string, MatInfo>;

/** Reflections of the sky, dimmed where the baked light says the sky is hidden. Its diffuse part is dropped: that is baked. */
class SkyReflection extends EnvironmentNode {
  constructor(env: N, readonly open: N) { super(env); }
  setup(b: any) {
    const c = b.context, radiance = c.radiance, irradiance = c.irradiance, r = vec3(0).toVar(), i = vec3(0).toVar();
    c.radiance = r; c.irradiance = i; const out = super.setup(b); c.radiance = radiance; c.irradiance = irradiance;
    radiance.addAssign((r).mul(this.open)); return out;
  }
}
export class StreetMaterial extends MeshStandardNodeMaterial {
  /** 0 to 1: how much sky this point sees. */
  openNode: N = float(1);
  setupEnvironment(b: any): any { const env = (this as any).envNode ?? b.environmentNode; return env ? new SkyReflection(env, this.openNode) : null; }
}
class LeafMaterial extends MeshSSSNodeMaterial {
  openNode: N = float(1);
  setupEnvironment(b: any): any { const env = (this as any).envNode ?? b.environmentNode; return env ? new SkyReflection(env, this.openNode) : null; }
}

export interface Light { lightmap: Texture | null; pieces: Texture | null; sky: number }
export interface RoadSheet { map: Texture; cols: number; rows: number }

export class StreetKit {
  /** 0 dry, 0.5 wet in patches, 1 puddles. */
  readonly wet = uniform(0);
  /** Colour of a mirror image of the street, given by the engine for flat places. */
  reflection: N | null = null;
  /** How much sky is left on the ground under whoever stands on it. */
  contact: N | null = null;
  private maps = new Map<string, Promise<Texture>>(); private ready = new Map<string, Texture>();
  constructor(private loader: KTX2Loader, private base = "/assets/tex/", private aniso = 8) {}
  load(file: string, colour = false): Promise<Texture> {
    let p = this.maps.get(file);
    if (!p) this.maps.set(file, (p = this.loader.loadAsync(this.base + file + ".ktx2").then((t) => { t.wrapS = t.wrapT = RepeatWrapping; t.anisotropy = this.aniso; if (colour) t.colorSpace = SRGBColorSpace; t.userData.shared = true; this.ready.set(file, t); return t; })));
    return p;
  }
  /** Fetches what a list of materials needs. */
  async prepare(names: Iterable<string>) {
    const files = new Set<string>(["macro"]), sets = new Set<string>();
    for (const n of names) { const s = MATERIALS[n]?.set; if (s) sets.add(s); if (n === "land") sets.add("dirt"); if (n === "leaf") files.add("leaves"); if (n === "decal") files.add("decals_c").add("decals_n"); if (n === "prop") sets.add("paint"); if (n === "plaster") sets.add("plaster_old"); }
    await Promise.all([...[...files].map((f) => this.load(f, f === "leaves" || f === "decals_c")), ...[...sets].flatMap((s) => [this.load(s + "_c", true), this.load(s + "_n")])]);
  }

  /** The same for surfaces that are not in the register of a level. */
  async stock(...sets: string[]) { await Promise.all([this.load("macro"), ...sets.flatMap((s) => [this.load(s + "_c", true), this.load(s + "_n")])]); }

  /** Slow noise in four channels. */
  macro(p: N) { return texture(this.ready.get("macro")!, p) as N; }
  /** Colour, height and normal of a tiling surface at `p` metres, without a visible tile: two shifted copies are blended by slow noise. */
  surface(set: string, p: N, shuffle = true) {
    const s = SETS[set], c = this.ready.get(set + "_c")!, n = this.ready.get(set + "_n")!, q = p.mul(vec2(1 / s.size, -1 / s.size)).toVar();
    let col: N, nrm: N;
    if (shuffle) {
      const k = this.macro(q.mul(0.13)).r.mul(8).toVar(), i = floor(k), f = fract(k), a = sin(vec2(3, 7).mul(i)).toVar(), b = sin(vec2(3, 7).mul(i.add(1))).toVar(), dx = dFdx(q).toVar(), dy = dFdy(q).toVar();
      const A = texture(c, q.add(a)).grad(dx, dy).toVar(), B = texture(c, q.add(b)).grad(dx, dy).toVar(), w = smoothstep(0.2, 0.8, f.sub(A.a.sub(B.a).mul(0.4))).toVar();
      col = mix(A, B, w); nrm = mix(texture(n, q.add(a)).grad(dx, dy).ra, texture(n, q.add(b)).grad(dx, dy).ra, w);
    } else { col = texture(c, q) as N; nrm = texture(n, q).ra; }
    col = col.toVar(); const xy = nrm.mul(2).sub(1).toVar(), lum = dot(col.rgb, vec3(0.2126, 0.7152, 0.0722));
    return { col: col.rgb, h: col.a, n: xy, rough: clamp(float(s.rough[0]).add(lum.mul(s.rough[1])).add(col.a.mul(s.rough[2])), 0.05, 1) };
  }
  /** Tangent-space bump, with the frame taken from how `p` runs over the surface. */
  bump(xy: N, p: N, amount: N = 1) {
    const dp1 = dFdx(positionView), dp2 = dFdy(positionView), d1 = dFdx(p), d2 = dFdy(p), Ng = normalView as N, a = cross(dp2, Ng), b = cross(Ng, dp1), T = a.mul(d1.x).add(b.mul(d2.x)), B = a.mul(d1.y).add(b.mul(d2.y)), k = inverseSqrt(max(max(dot(T, T), dot(B, B)), 1e-20));
    return normalize(T.mul(k).mul(xy.x.mul(amount)).add(B.mul(k).mul(xy.y.mul(amount))).add(Ng)) as N;
  }
  /** Rain on a porous surface: darker, then shiny, then a film of water. `low` is 1 in the hollows. */
  private soak(m: N, col: N, rough: N, nrm: N, low: N, flat: N) {
    const w = this.wet as N, damp = smoothstep(0, 0.35, w.mul(1.5).sub(low.oneMinus().mul(0.6))).toVar(), pool = smoothstep(0.02, 0.16, low.sub(float(1.12).sub(w.mul(0.62)))).mul(flat).toVar();
    m.colorNode = vec4(col.mul(mix(1, 0.42, damp)).mul(mix(1, 0.6, pool)), 1); m.roughnessNode = mix(mix(rough, rough.mul(0.35).add(0.08), damp), 0.035, pool); m.normalNode = normalize(mix(nrm, normalView as N, pool.mul(0.97)));
    if (this.reflection) { const v = normalize((cameraPosition).sub(positionWorld)), f = float(0.02).add(float(0.98).mul(clamp(v.y, 0, 1).oneMinus().pow(5))); m.emissiveNode = (this.reflection).rgb.mul(f).mul(pool.add(damp.mul(0.25))); }
  }
  private lit(m: StreetMaterial | LeafMaterial, light: Light, piece: boolean) {
    let e: N;
    if (piece && light.pieces) {
      // six colours of light measured in front of this very piece
      const id = this.piece(), at = (k: N) => textureLoad(light.pieces!, ivec2(id.mod(256).mul(8).add(k), id.div(256))).rgb;
      const n = normalWorld, q = n.mul(n), side = (v: N, k: number) => at(v.greaterThan(0).select(int(k), int(k + 1)));
      e = side(n.x, 0).mul(q.x).add(side(n.y, 2).mul(q.y)).add(side(n.z, 4).mul(q.z));
    } else if (light.lightmap) e = texture(light.lightmap, uv(1)).rgb;
    else e = vec3(light.sky);
    if (!piece && this.contact) m.aoNode = this.contact;
    (m).lightMapNode = e; m.openNode = clamp(dot(e, vec3(0.2126, 0.7152, 0.0722)).div(light.sky), 0, 1);
  }
  /** Number of the placed piece this pixel belongs to. */
  private piece(): N { return int(round(varying(attribute("iid", "float")))); }

  build(name: string, light: Light, o: { piece?: boolean; road?: RoadSheet | null } = {}): StreetMaterial | LeafMaterial {
    const m: N = name === "leaf" ? new LeafMaterial() : new StreetMaterial(); m.name = name; m.metalness = 0;
    const mask = attribute("_mask", "vec4") as N, tint = attribute("color", "vec4") as N, p = uv() as N, w = positionWorld as N, flatUp = smoothstep(0.9, 0.98, (normalWorld).y);
    const paint = varying(tint.rgb.pow(2.2)), age = varying(tint.a); m.vertexColors = false;
    this.lit(m, light, !!o.piece);
    if (name === "asphalt") {
      const g = w.xz, d = this.surface("asphalt", g), far = this.macro(g.mul(0.021)); let tone: N = float(0.5), crack: N = float(0);
      if (o.road) {
        const row = round(mask.x.mul(255)), strip = round(mask.y.mul(255)), width = mask.z.mul(20), c = mod(row, o.road.cols), r = floor(row.div(o.road.cols)), H = o.road.rows * 224;
        const q = vec2(c.add(clamp(p.y.div(24).sub(strip), 0.0006, 0.9994)).div(o.road.cols), r.mul(224).add(4).add(clamp(p.x.div(width).add(0.5), 0.004, 0.996).mul(216)).div(H)), s = texture(o.road.map, q).toVar(); tone = s.r; crack = s.a;
      }
      const k = smoothstep(0.3, 0.72, crack.add(d.h.sub(0.5).mul(-0.5)).add(far.b.sub(0.5).mul(0.12))).toVar(), t = tone.sub(0.5);
      // sun and dust bleach the old asphalt towards a warm grey, new patches stay blue-black
      const col = d.col.mul(1.22).mul(t.mul(3.1).add(1).max(0.25)).mul(mix(vec3(0.93, 0.97, 1.05), vec3(1.07, 1.0, 0.9), smoothstep(0.38, 0.62, tone))).mul(far.r.sub(0.5).mul(0.35).add(1)).mul(k.mul(-0.72).add(1));
      this.soak(m, col, clamp(d.rough.sub(t.mul(0.35)).add(k.mul(0.1)), 0.35, 1), this.bump(d.n.mul(k.oneMinus()), vec2(g.x, g.y.negate()).mul(vec2(1, -1)), 0.8), clamp(far.r.mul(0.75).add(tone.oneMinus().mul(0.45)).add(k.mul(0.15)), 0, 1), flatUp);
    } else if (name === "sidewalk") {
      const g = w.xz, d = this.surface("asphalt_new", g), a = this.macro(g.mul(0.05)), b = this.macro(g.mul(0.31)), edge = max(mask.x, mask.y).pow(5), k = b.a.mul(0.8);
      const col = d.col.mul(MATERIALS.sidewalk.gain!).mul(a.r.sub(0.5).mul(0.7).add(1)).mul(vec3(1.04, 1, 0.93)).mul(b.b.mul(-0.14).add(1)).mul(k.mul(-0.6).add(1)).mul(mix(vec3(1), vec3(0.78, 0.74, 0.62), edge.mul(0.8)));
      this.soak(m, col, clamp(d.rough.add(0.1), 0.4, 1), this.bump(d.n, g, 0.9), a.r, flatUp);
    } else if (name === "dirt" || name === "land" || name === "grass") {
      const g = w.xz, a = this.macro(g.mul(0.037)), b = this.macro(g.mul(0.21)), d = this.surface("dirt", g), e = this.surface(name === "dirt" ? "dirt" : "grass", g.mul(name === "dirt" ? 1.7 : 1)), k = smoothstep(0.35, 0.65, a.r.add(b.r.sub(0.5).mul(0.5)).add(e.h.sub(d.h).mul(0.3)));
      const col = mix(d.col.mul(0.9), e.col.mul(name === "dirt" ? vec3(0.85) : vec3(0.72, 0.8, 0.52)), k).mul(b.b.mul(0.25).add(0.8)); this.soak(m, col, d.rough, this.bump(mix(d.n, e.n, k), g, 1.1), a.r, flatUp);
    } else if (name === "glass") {
      // a dark room behind a pane that is never quite flat, a curtain in some of them
      const id = o.piece ? varying(attribute("iid", "float")) : float(3), seed = fract(sin(id.mul(12.9898)).mul(43758.5453)), a = this.macro(p.mul(0.23).add(seed)), fold = sin(p.x.mul(58).add(seed.mul(20)).add(a.r.mul(6))).mul(0.5).add(0.5), curtain = smoothstep(0.42, 0.44, seed).mul(smoothstep(0.02, 0.05, p.x.sub(seed.sub(0.6).mul(0.7)).abs())), room = vec3(0.022, 0.02, 0.018);
      m.colorNode = vec4(mix(room, vec3(0.42, 0.39, 0.33).mul(fold.mul(0.35).add(0.6)).mul(0.5), curtain).mul(a.b.mul(0.15).add(0.9)), 1); m.roughnessNode = float(0.05).add(a.g.mul(0.1)); m.normalNode = this.bump(a.rg.sub(0.5).mul(0.03), p); m.envMapIntensity = 1; m.openNode = max(m.openNode, 0.35);
    } else if (name === "decal") {
      // iron covers, leaves, scraps and tags: iron is the only one that shines
      const t = texture(this.ready.get("decals_c")!, p), cell = round(mask.x.mul(255)), iron = cell.lessThan(4).select(float(1), float(0)), n = texture(this.ready.get("decals_n")!, p).ra.mul(2).sub(1), top = dot(t.rgb, vec3(0.333)).mul(6).clamp(0, 1);
      m.transparent = true; m.depthWrite = false; m.polygonOffset = true; m.polygonOffsetFactor = -2; m.polygonOffsetUnits = -4; m.colorNode = vec4(t.rgb, t.a); m.roughnessNode = mix(float(0.9), mix(0.75, 0.38, top), iron); m.metalnessNode = iron.mul(top).mul(0.35); m.normalNode = this.bump(n, vec2(p.x, p.y.negate()), 1);
    } else if (name === "leaf") {
      const t = texture(this.ready.get("leaves")!, p) as N, id = varying(attribute("iid", "float")) as N, v = fract(sin(id.mul(78.233)).mul(43758.5453)); m.side = DoubleSide; m.alphaTest = 0.42; m.alphaHash = false;
      const c = t.rgb.mul(mix(vec3(0.82, 0.9, 0.8), vec3(1.18, 1.06, 0.92), v)).mul(mask.y.mul(0.45).add(0.6)); m.colorNode = vec4(c, t.a); m.roughnessNode = float(0.72); m.specularIntensity = 0.35; m.thicknessColorNode = c.mul(vec3(1.2, 1.5, 0.45)); m.thicknessDistortionNode = float(0.3); m.thicknessAmbientNode = float(0.0); m.thicknessAttenuationNode = float(1); m.thicknessPowerNode = float(3); m.thicknessScaleNode = float(0.22);
    } else if (name === "prop") {
      const d = this.surface("paint", p.add(w.xy.mul(0.37)).add(w.z.mul(0.21)), false), a = this.macro(w.xz.add(w.y.mul(vec2(0.7, 0.4))).mul(0.35)), own = this.pieceColour(o.piece ? light : null) as N;
      const fade = this.macro(w.xz.add(w.y.mul(vec2(0.7, 0.4))).mul(0.12)), base = paint.mul(mix(vec3(1), own, mask.z)).mul(fade.r.sub(0.5).mul(0.35).add(1)), dirt = smoothstep(0.35, 1.05, a.r.mul(0.6).add(mask.w.mul(0.5)).add(a.g.mul(0.2))), fine = this.macro(p.mul(1.1).add(w.y.mul(0.13))), chip = smoothstep(0.70, 0.76, fine.b.mul(0.5).add(a.r.mul(0.42))).mul(smoothstep(0.2, 0.45, mask.w)).mul(mask.z);
      m.colorNode = vec4(mix(mix(base.mul(d.col.g.div(0.42).mul(0.5).add(0.5)), base.mul(0.45).add(vec3(0.03, 0.022, 0.014)), dirt.mul(0.75)), vec3(0.17, 0.085, 0.045), chip), 1); m.roughnessNode = clamp(mask.x.add(dirt.mul(0.25)), 0.05, 1); m.metalnessNode = mask.y.mul(dirt.mul(0.6).oneMinus()); m.normalNode = this.bump(d.n, p, 0.35);
    } else if (name === "coppi") {
      const d = this.surface("coppi", p, false), a = this.macro(p.mul(0.06)), b = this.macro(p.mul(0.4)), lichen = smoothstep(0.55, 0.8, a.r.mul(0.6).add(b.b.mul(0.45)));
      this.soak(m, mix(d.col.mul(vec3(1.05, 1.35, 1.7)).mul(a.r.mul(0.7).add(0.62)), vec3(0.2, 0.185, 0.13), lichen.mul(0.55)), d.rough, this.bump(d.n, p, 1.4), float(0.2), float(0));
    } else {
      // plaster and everything that is cast or cut: paint over an older coat over the bare render, stained by water
      const set = MATERIALS[name]?.set ?? "concrete", wall = name === "plaster", d = this.surface(set, p), a = this.macro(p.mul(vec2(0.055, 0.075))).toVar(), b = this.macro(p.mul(0.37)).toVar(), run = this.macro(p.mul(vec2(0.52, 0.05))).g, neutral = SETS[set].neutral, det = neutral ? d.col.div(0.42) : d.col.div(vec3(...(SETS[set].mean as [number, number, number])));
      let col: N = paint.mul(det.mul(wall ? 0.75 : 1).add(wall ? 0.25 : 0)), nrm = d.n, rough = d.rough, h = d.h;
      const blot = this.macro(p.mul(vec2(0.021, 0.027)).add(0.37));
      col = col.mul(a.r.sub(0.5).mul(0.6).add(1)).mul(b.r.sub(0.5).mul(0.22).add(1)).mul(mix(vec3(1.05, 1.01, 0.95), vec3(0.9, 0.84, 0.8), smoothstep(0.25, 0.75, blot.r.mul(0.7).add(a.b.mul(0.3)))));
      if (wall) {
        const old = this.surface("plaster_old", p.mul(0.8)), lost = smoothstep(0.0, 0.05, a.b.mul(0.34).add(b.r.mul(0.3)).add(mask.y.mul(0.34)).add(mask.x.mul(0.1)).add(old.h.mul(0.05)).sub(float(1.0).sub(age.mul(0.42)))).toVar(), rim = lost.mul(lost.oneMinus()).mul(4);
        col = mix(col, vec3(0.34, 0.30, 0.245).mul(old.col.div(0.42)), lost).mul(rim.mul(-0.35).add(1)); nrm = mix(nrm.mul(0.9), old.n.mul(1.3), lost); rough = mix(rough, 0.95, lost); h = mix(h, old.h, lost);
        col = col.mul(smoothstep(0.35, 0.9, b.a).mul(age).mul(-0.5).add(1));
      }
      // rain: streaks under sills and copings, splashes at the foot, soot under the eaves
      const streak = smoothstep(0.32, 0.72, run.add(mask.x.mul(0.35)).add(b.r.mul(0.1))).mul(mask.x).mul(age.mul(0.6).add(0.4)), foot = smoothstep(0.35, 1.0, mask.y.add(a.r.mul(0.45)).add(b.b.mul(0.2)).sub(0.35)), cap = smoothstep(0.35, 0.9, mask.z.add(b.r.mul(0.5)).sub(0.25)).mul(age.mul(0.7).add(0.3));
      col = col.mul(mix(vec3(1), vec3(0.42, 0.40, 0.36), streak.mul(0.72))).mul(mix(vec3(1), vec3(0.5, 0.46, 0.37), foot.mul(0.75))).mul(mix(vec3(1), vec3(0.45, 0.43, 0.38), cap.mul(0.62)));
      if (name === "sill" || name === "kerb") col = col.mul(mix(1, 0.62, smoothstep(0.45, 0.8, b.b.mul(0.6).add(a.g.mul(0.5)))));
      if (name === "block") { const q = vec2(p.x.div(0.4).add(mod(floor(p.y.div(0.2)), 2).mul(0.5)), p.y.div(0.2)), f = fract(q), e = max(smoothstep(0.03, 0.0, f.x.mul(0.4).min(f.x.oneMinus().mul(0.4))), smoothstep(0.02, 0.0, f.y.mul(0.2).min(f.y.oneMinus().mul(0.2)))); col = col.mul(e.mul(-0.35).add(1)).mul(fract(sin(dot(floor(q), vec2(12.9, 78.2))).mul(43758.5)).mul(0.2).add(0.9)); }
      // the hand of the plasterer: slow waves that only low sun can see
      const wave = wall ? this.macro(p.mul(0.11)).rg.sub(0.5).mul(0.16) : vec2(0);
      this.soak(m, clamp(col, 0.02, 0.85), clamp(rough, 0.3, 1), this.bump(nrm.add(wave), p, wall ? 1.1 : 0.9), float(0.35).add(mask.y.mul(0.4)), float(0)); void h;
    }
    return m;
  }
  /** Colour given to one placed piece, kept next to its light. */
  private pieceColour(light: Light | null): N {
    if (!light?.pieces) return vec3(1);
    const id = this.piece(); return textureLoad(light.pieces, ivec2(id.mod(256).mul(8).add(6), id.div(256))).rgb;
  }
}
