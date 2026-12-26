// The whole place in grey boxes, straight from its plan. Everything is playable before a single material exists,
// and any piece still missing falls back to this.
import {
  BoxGeometry,
  BufferAttribute,
  BufferGeometry,
  Color,
  ConeGeometry,
  CylinderGeometry,
  DataTexture,
  Group,
  Matrix4,
  Mesh,
  ExtrudeGeometry,
  Path,
  Shape,
  NearestFilter,
  Object3D,
  RGBAFormat,
  ShapeUtils,
  SphereGeometry,
  Vector2,
} from "three/webgpu";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { arrange, solid } from "../core/matter.ts";
import type { Ground, Layout, P2, Surface } from "./layout.ts";

const grey = (color: number) => solid({ color, rough: 0.95 }, "grey");
const TINT: Record<Surface, number> = {
  grass: 0x6c7560,
  asphalt: 0x4d4f53,
  sampietrini: 0x5b5751,
  sidewalk: 0x8b877e,
  travertine: 0xa79f8f,
  dirt: 0x857860,
  water: 0x3a5566,
};

export function terrain(plan: Layout, ground: Ground, contact: any = null, step = 2) {
  // the ground gives way to the floor of the tunnels
  const h = (x: number, z: number) => {
    const y = ground.terrain(x, z);
    return ground.floors.some((f) => f.test(x, z)) ? y - 0.6 : y;
  };
  const [x0, z0, x1, z1] = plan.bounds,
    nx = Math.round((x1 - x0) / step),
    nz = Math.round((z1 - z0) / step);
  const pos = new Float32Array((nx + 1) * (nz + 1) * 3),
    uv = new Float32Array((nx + 1) * (nz + 1) * 2),
    idx: number[] = [];
  for (let j = 0; j <= nz; j++)
    for (let i = 0; i <= nx; i++) {
      const k = j * (nx + 1) + i,
        x = x0 + i * step,
        z = z0 + j * step;
      pos.set([x, h(x, z), z], k * 3);
      uv.set([i / nx, j / nz], k * 2);
      if (i < nx && j < nz) idx.push(k, k + nx + 1, k + 1, k + 1, k + nx + 1, k + nx + 2);
    }
  const g = new BufferGeometry();
  g.setAttribute("position", new BufferAttribute(pos, 3));
  g.setAttribute("uv", new BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  const tw = Math.round((x1 - x0) / 0.25),
    th = Math.round((z1 - z0) / 0.25),
    px = new Uint8Array(tw * th * 4),
    c = new Color();
  for (let j = 0; j < th; j++)
    for (let i = 0; i < tw; i++) {
      c.setHex(TINT[ground.surface(x0 + (i + 0.5) * 0.25, z0 + (j + 0.5) * 0.25)]).convertLinearToSRGB();
      px.set([c.r * 255, c.g * 255, c.b * 255, 255], (j * tw + i) * 4);
    }
  const t = new DataTexture(px, tw, th, RGBAFormat);
  t.colorSpace = "srgb";
  t.magFilter = NearestFilter;
  t.needsUpdate = true;
  const m = new Mesh(arrange(g), solid({ map: t, rough: 0.95 }));
  void contact;
  m.receiveShadow = true;
  m.name = "ground";
  return m;
}

function prism(poly: P2[], y0: number, y1: number) {
  const pos: number[] = [],
    n = poly.length,
    area = ShapeUtils.area(poly.map((p) => new Vector2(...p)));
  const P = area > 0 ? [...poly].reverse() : poly;
  for (let i = 0; i < n; i++) {
    const [a, b] = [P[i], P[(i + 1) % n]];
    pos.push(a[0], y0, a[1], b[0], y0, b[1], b[0], y1, b[1], a[0], y0, a[1], b[0], y1, b[1], a[0], y1, a[1]);
  }
  for (const [i, j, k] of ShapeUtils.triangulateShape(
    P.map((p) => new Vector2(...p)),
    [],
  ))
    for (const q of [i, k, j]) pos.push(P[q][0], y1, P[q][1]);
  const g = new BufferGeometry();
  g.setAttribute("position", new BufferAttribute(new Float32Array(pos), 3));
  g.computeVertexNormals();
  return g;
}
export function bar(a: P2, b: P2, y0: number, h: number, thick: number) {
  const dx = b[0] - a[0],
    dz = b[1] - a[1],
    l = Math.hypot(dx, dz) || 1,
    nx = (-dz / l) * thick * 0.5,
    nz = (dx / l) * thick * 0.5;
  return prism(
    [
      [a[0] + nx, a[1] + nz],
      [b[0] + nx, b[1] + nz],
      [b[0] - nx, b[1] - nz],
      [a[0] - nx, a[1] - nz],
    ],
    y0,
    y0 + h,
  );
}
const box = (w: number, h: number, d: number, x = 0, y = 0, z = 0) => {
  const g = new BoxGeometry(w, h, d).toNonIndexed();
  g.deleteAttribute("uv");
  g.translate(x, y + h / 2, z);
  return g;
};
const cyl = (r0: number, r1: number, h: number, y = 0, n = 10) => {
  const g = new CylinderGeometry(r1, r0, h, n).toNonIndexed();
  g.deleteAttribute("uv");
  g.translate(0, y + h / 2, 0);
  return g;
};
const ball = (r: number, sy: number, y: number) => {
  const g = new SphereGeometry(r, 14, 9).toNonIndexed();
  g.deleteAttribute("uv");
  g.scale(1, sy, 1);
  g.translate(0, y, 0);
  return g;
};

const PROP: Record<string, [BufferGeometry[], number]> = {
  pine: [[cyl(0.28, 0.2, 9), ball(4.2, 0.34, 10.2)], 0x55624a],
  cypress: [
    [
      (() => {
        const g = new ConeGeometry(1, 9, 10).toNonIndexed();
        g.deleteAttribute("uv");
        g.translate(0, 4.6, 0);
        return g;
      })(),
    ],
    0x4a5642,
  ],
  tree_plane: [[cyl(0.22, 0.16, 4), ball(2.8, 0.9, 6)], 0x66704f],
  lemon: [[cyl(0.08, 0.07, 1.2), ball(1.1, 1, 2)], 0x66704f],
  oleander: [[ball(1.2, 1.1, 1.2)], 0x6a7455],
  lamp: [[cyl(0.09, 0.06, 7.5), box(0.12, 0.1, 1.5, 0, 7.5, 0.6)], 0x777777],
  pole: [[cyl(0.15, 0.1, 8.5)], 0x7a6c5c],
  lamp_wall: [[box(0.3, 0.4, 0.3, 0, 4.6, 0)], 0x999999],
  lamp_low: [[cyl(0.07, 0.07, 3.6), box(0.4, 0.25, 0.4, 0, 3.6, 0)], 0x888888],
  lamp_roman: [[cyl(0.12, 0.08, 5), box(0.5, 0.6, 0.5, 0, 5, 0)], 0x666666],
  dumpster: [[box(1.2, 1.35, 1.0)], 0x5d6b60],
  nasone: [[cyl(0.17, 0.15, 1.1)], 0x666a66],
  bollard: [[cyl(0.1, 0.09, 0.8)], 0x8d8a80],
  traffic_light: [[cyl(0.06, 0.06, 3), box(0.3, 0.9, 0.25, 0, 2.6, 0)], 0x555555],
  van: [[box(1.9, 1.9, 4.9, 0, 0.35, 0)], 0x9a9a9a],
  ape: [[box(1.3, 1.5, 2.9, 0, 0.2, 0)], 0x8a9a8a],
  scooters: [[box(0.35, 1, 1.8, 0, 0.1, -0.9), box(0.35, 1, 1.8, 0, 0.1, 0.9)], 0x7a7a80],
  car: [[box(1.6, 0.75, 3.6, 0, 0.3, 0), box(1.4, 0.6, 2, 0, 1.0, -0.2)], 0x8f8f94],
  panda_sale: [[box(1.5, 0.75, 3.4, 0, 0.3, 0), box(1.4, 0.62, 2.1, 0, 1.0, -0.2)], 0x8fb4cf],
};
/** One mesh written out as many times as it is needed. */
const many = (g: BufferGeometry, colour: number, at: Matrix4[]) => {
  const m = new Mesh(arrange(mergeGeometries(at.map((x) => g.clone().applyMatrix4(x)))), grey(colour));
  m.castShadow = m.receiveShadow = true;
  return m;
};
export const kindOf = (type: string) => (type in PROP ? type : type.split("_")[0]);

export function greybox(plan: Layout, ground: Ground, skip: Set<string> = new Set(), contact: any = null) {
  const root = new Group();
  root.name = "greybox";
  if (!skip.has("ground")) root.add(terrain(plan, ground, contact));
  const solids: BufferGeometry[] = [],
    walls: BufferGeometry[] = [];
  if (!skip.has("buildings"))
    for (const b of plan.buildings) {
      if (skip.has(b.id)) continue;
      if (b.style === "viaduct") {
        solids.push(prism(b.poly, 7.5, 9.6));
        continue;
      }
      const storey = b.style === "umbertino" ? 3.9 : b.style === "rationalist" ? 4.4 : 3.1;
      solids.push(prism(b.poly, b.y - 1, b.y + b.floors * storey + 0.8));
    }
  if (!skip.has("walls"))
    for (const w of plan.walls)
      for (let i = 1; i < w.pts.length; i++) {
        const a = w.pts[i - 1],
          b = w.pts[i];
        walls.push(bar(a, b, Math.min(ground.height(...a), ground.height(...b)) - 0.4, w.h + 0.4, w.thick ?? 0.25));
      }
  for (const [list, color] of [
    [solids, 0xb9b2a6],
    [walls, 0x9d978c],
  ] as const)
    if (list.length) {
      const m = new Mesh(arrange(mergeGeometries(list as BufferGeometry[])), grey(color));
      m.castShadow = m.receiveShadow = true;
      root.add(m);
    }

  const kinds = new Map<string, Matrix4[]>(),
    o = new Object3D();
  if (!skip.has("props"))
    for (const p of plan.props) {
      const k = kindOf(p.type);
      if (!PROP[k] || skip.has(k)) continue;
      o.position.set(p.x, p.y, p.z);
      o.rotation.y = p.yaw;
      o.updateMatrix();
      let l = kinds.get(k);
      if (!l) kinds.set(k, (l = []));
      l.push(o.matrix.clone());
    }
  for (const [k, ms] of kinds) {
    const m = many(mergeGeometries(PROP[k][0]), PROP[k][1], ms);
    m.name = k;
    root.add(m);
  }

  // the mouths: a wall with an arch in it
  if (!skip.has("portals"))
    for (const p of Object.values(plan.portals)) {
      const g = new Group(),
        stone = grey(0xa89f90),
        W = 11,
        H = 8.4;
      g.position.set(p.x, p.y, p.z);
      g.rotation.y = p.yaw;
      g.name = "portal";
      const face = new Shape(
          [
            [-W, -1],
            [W, -1],
            [W, H],
            [-W, H],
          ].map(([x, y]) => new Vector2(x, y)),
        ),
        arch = new Path();
      arch.moveTo(-4.4, -1);
      arch.lineTo(-4.4, 2.6);
      for (let i = 1; i < 16; i++) {
        const a = Math.PI - (Math.PI * i) / 16;
        arch.lineTo(Math.cos(a) * 4.4, 2.6 + Math.sin(a) * 2.9);
      }
      arch.lineTo(4.4, 2.6);
      arch.lineTo(4.4, -1);
      face.holes.push(arch);
      const m = new Mesh(arrange(new ExtrudeGeometry(face, { depth: 1, bevelEnabled: false })), stone);
      m.castShadow = m.receiveShadow = true;
      g.add(m);
      root.add(g);
    }

  if (plan.colosseum && !skip.has("colosseum")) {
    const c = plan.colosseum,
      bays = c.arches,
      g = mergeGeometries(
        [0, 1, 2]
          .flatMap((f) => [box(2.4, 11.5, 3, -2.2, f * 11.5, 0), box(4.6, 3.2, 3, 0.9, f * 11.5 + 8.3, 0)])
          .concat([box(6.9, 12, 2.4, 0, 34.5, 0)]),
      );
    const low = mergeGeometries([0, 1].flatMap((f) => [box(2.4, 11.5, 3, -2.2, f * 11.5, 0), box(4.6, 3.2, 3, 0.9, f * 11.5 + 8.3, 0)]));
    const A: Matrix4[] = [],
      B: Matrix4[] = [];
    for (let i = 0; i < bays; i++) {
      const d = (i / bays) * 360,
        t = (d * Math.PI) / 180,
        tall = d >= c.outerFrom && d <= c.outerTo;
      o.position.set(c.a * Math.cos(t) * (tall ? 1 : 0.9), 0, c.b * Math.sin(t) * (tall ? 1 : 0.88));
      o.rotation.y = Math.atan2(Math.cos(t) / c.a, Math.sin(t) / c.b);
      o.updateMatrix();
      (tall ? A : B).push(o.matrix.clone());
    }
    for (const [geo, ms] of [
      [g, A],
      [low, B],
    ] as const)
      root.add(many(geo, 0xb8ab93, ms));
  }
  return root;
}
