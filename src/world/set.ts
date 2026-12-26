// A room to stay in: one mesh lit by three lamps baked in three channels, the few things that move, and the light they
// stand in. Axes of a room: the opening is at z = 0, +z goes in, the floor is y = 0, x grows to the LEFT of who enters.
import {
  Box3,
  Color,
  Group,
  Matrix3,
  Mesh,
  NoColorSpace,
  Object3D,
  SRGBColorSpace,
  Vector3,
  type Material,
  type Texture,
} from "three/webgpu";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import type { KTX2Loader } from "three/addons/loaders/KTX2Loader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import { outfit, softly, tintOf, type Look, type Soft } from "../core/matter.ts";
import { asStatic } from "./sun.ts";
import { ROOMS, type Indoors } from "./surround.ts";

export type Lamp = "bulb" | "screen" | "day";
export type Moment = "enter" | "during" | "end";
/** `rest`: waiting on the bench. `alone`: in its place while others are still missing. `all`: everything is in. `air`: flying. */
export type State = "rest" | "alone" | "all" | "air";
export interface SetInfo {
  name: string;
  version: number;
  files: string[];
  bytes: Record<string, number>;
  triangles: number;
  /** Where to look from the cameras of the room, and the vertical angle. */ eyes: Record<
    string,
    { look: [number, number, number]; fov: number }
  >;
  /** Colour of each lamp at strength 1. */ lamps: Record<Lamp, [number, number, number]>;
  /** Strength of each lamp. */ moments: Record<Moment, Record<Lamp, number> & { exposure: number }>;
  /** Two heights, six sides (+x -x +y -y +z -z), three lamps. */ soft: {
    name: string;
    at: [number, number, number];
    y: [number, number];
    light: number[][][];
  }[];
}
export interface SetContext {
  ktx2: KTX2Loader;
  base?: string;
  gltf?: GLTFLoader;
}
const LAMPS: Lamp[] = ["bulb", "screen", "day"],
  OPEN = { height: 2.4, half: 1.2, lean: (86 * Math.PI) / 180 };

export class Room {
  readonly root = new Group();
  readonly nodes: Record<string, Object3D> = {};
  /** Colour and strength of each lamp now. Write here, then `relight()`. */
  readonly lamps: Record<Lamp, Color> = { bulb: new Color(0), screen: new Color(0), day: new Color(0) };
  /** Handed to every baked look: one lamp per column. */
  private readonly bulbs = new Matrix3();
  private readonly looks = new Map<string, Record<State, Material>>();
  private readonly watched: { s: Soft; p: Vector3; o: Object3D | null; k: number }[] = [];
  private readonly fans: Object3D[] = [];
  private readonly spot = new Vector3();
  private readonly walls = new Box3();
  private readonly here = new Vector3();
  private readonly indoors: Indoors = {
    heart: new Vector3(),
    holds: (eye) => {
      const r = this.root;
      if (!r.visible || !r.parent || !this.walls.containsPoint(r.worldToLocal(this.here.copy(eye)))) return false;
      r.localToWorld(this.indoors.heart.set(0, 1.45, 3.4));
      return true;
    },
  };
  constructor(
    readonly info: SetInfo,
    private readonly sheets: Texture[],
  ) {
    this.root.name = info.name;
    this.root.userData.room = this;
  }

  /** Sets the three lamps to a moment, or between two of them. */
  moment(a: Moment, b: Moment = a, k = 0) {
    const m = this.info.moments;
    for (const l of LAMPS) this.lamps[l].setRGB(...this.info.lamps[l]).multiplyScalar(m[a][l] + (m[b][l] - m[a][l]) * k);
    this.relight();
    return m[a].exposure + (m[b].exposure - m[a].exposure) * k;
  }
  relight() {
    const { bulb, screen, day } = this.lamps;
    this.bulbs.set(bulb.r, screen.r, day.r, bulb.g, screen.g, day.g, bulb.b, screen.b, day.b);
    for (const w of this.watched) this.fill(w.s, w.o ? this.root.worldToLocal(w.o.getWorldPosition(this.spot)) : w.p, w.k);
  }
  private fill(s: Soft, p: Vector3, k: number) {
    const P = this.info.soft,
      w = P.map((q) => 1 / (0.04 + (q.at[0] - p.x) ** 2 + (q.at[2] - p.z) ** 2)),
      sum = w.reduce((a, b) => a + b, 0),
      e = [0, 0, 0],
      y0 = this.root.getWorldPosition(new Vector3()).y;
    s.y = y0;
    s.low = P.reduce((a, q, i) => a + (q.y[0] * w[i]) / sum, 0);
    s.high = P.reduce((a, q, i) => a + (q.y[1] * w[i]) / sum, 0);
    // the six sides are those of the room: a room turned in the world turns them with it
    const c = Math.cos(this.root.rotation.y),
      n = Math.sin(this.root.rotation.y),
      side = [
        [c, 0, n],
        [-c, 0, -n],
        [0, 1, 0],
        [0, -1, 0],
        [-n, 0, c],
        [n, 0, -c],
      ];
    for (let h = 0; h < 2; h++)
      for (let i = 0; i < 6; i++) {
        e[0] = e[1] = e[2] = 0;
        const d = side[i],
          ways: [number, number][] = [
            [d[0] > 0 ? 0 : 1, d[0] ** 2],
            [d[1] > 0 ? 2 : 3, d[1] ** 2],
            [d[2] > 0 ? 4 : 5, d[2] ** 2],
          ];
        for (let j = 0; j < P.length; j++)
          for (const [f, a] of ways)
            if (a > 1e-6)
              for (let l = 0; l < 3; l++) {
                const q = this.lamps[LAMPS[l]],
                  v = (P[j].light[h][f][l] * w[j] * a) / sum;
                e[0] += v * q.r;
                e[1] += v * q.g;
                e[2] += v * q.b;
              }
        tintOf(s, h * 6 + i, e[0] * k, e[1] * k, e[2] * k);
      }
  }
  /** Light for whoever moves in here: give it to `userData.soft`. With an object it follows it at every `relight()`. `k`: how much of it, for who stands in the shade of what is around. */
  soft(at: Vector3 | Object3D, k = 1): Soft {
    const s = softly(),
      o = (at as Object3D).isObject3D ? (at as Object3D) : null;
    this.watched.push({ s, p: o ? new Vector3() : (at as Vector3).clone(), o, k });
    this.relight();
    return s;
  }
  /** Which of its own pictures of light a piece wears. The shade on the bench goes when the piece leaves. */
  wear(piece: string, state: State) {
    const o = this.nodes[piece],
      m = this.looks.get("hero")?.[state];
    if (!o || !m) return;
    o.traverse((c) => {
      const q = c as Mesh;
      if (q.isMesh && q.userData.lit) q.material = m;
    });
    const s = this.nodes[piece.replace("part_", "shade_")];
    if (s) s.visible = state === "rest";
  }
  /** Puts a piece on the bench or in its place, without the flight. */
  lay(piece: string, on: "rest" | "home") {
    const o = this.nodes[piece],
      r = this.nodes[piece.replace("part_", "rest_")];
    if (!o || !r) return;
    const h = o.userData.home as { p: Vector3; q: any };
    if (on === "rest") {
      o.position.copy(r.position);
      o.quaternion.copy(r.quaternion);
    } else {
      o.position.copy(h.p);
      o.quaternion.copy(h.q);
    }
  }
  get pieces() {
    return Object.keys(this.nodes).filter((k) => k.startsWith("part_"));
  }
  /** The up-and-over door: 0 shut, 1 open. Its middle climbs in the rails while the top slides in. */
  door(k: number) {
    const d = this.nodes.door;
    if (!d) return;
    const a = OPEN.lean * k;
    d.rotation.set(a, 0, 0);
    d.position.set(0, OPEN.height - 0.04 - OPEN.half * Math.cos(a), 0.1);
  }
  /** Turns the fans by so many radians. */
  spin(by: number) {
    for (const f of this.fans) f.rotateZ(by);
  }
  /** @internal */
  adopt(scene: Object3D, look: (name: string, l: Look) => void, hero: ((state: State) => Material) | null) {
    outfit(scene, (l, name) => look(name, l));
    this.root.add(scene);
    scene.updateMatrixWorld(true);
    scene.traverse((o) => {
      if (o.name) this.nodes[o.name] ??= o;
      if (o.name.startsWith("fan_")) this.fans.push(o);
      if (o.name.startsWith("part_") && !(o as Mesh).userData.home) o.userData.home = { p: o.position.clone(), q: o.quaternion.clone() };
    });
    if (hero) this.looks.set("hero", { rest: hero("rest"), alone: hero("alone"), all: hero("all"), air: hero("air") });
  }
  get matrix() {
    return this.bulbs;
  }
  /** @internal From now on what shines in here mirrors the room, also for who stands `door` metres in front of it. */
  settle(door = 4) {
    this.walls.setFromObject(this.nodes.room);
    this.walls.min.z = -door;
    ROOMS.add(this.indoors);
  }
  dispose() {
    ROOMS.delete(this.indoors);
    const seen = new Set<Material>();
    this.root.traverse((o) => {
      const q = o as Mesh;
      if (q.isMesh) {
        (q as any).dispose();
        q.geometry.dispose();
        seen.add(q.material as Material);
      }
    });
    this.looks.forEach((l) => Object.values(l).forEach((m) => seen.add(m)));
    seen.forEach((m) => m.dispose());
    this.sheets.forEach((t) => t.dispose());
    this.root.removeFromParent();
  }
}

export async function loadSet(name: string, ctx: SetContext): Promise<Room> {
  const dir = `${ctx.base ?? "/assets/"}sets/${name}/`,
    info = (await (await fetch(`${dir}set.json`)).json()) as SetInfo,
    loader = ctx.gltf ?? new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const pic = (f: string, srgb = false) =>
    info.files.includes(f)
      ? ctx.ktx2.loadAsync(dir + f).then((t) => {
          t.colorSpace = srgb ? SRGBColorSpace : NoColorSpace;
          t.anisotropy = /colour|normal|orm/.test(f) ? 8 : 1;
          return t as Texture;
        })
      : Promise.resolve(null);
  const [gltf, rc, ro, rn, hc, ho, hn, still, all, alone, rest, shade, dimStill, dimAll] = await Promise.all([
    loader.loadAsync(dir + "set.glb"),
    pic("room_colour.ktx2", true),
    pic("room_orm.ktx2"),
    pic("room_normal.ktx2"),
    pic("hero_colour.ktx2", true),
    pic("hero_orm.ktx2"),
    pic("hero_normal.ktx2"),
    pic("light.ktx2"),
    pic("light_all.ktx2"),
    pic("light_alone.ktx2"),
    pic("light_rest.ktx2"),
    pic("shade.ktx2"),
    pic("light_shade.ktx2"),
    pic("light_all_shade.ktx2"),
  ]);
  // The sun that comes through the blinds has its stripes (slats.ts). A probe that happened to stand in one took it for the light of the whole room, and whoever wears the stripes
  // got the average of them again under each: pale blue stripes on a grey back. What the walls throw back is never more than this.
  if (name === "office") for (const p of info.soft) for (const h of p.light) for (const f of h) f[2] = Math.min(f[2], 0.36);
  const room = new Room(
      info,
      [rc, ro, rn, hc, ho, hn, still, all, alone, rest, shade, dimStill, dimAll].filter((t): t is Texture => !!t),
    ),
    lit = { map: null, rough: 1, metal: 1, ao: 1, bump: 1, set: 0, setN: 0 } as Look;
  const dress = (
    map: Texture | null,
    orm: Texture | null,
    normal: Texture | null,
    bake: Texture | null,
    shade: Texture | null = null,
  ): Look => ({ ...lit, map, orm, normal, bake, shade, bulbs: room.matrix });
  // which picture of light: what stands still has the big one, the pieces have theirs, whatever spins takes the soft light of the place
  const scene = gltf.scene,
    own = new Set<Object3D>();
  scene.traverse((o) => {
    const q = o as Mesh;
    if (!q.isMesh) return;
    let n: Object3D | null = q;
    while (n && !/^(room|desk|door|board|rim|ball|cables|part_|fan_|shade_)/.test(n.name)) n = n.parent;
    const src = q.material as Material,
      k = n?.name ?? "";
    if (!/^solid_/.test(src.name)) return;
    const m = src.clone();
    m.name = `${src.name}|${/^(room|desk)/.test(k) ? "still" : /^(fan_|ball)/.test(k) ? "air" : "all"}`;
    q.material = m;
    if (/^part_/.test(k)) own.add(q);
  });
  own.forEach((o) => (o.userData.lit = true));
  const light = { still, all, alone, rest, air: null } as Record<string, Texture | null>,
    dim = { still: dimStill, all: dimAll } as Record<string, Texture | null>,
    made: { m?: Material } = {};
  room.adopt(
    scene,
    (n, l) => {
      const [, g, s] = /^solid_(room|hero)\|(\w+)$/.exec(n) ?? [];
      if (g) Object.assign(l, g === "room" ? dress(rc, ro, rn, light[s], dim[s]) : dress(hc, ho, hn, light[s], dim[s]));
      else if (n === "glass_shade") Object.assign(l, { map: shade, rough: 1, metal: 0, specular: 0 });
    },
    null,
  );
  scene.traverse((o) => {
    if (o.userData.lit) made.m = (o as Mesh).material as Material;
  });
  if (made.m) {
    const m = made.m;
    room.adopt(
      new Group(),
      () => {},
      (state) => {
        if (state === "all") return m;
        const kept = m.userData;
        m.userData = {};
        const c = m.clone();
        m.userData = kept;
        c.userData = { ...kept, look: { ...(m.userData.look as Look), bake: light[state] } };
        return c;
      },
    );
  }
  for (const n of ["room", "desk"]) if (room.nodes[n]) asStatic(room.nodes[n]);
  scene.traverse((o) => {
    const q = o as Mesh;
    if (q.isMesh) {
      q.userData.whole = true;
      q.castShadow = false;
      if (/^glass_shade/.test((q.material as Material).name)) q.renderOrder = 1;
    }
  });
  for (const k of Object.keys(room.nodes)) {
    const o = room.nodes[k];
    if (/^(fan_|part_|bulb|screen|light_|glass|led|key|ball|net|bottle|panes|window)/.test(k))
      o.traverse((c) => {
        if ((c as Mesh).isMesh && !c.userData.soft)
          c.userData.soft = room.soft(k.startsWith("fan_") && o.parent?.name.startsWith("part_") ? o.parent : o);
      });
  }
  for (const p of room.pieces) {
    room.lay(p, "rest");
    room.wear(p, "rest");
  }
  if (room.nodes.cables) room.nodes.cables.visible = false;
  room.door(1);
  room.moment("enter");
  room.settle();
  return room;
}
