// At the end of the street somebody painted a cat six storeys tall on the blind side of a palazzo. She sleeps, with an arm
// stretched out to where the road turns. Her eyelids are the roller shutters of two real windows: when the storm comes
// somebody is home, the shutters go up, the light goes on, and Lulù looks at whoever is riding under her.
// The painting comes from tools/mural/giant.py, the wall from tools/blender/street/gen/blind.py: same numbers in all three.
import {
  BufferAttribute,
  BufferGeometry,
  DataTexture,
  Group,
  LinearFilter,
  LinearMipmapLinearFilter,
  Mesh,
  Path,
  PlaneGeometry,
  RGBAFormat,
  RepeatWrapping,
  SRGBColorSpace,
  Shape,
  ShapeGeometry,
  Vector2,
  Vector4,
  type Material,
  type Texture,
} from "three/webgpu";
import { softAt } from "../actors/lit.ts";
import { smooth } from "../core/math.ts";
import { arrange, clear, solid, type Look, type Soft } from "../core/matter.ts";
import type { Game } from "../game.ts";
import type { Place } from "../world/place.ts";
import type { Paint } from "./mural.ts";

/** Metres from the lower left corner of the wall, as the rider sees it. */
const W = 19,
  H = 24,
  EYES = [
    [5.95, 14],
    [11.85, 14],
  ],
  WIDE = 2.7,
  HIGH = 1.8,
  STAIRS = [
    [1.75, 18.1, 0.55, 0.8],
    [1.6, 10.3, 0.55, 0.8],
    [17.55, 19.2, 0.6, 0.9],
    [15.4, 1.6, 0.9, 0.7],
  ];
/** How far behind the wall things are: the shutter, the glass, the pupil, the lit curtain. The deeper the pupil, the more it follows. */
const LID = 0.15,
  PANE = 0.23,
  SLIT = 0.72,
  IRIS = 0.95;

/** A sheet with holes, u to the right and v down as pictures count it, facing -z. */
function sheet(w: number, h: number, holes: number[][]) {
  const cut = (k: 0 | 1, end: number) =>
      [...new Set([0, end, ...holes.flatMap((q) => [q[k] - q[k + 2] / 2, q[k] + q[k + 2] / 2])])].sort((a, b) => a - b),
    X = cut(0, w),
    Y = cut(1, h),
    pos: number[] = [],
    nor: number[] = [],
    uvs: number[] = [],
    idx: number[] = [];
  for (const y of Y)
    for (const x of X) {
      pos.push(-x, y, 0);
      nor.push(0, 0, -1);
      uvs.push(x / w, y / h);
    }
  for (let j = 0; j + 1 < Y.length; j++)
    for (let i = 0; i + 1 < X.length; i++) {
      const x = (X[i] + X[i + 1]) / 2,
        y = (Y[j] + Y[j + 1]) / 2;
      if (holes.some((q) => Math.abs(x - q[0]) < q[2] / 2 && Math.abs(y - q[1]) < q[3] / 2)) continue;
      const a = j * X.length + i,
        b = a + X.length;
      idx.push(a, a + 1, b, b, a + 1, b + 1);
    }
  const g = new BufferGeometry();
  g.setAttribute("position", new BufferAttribute(new Float32Array(pos), 3));
  g.setAttribute("normal", new BufferAttribute(new Float32Array(nor), 3));
  g.setAttribute("uv", new BufferAttribute(new Float32Array(uvs), 2));
  g.setIndex(idx);
  return g;
}
/** A flat piece in front of the street, with the part of a picture that goes on it: [left, top, width, height], 0 to 1. */
function card(w: number, h: number, [u0, v0, uw, vh]: number[], m: Material, rows = 0) {
  const g = new PlaneGeometry(w, h),
    a = g.attributes.uv as BufferAttribute,
    two = new Float32Array(8);
  for (let i = 0; i < 4; i++) {
    const u = a.getX(i),
      v = a.getY(i);
    two[i * 2] = u * 4;
    two[i * 2 + 1] = (1 - v) * rows;
    a.setXY(i, u0 + u * uw, v0 + (1 - v) * vh);
  }
  g.setAttribute("uv1", new BufferAttribute(two, 2));
  g.rotateY(Math.PI);
  const o = new Mesh(arrange(g), m);
  o.receiveShadow = true;
  return o;
}
/** A cat's pupil: two arcs that meet in a point above and in one below. */
function lens(w: number, h: number, m: Material) {
  const side = Array.from({ length: 25 }, (_, i) => {
      const a = (i / 24 - 0.5) * Math.PI;
      return new Vector2((Math.max(0, Math.cos(a)) ** 1.35 * w) / 2, (Math.sin(a) * h) / 2);
    }),
    g = new ShapeGeometry(
      new Shape([
        ...side,
        ...side
          .slice(1, -1)
          .reverse()
          .map((p) => new Vector2(-p.x, p.y)),
      ]),
    );
  g.rotateY(Math.PI);
  return new Mesh(arrange(g), m);
}
/** The wall round an eye: the window is square, and the painter closed its corners with fur. The inner corner sits lower, as in every cat. Same plane, same paint and same picture as the wall. */
function brow([x, y]: number[], out: number) {
  const s = new Shape(
      [
        [-1, -1],
        [1, -1],
        [1, 1],
        [-1, 1],
      ].map(([i, j]) => new Vector2(x + (i * WIDE) / 2, y + (j * HIGH) / 2)),
    ),
    hole = new Path(),
    at = (u: number, v: number) => [x + out * u, y + v] as const;
  hole.moveTo(...at(-1.32, -0.42));
  hole.bezierCurveTo(...at(-0.75, 1.17), ...at(0.8, 1.07), ...at(1.32, 0.2));
  hole.bezierCurveTo(...at(0.75, -1.07), ...at(-0.7, -1.05), ...at(-1.32, -0.42));
  s.holes.push(hole);
  const g = new ShapeGeometry(s, 18),
    p = g.attributes.position as BufferAttribute,
    n = g.attributes.normal as BufferAttribute,
    uv = g.attributes.uv as BufferAttribute;
  for (let i = 0; i < p.count; i++) {
    uv.setXY(i, p.getX(i) / W, p.getY(i) / H);
    p.setX(i, -p.getX(i));
    n.setXYZ(i, 0, 0, -1);
  }
  return g;
}
/** One slat of a roller shutter: a round back and a dark joint. */
function slat() {
  const n = 32,
    px = new Uint8Array(n * 4 * 4);
  for (let y = 0; y < n; y++) {
    const t = (y + 0.5) / n,
      s = t > 0.88 ? 0.75 : (t / 0.88 - 0.5) * -0.62;
    for (let x = 0; x < 4; x++) px.set([128, 128 + s * 127, 255 * Math.sqrt(1 - s * s) * 0.5 + 127, 255], (y * 4 + x) * 4);
  }
  const t = new DataTexture(px, 4, n, RGBAFormat);
  t.wrapS = t.wrapT = RepeatWrapping;
  t.magFilter = LinearFilter;
  t.minFilter = LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 8;
  t.needsUpdate = true;
  return t;
}

export interface Giant {
  /** 0 asleep, 1 wide awake: call it at every frame with what is over the street: anything above 0 wakes her. */ update(
    dt: number,
    storm: number,
  ): void;
}
const cats = new WeakMap<Place, Giant>();
export const giantOf = (p: Place) => cats.get(p);

/** Puts her on the wall before the place is shown. `coat` is the paint of the long wall. */
export async function giantWall(g: Game, place: Place, coat: (look: Paint) => Material) {
  const strip = place.level?.info.walls?.giant?.[0],
    level = place.level;
  if (!strip || !level || !(await g.assets.has("mural/giant.ktx2"))) return;
  const get = (f: string, colour: boolean) =>
    g.assets.ktx2.loadAsync(`${g.assets.base}mural/${f}.ktx2`).then((t) => {
      if (colour) t.colorSpace = SRGBColorSpace;
      t.anisotropy = g.stage.tier.aniso;
      return t as Texture;
    });
  const [art, order, eye] = await Promise.all([get("giant", true), get("giant_order", false), get("giant_eye", true)]),
    root = new Group(),
    [x, , z] = strip.o,
    y = strip.ground;
  root.name = "giant";
  root.position.set(x, y, z);
  const paint = new Mesh(
    sheet(W, H, [...EYES.map((e) => [...e, WIDE, HIGH]), ...STAIRS]),
    coat({ art, under: art, order, way: new Vector2(-1, 0), wall: new Vector4(y, H, 1000, 1) }),
  );
  paint.name = "giant_paint";
  paint.position.z = -0.01;
  paint.receiveShadow = true;
  root.add(paint);
  EYES.forEach((e, i) => {
    const o = new Mesh(brow(e, i ? 1 : -1), paint.material);
    o.name = "giant_brow";
    o.position.z = -0.01;
    o.receiveShadow = true;
    root.add(o);
  });
  // up there the light of the wall is what the lids have too, without the ground that the probes see
  const soft: Soft = softAt({ info: level.info.probes, data: level.probes.map.image.data as Uint32Array }, x - W / 2, y, z - 1.5),
    ribs = slat();
  const dark = solid({ color: 0x020203, rough: 0.9, specular: 0 }, "pupil"),
    lids: Mesh[] = [],
    irises: Look[] = [],
    slits: Mesh[] = [],
    sparks: Look[] = [];
  EYES.forEach(([u, v], i) => {
    const lid = card(
        WIDE + 0.06,
        HIGH + 0.06,
        [(u - WIDE / 2) / W, 1 - (v + HIGH / 2) / H, WIDE / W, HIGH / H],
        solid({ map: art, normal: ribs, setN: 1, bump: 0.9, rough: 0.7 }, "lid"),
        34,
      ),
      iris = solid({ map: eye, lit: 0.02, specular: 0, shine: 0 }, "iris"),
      room = card(WIDE * 1.75, HIGH * 1.9, [0.004, 0.004, 0.492, 0.992], iris),
      slit = lens(0.74, HIGH * 1.12, dark),
      glass = card(WIDE, HIGH, [0.5, i / 2, 0.5, 0.5], clear({ map: eye, rough: 0.12, specular: 1 }, "glass"));
    [lid, room, slit, glass].forEach((o, k) => {
      o.position.set(-u, v, [LID, IRIS, SLIT, PANE][k]);
      o.userData.soft = soft;
      root.add(o);
    });
    lid.castShadow = false;
    lids.push(lid);
    irises.push(iris.userData.look);
    slits.push(slit);
    // and the light of the street in her eye, up and to the left in both, as whoever paints eyes puts it
    const wet = solid({ color: 0xf4fbff, lit: 0, specular: 0, shine: 0 }, "spark"),
      spark = lens(0.26, 0.34, wet);
    spark.position.set(-u + 0.3, v + 0.34, PANE + 0.05);
    spark.userData.soft = soft;
    root.add(spark);
    sparks.push(wet.userData.look);
  });
  place.root.add(root);
  place.leave.push(() => {
    [art, order, eye, ribs].forEach((t) => t.dispose());
  });

  let t = -1; // seconds since she heard something, -1 while she sleeps
  cats.set(place, {
    update(dt, storm) {
      if (t < 0) {
        if (storm > 0) t = 0;
        else return;
      }
      t += dt;
      EYES.forEach(([, v], i) => {
        // the left one first, a little; a rest; then both, the second a breath later, as anybody does who was sleeping well
        const s = t - i * 0.4,
          up = 0.24 * smooth(0, 0.6, s) + 0.76 * smooth(1.05, 2.3, s),
          on = smooth(0.15, 0.3, s) * (0.6 + 0.4 * smooth(0.42, 0.5, s)) * (s > 0.3 && s < 0.38 ? 0.25 : 1);
        lids[i].position.y = v + up * (HIGH + 0.12);
        lids[i].visible = up < 0.995;
        irises[i].shine = 0.78 * on;
        sparks[i].shine = 1.5 * on;
        slits[i].scale.x = 2 - 1.1 * smooth(0.9, 2.7, s) + 0.06 * Math.sin(t * 0.7); // the light makes the pupils close
      });
    },
  });
}
