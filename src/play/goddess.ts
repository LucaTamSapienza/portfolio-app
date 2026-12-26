// Minerva in the basin: a marble head five metres high, a bronze shield whose other half is its reflection, a fist that has
// not let go of the spear. Lit by lamps that were baked one by one. She is ready before anybody arrives; what she does is in minerva.ts.
import {
  BufferAttribute,
  BufferGeometry,
  CanvasTexture,
  Color,
  Group,
  Matrix3,
  Matrix4,
  Mesh,
  NoColorSpace,
  PlaneGeometry,
  Raycaster,
  RepeatWrapping,
  SRGBColorSpace,
  TextureLoader,
  Vector3,
  type Texture,
} from "three/webgpu";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { softAt } from "../actors/lit.ts";
import type { Game } from "../game.ts";
import { arrange, clear, solid, type Look } from "../core/matter.ts";
import { asStatic } from "../world/sun.ts";
import type { Place } from "../world/place.ts";
import { lerp, rng, smooth } from "../core/math.ts";
import { sitDown } from "./students.ts";

/** Height of the water, a hand under the rim. */
export const WATER = 0.27;
/** The lamps are yellow already: bronze as brown as it is would turn to rust under them. */
const BRONZE = new Color(0.72, 0.88, 0.92).multiplyScalar(
  1 / 0.66,
); /* and what the sheet keeps for the edges that catch the light (FLAT in bronze.py) */
const WARM = new Color(1, 0.6, 0.27),
  PAPER = new Color(1, 0.83, 0.58);
interface Info {
  lamps: Record<"sky" | "flood" | "answer", number>;
  mean: Record<"sky" | "flood" | "answer", number>;
}

export class Goddess {
  readonly root = new Group();
  private bulbs = new Matrix3();
  private pools: Look[] = [];
  private near: Mesh[] = [];
  private far: Mesh[] = [];
  private maps: Texture[] = [];
  private sky = new Color();
  /** The floodlights and the light of the books, 0 to 1 and beyond. */
  flood = 1;
  answer = 0;
  constructor(
    readonly place: Place,
    readonly x: number,
    readonly z: number,
  ) {
    this.root.position.set(x, WATER, z);
    this.root.rotation.y = Math.PI;
    place.root.add(this.root);
  }

  async raise(g: Game) {
    const A = g.assets,
      base = `${A.base}minerva/`,
      kinds = ["color", "bake", "orm", "normal"],
      sheet = (who: string) => Promise.all(kinds.map((n) => A.ktx2.loadAsync(`${base}colossus_${who}${n}.ktx2`))),
      [close, distant, info, marble, bronze, fist, skin] = await Promise.all([
        A.model("minerva/colossus.glb"),
        A.model("minerva/colossus_far.glb"),
        fetch(`${base}colossus.json`).then((r) => r.json() as Promise<Info>),
        sheet(""),
        sheet("bronze_"),
        A.model("minerva/fist.glb"),
        Promise.all(kinds.map((n) => A.ktx2.loadAsync(`${base}fist_${n}.ktx2`))),
      ]);
    if (!close || !distant) return;
    this.maps = [...marble, ...bronze, ...skin];
    this.maps.forEach((t, i) => {
      t.colorSpace = i % 4 < 2 ? SRGBColorSpace : NoColorSpace;
      t.anisotropy = g.stage.tier.aniso;
    });
    const made = (m: Texture[], more: Look, name: string) =>
        solid({ map: m[0], bake: m[1], orm: m[2], normal: m[3], bulbs: this.bulbs, ao: 1, rough: 1, bump: 1, ...more }, name),
      stuff = {
        stone: made(marble, { ripple: 0.22, metal: 0, rough: 1.45, specular: 0.09 }, "marble"),
        bronze: made(bronze, { ripple: 0.2, metal: 0.6, rough: 1.28, specular: 0.7, fuzz: new Color(0.022, 0.03, 0.036) }, "bronze"),
      }; // the edge of old bronze keeps a little of the sky
    this.skin.push(stuff.stone.userData.look);
    for (const what of ["stone", "bronze"] as const)
      for (const far of [false, true])
        (far ? distant : close).scene.getObjectByName(what)?.traverse((c) => {
          const m = c as Mesh;
          if (!m.isMesh) return;
          m.updateWorldMatrix(true, false);
          const geo = m.geometry.clone().applyMatrix4(m.matrixWorld);
          geo.setAttribute("uv1", geo.attributes.uv);
          const o = new Mesh(arrange(geo), stuff[what]);
          o.name = what;
          if (what === "bronze") o.userData.tint = BRONZE;
          o.castShadow = o.receiveShadow = true;
          o.visible = !far;
          this.root.add(o);
          (far ? this.far : this.near).push(o);
        });
    // the hand was made after her, bone by bone, and has its own four sheets (hand.py)
    const own = made(skin, { ripple: 0.22, metal: 0, rough: 1.45, specular: 0.09 }, "marble");
    this.skin.push(own.userData.look);
    fist?.scene.traverse((c) => {
      const m = c as Mesh;
      if (!m.isMesh) return;
      m.updateWorldMatrix(true, false);
      const geo = m.geometry.clone().applyMatrix4(m.matrixWorld);
      geo.setAttribute("uv1", geo.attributes.uv);
      const o = new Mesh(arrange(geo), own);
      o.name = "fist";
      o.castShadow = o.receiveShadow = true;
      this.root.add(o);
    });
    // the shield again with twice the relief, for whoever stands under her chin. It comes when everything else is here, and a phone never asks for it
    if (g.stage.tier.lod !== 1)
      void (async () => {
        await g.rider.later;
        const look = stuff.bronze.userData.look as Look,
          late = async (n: string) => {
            const t = await A.ktx2.loadAsync(`${base}colossus_bronze_${n}.ktx2`);
            t.colorSpace = NoColorSpace;
            t.anisotropy = g.stage.tier.aniso;
            if (this.gone) {
              t.dispose();
              return null;
            }
            this.maps.push(t);
            return t;
          },
          fine = await late("fine");
        if (fine) look.normal = fine;
        // colour and shade once more: from three metres the squares of their compression were all that one saw of the relief
        const plain = (n: string, space: string) =>
            new TextureLoader().loadAsync(`${base}colossus_bronze_${n}_fine.webp`).then((t) => {
              t.flipY = false;
              t.colorSpace = space;
              t.anisotropy = g.stage.tier.aniso;
              this.maps.push(t);
              if (this.gone) t.dispose();
              return t;
            }),
          [map, orm] = await Promise.all([plain("color", SRGBColorSpace), plain("orm", NoColorSpace)]);
        if (this.gone) return;
        Object.assign(look, { map, orm });
        // and the grain that no sheet has room for: hammer, scratches, pores, a tile of ninety centimetres
        const grain = fine && (await late("grain"));
        if (grain) {
          grain.wrapS = grain.wrapT = RepeatWrapping;
          Object.assign(look, { weave: grain, weaves: 12.5, relief: 0.8, thread: 0.8 });
        }
      })().catch(() => {
        /* the plain relief stays */
      });
    // the colour of the evening, read where she stands
    const l = this.place.level;
    if (l) {
      const s = softAt({ info: l.info.probes, data: l.probes.map.image.data as Uint32Array }, this.x, WATER, this.z - 4);
      for (const m of [s.at[2], s.at[3]])
        for (let i = 0; i < 3; i++)
          for (let k = 0; k < 3; k++) {
            const e = m.elements[i * 3 + k] / 6;
            if (k === 0) this.sky.r += e;
            if (k === 1) this.sky.g += e;
            if (k === 2) this.sky.b += e;
          }
      this.sky.multiplyScalar(1 / Math.max(0.2, info.mean.sky));
    } else this.sky.setRGB(0.5, 0.55, 0.75);
    this.life();
    this.lampsUnderWater();
    asStatic(this.root);
    for (const o of this.root.children) if (o.userData.unseen) o.layers.set(0);
    this.update();
  }
  /** Where a ray from above, or from the front, meets the stone. */
  private feel(from: Vector3, dir: Vector3) {
    this.root.updateMatrixWorld(true);
    const r = new Raycaster(from, dir.normalize()),
      h = r.intersectObjects(this.near, false)[0];
    return h ? { p: h.point.clone(), n: h.face!.normal.clone().transformDirection(this.root.matrixWorld) } : null;
  }

  /** What tells how large she is: grass in the cracks, pigeons that own the place. */
  private life() {
    this.root.updateMatrixWorld(true);
    const r = rng(12),
      parts: BufferGeometry[] = [],
      inv = this.root.matrixWorld.clone().invert(),
      down = new Vector3(0, -1, 0);
    const tuft = (p: Vector3, n: Vector3, blades: number, tall: number) => {
      const pos: number[] = [],
        col: number[] = [],
        idx: number[] = [],
        nor: number[] = [];
      for (let i = 0; i < blades; i++) {
        const a = r() * 6.28,
          lean = 0.25 + r() * 0.7,
          h = tall * (0.45 + r() * 0.75),
          w = 0.004 + r() * 0.004,
          bx = p.x + (r() - 0.5) * 0.09,
          bz = p.z + (r() - 0.5) * 0.09,
          dx = Math.cos(a),
          dz = Math.sin(a),
          k = pos.length / 3,
          dry = r() < 0.45,
          c = dry ? [0.34, 0.27, 0.12] : [0.07, 0.115, 0.03];
        for (let j = 0; j < 3; j++) {
          const u = j / 2,
            X = bx + dx * lean * h * u * u + n.x * 0.02,
            Y = p.y - 0.01 + h * u * (1 - 0.25 * lean * u),
            Z = bz + dz * lean * h * u * u + n.z * 0.02,
            ww = w * (1 - u * 0.85);
          pos.push(X - dz * ww, Y, Z + dx * ww, X + dz * ww, Y, Z - dx * ww);
          for (let q = 0; q < 2; q++) {
            col.push(c[0] * (0.5 + u * 0.6), c[1] * (0.5 + u * 0.6), c[2] * (0.5 + u * 0.6));
            nor.push(dx * 0.5, 0.85, dz * 0.5);
          }
        }
        idx.push(k, k + 1, k + 2, k + 2, k + 1, k + 3, k + 2, k + 3, k + 4, k + 4, k + 3, k + 5);
      }
      const g = new BufferGeometry();
      g.setAttribute("position", new BufferAttribute(new Float32Array(pos), 3));
      g.setAttribute("normal", new BufferAttribute(new Float32Array(nor), 3));
      g.setAttribute("color", new BufferAttribute(new Float32Array(col), 3));
      g.setIndex(idx);
      parts.push(g);
    };
    for (const [dx, dz, n, t] of [
      [-2.9, 0.55, 30, 0.2],
      [-3.7, 0.7, 22, 0.16],
      [-2.2, 0.9, 24, 0.22],
      [0.75, 0.9, 20, 0.17],
      [-0.9, 1.1, 22, 0.2],
    ] as const) {
      const h = this.feel(new Vector3(this.x + dx, 9, this.z + dz), down.clone());
      if (h) tuft(h.p, h.n, n, t);
    }
    // what has stood in a fountain for years wears a belt of weed, as high as the water ever got
    {
      const n = 30,
        pos: number[] = [],
        col: number[] = [],
        nor: number[] = [],
        idx: number[] = [];
      for (let i = 0; i <= n; i++) {
        const a = ((i % n) / n) * 6.2832,
          X = Math.cos(a),
          Z = Math.sin(a),
          h = 0.07 + 0.05 * Math.sin(a * 3 + 1) + 0.05 * r();
        for (const [y, c] of [
          [-0.03, 0.4],
          [h * 0.5, 0.75],
          [h, 1.2],
        ] as const) {
          const at = 5.35 + 0.0317 * y;
          pos.push(at + X * 0.171, y, 0.55 - 0.0317 * y + Z * 0.171);
          nor.push(X, 0.3, Z);
          col.push(0.03 * c, 0.052 * c, 0.016 * c);
        }
        if (i < n)
          for (const j of [0, 1]) {
            const k = i * 3 + j;
            idx.push(k, k + 1, k + 3, k + 3, k + 1, k + 4);
          }
      }
      const g = new BufferGeometry();
      g.setAttribute("position", new BufferAttribute(new Float32Array(pos), 3));
      g.setAttribute("normal", new BufferAttribute(new Float32Array(nor), 3));
      g.setAttribute("color", new BufferAttribute(new Float32Array(col), 3));
      g.setIndex(idx);
      parts.push(g.applyMatrix4(this.root.matrixWorld));
    }
    // they took the rim of the shield, where the evening is behind them
    for (const [a, yaw] of [
      [0.86, 2.6],
      [0.93, -2.4],
      [2.16, 0.7],
    ] as const) {
      const p = onShield(a);
      parts.push(pigeon(yaw).translate(p.x, p.y, p.z).applyMatrix4(this.root.matrixWorld));
    }
    if (!parts.length) return;
    const g = arrange(
      mergeGeometries(
        parts.map((p) => {
          for (const k of Object.keys(p.attributes)) if (!["position", "normal", "color"].includes(k)) p.deleteAttribute(k);
          return p;
        }),
        false,
      )!,
    );
    g.applyMatrix4(inv);
    const o = new Mesh(g, solid({ rough: 0.85, specular: 0.6 }, "life"));
    o.name = "life";
    o.receiveShadow = true;
    o.castShadow = false;
    const l = this.place.level;
    if (l) o.userData.soft = softAt({ info: l.info.probes, data: l.probes.map.image.data as Uint32Array }, this.x, 0, this.z);
    this.root.add(o);
  }
  /** Patches that breathe under the surface where the lamps are: warm in the middle, green where the water takes over. */
  private lampsUnderWater() {
    // the lamp lies on the bottom: what arrives up here is a wide green cloud, softly folded by the ripples it comes through, with no disc in it and no bright threads: those belong to a swimming pool at noon
    const n = 256,
      c = document.createElement("canvas"),
      x = c.getContext("2d")!;
    c.width = c.height = n;
    const im = x.createImageData(n, n);
    for (let j = 0; j < n; j++)
      for (let i = 0; i < n; i++) {
        const u = (i - n / 2 + 0.5) / (n / 2),
          v = (j - n / 2 + 0.5) / (n / 2),
          a = u + 0.09 * Math.sin(v * 13 + 2 * Math.sin(u * 5)) + 0.04 * Math.sin(v * 31 + u * 9),
          b = v + 0.08 * Math.sin(u * 11 + 1.7 * Math.sin(v * 6 + 1)) + 0.035 * Math.sin(u * 27 - v * 8);
        const d = Math.hypot(a, b),
          edge = Math.max(0, 1 - Math.hypot(u, v)),
          net =
            (1 - Math.abs(Math.sin(a * 11 + 1.6 * Math.sin(b * 7)))) ** 3 +
            (1 - Math.abs(Math.sin(b * 12 + 1.8 * Math.sin(a * 6 + 2)))) ** 3,
          wave = 0.62 + 0.26 * Math.min(1.3, net),
          k = (Math.exp(-d * d * 5) * 0.42 * wave + Math.exp(-d * d * 26) * 0.3 * (0.55 + 0.3 * net)) * Math.min(1, edge * 4),
          core = Math.exp(-d * d * 16) * Math.min(1, 0.5 + net * 0.25),
          o = (j * n + i) * 4;
        im.data[o] = 104 + 122 * core;
        im.data[o + 1] = 142 + 50 * core;
        im.data[o + 2] = 108 + 14 * core;
        im.data[o + 3] = Math.min(255, k * 255);
      }
    x.putImageData(im, 0, 0);
    const map = new CanvasTexture(c);
    map.colorSpace = SRGBColorSpace;
    this.maps.push(map);
    const quads = [
        [2.6, 4.9, 1.9],
        [3.5, -1.5, 2.2],
        [-3.2, -1.7, 2.2],
        [-6.9, 2.7, 1.1],
        [-3.6, 3.0, 1.3],
      ].map(([X, Z, s], i) =>
        new PlaneGeometry(s * 2.3, s * 2.3)
          .rotateX(-Math.PI / 2)
          .rotateY(i * 1.9)
          .applyMatrix4(new Matrix4().makeTranslation(-X, 0.012, Z)),
      ),
      look: Look = { map, lit: 0, specular: 0, shine: 1, ripple: 0.3, opacity: 0.7 };
    const o = new Mesh(arrange(mergeGeometries(quads)!), clear(look, "glass_glow"));
    this.pools.push(look);
    this.look = (o.material as any).userData.look;
    o.name = "glow";
    o.receiveShadow = true;
    o.castShadow = false;
    o.renderOrder = 3;
    o.userData.unseen = true;
    this.root.add(o);
  }
  private look: Look | null = null;
  update() {
    const e = this.bulbs.elements,
      f = this.flood * 3.9,
      a = this.answer * 1.7,
      k = 0.34;
    [e[0], e[1], e[2]] = [this.sky.r * k * 0.78, this.sky.g * k * 0.95, this.sky.b * k * 1.25];
    [e[3], e[4], e[5]] = [WARM.r * f, WARM.g * f, WARM.b * f];
    [e[6], e[7], e[8]] = [PAPER.r * a, PAPER.g * a, PAPER.b * a];
    if (this.look) this.look.shine = 0.9 * this.flood;
  }
  /** From far away a sixth of the triangles does. */
  see(d: number) {
    /* a pore smaller than a pixel is not relief any more, it is a white dot that comes and goes on the edge of her nose */ const flat =
      lerp(1, 0.4, smooth(5, 18, d));
    for (const l of this.skin) l.bump = flat;
    const f = d > 34;
    for (const o of this.far) o.visible = f;
    for (const o of this.near) o.visible = !f;
  }
  private skin: Look[] = [];
  private gone = false;
  dispose() {
    this.gone = true;
    this.maps.forEach((t) => t.dispose());
  }
}
/** The point of the spear, and a point on the rim of the shield (radians, from her left), as in tools/blender/minerva/plan.py. */
export const TIP = new Vector3(5.75, 12.6, 0.15);
const onShield = (a: number) =>
  new Vector3(Math.cos(a), Math.sin(a), 0)
    .multiplyScalar(5.6)
    .applyMatrix4(new Matrix4().makeRotationY(-0.0873).multiply(new Matrix4().makeRotationX(-0.157)))
    .add(new Vector3(0.1, 0, -4.13));
/** Round, puffed up against the evening. */
function pigeon(yaw: number): BufferGeometry {
  const rows = 11,
    sides = 12,
    pos: number[] = [],
    col: number[] = [],
    idx: number[] = [];
  // along the body from tail to beak: height, half width, half thickness, colour
  const spine: [number, number, number, number, number[]][] = [
    [-0.2, 0.065, 0.018, 0.004, [0.05, 0.055, 0.065]],
    [-0.13, 0.078, 0.028, 0.01, [0.1, 0.11, 0.13]],
    [-0.08, 0.09, 0.045, 0.034, [0.22, 0.24, 0.27]],
    [-0.02, 0.098, 0.058, 0.055, [0.27, 0.29, 0.33]],
    [0.035, 0.112, 0.056, 0.058, [0.2, 0.22, 0.26]],
    [0.075, 0.14, 0.042, 0.044, [0.06, 0.1, 0.09]],
    [0.088, 0.172, 0.027, 0.03, [0.07, 0.075, 0.11]],
    [0.098, 0.196, 0.023, 0.024, [0.12, 0.13, 0.16]],
    [0.112, 0.204, 0.017, 0.016, [0.12, 0.13, 0.16]],
    [0.128, 0.199, 0.005, 0.005, [0.05, 0.045, 0.04]],
    [0.142, 0.193, 0.001, 0.001, [0.05, 0.045, 0.04]],
  ];
  spine.forEach(([z, y, w, t, c]) => {
    for (let i = 0; i < sides; i++) {
      const a = (i / sides) * Math.PI * 2;
      pos.push(Math.cos(a) * w, y + Math.sin(a) * t, z);
      const k = Math.sin(a) < -0.3 ? 0.8 : 1;
      col.push(c[0] * k, c[1] * k, c[2] * k);
    }
  });
  for (let r = 0; r < rows - 1; r++)
    for (let i = 0; i < sides; i++) {
      const a = r * sides + i,
        b = r * sides + ((i + 1) % sides);
      idx.push(a, b, a + sides, a + sides, b, b + sides);
    }
  const g = new BufferGeometry();
  g.setAttribute("position", new BufferAttribute(new Float32Array(pos), 3));
  g.setAttribute("color", new BufferAttribute(new Float32Array(col), 3));
  g.setIndex(idx);
  g.translate(0, -0.035, 0);
  g.rotateY(yaw);
  g.computeVertexNormals();
  return g;
}

const here = new WeakMap<Place, Goddess>();
export const goddessOf = (p: Place) => here.get(p);
/** Called while the place is being dressed, so that she is there from the first look. */
export async function raise(g: Game, place: Place) {
  const s = place.plan.props.find((p) => p.type === "minerva");
  if (!s) return;
  const it = new Goddess(place, s.x, s.z);
  here.set(place, it);
  place.level?.root.traverse((o) => {
    const m = o as Mesh;
    if (m.isMesh && (m.material as any).name === "water") m.position.y = WATER;
  });
  place.pond = { x: 0, y: WATER, z: 104, r: 62 };
  place.lamps = glowOf(it);
  // in front of her the headlight goes down, as anybody would do: at full strength it burns a hole in the rim. The same when it only grazes a corner of it:
  // one end of the wall was cream and the other in the dark. Five looks across the width of the beam, so that nothing changes at once
  const wall = (x: number, z: number, dx: number, dz: number) => {
    let a = 0,
      b = 40;
    for (const [p, d, lo, hi] of [
      [x, dx, it.x - 8.3, it.x + 8.3],
      [z, dz, it.z - 9.3, it.z + 24.3],
    ] as const) {
      if (Math.abs(d) < 1e-4) {
        if (p < lo || p > hi) return 40;
        continue;
      }
      const s = (lo - p) / d,
        e = (hi - p) / d;
      a = Math.max(a, Math.min(s, e));
      b = Math.min(b, Math.max(s, e));
    }
    return a < b ? a : 40;
  };
  place.watch.push((x, z) => {
    const l = g.air.beam,
      X = it.x - l.position.x,
      Z = it.z - 9 - l.position.z,
      d = Math.hypot(X, Z) || 1,
      on = ((l.target.position.x - l.position.x) * X + (l.target.position.z - l.position.z) * Z) / d;
    l.intensity *= 1 - 0.8 * smooth(0.8, 0.97, on) * smooth(78, 50, Math.hypot(x - it.x, z - it.z));
    const a = Math.atan2(l.target.position.x - l.position.x, l.target.position.z - l.position.z);
    let near = 0;
    for (const o of [-0.42, -0.21, 0, 0.21, 0.42])
      near += smooth(26, 5, wall(l.position.x, l.position.z, Math.sin(a + o), Math.cos(a + o))) / 5;
    l.intensity *= 1 - 0.72 * Math.min(1, near * 2);
  });
  await Promise.all([it.raise(g), sitDown(g, place)]).catch((e) => console.warn("minerva:", e));
}

/** What the square gives to whoever crosses it: more of the open sky on the shoulders than the walls would leave, and from
 *  the side of the basin the warm light of her lamps, which draws an edge on a dark back. */
const glowOf = (it: Goddess) => (x: number, _y: number, z: number, out: Color[]) => {
  const wide = Math.max(0, 1 - Math.hypot(x - it.x, z - it.z) / 75),
    k = 1 + 1.2 * Math.min(1, wide * 2);
  for (const o of [0, 6]) {
    const up = out[o + 2],
      q = o ? k : 1 + (k - 1) * 0.35;
    up.r *= q;
    up.g *= q;
    up.b *= q;
  }
  // as wide as the basin, so it comes from more than one side
  for (const s of [-1, 1]) {
    const X = it.x + s * 6 - x,
      Z = it.z - 3 - z,
      l = Math.hypot(X, Z) || 1,
      e = it.flood * 2.1 * smooth(46, 16, l);
    for (const o of [0, 6]) {
      const h = o ? 1 : 0.32,
        side = (i: number, w: number) => {
          if (w <= 0) return;
          const c = out[o + i];
          c.r += WARM.r * w * h;
          c.g += WARM.g * w * h;
          c.b += WARM.b * w * h;
        };
      side(0, (X / l) * e);
      side(1, (-X / l) * e);
      side(4, (Z / l) * e);
      side(5, (-Z / l) * e);
    }
  }
};
