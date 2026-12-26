// What the streets are made of. One register (materials.json) names the surfaces for Blender and for the game; here each
// name becomes a look of one of four shaders: what stands, what lies, what grows, what sticks. Rain on demand.
import { RepeatWrapping, SRGBColorSpace, Vector2, Vector3, type Texture } from "three/webgpu";
import * as TSL from "three/tsl";
import type { KTX2Loader } from "three/addons/loaders/KTX2Loader.js";
import register from "./materials.json";
import type { Mirror } from "./mirror.ts";
import { ASPHALT, BASIN, COBBLES, PAVING, SIDEWALK, SOIL, groundGraph } from "./street/ground.ts";
import type { LeafMaterial, Light, StreetMaterial } from "./street/light.ts";
import type { Mineral } from "./street/mineral.ts";
import { bump, lay, type Tile } from "./street/surface.ts";
import { NET, STICKER, leafGraph, veilGraph } from "./street/veil.ts";
import { FAR, MINERAL, PANE, PROP, ROOF, wallGraph } from "./street/wall.ts";

export { StreetMaterial, type Light } from "./street/light.ts";
const { float, texture, uniform, vec3 } = TSL as any;
type N = any;
interface SetInfo {
  src: string;
  res: number;
  size: number;
  mean: number[];
  rough: number[];
  neutral?: boolean;
}
interface MatInfo {
  set?: string;
  tinted?: boolean;
  /** Keeps the colour of its texture, times the tint. */ own?: boolean;
  gain?: number;
}
export const SETS = register.sets as unknown as Record<string, SetInfo>;
export const MATERIALS = register.materials as Record<string, MatInfo>;
export interface RoadSheet {
  /** Tone of the asphalt. */ map: Texture;
  /** Distance to the nearest crack, and white paint. */ marks: Texture;
  cols: number;
  rows: number;
}

/** Colours of a texture as changes around one: grey sets were neutralised at 0.42, the others keep their mean. */
const around = (set: string) => {
  const s = SETS[set];
  return s.neutral ? new Vector3(1, 1, 1).divideScalar(0.42) : new Vector3(1 / s.mean[0], 1 / s.mean[1], 1 / s.mean[2]);
};

export class StreetKit {
  /** 0 dry, 0.5 wet in patches, 1 puddles. */
  readonly wet = uniform(0);
  /** Rain that is falling now, 0 to 1. */
  readonly rain = uniform(0);
  /** How much of a low sun the road throws back at who rides towards it, 0 to 1. */
  readonly skim = uniform(0);
  /** Points at the sun of the place. */
  readonly sun = uniform(new Vector3(0, 1, 0));
  /** The street upside down, given by the engine where the ground is flat and the machine can afford it. */
  mirror: Mirror | null = null;
  /** How much sky is left on the ground under whoever stands on it. */
  contact: N | null = null;
  private maps = new Map<string, Promise<Texture>>();
  private ready = new Map<string, Texture>();
  private graphs = new Map<string, () => StreetMaterial | LeafMaterial>();
  constructor(
    private loader: KTX2Loader,
    private base = "/assets/tex/",
    private aniso = 8,
  ) {}
  load(file: string, colour = false): Promise<Texture> {
    let p = this.maps.get(file);
    if (!p)
      this.maps.set(
        file,
        (p = this.loader.loadAsync(this.base + file + ".ktx2").then((t) => {
          t.wrapS = t.wrapT = RepeatWrapping;
          t.anisotropy = this.aniso;
          if (colour) t.colorSpace = SRGBColorSpace;
          t.userData.shared = true;
          this.ready.set(file, t);
          return t;
        })),
      );
    return p;
  }
  /** Fetches what a list of materials needs. */
  async prepare(names: Iterable<string>) {
    const files = new Set<string>(["macro"]),
      sets = new Set<string>(["plaster_old", "concrete"]);
    for (const n of names) {
      const s = MATERIALS[n]?.set;
      if (s) sets.add(s);
      if (n === "land") sets.add("dirt");
      if (n === "sampietrini") sets.add("asphalt");
      if (n === "leaf") files.add("leaves");
      if (n === "decal" || n === "net") files.add("signs_c").add("signs_n");
      if (n === "prop") sets.add("paint");
    }
    await Promise.all([
      ...[...files].map((f) => this.load(f, f === "leaves" || f === "signs_c")),
      ...[...sets].flatMap((s) => [this.load(s + "_c", true), this.load(s + "_n")]),
    ]);
  }
  /** The same for surfaces that are not in the register of a level. */
  async stock(...sets: string[]) {
    await Promise.all([this.load("macro"), ...sets.flatMap((s) => [this.load(s + "_c", true), this.load(s + "_n")])]);
  }

  /** Slow noise in four channels. */
  macro = (p: N): N => texture(this.ready.get("macro")!, p);
  private tile(set: string): Tile {
    const s = SETS[set];
    return {
      c: texture(this.ready.get(set + "_c")!),
      n: texture(this.ready.get(set + "_n")!),
      size: float(s.size),
      rough: vec3(...(s.rough as [number, number, number])),
    };
  }
  /** Colour, height and normal of a tiling surface at `p` metres. */
  surface(set: string, p: N, shuffle = true) {
    return lay(this.tile(set), p, shuffle ? this.macro : null);
  }
  bump(xy: N, p: N, amount: N = 1): N {
    return bump(xy, p, amount);
  }

  /** The textures of a set, as a look wants them. */
  private pair(set: string) {
    const s = SETS[set];
    return {
      c: this.ready.get(set + "_c"),
      n: this.ready.get(set + "_n"),
      size: s.size,
      rough: new Vector3(...(s.rough as [number, number, number])),
    };
  }
  private graph(name: "wall" | "ground" | "veil" | "leaf") {
    let g = this.graphs.get(name);
    if (!g)
      this.graphs.set(
        name,
        (g =
          name === "wall"
            ? wallGraph({
                macro: this.macro,
                wet: this.wet,
                contact: this.contact,
                under: this.tile("plaster_old"),
                sun: this.sun,
                mirror: this.mirror,
              })
            : name === "ground"
              ? groundGraph(this)
              : name === "veil"
                ? veilGraph(this.macro, this.ready.get("signs_c")!, this.ready.get("signs_n")!, this.wet, this.sun, this.mirror)
                : leafGraph(this.ready.get("leaves")!)),
      );
    return g;
  }

  /** `setts`: metres of old cobbles left bare along the kerbs of an asphalt road. */
  build(name: string, light: Light, road: RoadSheet | null = null, setts = 0): StreetMaterial | LeafMaterial {
    const make = (family: "wall" | "ground" | "veil" | "leaf", look: object) => {
        const m = this.graph(family)();
        m.name = name;
        m.userData.look = { light, ...look };
        return m;
      },
      info = MATERIALS[name];
    if (name === "asphalt")
      return make("ground", { kind: ASPHALT, a: this.pair("asphalt"), b: setts ? this.pair("sampietrini") : undefined, road, setts });
    if (name === "sampietrini")
      return make("ground", {
        kind: COBBLES,
        a: this.pair("sampietrini"),
        b: this.pair("asphalt"),
        /* basalt under the sun is a dark stone: the scan was taken in the shade */ gain: new Vector3(
          ...(light.stone ?? [1, 1, 1]),
        ).multiplyScalar(light.night ? 1 : 0.66),
        /* streets that people live in are dug up; around a monument somebody drew a line of travertine */ wild: light.night ? 0 : 0.3,
        setts: light.night ? 0.28 : 0,
      });
    if (name === "sidewalk" || name === "flags")
      return make("ground", {
        kind: SIDEWALK,
        setts: name === "flags" ? 1 : 0,
        a: this.pair("asphalt_new"),
        gain: new Vector3(1, 1, 1).multiplyScalar(info.gain!),
      });
    if (name === "dirt" || name === "land" || name === "grass")
      return make("ground", {
        kind: SOIL,
        a: this.pair(name === "grass" ? "grass" : "dirt"),
        b: this.pair(name === "dirt" ? "dirt" : "grass"),
        wild: name === "dirt" ? 0 : 1,
      });
    if (name === "water") return make("ground", { kind: BASIN });
    if (name === "leaf") return make("leaf", {});
    if (name === "decal") return make("veil", { kind: STICKER });
    if (name === "net") return make("veil", { kind: NET });
    if (name === "glass") return make("wall", { kind: PANE });
    if (name === "far") return make("wall", { kind: FAR });
    if (name === "prop" || name === "stone")
      return make("wall", { kind: PROP, a: this.pair(name === "stone" ? "concrete" : "paint"), cut: name === "stone" ? 1 : 0 });
    if (name === "coppi") return make("wall", { kind: ROOF, a: this.pair("coppi") });
    const set = info?.set ?? "concrete",
      mineral: Mineral = {
        gain: info?.own ? new Vector3(1, 1, 1) : around(set),
        show: name === "plaster" ? 0.75 : name === "brick" ? 0.56 : 1,
        plaster: name === "plaster" ? 1 : 0,
        dim: name === "sill" || name === "kerb" ? 0.38 : 0,
        /* what does not show of a brick is the mean of all of them: burnt ones and pale ones side by side look like pixels */ rest:
          name === "brick"
            ? new Vector3(...(SETS[set].mean as [number, number, number])).multiplyScalar(0.44)
            : new Vector3().setScalar(name === "plaster" ? 0.25 : 0),
        cut: name === "brick" || name === "ashlar" ? 1 : 0,
      };
    if (name === "block") Object.assign(mineral, { joints: 1, size: new Vector2(0.4, 0.2) });
    if (name === "slab") Object.assign(mineral, { joints: 2, size: new Vector2(2.3, 0.92) });
    if (name === "course") Object.assign(mineral, { joints: 3, size: new Vector2(1.35, 0.36) });
    return name === "paving"
      ? make("ground", { kind: PAVING, a: this.pair(set), gain: around(set) })
      : make("wall", { kind: MINERAL, a: this.pair(set), mineral });
  }
}
