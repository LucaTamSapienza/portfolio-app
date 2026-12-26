// Everything that sleeps along the kerb: cars, vans, three-wheelers, scooters on their stands. One model for each kind,
// painted many times, close ones in full detail. They reflect the street because they borrow the cube of whoever rides by.
import {
  BufferAttribute,
  BufferGeometry,
  Color,
  Euler,
  Group,
  Matrix4,
  Mesh,
  MeshStandardMaterial,
  Quaternion,
  Vector3,
  Vector4,
  type Material,
  type MeshStandardNodeMaterial,
  type Object3D,
} from "three/webgpu";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import type { GLTF } from "three/addons/loaders/GLTFLoader.js";
import { RESTING } from "../actors/bodies.ts";
import { softAt, type SoftLight } from "../actors/lit.ts";
import type { Assets } from "../core/assets.ts";
import { arrange, matter, weather, type Look, type Soft } from "../core/matter.ts";
import { smooth } from "../core/math.ts";
import { pack } from "../core/pack.ts";
import type { Place } from "./place.ts";
import { freshener, maxi, odds, paneAt, panes, rack, seams, shod, stance, strips, trinkets, wheels, type Parked } from "./odds.ts";
import { patina, streaks } from "./patina.ts";
import { plateOf, plates, type Plate } from "./plates.ts";
import { sheet } from "./sheet.ts";
import { slim } from "./thrift.ts";
import type { Foot } from "./stains.ts";

/** Colour over the neutral paint of the model, then how metallic and how rough compared with it. No white is white: ten years in the street leave it at
 *  a little more than a half, and a whiter one under a low sun burns together with its windows and its doors. */
type Paint = [number, number, number, number?, number?];
interface Kind {
  files: [string, string];
  /** A spot of the atlas that is smooth and pale: whoever wants to be glass or a lamp from afar borrows it. */ blank?: [number, number];
  /** The same on the model for close up. */ pale?: [number, number];
  /** Pale without being smooth, when the smooth spot has a colour. */ flat?: [number, number];
  /** Where the atlas of the far model keeps the headlamps: baked shut they come out white as paper, and an unlit lamp is grey glass, darker at the top. */ lamps?: [
    number,
    number,
    number,
    number,
  ];
  /** Half width, half length, distance between the axles. */ size: [number, number, number];
  close: number;
  far: number;
  paints: Record<string, Paint[]>;
  /** A car that somebody measured and drew bolt by bolt (tools/blender/vehicles/transplant.py): its joints, its seals and its rubber are in the model, and nothing has to be drawn on it. */ whole?: boolean;
}
const PANDA: Record<string, Paint[]> = {
  white: [[0.56, 0.56, 0.53]],
  red: [[0.4, 0.03, 0.026]],
  green: [[0.05, 0.155, 0.095]],
  blue: [[0.05, 0.1, 0.23]],
  wine: [[0.115, 0.018, 0.024]],
  sand: [[0.5, 0.43, 0.3]],
  any: [
    [0.58, 0.5, 0.35],
    [0.56, 0.56, 0.53],
  ],
  sale: [[0.306, 0.525, 0.7]],
};
/** On the sheet of swatches of the whole cars. */
const SMOOTH: [number, number] = [0.5 / 16, 0.125],
  DULL: [number, number] = [1.5 / 16, 0.125];
/** The roughest spot of that sheet: with the sun along the street anything smoother throws it at whoever looks from behind, and black plastic comes out cream. */
const RUBBER: [number, number] = [6.5 / 16, 0.125];
/** Two years of brake dust on every rim of a model that is on the road. The shape is shared: once is enough. */
export function dusty(g: BufferGeometry) {
  if (g.userData.dusty) return;
  g.userData.dusty = true;
  for (const u of [g.attributes.uv, g.attributes.uv1]) {
    for (let i = 0; i < u.count; i++) u.setXY(i, ...RUBBER);
    u.needsUpdate = true;
  }
}
const SMALL: Record<string, Paint[]> = {
  white: [
    [0.54, 0.535, 0.51],
    [0.56, 0.54, 0.47],
  ],
  grey: [
    [0.33, 0.34, 0.35, 0.6],
    [0.106, 0.112, 0.125, 0.6],
    [0.25, 0.27, 0.29, 0.6],
  ],
  blue: [
    [0.03, 0.05, 0.125],
    [0.115, 0.15, 0.19, 0.4],
  ],
  red: [[0.255, 0.026, 0.022]],
  wine: [[0.1, 0.018, 0.022]],
  green: [[0.034, 0.072, 0.056]],
  sand: [[0.4, 0.36, 0.285]],
  any: [
    [0.255, 0.026, 0.022],
    [0.034, 0.072, 0.056],
    [0.5, 0.485, 0.43],
    [0.03, 0.031, 0.035],
  ],
};
const KINDS: Record<string, Kind> = {
  panda: {
    files: ["panda", "panda_lod1"],
    blank: [0.9341, 0.729],
    pale: [0.1624, 0.6921],
    lamps: [0.834, 0.207, 0.93, 0.242],
    size: [0.76, 1.7, 2.16],
    close: 15,
    far: 260,
    paints: PANDA,
  },
  // the three that people really drove here in those years. A sheet of swatches for all of them: where the smooth pale one is, and the dull one
  five: {
    files: ["car_five", "car_five_lod1"],
    blank: SMOOTH,
    pale: SMOOTH,
    flat: DULL,
    size: [0.79, 1.8, 2.41],
    close: 15,
    far: 260,
    paints: SMALL,
    whole: true,
  },
  box: {
    files: ["car_box", "car_box_lod1"],
    blank: SMOOTH,
    pale: SMOOTH,
    flat: DULL,
    size: [0.78, 1.82, 2.36],
    close: 15,
    far: 260,
    paints: SMALL,
    whole: true,
  },
  round: {
    files: ["car_round", "car_round_lod1"],
    blank: SMOOTH,
    pale: SMOOTH,
    flat: DULL,
    size: [0.8, 1.85, 2.34],
    close: 15,
    far: 260,
    paints: SMALL,
    whole: true,
  },
  van: {
    files: ["van", "van_lod1"],
    blank: [0.9736, 0.8857],
    pale: [0.6177, 0.7974],
    size: [1.0, 2.6, 3.1],
    close: 15,
    far: 300,
    paints: { white: [[0.56, 0.56, 0.545]], any: [[0.34, 0.35, 0.36]] },
  },
  ape: {
    files: ["ape", "ape_lod1"],
    blank: [0.8784, 0.9185],
    pale: [0.1033, 0.5374],
    size: [0.64, 1.4, 1.8],
    close: 13,
    far: 200,
    paints: {
      any: [
        [0.094, 0.194, 0.137],
        [0.125, 0.25, 0.375],
        [0.54, 0.53, 0.49],
      ],
    },
  },
  // forty years old and still under a sheet every night
  cover: { files: ["car_box_lod1", "car_box_lod1"], size: [0.86, 1.95, 2.36], close: -1, far: 200, paints: { any: [[1, 1, 1]] } },
  // sheet steel of sixty years ago, and the big one of who crosses the city twice a day: with the one that is ridden, no two in a row are the same
  old: {
    files: ["scooter_old", "scooter_old_lod1"],
    size: [0.3, 0.88, 1.2],
    close: 11,
    far: 150,
    paints: {
      any: [
        [0.62, 0.57, 0.44],
        [0.3, 0.45, 0.36],
        [0.4, 0.035, 0.03],
        [0.2, 0.36, 0.44],
        [0.55, 0.55, 0.52],
        [0.09, 0.16, 0.12],
      ],
    },
  },
  maxi: {
    files: ["scooter_maxi", "scooter_maxi_lod1"],
    size: [0.34, 1.12, 1.51],
    close: 11,
    far: 150,
    paints: {
      any: [
        [0.075, 0.078, 0.084, 0.6],
        [0.5, 0.51, 0.52, 0.8],
        [0.54, 0.54, 0.525],
        [0.035, 0.06, 0.13, 0.5],
        [0.16, 0.022, 0.026, 0.4],
      ],
    },
  },
  // this one leaves the factory painted: these are changes to its grey
  scooters: {
    files: ["scooter_lod1", "scooter_lod2"],
    size: [0.3, 0.95, 1.33],
    close: 11,
    far: 150,
    paints: {
      any: [
        [1, 1, 1],
        [0.2, 0.2, 0.21],
        [4.6, 4.5, 4.2],
        [0.2, 0.2, 0.21],
        [2.7, 0.16, 0.14],
        [0.35, 0.6, 1.25],
      ],
    },
  },
};
/** Under lacquer there is no air: the paint itself mirrors almost nothing, only the coat above it does. Left with a shine of its own, a low sun smears over the whole side of a car and a red one turns cream. */
export function undercoat(
  l: Look,
  m: unknown,
  metal = 1,
  rough = 1,
  /** Something that carries crates and has never been waxed. */ work = false,
) {
  const { film, beads } = patina();
  l.coat = 1;
  l.coatRough = work ? 0.3 : 0.16;
  l.aged = work ? 0.5 : 0.38;
  l.metal = metal;
  l.rough = rough * 1.4;
  l.weave = film;
  l.normal = beads;
  l.bump = 0;
  l.gloss = work ? 1.3 : 1.7;
  l.peak = work ? 0.8 : 1.4;
  (m as { specularIntensity: number }).specularIntensity = 0.1;
}
/** How faded, how dirty, a number of its own, where its wheels are. Two cars in five have a roof that has seen too much sun. */
export const worn = (n: number, axle: number, dirt = 1) =>
  new Vector4(
    rnd(n + 0.31) < 0.42 ? 0.55 + 0.45 * rnd(n + 5.1) : 0.12 * rnd(n + 2.7),
    dirt * (0.62 + 0.6 * rnd(n + 8.3)),
    rnd(n + 3.9),
    axle / 2,
  );
/** Where the rubber meets the road: from the middle, front and rear axle, half as wide as the tyre is. */
export const TYRES: Record<string, [number, number, number, number]> = {
  panda: [0.64, 1.075, -1.1, 0.085],
  five: [0.658, 1.225, -1.225, 0.085],
  box: [0.681, 1.191, -1.191, 0.078],
  round: [0.728, 1.171, -1.171, 0.078],
  van: [0.74, 1.32, -1.36, 0.1],
};
/** Where the aerial stands (height, metres ahead of the middle) and where the third brake light is. */
const TOPS: Record<string, [[number, number], [number, number, number]]> = {
  panda: [
    [1.415, 0.14],
    [1.33, -1.35, 0.1],
  ],
  five: [
    [1.33, 0.12],
    [1.17, -1.42, 0.1],
  ],
  box: [
    [1.425, -0.95],
    [1.32, -1.47, 0.12],
  ],
  round: [
    [1.43, -1],
    [1.3, -1.34, 0.11],
  ],
};
/** Under the mirror inside. */
const MIRROR: Record<string, [number, number, number]> = {
  panda: [0, 1.25, 0.3],
  five: [0, 1.15, 0.27],
  box: [0, 1.22, 0.36],
  round: [0, 1.25, 0.31],
};
/** How big the wheel is and how much the front ones were left turned. */
const LEFT: Record<string, [number, number]> = {
  panda: [0.278, -0.3],
  five: [0.2714, 0.24],
  box: [0.272, -0.22],
  round: [0.283, 0.2],
  van: [0.305, 0.16],
};
/** Metres beyond which a phone draws a slimmer version, and what share of the triangles it has. */
const SLIM = [
    [11, 0.35],
    [28, 0.1],
  ] as const,
  /** The same on a computer: only where a car is as tall as a thumbnail. */ SLIM_FAR = [
    [16, 0.5],
    [42, 0.24],
    [75, 0.14],
  ] as const,
  /** Metres beyond which paint and the rest are one thing. */ FOLD = 20;
/** Whatever stands on two wheels, and how far each one leans: the old one is up on its stand. */
const TWO: Record<string, number> = { scooters: -RESTING, old: 0, maxi: -0.055 },
  THREE = ["old", "maxi", "scooters"];
const rnd = (n: number) => {
  const v = Math.sin(n * 127.1 + 11.7) * 43758.5453;
  return v - Math.floor(v);
};

/** Where a car of the plan really stands: a hand off the line, never quite parallel, and three in ten came from the other side. Whoever lights its lamps asks here. */
export function settled(p: { x: number; z: number; yaw: number; seed: number }) {
  const r = (i: number) => rnd(p.seed * 7.31 + i * 3.17);
  return {
    x: p.x + Math.cos(p.yaw) * (r(1) - 0.5) * 0.12,
    z: p.z - Math.sin(p.yaw) * (r(1) - 0.5) * 0.12,
    yaw: p.yaw + (r(2) - 0.5) * 0.045 + (r(3) < 0.3 ? Math.PI : 0),
  };
}

interface Piece {
  geo: BufferGeometry;
  src: Material;
}
/** The model that is also ridden keeps its leg up: parked, it needs another one, down to where the lean puts the ground. */
function leg(o: Object3D) {
  const at = [
      [0.113, 0.21, -0.02],
      [0.127, 0.17, 0.004],
      [0.139, 0.075, 0.04],
      [0.158, 0.03, 0.056],
      [0.162, 0.0205, 0.082],
    ],
    P: number[] = [],
    N: number[] = [],
    U: number[] = [],
    I: number[] = [];
  let atlas: Material | null = null;
  o.traverse((c) => {
    const m = (c as Mesh).material as Material;
    if (m?.name === "atlas") atlas ??= m;
  });
  if (!atlas) return;
  at.forEach(([x, y, z], j) => {
    const r = j > 2 ? 0.0125 : 0.0085;
    for (let i = 0; i < 6; i++) {
      const a = i * 1.0472,
        c = Math.cos(a),
        s = Math.sin(a);
      P.push(x + c * r, y + s * r * 0.35, z + s * r);
      N.push(c, 0.35 * s, s);
      U.push(0.0747, 0.1372);
      if (j) {
        const q = j * 6 + i,
          w = j * 6 + ((i + 1) % 6);
        I.push(q - 6, w - 6, q, w - 6, w, q);
      }
    }
  });
  const g = new BufferGeometry();
  g.setAttribute("position", new BufferAttribute(new Float32Array(P), 3));
  g.setAttribute("normal", new BufferAttribute(new Float32Array(N), 3));
  g.setAttribute("uv", new BufferAttribute(new Float32Array(U), 2));
  g.setIndex(I);
  o.add(new Mesh(g, atlas));
}
/** From across the road windows are dark mirrors and lamps are red plastic: painted on the body, they stop being two more things to draw. */
function borrow(p: Piece[], [u, v]: [number, number], lamps?: [number, number, number, number]): Piece[] {
  const atlas = p.find((q) => q.src.name === "atlas"),
    rest = p.filter((q) => /^(glass_|light_tail)/.test(q.src.name));
  if (!atlas || !rest.length) return p;
  const geo = mergeGeometries([
    atlas.geo,
    ...rest.map(({ geo, src }) => {
      const g = geo.clone(),
        c = src.name === "light_tail" ? [150, 5, 5] : null,
        C = g.attributes.color,
        P = g.attributes.position,
        U = g.attributes.uv,
        W = g.attributes.uv1;
      for (let i = 0; i < C.count; i++) {
        /* a pane is dark at its foot, where one looks into the car, and carries the sky at its top: one black for all of it is a sheet of slate */ const s =
          c ? 0 : smooth(0.95, 1.36, P.getY(i)) ** 1.5;
        C.setXYZW(i, c ? c[0] / 255 : 0.012 + 0.13 * s, c ? c[1] / 255 : 0.015 + 0.137 * s, c ? c[2] / 255 : 0.016 + 0.145 * s, 1);
        U.setXY(i, u, v);
        W.setXY(i, u, v);
      }
      return g;
    }),
  ])!;
  if (lamps) {
    const [a, b, c, d] = lamps,
      C = geo.attributes.color,
      U = geo.attributes.uv,
      P = geo.attributes.position;
    for (let i = 0; i < C.count; i++) {
      const x = U.getX(i),
        y = U.getY(i),
        k = (y - b) / (d - b);
      if (x > a && x < c && k > 0 && k < 1 && P.getZ(i) > 1.5) C.setXYZW(i, 0.09 + 0.2 * k, 0.1 + 0.2 * k, 0.11 + 0.2 * k, 1);
    }
  }
  geo.userData.arranged = true;
  geo.computeBoundingSphere();
  return [{ geo, src: atlas.src }, ...p.filter((q) => q !== atlas && !rest.includes(q))];
}
/** Close up glass is glass again: every pane and lens of a car in one thing, with its dust, its black edge and its colour on one sheet. */
const PANE = new MeshStandardMaterial({ name: "glass_mixed", transparent: true, roughness: 0.04 }),
  PANES: Record<string, [number, number, number]> = {
    glass_red: [107, 2, 2],
    glass_orange: [178, 51, 3],
    glass_side: [255, 255, 255],
    glass_smoke: [200, 200, 205],
    glass_clear: [255, 255, 255],
  };
function glaze(p: Piece[], pale?: [number, number]): Piece[] {
  const panes = p.filter((q) => PANES[q.src.name]),
    head = pale && p.find((q) => q.src.name === "light_head"),
    atlas = p.find((q) => q.src.name === "atlas"),
    out = p.filter((q) => !panes.includes(q) && !(head && (q === head || q === atlas))),
    mix = (list: BufferGeometry[]) => {
      const g = mergeGeometries(list)!;
      g.userData.arranged = true;
      g.computeBoundingSphere();
      return g;
    },
    dye = (g: BufferGeometry, [r, v, b]: [number, number, number], uv?: [number, number]) => {
      const c = g.clone(),
        C = c.attributes.color;
      for (let i = 0; i < C.count; i++) {
        C.setXYZW(i, r / 255, v / 255, b / 255, 1);
        if (uv) {
          c.attributes.uv.setXY(i, uv[0], uv[1]);
          c.attributes.uv1.setXY(i, uv[0], uv[1]);
        }
      }
      return c;
    };
  if (head && atlas) out.unshift({ geo: mix([atlas.geo, dye(head.geo, [255, 255, 250], pale)]), src: atlas.src });
  if (!panes.length) return out;
  const front = { low: 9, high: 0, wide: 0.1 };
  for (const q of panes)
    if (q.src.name === "glass_clear") {
      const a = q.geo.attributes.position;
      for (let i = 0; i < a.count; i++)
        if (a.getY(i) > 0.92) {
          front.low = Math.min(front.low, a.getY(i));
          front.high = Math.max(front.high, a.getY(i));
          front.wide = Math.max(front.wide, Math.abs(a.getX(i)));
        }
    }
  out.push({
    geo: mix(
      panes.map((q) => {
        const g = dye(q.geo, PANES[q.src.name]),
          a = g.attributes.position,
          U = g.attributes.uv,
          W = g.attributes.uv1;
        for (let i = 0; i < a.count; i++) {
          const x = a.getX(i),
            y = a.getY(i),
            z = a.getZ(i);
          U.setXY(i, ...paneAt(q.src.name, x, y, z, front));
          W.setXY(i, (x + z) * 1.52, y * 1.52);
        }
        return g;
      }),
    ),
    src: PANE,
  });
  return out;
}
/** Before anything is painted on it: tyres, wheels, and what a van carries on its head. */
function outfitted(k: string, p: Piece[], close: boolean, light?: boolean): Piece[] {
  const atlas = p.find((q) => q.src.name === "atlas"),
    kind = KINDS[k];
  if (atlas && k === "maxi") {
    const body = p.find((q) => q.src.name === "paint");
    if (body) maxi(body, atlas);
  }
  if (atlas && k === "cover") wheels(atlas.geo, TYRES.box, 0.272, 0, 0, KINDS.box.flat, 0.6);
  if (!atlas || !TYRES[k]) return p;
  wheels(atlas.geo, TYRES[k], LEFT[k][0], LEFT[k][1], 0, kind.whole ? RUBBER : kind.flat, close ? 1 : 0.42);
  if (!close && kind.blank)
    atlas.geo = stance(
      p.map((q) => q.geo),
      atlas.geo,
      TYRES[k],
      LEFT[k][0],
      light ? null : kind.blank,
    );
  // the same for the rubber and the trim around the windows of the whole ones: black, and with no light of its own when the sun comes along the street
  if (kind.whole) {
    const P = atlas.geo.attributes.position,
      c = atlas.geo.attributes.color,
      w = kind.size[0];
    for (let i = 0; i < P.count; i++)
      if (P.getY(i) > 0.86 && Math.abs(P.getX(i)) > w * 0.55 && Math.abs(P.getX(i)) < w * 1.04 && c.getX(i) < 0.08) {
        c.setXYZ(i, c.getX(i) * 0.6, c.getY(i) * 0.6, c.getZ(i) * 0.6);
        for (const u of [atlas.geo.attributes.uv, atlas.geo.attributes.uv1]) u.setXY(i, ...RUBBER);
      }
  }
  const spot = close ? kind.pale : kind.blank,
    body = p.find((q) => q.src.name === "paint");
  // rubber around the glass is black, also when the sun is on it. On the simple model whatever is above the doors and is not paint is rubber, a wiper or a mirror
  if (body && !close && k !== "van" && !kind.whole) {
    const y = atlas.geo.attributes.position,
      c = atlas.geo.attributes.color;
    for (let i = 0; i < y.count; i++) if (y.getY(i) > 0.9) c.setXYZ(i, c.getX(i) * 0.3, c.getY(i) * 0.3, c.getZ(i) * 0.31);
  }
  // close by, the lining of a car stays as it is, and what holds the glass from outside goes black: with a low sun on it grey rubber was the colour of the wall behind. Not the mirrors, which stand farther out
  if (body && close && !kind.whole) {
    const P = atlas.geo.attributes.position,
      c = atlas.geo.attributes.color,
      N = atlas.geo.attributes.normal,
      w = kind.size[0];
    for (let i = 0; i < P.count; i++) {
      const y = P.getY(i),
        x = Math.abs(P.getX(i));
      if (y > 0.84 && y < 1.5 && x > w * (1.02 - 0.42 * (y - 0.84)) - 0.12 && x < w * 1.06 && N.getX(i) * Math.sign(P.getX(i)) > 0.25)
        c.setXYZ(i, c.getX(i) * 0.22, c.getY(i) * 0.22, c.getZ(i) * 0.23);
    }
  }
  const lines =
    body && spot && !light && k !== "five"
      ? seams(
          body.geo,
          /* rubber does not shine: on the smooth spot a low sun made a row of pearls of it */ kind.whole ? RUBBER : spot,
          kind.whole ? (close ? 0.005 : 0.009) : close ? 0.006 : 0.0095,
          kind.whole ? (close ? 0.014 : 0.02) : close ? 0.013 : 0.018,
          k === "van" ? 1.12 : kind.whole ? 0.9 : 0.955,
        )
      : null;
  if (lines) {
    atlas.geo = mergeGeometries([
      atlas.geo,
      lines,
      ...(k !== "van" && !kind.whole ? [strips(body!.geo, spot!)] : []),
      ...(close && k !== "van" && !kind.whole ? [freshener(spot!, MIRROR[k])] : []),
    ])!;
    atlas.geo.userData.arranged = true;
    atlas.geo.computeBoundingSphere();
  }
  if (kind.whole && close && spot) {
    atlas.geo = mergeGeometries([atlas.geo, freshener(spot, MIRROR[k])])!;
    atlas.geo.userData.arranged = true;
    atlas.geo.computeBoundingSphere();
  }
  const more = !spot || light ? null : k === "van" ? rack(spot) : trinkets(spot, ...TOPS[k]);
  if (more) {
    atlas.geo = mergeGeometries([atlas.geo, more])!;
    atlas.geo.userData.arranged = true;
    atlas.geo.computeBoundingSphere();
  }
  return p;
}
/** A floodlight in the pavement lights a wall, not the belly of the car that stands on it: next to one, black bumpers and tyres were made of brass. Nothing comes from below that is stronger than most of the sky, and from no side more than twice and a half; by night much less, and what is cut loses half of its amber. */
function grounded(s: Soft, night: boolean): Soft {
  for (const o of [0, 6]) {
    const at = (i: number) => [s.at[Math.floor((o + i) / 3)].elements, (i % 3) * 3] as const,
      bright = (i: number) => {
        const [e, k] = at(i);
        return 0.2126 * e[k] + 0.7152 * e[k + 1] + 0.0722 * e[k + 2];
      },
      sky = bright(2);
    for (let i = 0; i < 6; i++)
      if (i !== 2) {
        const most = sky * (i === 3 ? (night ? 0.25 : 0.7) : night ? 1.4 : 2.5),
          l = bright(i),
          [e, k] = at(i);
        if (l > most) for (let c = 0; c < 3; c++) e[k + c] = (night ? (e[k + c] + l) / 2 : e[k + c]) * (most / l);
      }
  }
  return s;
}
/** One mesh per material, wheels and doors where the model has them. */
function flatten(gltf: GLTF, change?: (o: Object3D) => void): Piece[] {
  const root = gltf.scene.clone(true),
    by = new Map<Material, BufferGeometry[]>();
  change?.(root);
  root.updateMatrixWorld(true);
  root.traverse((o) => {
    const m = o as Mesh;
    if (m.isMesh)
      by.set(m.material as Material, [...(by.get(m.material as Material) ?? []), arrange(m.geometry).clone().applyMatrix4(m.matrixWorld)]);
  });
  return [...by].map(([src, list]) => {
    const geo = list.length > 1 ? mergeGeometries(list)! : list[0];
    geo.userData.arranged = true;
    geo.computeBoundingSphere();
    return { geo, src };
  });
}

interface Spot {
  m: Matrix4;
  paint: Paint;
  tint: Color;
  wear: Vector4;
  seed: number;
  soft?: Soft;
  x: number;
  z: number;
  /** Seen up to here, when it is less than the others. */ far?: number;
}
class Fleet {
  readonly root = new Group();
  private made = new Map<string, MeshStandardNodeMaterial>();
  private rough: Mesh[][];
  private fine: { at: number; parts: Mesh[]; pieces: Piece[] }[] = [];
  private was = "";
  /** Close when their detail arrived: they keep the simple version until nobody looks, or somebody would see them change. */ private late =
    new Set<number>();
  private x = 1e9;
  private z = 1e9;
  constructor(
    readonly kind: Kind,
    rough: Piece[],
    readonly spots: Spot[],
    private at: readonly (readonly [number, number])[],
  ) {
    this.rough = spots.map((s) => rough.map((p) => this.park(this.part(p, s), s)));
    this.root.add(...this.rough.flat());
    this.full = rough.map((p) => p.geo);
    this.names = rough.map((p) => p.src.name);
  }
  /** The versions for close up. They come later. */
  detail(fine: Piece[]) {
    const spots = this.spots;
    this.fine = Array.from({ length: Math.min(3, spots.length) }, () => ({
      at: -1,
      pieces: fine,
      parts: fine.map((p) => {
        const m = this.part(p, spots[0]);
        m.userData.unseen = true;
        m.visible = false;
        return m;
      }),
    }));
    this.root.add(...this.fine.flatMap((f) => f.parts));
    if (pack.riding)
      this.spots.forEach((s, i) => {
        if (Math.hypot(s.x - this.x, s.z - this.z) < this.kind.close + 1) this.late.add(i);
      });
    this.was = "";
  }
  /** On phones: from across the road, a third of the triangles; from further away, a tenth. */
  thin(slim: BufferGeometry[][]) {
    const old = [...this.folded.values()];
    this.slim = slim;
    this.folded.clear();
    this.thinned.clear();
    this.weigh();
    for (const g of old) g?.dispose();
  }
  dispose() {
    for (const g of [...this.full, ...(this.slim ?? []).flat(), ...this.folded.values()]) g?.dispose();
  }
  private slim: BufferGeometry[][] | null = null;
  full: BufferGeometry[] = [];
  names: string[] = [];
  private thinned = new Map<number, number>();
  private folded = new Map<string, BufferGeometry | null>();
  /** From far away nobody sees the lacquer: with its colour written on the points, the bodywork is drawn together with the rest of the car. */
  private fold(i: number, step: number): BufferGeometry | null {
    const key = `${i}|${step}`;
    let g = this.folded.get(key);
    if (g !== undefined) return g;
    g = null;
    const k = this.kind,
      spot = k.flat ?? k.blank,
      names = this.rough[i].map((m) => (m.material as Material).name),
      a = names.indexOf("atlas"),
      p = names.indexOf("paint");
    if (spot && a >= 0 && p >= 0) {
      const from = this.slim?.[step] ?? this.full,
        body = from[p].clone(),
        C = body.attributes.color,
        U = body.attributes.uv,
        W = body.attributes.uv1,
        t = this.spots[i].tint,
        N = body.attributes.normal,
        c = (v: number, j: number, sky: number) => Math.min(1, v * j * 1.12 + sky);
      for (let j = 0; j < C.count; j++) {
        /* the lacquer is gone, and with it the sky that lay on bonnet and roof: here it is again, as paint */ const sky =
          0.11 * Math.max(0, N.getY(j)) ** 2;
        C.setXYZW(j, c(t.r, C.getX(j), sky), c(t.g, C.getY(j), sky * 1.04), c(t.b, C.getZ(j), sky * 1.1), 1);
        U.setXY(j, spot[0], spot[1]);
        W.setXY(j, spot[0], spot[1]);
      }
      g = mergeGeometries([from[a], body])!;
      g.userData.arranged = true;
      g.computeBoundingSphere();
      body.dispose();
    }
    this.folded.set(key, g);
    return g;
  }
  private weigh() {
    this.spots.forEach((s, i) => {
      const d = Math.hypot(s.x - this.x, s.z - this.z),
        far = Math.max(this.at.filter(([at]) => d > at).length, this.fine.some((f) => f.at === i) ? 1 : 0);
      /* who has its detail on is only a shadow and a reflection here */ if (far === this.thinned.get(i)) return;
      this.thinned.set(i, far);
      const one = far && this.at[far - 1][0] > FOLD ? this.fold(i, far - 1) : null;
      this.rough[i].forEach((m, k) => {
        const n = (m.material as Material).name;
        m.geometry = one && n === "atlas" ? one : ((far && this.slim?.[far - 1]) || this.full)[k];
        m.visible = !(one && n === "paint");
      });
    });
  }
  private look(p: Piece, [, , , metal = 1, rough = 1]: Paint) {
    const paint = p.src.name === "paint",
      k = `${p.src.uuid}${paint ? `${metal},${rough}` : ""}`;
    let m = this.made.get(k);
    if (!m)
      this.made.set(
        k,
        (m = matter(p.src, (l, x) => {
          if (paint) undercoat(l, x, metal, rough, this.kind === KINDS.ape || this.kind === KINDS.van);
          else if (p.src.name === "atlas")
            l.specular = 0.5; /* from across the road the glass is painted on this one: with all its shine a low sun makes it as white as the door */
          // seats, a wheel and a shelf behind it: glass shows what is inside where one looks straight through, the street where one does not. Drops stand on it when it rains
          if (p.src === PANE) {
            l.map = panes();
            l.set = 0;
            l.normal = streaks();
            l.setN = 1;
            /* what lies on a windscreen is dust, not paint: with the sun on it, it was a sheet of torn paper on the dashboard */ l.lit = 0.15;
            l.specular = 0.8;
            Object.defineProperty(l, "bump", { get: () => 0.95 * weather.wet.value });
          } else if (/^glass_(side|smoke)/.test(p.src.name)) {
            l.opacity = /side/.test(p.src.name) ? 0.56 : 0.66;
            l.specular = 2.2;
            x.color.setRGB(0.01, 0.014, 0.014);
          }
        })),
      );
    return m;
  }
  private part({ geo, src }: Piece, s: Spot) {
    const m = new Mesh(geo, this.look({ geo, src }, s.paint));
    m.name = `parked_${src.name}`;
    m.matrixAutoUpdate = false;
    m.receiveShadow = true;
    m.castShadow = !(m.material as Material).transparent;
    return m;
  }
  private park(m: Mesh, s: Spot) {
    m.matrix.copy(s.m);
    m.matrixWorldNeedsUpdate = true;
    if ((m.material as Material).name === "paint") {
      m.userData.tint = s.tint;
      m.userData.wear = s.wear;
    }
    m.userData.soft = s.soft;
    return m;
  }
  /** Close ones get their detail back. Shadows, puddles and paint always see the simple one. */
  update(x: number, z: number, chosen?: Set<Spot>) {
    this.x = x;
    this.z = z;
    this.weigh();
    for (const i of this.late) if (Math.hypot(this.spots[i].x - x, this.spots[i].z - z) > this.kind.close + 2) this.late.delete(i);
    // drops are for whoever stands next to them: from eight metres wet glass is a soft mirror, and drawn drop by drop it is a television with no aerial
    const wet = weather.wet.value as number;
    for (const f of this.fine)
      if (f.at >= 0) {
        const s = this.spots[f.at],
          mist = wet * smooth(5, 8.5, Math.hypot(s.x - x, s.z - z));
        for (const m of f.parts) if ((m.material as Material).name === PANE.name) m.userData.mist = mist;
      }
    const d = this.spots.map((s, i) => [Math.hypot(s.x - x, s.z - z), i] as const).sort((a, b) => a[0] - b[0]),
      near = d
        .filter(([v, i]) => v < this.kind.close && (!chosen || chosen.has(this.spots[i])) && !this.late.has(i))
        .slice(0, this.fine.length)
        .map(([, i]) => i),
      /* which ones, not how many: a jump that loses one and finds another left its number plate hanging in the air */ away = d.reduce(
        (n, [v, i]) => n + (v > (this.spots[i].far ?? this.kind.far) ? 2 ** i : 0),
        0,
      ),
      key = `${near}|${away}`;
    if (key === this.was) return;
    this.was = key;
    for (const [v, i] of d)
      for (const m of this.rough[i])
        if (v < (this.spots[i].far ?? this.kind.far) && !near.includes(i)) m.layers.enable(0);
        else m.layers.disable(0);
    const idle = this.fine.filter((f) => !near.includes(f.at));
    for (const f of idle) {
      f.at = -1;
      f.parts.forEach((m) => (m.visible = false));
    }
    for (const i of near)
      if (!this.fine.some((f) => f.at === i)) {
        const f = idle.pop()!,
          s = this.spots[i];
        f.at = i;
        f.parts.forEach((m, k) => {
          m.material = this.look(f.pieces[k], s.paint);
          this.park(m, s);
          m.visible = true;
        });
      }
  }
}

export interface Kerbside {
  root: Group;
  kinds: Set<string>;
  /** What hides the ground from the sky. */ under: Foot[];
  update(x: number, z: number): void;
}
export async function kerbside(
  place: Place,
  assets: Assets,
  o: { /** Phones only see the simple version. */ light?: boolean } = {},
): Promise<Kerbside | null> {
  const plan = place.plan,
    ground = place.ground,
    l = place.level,
    light: SoftLight | null = l ? { info: l.info.probes, data: l.probes.map.image.data as Uint32Array } : null,
    fleets: Fleet[] = [];
  let gone = false;
  place.leave.push(() => {
    gone = true;
    fleets.forEach((f) => f.dispose());
  });
  const root = new Group(),
    under: Foot[] = [],
    done = new Set<string>(),
    signs: (Plate & { far: number })[] = [],
    cars: Parked[] = [];
  root.name = "kerbside";
  /** What a phone draws only at arm's length leaves neither its shade nor its plate behind when it is not there. */
  const rare = (far?: number) => !!o.light && (far ?? 99) < 12;
  // two shapes of small car. The one that is for sale is a third, and has a street to itself
  const small = plan.props.filter((p) => /^car_(hatch|panda|city)/.test(p.type)).length,
    kindOf = (t: string, seed: number) => {
      const k = t.startsWith("car_") ? t.split("_")[1] : t.split("_")[0];
      return k === "city"
        ? "round"
        : k === "panda" && !t.endsWith("sale")
          ? rnd(seed * 3.3) < 0.45
            ? "five"
            : "box"
          : k === "hatch"
            ? small < 4 || rnd(seed * 5.7) < 0.4
              ? "box"
              : rnd(seed * 5.7) < 0.72
                ? "round"
                : "five"
            : k;
    },
    groups = new Map<string, typeof plan.props>();
  for (const p of plan.props) {
    const k = kindOf(p.type, p.seed);
    /* `extra` under a metre: a phone does without it, and does not download it */ if (
      o.light &&
      typeof p.extra === "number" &&
      p.extra < 2
    )
      continue;
    if (KINDS[k]) for (const n of k === "scooters" ? THREE : [k]) groups.set(n, [...(groups.get(n) ?? []), p]);
  }
  await Promise.all(
    [...groups].map(async ([k, props]) => {
      const kind = KINDS[k],
        [rough, cloth] = await Promise.all([
          assets.model(`vehicles/${kind.files[1]}.glb`),
          k === "cover" ? assets.model("props/car_cover.glb") : null,
        ]);
      if (!rough) return;
      const here: Fleet[] = [],
        waiting: [Fleet, ((o: Object3D) => void) | undefined][] = [];
      done.add(k);
      for (const p of props) done.add(p.type);
      const spots: Spot[] = [],
        sale: Spot[] = [],
        /** Whoever left a helmet on the mirror comes back in a minute. */ back: Spot[] = [],
        q = new Quaternion(),
        ahead = new Vector3(0, 0, 1),
        turn = new Quaternion(),
        pos = new Vector3(),
        one = new Vector3(1, 1, 1);
      const put = (x: number, z: number, yaw: number, roll: number, paint: Paint, list = spots, far?: number) => {
        // each wheel on its own bit of road
        const [w, l, axle] = kind.size,
          s = Math.sin(yaw),
          c = Math.cos(yaw),
          h = (a: number, b: number) => ground.height(x + c * a + s * b, z - s * a + c * b),
          hf = (h(-w * 0.8, axle / 2) + h(w * 0.8, axle / 2)) / 2,
          hr = (h(-w * 0.8, -axle / 2) + h(w * 0.8, -axle / 2)) / 2,
          hl = (h(w * 0.8, axle / 2) + h(w * 0.8, -axle / 2)) / 2,
          hd = (h(-w * 0.8, axle / 2) + h(-w * 0.8, -axle / 2)) / 2,
          tilt = k in TWO ? 0 : Math.atan2(hl - hd, w * 1.6),
          pitch = -Math.atan2(hf - hr, axle),
          y = (hf + hr) / 2;
        q.setFromEuler(new Euler(pitch, yaw, tilt, "YXZ"));
        pos.set(x, y - 0.012, z);
        /* tyres give under the weight */ if (!rare(far))
          under.push({
            m: new Matrix4().compose(pos, q, one),
            w,
            l,
            tyres: k in TWO || k === "cover" ? undefined : TYRES[k],
            press:
              o.light || !(k in TWO)
                ? undefined
                : [
                    [0, axle / 2, 0.045, 0.1],
                    [0, -axle / 2, 0.045, 0.1],
                  ],
          });
        if (roll) q.multiply(turn.setFromAxisAngle(ahead, roll));
        // tired springs, a boot nobody empties: up to two centimetres lower behind, one on the side of whoever drives. No two cars in a row have the same line under the windows
        else if (!(k in TWO) && k !== "cover") {
          const sag = rnd(x * 5.3 + z * 0.7) ** 2 * 0.022,
            side = rnd(x * 2.1 + z * 6.1) ** 2 * 0.01;
          pos.y -= (sag + side) / 2;
          q.multiply(turn.setFromEuler(new Euler(-sag / axle, 0, side / w / 1.6, "YXZ")));
        }
        list.push({
          m: new Matrix4().compose(pos, q, one),
          paint,
          tint: new Color(paint[0], paint[1], paint[2]),
          wear: worn(x * 3.7 + z * 1.3, axle, k in TWO ? 0.4 : k === "ape" ? 1.7 : 1.15),
          seed: rnd(x * 1.9 + z * 2.3),
          soft: light ? grounded(softAt(light, x, y, z), !!place.level?.info.night) : undefined,
          x,
          z,
          far,
        });
      };
      for (const p of props) {
        const r = (i: number) => rnd(p.seed * 7.31 + i * 3.17),
          far = o.light && p.extra ? (p.extra === true ? 100 : p.extra) : undefined,
          tone = p.type.split("_").pop()!,
          list = kind.paints[tone] ?? kind.paints.any,
          s = Math.sin(p.yaw),
          c = Math.cos(p.yaw);
        if (k in TWO)
          for (const i of [-1, 0, 1]) {
            // each has its own idea of where the kerb is, a hand further out or in, and of what parallel means: up to fifteen degrees
            if ((tone === "one" ? i !== 0 : i === 0 && r(9) < 0.4) || THREE[(Math.floor(r(20) * 3) + i + 1) % 3] !== k) continue;
            const a = i * 0.8 + (r(i + 4) - 0.5) * 0.16,
              b = (r(i + 15) - 0.5) * 0.22,
              turn_ = (r(i + 7) < 0.5 ? -1 : 1) * (0.05 + 0.19 * r(i + 17));
            const yaw = p.yaw + 1.28 + turn_;
            put(
              p.x + s * a + Math.sin(yaw) * b,
              p.z + c * a + Math.cos(yaw) * b,
              yaw,
              TWO[k],
              list[Math.floor(r(i + 12) * list.length)],
              k === "old" && !back.length && r(23) < 0.75 ? back : spots,
              far,
            );
          }
        else if (tone === "sale") put(p.x, p.z, p.yaw, 0, list[0], sale);
        else {
          // two of the same model and of the same pale grey one behind the other are a car park in a game: the second to arrive has another colour. In the shade of a sunset white is a grey too
          const at = settled(p),
            i = Math.floor(r(5) * list.length),
            pale = (q: Paint) => Math.min(q[0], q[1], q[2]) > 0.2 && Math.max(q[0], q[1], q[2]) - Math.min(q[0], q[1], q[2]) < 0.08,
            twin = (q: Paint) =>
              spots.some((o) => Math.hypot(o.x - at.x, o.z - at.z) < 14 && (o.paint === q || (pale(o.paint) && pale(q)))),
            more = kind.paints.any ?? list;
          const paint = twin(list[i])
            ? ([...more, ...more].slice(Math.floor(r(6) * more.length)).find((q) => !twin(q)) ?? list[i])
            : list[i];
          put(at.x, at.z, at.yaw, 0, paint, spots, far);
        }
      }
      const park = (o: Object3D) => {
          o.getObjectByName("sign_for_sale")?.removeFromParent();
          if (k === "scooters") {
            o.getObjectByName("steer")?.rotateY(0.42);
            if (o.getObjectByName("wheel_front")) leg(o);
          }
        },
        add = (list: Spot[], change?: (o: Object3D) => void) => {
          if (!list.length) return;
          const made = outfitted(k, flatten(rough, change), false, o.light),
            by = (n: string) => made.find((q) => q.src.name === n)?.geo;
          for (const s of list) cars.push({ kind: k, m: s.m, seed: s.seed, glass: by("glass_side"), paint: by("paint") });
          const lo = cloth
              ? sheet(
                  made,
                  flatten(cloth, (c) => c.getObjectByName(o.light ? "sheet" : "sheet_far")?.removeFromParent()),
                  TYRES.box,
                  LEFT.box[0],
                  !!o.light,
                )
              : kind.blank
                ? borrow(made, kind.blank, kind.lamps)
                : made,
            f = new Fleet(kind, lo, list, o.light ? SLIM : SLIM_FAR);
          fleets.push(f);
          here.push(f);
          if (k !== "cover") waiting.push([f, change]);
          root.add(f.root);
        };
      if (k === "old") {
        add(spots, (o) => o.getObjectByName("helmet")?.removeFromParent());
        add(back);
      } else add(spots, park);
      add(sale);
      if (sale.length) place.spots.set("sale", sale[0].m);
      if (k !== "cover")
        for (const l of [spots, sale, back])
          for (const { m, far } of l) if (!rare(far)) signs.push({ kind: k, m, text: l === sale ? "sale" : "", far: far ?? kind.far });
      const lighter = async (table: readonly (readonly [number, number])[]) => {
        for (const f of here) {
          const g = await Promise.all(
            table.map(([, share]) =>
              slim(f.full, share).then((l) => {
                const i = f.names.indexOf("atlas");
                if (!o.light && share < 0.3 && TYRES[k] && kind.blank && i >= 0)
                  l[i] = shod(l[i], TYRES[k], LEFT[k][0], kind.whole ? RUBBER : kind.blank);
                return l;
              }),
            ),
          );
          if (gone) g.flat().forEach((x) => x.dispose());
          else f.thin(g);
        }
      };
      if (o.light)
        pack.later(async () => {
          if (!gone) await lighter(SLIM);
        });
      else
        pack.later(async () => {
          if (!gone) await lighter(SLIM_FAR);
        }, true);
      if (!o.light)
        pack.later(async () => {
          if (gone) return;
          const fine = await assets.model(`vehicles/${kind.files[0]}.glb`);
          if (fine && !gone) for (const [f, change] of waiting) f.detail(glaze(outfitted(k, flatten(fine, change), true), kind.pale));
        });
    }),
  );
  if (!fleets.length) return null;
  done.add("car").add("panda");
  const extra = o.light ? null : odds(cars.filter((c) => TYRES[c.kind]));
  if (extra) root.add(extra);
  // nearest first, so that whoever rides by reads them all before the first one comes back
  let n = 0,
    leaning = 0;
  const tags = plates(
    signs
      .sort((a, b) => place.route.project(a.m.elements[12], a.m.elements[14]).s - place.route.project(b.m.elements[12], b.m.elements[14]).s)
      .map((p) => ({ ...p, text: plateOf(p.kind, p.kind in TWO ? leaning++ : /^(van|ape)$/.test(p.kind) || p.text ? 0 : n++, !!p.text) })),
  );
  root.add(tags);
  // a plate comes and goes with its car: they are all one drawing, and those of cars too far to be drawn are folded away
  const index = tags.geometry.index!,
    all = Array.from(index.array),
    whose = tags.userData.whose as number[];
  let folded = whose.map(() => "0").join("");
  const fold = (x: number, z: number) => {
    const off = whose
      .map((i) => (Math.hypot(signs[i].m.elements[12] - x, signs[i].m.elements[14] - z) > signs[i].far ? "1" : "0"))
      .join("");
    if (off === folded) return;
    folded = off;
    all.forEach((v, i) => index.setX(i, off[Math.floor(i / 6)] === "1" ? 0 : v));
    index.needsUpdate = true;
  };
  let x0 = 1e9,
    z0 = 1e9,
    ax = 0,
    az = 0;
  return {
    root,
    kinds: done,
    under,
    update(x, z) {
      const went = Math.hypot(x - x0, z - z0);
      if (went < 1) return;
      ax = went < 9 ? (x - x0) / went : 0;
      az = went < 9 ? (z - z0) / went : 0;
      x0 = x;
      z0 = z;
      /* at most two cars at a time with every screw: the ones about to go by, not the ones that have */ const cars = fleets.filter(
          (f) => !f.kind.files[0].startsWith("scooter"),
        ),
        chosen = new Set(
          cars
            .flatMap((f) => f.spots)
            .map((s) => [Math.hypot(s.x - x - ax * 5, s.z - z - az * 5), s] as const)
            .sort((a, b) => a[0] - b[0])
            .slice(0, 2)
            .map(([, s]) => s),
        );
      fleets.forEach((f) => f.update(x, z, cars.includes(f) ? chosen : undefined));
      fold(x, z);
    },
  };
}
