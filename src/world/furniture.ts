// Lamps, poles, bins, chairs, the fountain that never stops: the small life of a street. One file and one sheet of paint
// for all of it; each thing stands in its own light, close ones in full detail.
import {
  BufferAttribute,
  BufferGeometry,
  Color,
  DataTexture,
  Euler,
  Group,
  LinearFilter,
  Matrix4,
  Mesh,
  Quaternion,
  RGBAFormat,
  Vector3,
  type Material,
  type MeshStandardNodeMaterial,
  type Object3D,
} from "three/webgpu";
import { softAt, type SoftLight } from "../actors/lit.ts";
import type { Assets } from "../core/assets.ts";
import { arrange, clear, matter, type Soft } from "../core/matter.ts";
import { flares } from "../fx/flares.ts";
import { star } from "../fx/patches.ts";
import type { Place } from "./place.ts";
import type { Foot, Pad } from "./stains.ts";

/** Light of each kind of lamp one metre away, as it was baked (`HEAD` in tools/blender/street/bake.py), and the radius of its glass. */
const LAMPS: Record<string, { light: Color; r: number }> = {
  lamp: { light: new Color(85, 56, 31), r: 0.13 },
  lamp_low: { light: new Color(25, 14.2, 4.6), r: 0.11 },
  lamp_roman: { light: new Color(95, 46.5, 14.2), r: 0.13 },
  lamp_wall: { light: new Color(7.5, 4.2, 1.65), r: 0.1 },
};
interface Kind {
  /** Half width and half length of what hides the ground. */ foot: [number, number];
  /** What touches the ground, when it is not all of that. */ press?: Pad[];
  /** Metres within which it is drawn in full, and beyond which nobody would see it. */ near: number;
  far: number;
}
const KINDS: Record<string, Kind> = {
  lamp: { foot: [0.16, 0.16], near: 20, far: 300 },
  pole: { foot: [0.16, 0.16], near: 16, far: 300 },
  lamp_roman: { foot: [0.2, 0.2], near: 16, far: 300 },
  lamp_low: { foot: [0.09, 0.09], near: 14, far: 200 },
  lamp_wall: { foot: [0, 0], near: 18, far: 200 },
  bollard: { foot: [0.055, 0.055], near: 8, far: 70 },
  dumpster: { foot: [0.75, 0.5], press: [[0, 0, 0.64, 0.42]], near: 13, far: 160 },
  nasone: { foot: [0.2, 0.2], near: 12, far: 90 },
  traffic_light: { foot: [0.1, 0.1], near: 16, far: 160 },
  bin: { foot: [0.2, 0.2], near: 11, far: 90 },
  sign_no: { foot: [0.05, 0.05], near: 12, far: 120 },
  scooter_cover: { foot: [0.3, 0.9], press: [[0, -0.07, 0.16, 0.8]], near: 12, far: 120 },
  chair: {
    foot: [0.2, 0.2],
    press: [
      [-0.22, -0.22, 0.02, 0.02],
      [0.22, -0.22, 0.02, 0.02],
      [-0.22, 0.22, 0.02, 0.02],
      [0.22, 0.22, 0.02, 0.02],
    ],
    near: 22,
    far: 60,
  } /* the plain one has arms that nothing holds */,
  crate: { foot: [0.27, 0.18], near: 9, far: 60 },
  bag: { foot: [0.24, 0.24], press: [[0, 0, 0.29, 0.25]], near: 9, far: 60 },
};
/** Two containers in a row are never the same: glass goes in the green one, everything else in the grey one. */
const PLASTIC = [new Color(0.046, 0.178, 0.084), new Color(0.075, 0.082, 0.088)];
const SODIUM = new Color(1, 0.6, 0.28),
  AMBER = new Color(1, 0.42, 0.04);

/** What sits on its own flat base follows the slope of the street. Poles stay upright. */
const LOW = /^(nasone|dumpster|bin|chair|crate|bag|scooter_cover)/;
interface Thing {
  x: number;
  z: number;
  near: number;
  far: number;
  fine: Mesh[];
  rough: Mesh[];
  shown: number;
}
export interface Furniture {
  root: Group;
  kinds: Set<string>;
  under: Foot[];
  update(x: number, z: number): void;
}

export async function furniture(
  place: Place,
  assets: Assets,
  o: { /** Phones only see the simple version. */ light?: boolean } = {},
): Promise<Furniture | null> {
  // a lamp post is the closest thing to the camera when the ride begins: its detail is there from the start, except on phones
  const [gltf, close] = await Promise.all([assets.model("props/street.glb"), o.light ? null : assets.near("props/street")]);
  if (!gltf) return null;
  gltf.scene.updateMatrixWorld(true);
  close?.scene.updateMatrixWorld(true);
  const l = place.level,
    night = !!l?.info.night,
    light: SoftLight | null = l ? { info: l.info.probes, data: l.probes.map.image.data as Uint32Array } : null,
    root = new Group(),
    under: Foot[] = [],
    kinds = new Set<string>(),
    things: Thing[] = [];
  root.name = "furniture";
  // by name: the close-up versions come in a file of their own, without pictures, and wear the same paint
  const made = new Map<string, MeshStandardNodeMaterial>(),
    look = (m: Material) => {
      let r = made.get(m.name);
      if (r) return r;
      made.set(m.name, (r = matter(m)));
      if (m.name === "light_lamp" && night) {
        r.emissive.copy(SODIUM);
        r.emissiveIntensity = 30;
      }
      return r;
    };
  // whoever has the pictures goes first, or everything seen from close would stay white
  gltf.scene.traverse((c) => {
    const m = c as Mesh;
    if (m.isMesh) look(m.material as Material);
  });
  const shapes = new Map<string, { geo: BufferGeometry; src: Material }[]>(),
    shape = (name: string) => {
      let s = shapes.get(name);
      if (!s) {
        const list: { geo: BufferGeometry; src: Material }[] = [];
        (gltf.scene.getObjectByName(name) ?? close?.scene.getObjectByName(name))?.traverse((c) => {
          const m = c as Mesh;
          if (m.isMesh) list.push({ geo: arrange(m.geometry.clone().applyMatrix4(m.matrixWorld)), src: m.material as Material });
        });
        shapes.set(name, (s = list));
      }
      return s;
    };
  const q = new Quaternion(),
    one = new Vector3(1, 1, 1),
    lean = new Quaternion(),
    n = new Vector3(),
    UP = new Vector3(0, 1, 0);
  let bins = 0,
    x0 = 1e9,
    z0 = 1e9;
  const lit: Vector3[] = [];
  for (const p of place.plan.props) {
    const m = new Matrix4();
    const kind = KINDS[p.type];
    if (!kind || !(shape(`${p.type}_lod1`).length || shape(p.type).length)) continue;
    kinds.add(p.type);
    const y = place.ground.height(p.x, p.z);
    q.setFromEuler(new Euler(0, p.yaw, 0));
    if (LOW.test(p.type)) {
      const h = (x: number, z: number) => place.ground.height(x, z),
        e = 0.35;
      q.premultiply(
        lean.setFromUnitVectors(UP, n.set(h(p.x - e, p.z) - h(p.x + e, p.z), 2 * e, h(p.x, p.z - e) - h(p.x, p.z + e)).normalize()),
      );
    }
    m.compose(new Vector3(p.x, y, p.z), q, one);
    const soft: Soft | undefined = light ? softAt(light, p.x, y, p.z) : undefined,
      tint = p.type === "dumpster" ? PLASTIC[bins++ % 2] : null;
    const put = (name: string, rough: boolean) =>
      shape(name).map(({ geo, src }) => {
        const o = new Mesh(geo, look(src));
        o.name = name;
        o.matrixAutoUpdate = false;
        o.matrix.copy(m);
        o.matrixWorldNeedsUpdate = true;
        o.userData.soft = soft;
        if (tint && src.name === "tint") o.userData.tint = tint;
        o.receiveShadow = true;
        o.castShadow = !(o.material as Material).transparent;
        if (!rough) {
          o.userData.unseen = true;
          o.visible = false;
        }
        root.add(o);
        return o;
      });
    const simple = shape(`${p.type}_lod1`).length ? `${p.type}_lod1` : p.type;
    const t: Thing = {
      x: p.x,
      z: p.z,
      near: o.light ? 0 : kind.near,
      far: kind.far * (o.light ? 0.4 : 1),
      fine: o.light ? [] : put(p.type, false),
      rough: put(simple, true),
      shown: -1,
    };
    things.push(t);
    if (LAMPS[p.type])
      for (const { geo, src } of shape(simple))
        if (src.name === "light_lamp") {
          geo.computeBoundingSphere();
          const at = geo.boundingSphere!.center.clone().applyMatrix4(m);
          place.bulbs.push({ at, ...LAMPS[p.type], on: night ? 1 : 0 });
          if (night && o.light) lit.push(at);
          break;
        }
    if (kind.foot[0])
      under.push({
        m: m.clone(),
        w: kind.foot[0],
        l: kind.foot[1],
        press: o.light ? undefined : (kind.press ?? [[0, 0, kind.foot[0], kind.foot[1]]]),
      });
    if (p.type === "nasone") {
      const a = socket(gltf.scene, "socket_water"),
        b = socket(gltf.scene, "socket_drain");
      if (a && b) for (const w of water(a, b, m, soft)) root.add(w);
    }
    if (p.type === "traffic_light") place.spots.set("lights", m.clone());
  }
  if (!things.length) return null;
  if (lit.length) root.add(flares(lit, SODIUM, 11, undefined, 0.75, star()));
  // nobody has fixed the lights: they have been blinking for years
  const blink = (t: number) => {
    const amber = made.get("light_amber");
    if (amber) amber.emissive.copy(AMBER).multiplyScalar(t % 1.2 < 0.6 ? 7 : 0);
  };
  return {
    root,
    kinds,
    under,
    update(x, z) {
      blink(performance.now() / 1000);
      if (Math.hypot(x - x0, z - z0) < 0.5) return;
      x0 = x;
      z0 = z;
      for (const t of things) {
        const d = Math.hypot(t.x - x, t.z - z);
        const k = d < t.near ? 0 : d < t.far ? 1 : 2;
        if (k === t.shown) continue;
        t.shown = k;
        for (const o of t.fine) o.visible = k === 0;
        for (const o of t.rough)
          if (k === 1) o.layers.enable(0);
          else o.layers.disable(0);
      }
    },
  };
}
const socket = (o: Object3D, name: string) => {
  const s = o.getObjectByName(name);
  return s ? new Vector3().setFromMatrixPosition(s.matrixWorld) : null;
};

/** The thread of a nasone and the wet stone around it. */
function water(a: Vector3, b: Vector3, m: Matrix4, soft?: Soft): Mesh[] {
  const ROWS = 18,
    SIDES = 8,
    pos = new Float32Array((ROWS + 1) * SIDES * 3),
    idx: number[] = [],
    g = new BufferGeometry(),
    at = new BufferAttribute(pos, 3);
  for (let j = 0; j < ROWS; j++)
    for (let i = 0; i < SIDES; i++) {
      const p = j * SIDES + i,
        n = j * SIDES + ((i + 1) % SIDES);
      idx.push(p, p + SIDES, n, n, p + SIDES, n + SIDES);
    }
  g.setAttribute("position", at);
  g.setIndex(idx);
  const flow = (t: number) => {
    // it leaves the spout with a push and falls: thinner and thinner, then it breaks into beads
    for (let j = 0; j <= ROWS; j++) {
      const k = j / ROWS,
        y = a.y + (b.y - a.y) * k * k * 0.55 + (b.y - a.y) * k * 0.45,
        z = a.z + (b.z + 0.03 - a.z) * Math.sqrt(k),
        w = 0.0088 * (1 - k * 0.35) * (1 + Math.sin(k * 23 - t * 19) * 0.16 * k + Math.sin(k * 51 - t * 31) * 0.12 * k);
      for (let i = 0; i < SIDES; i++) {
        const u = (i / SIDES) * Math.PI * 2,
          o = (j * SIDES + i) * 3;
        pos[o] = Math.cos(u) * w + Math.sin(t * 7 + k * 5) * 0.0016 * k;
        pos[o + 1] = y;
        pos[o + 2] = z + Math.sin(u) * w;
      }
    }
    at.needsUpdate = true;
  };
  flow(0);
  g.computeVertexNormals();
  arrange(g);
  g.computeBoundingSphere();
  const thread = new Mesh(g, clear({ color: 0xdfeaf0, rough: 0.04, specular: 3, opacity: 0.42 }, "glass_water")),
    put = (o: Mesh) => {
      o.matrixAutoUpdate = false;
      o.matrix.copy(m);
      o.matrixWorldNeedsUpdate = true;
      o.userData.soft = soft;
      o.userData.unseen = true;
      o.receiveShadow = true;
      o.castShadow = false;
      return o;
    };
  thread.onBeforeRender = () => flow((performance.now() / 1000) % 1000);
  thread.name = "thread";
  // wet stone is darker and shines: a splash with an uneven edge
  const N = 64,
    px = new Uint8Array(N * N * 4);
  for (let j = 0; j < N; j++)
    for (let i = 0; i < N; i++) {
      const x = ((i + 0.5) / N) * 2 - 1,
        y = ((j + 0.5) / N) * 2 - 1,
        u = Math.atan2(y, x),
        r = Math.hypot(x, y) / (0.72 + 0.1 * Math.sin(u * 3 + 1) + 0.07 * Math.sin(u * 5 + 2) + 0.04 * Math.sin(u * 11));
      px[(j * N + i) * 4 + 3] = 255 * Math.min(1, Math.max(0, (1 - r) * 4));
    }
  const map = new DataTexture(px, N, N, RGBAFormat);
  map.minFilter = map.magFilter = LinearFilter;
  map.needsUpdate = true;
  const W = 0.62,
    s = new BufferGeometry();
  s.setAttribute(
    "position",
    new BufferAttribute(new Float32Array([-W, 0.014, -W * 0.4, W, 0.014, -W * 0.4, -W, 0.014, W * 1.5, W, 0.014, W * 1.5]), 3),
  );
  s.setAttribute("uv", new BufferAttribute(new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), 2));
  s.setIndex([0, 2, 1, 1, 2, 3]);
  s.computeVertexNormals();
  const splash = new Mesh(arrange(s), clear({ map, color: 0x0a0a0a, rough: 0.09, specular: 1, opacity: 0.55 }, "glass_wet"));
  splash.renderOrder = 2;
  splash.name = "splash";
  return [put(thread), put(splash)];
}
