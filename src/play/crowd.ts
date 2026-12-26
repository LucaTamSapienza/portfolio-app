// The evening traffic behind the Colosseum: headlights on the road beyond the trees, white towards you and red away, and the
// cars that carry them. The people at its foot are in folk.ts.
import {
  BoxGeometry,
  BufferAttribute,
  BufferGeometry,
  Color,
  Matrix4,
  Mesh,
  Vector3,
  type Group,
  type Material,
  type MeshStandardNodeMaterial,
  type Object3D,
} from "three/webgpu";
import { Folk, Person, type Look } from "../actors/folk.ts";
import { softAt } from "../actors/lit.ts";
import type { Game } from "../game.ts";
import { arrange, clear, outfit, solid } from "../core/matter.ts";
import { flares } from "../fx/flares.ts";
import { under } from "../fx/patches.ts";
import type { Place } from "../world/place.ts";
import { settled, undercoat, worn } from "../world/kerbside.ts";
import { stains } from "../world/stains.ts";

/** Dark where something touches the ground: x, y, z, half width, half depth. One mesh for all of them. */
export function shades(at: number[][]) {
  const g = new BufferGeometry(),
    p: number[] = [],
    uv: number[] = [],
    idx: number[] = [];
  at.forEach(([x, y, z, w, d], i) => {
    for (const [a, b] of [
      [-1, -1],
      [1, -1],
      [-1, 1],
      [1, 1],
    ]) {
      p.push(x + a * w, y, z + b * d);
      uv.push((a + 1) / 2, (b + 1) / 2);
    }
    idx.push(i * 4, i * 4 + 2, i * 4 + 1, i * 4 + 1, i * 4 + 2, i * 4 + 3);
  });
  g.setAttribute("position", new BufferAttribute(new Float32Array(p), 3));
  g.setAttribute(
    "normal",
    new BufferAttribute(
      new Float32Array(p.length).map((_, i) => (i % 3 === 1 ? 1 : 0)),
      3,
    ),
  );
  g.setAttribute("uv", new BufferAttribute(new Float32Array(uv), 2));
  g.setIndex(idx);
  g.computeBoundingSphere();
  const m = new Mesh(arrange(g), clear({ map: under(), rough: 1, specular: 0 }, "shade"));
  m.name = "shades";
  m.castShadow = false;
  m.renderOrder = 1;
  m.userData.unseen = true;
  return m;
}
/** The street behind the square (`corso` in the plan), where the evening traffic goes: two bends that go out of sight behind the monument. The first few are whole cars with somebody inside, one of them for hire; further on two lamps are enough. */
interface Corso {
  lines: [number, number][][];
  half: number;
  walk: number;
  houses: [number, number, number, number, number, number, number, number, number, string][];
  bus: [number, number, number][];
}
const corsoOf = (place: Place) => (place.plan.zones as unknown as { corso?: Corso }).corso,
  CARS = 16,
  /** The street lies a hand over the bare ground (gen/corso.py). */ RISE = 0.09;
interface Body {
  root: Group;
  wheels: Object3D[];
  driver: Person | null;
  lit: number;
  skins: Mesh[];
}
const BODIES: {
  file: string;
  paint: [number, number, number];
  metal: number;
  who: Look;
  hire?: boolean;
  seat: [number, number, number];
}[] = [
  {
    file: "car_box",
    paint: [0.62, 0.62, 0.6],
    metal: 0,
    hire: true,
    seat: [0.33, -0.01, 0.06],
    who: { cast: "jacket", tall: 0.92, wear: { hair: [0.2, 0.19, 0.18], top: [0.05, 0.05, 0.06] } },
  },
  {
    file: "car_five",
    paint: [0.05, 0.07, 0.11],
    metal: 1,
    seat: [0.33, -0.06, 0.06],
    who: { cast: "woman", tall: 0.97, wear: { top: [0.2, 0.05, 0.05] } },
  },
  {
    file: "van",
    paint: [0.45, 0.45, 0.43],
    metal: 0,
    seat: [0.33, 0.26, 0.36],
    who: { cast: "man", tall: 0.96, wear: { top: [0.07, 0.09, 0.05] } },
  },
  {
    file: "car_five",
    paint: [0.16, 0.02, 0.025],
    metal: 1,
    seat: [0.33, -0.06, 0.06],
    who: { cast: "youth", tall: 0.98, wear: { top: [0.1, 0.1, 0.1] } },
  },
  {
    file: "car_box",
    paint: [0.3, 0.31, 0.32],
    metal: 1,
    seat: [0.33, -0.01, 0.06],
    who: { cast: "man", tall: 0.95, wear: { top: [0.12, 0.13, 0.16] } },
  },
  {
    file: "car_five",
    paint: [0.5, 0.48, 0.42],
    metal: 0,
    seat: [0.33, -0.06, 0.06],
    who: { cast: "woman", tall: 0.95, wear: { top: [0.05, 0.09, 0.1] } },
  },
];
/** Half the track, front axle, rear axle, half the width of a tyre: the same cars that are parked in kerbside.ts. */
const TREAD: Record<string, [number, number, number, number]> = {
  car_five: [0.658, 1.225, -1.225, 0.085],
  car_box: [0.681, 1.191, -1.191, 0.078],
  van: [0.74, 1.32, -1.36, 0.1],
};
/** What is lit on the ground floor when the evening is long: a bar, a shop that will not close, a door left open; and a bus with nobody in a hurry on it, waiting at its stop. Two drawings for all of it: what gives light, and what stands in front of it. */
function open(place: Place, z: Corso): Mesh[] {
  const P: number[] = [],
    C: number[] = [],
    I: number[] = [],
    D: number[] = [],
    DC: number[] = [],
    DI: number[] = [],
    luck = (n: number) => {
      const v = Math.sin(n * 57.3 + 2.9) * 43758.5453;
      return v - Math.floor(v);
    };
  /** A pane or a board: middle of its foot, along, half as wide, how high, colour. */
  const board = (
    p: number[],
    c: number[],
    x: number[],
    o: Vector3,
    u: Vector3,
    w: number,
    h: number,
    rgb: readonly number[],
    up = new Vector3(0, 1, 0),
  ) => {
    const n = p.length / 3;
    for (const [a, b] of [
      [-w, 0],
      [w, 0],
      [-w, h],
      [w, h],
    ])
      p.push(o.x + u.x * a + up.x * b, o.y + up.y * b, o.z + u.z * a + up.z * b);
    for (let i = 0; i < 4; i++) c.push(rgb[0], rgb[1], rgb[2]);
    x.push(n, n + 1, n + 2, n + 2, n + 1, n + 3);
  };
  const box = (o: Vector3, u: Vector3, f: Vector3, w: number, h: number, d: number, rgb: readonly number[]) => {
    const at = (a: number, b: number) => o.clone().addScaledVector(u, a).addScaledVector(f, b),
      back = u.clone().negate(),
      b = f.clone().negate();
    board(D, DC, DI, at(0, d), u, w, h, rgb);
    board(D, DC, DI, at(0, -d), back, w, h, rgb);
    board(D, DC, DI, at(w, 0), b, d, h, rgb);
    board(D, DC, DI, at(-w, 0), f, d, h, rgb);
    board(D, DC, DI, at(0, -d).setY(o.y + h), u, w, d * 2, rgb, f);
  };
  const DARK = [0.03, 0.03, 0.032],
    KIND = [
      [1, 0.5, 0.17],
      [1, 0.62, 0.28],
      [0.8, 0.88, 0.9],
      [1, 0.42, 0.12],
      [1, 0.56, 0.22],
    ] as const;
  z.houses.forEach(([x, y_, ux, uz, nx, nz, wide, deep], h) => {
    const u = new Vector3(ux, 0, uz),
      out = new Vector3(-nx, 0, -nz),
      y = Math.min(place.ground.height(x, y_), place.ground.height(x + out.x * 8, y_ + out.z * 8)) + 0.16,
      face = new Vector3(x, y, y_).addScaledVector(out, deep / 2 + 0.12);
    for (let k = 0; k < wide / 3; k++) {
      const n = h * 13 + k,
        r = luck(n),
        o = face.clone().addScaledVector(u, -wide / 2 + 1.5 + k * 3);
      if (r > 0.86) continue; /* the painted window stays */
      // a rolling shutter, down since eight; or a lit front with what is in it, cut by a door frame and by whoever stands inside
      if (r > 0.42) {
        box(o.clone().setY(y - 0.3), u, out, 1.12, 2.95, 0.03, r > 0.7 ? [0.1, 0.1, 0.098] : [0.075, 0.085, 0.08]);
        continue;
      }
      const c = KIND[Math.floor(luck(n + 0.4) * KIND.length)],
        e = 0.5 + 0.7 * luck(n + 0.7);
      board(
        P,
        C,
        I,
        o.clone().setY(y + 0.12),
        u,
        1.12,
        1.95,
        c.map((v) => v * e * 0.75),
      );
      board(
        P,
        C,
        I,
        o.clone().setY(y + 2.07),
        u,
        1.12,
        0.5,
        c.map((v) => v * e * 1.15),
      );
      const near = o.clone().addScaledVector(out, 0.05);
      for (const a of [-1.12, luck(n + 1.1) - 0.5, 1.12]) box(near.clone().addScaledVector(u, a).setY(y), u, out, 0.045, 2.6, 0.03, DARK);
      box(near.clone().setY(y), u, out, 1.12, 0.38 + 0.5 * luck(n + 1.7), 0.02, [0.05, 0.035, 0.025]);
      for (let q = 0; q < 3; q++)
        box(
          near
            .clone()
            .addScaledVector(u, -0.85 + 0.7 * q + 0.2 * luck(n + q))
            .setY(y + 0.4),
          u,
          out,
          0.08 + 0.12 * luck(n + q * 3),
          0.4 + 0.9 * luck(n + q * 7),
          0.01,
          [0.06, 0.045, 0.03],
        );
      if (luck(n + 2.3) < 0.55) {
        const a = o
            .clone()
            .setY(y + 2.75)
            .addScaledVector(out, 0.02),
          down = out.clone().multiplyScalar(0.9).setY(-0.42);
        board(
          D,
          DC,
          DI,
          a,
          u,
          1.35,
          1.25,
          [
            [0.09, 0.03, 0.025],
            [0.03, 0.06, 0.045],
            [0.16, 0.14, 0.11],
          ][n % 3],
          down,
        );
      }
    }
  });
  z.bus.forEach(([x, z_, yaw], i) => {
    const f = new Vector3(Math.sin(yaw), 0, Math.cos(yaw)),
      u = new Vector3(f.z, 0, -f.x),
      y = place.ground.height(x, z_) + RISE,
      o = new Vector3(x, y, z_),
      RED = [0.2, 0.025, 0.02],
      GREY = [0.16, 0.16, 0.165],
      at = (a: number, b: number, c: number) =>
        o
          .clone()
          .addScaledVector(u, a)
          .addScaledVector(f, b)
          .setY(y + c);
    box(at(0, 0, 0.32), u, f, 1.24, 0.86, 5.95, RED);
    box(at(0, 0, 2.62), u, f, 1.24, 0.42, 5.95, GREY);
    box(at(0, -0.8, 3.04), u, f, 0.85, 0.2, 2.6, [0.1, 0.1, 0.1]);
    for (const b of [-3.3, 2.9]) for (const a of [-1.12, 1.12]) box(at(a, b, 0), u, f, 0.15, 0.94, 0.47, [0.015, 0.015, 0.016]);
    for (const s of [-1, 1]) {
      const w = u.clone().multiplyScalar(s),
        along_ = f.clone().multiplyScalar(-s);
      board(P, C, I, at(1.21 * s, 0, 1.18), along_, 5.85, 1.44, [0.5, 0.47, 0.36]);
      for (let k = -4; k <= 4; k++) box(at(1.235 * s, k * 1.45, 1.18), w, along_, 0.012, 1.44, k % 3 ? 0.045 : 0.1, DARK);
      /* who is on it */ for (let k = 0; k < 7; k++)
        if (luck(k * 3 + i * 7 + s) < 0.6) {
          const b = -4.9 + k * 1.45 + 0.5 * luck(k + s);
          box(at(1.22 * s, b, 1.18), w, along_, 0.006, 0.42, 0.23, [0.05, 0.05, 0.06]);
          box(at(1.222 * s, b, 1.6), w, along_, 0.006, 0.24, 0.1, [0.09, 0.06, 0.045]);
        }
    }
    board(P, C, I, at(0, 5.97, 1.05), u, 1.1, 1.4, [0.42, 0.46, 0.42]);
    board(P, C, I, at(0, 5.98, 2.66), u, 0.8, 0.26, [1, 0.42, 0.08]);
    board(P, C, I, at(0, -5.97, 1.5), u.clone().negate(), 0.95, 0.9, [0.34, 0.37, 0.34]);
    for (const a of [-0.95, 0.95]) {
      board(P, C, I, at(a, 5.98, 0.62), u, 0.14, 0.16, [6, 5.4, 4]);
      board(P, C, I, at(a, -5.98, 0.9), u.clone().negate(), 0.09, 0.3, [4, 0.12, 0.05]);
    }
    // the pole of the stop, and three who have stopped believing in the timetable
    const stop = at(2.9, 6.6, 0.13);
    box(stop, u, f, 0.035, 2.7, 0.035, GREY);
    box(stop.clone().setY(stop.y + 1.75), u, f, 0.04, 0.95, 0.24, [0.3, 0.28, 0.2]);
    for (let k = 0; k < 3; k++) {
      const q = stop
          .clone()
          .addScaledVector(f, -1.1 - k * 0.75 - 0.4 * luck(k + i))
          .addScaledVector(u, 0.3 * luck(k * 5 + i)),
        tall = 1.58 + 0.2 * luck(k * 7 + i),
        c = [
          [0.07, 0.08, 0.13],
          [0.2, 0.17, 0.12],
          [0.05, 0.05, 0.05],
        ][k];
      for (const a of [-0.09, 0.09]) box(q.clone().addScaledVector(u, a), u, f, 0.06, tall * 0.48, 0.07, [0.03, 0.035, 0.05]);
      box(q.clone().setY(q.y + tall * 0.46), u, f, 0.19, tall * 0.2, 0.1, c);
      box(q.clone().setY(q.y + tall * 0.64), u, f, 0.23, tall * 0.19, 0.11, c);
      box(q.clone().setY(q.y + tall * 0.85), u, f, 0.075, tall * 0.15, 0.09, [0.2, 0.13, 0.1]);
    }
  });
  const mesh = (p: number[], c: number[], i: number[], m: MeshStandardNodeMaterial, name: string) => {
    const g = new BufferGeometry();
    g.setAttribute("position", new BufferAttribute(new Float32Array(p), 3));
    g.setAttribute("color", new BufferAttribute(new Float32Array(c), 3));
    g.setIndex(i);
    g.computeVertexNormals();
    arrange(g);
    g.computeBoundingSphere();
    const q = new Mesh(g, m);
    q.name = name;
    q.castShadow = false;
    q.receiveShadow = false;
    return q;
  };
  return [
    mesh(P, C, I, solid({ shine: 0.11, lit: 0, specular: 0, rough: 1 }, "shop_light"), "corso_lit"),
    mesh(D, DC, DI, solid({ rough: 0.75, specular: 0.4 }, "corso"), "corso_dark"),
  ];
}
const bodies = new WeakMap<Place, (Body | null)[]>();
/** The cars themselves arrive after the ride has begun: until then, and on a phone, there are only their lamps. */
export async function gather(g: Game, place: Place) {
  await g.rider.later;
  const list = bodies.get(place);
  if (!list) return;
  const crew = await Folk.come(),
    small = g.stage.tier.lod === 1;
  for (const [i, b] of (small ? BODIES.slice(0, 2) : BODIES).entries()) {
    const m = await g.assets.model(`vehicles/${b.file}_lod1.glb`);
    if (!m || bodies.get(place) !== list) return;
    const root = m.scene.clone(true),
      out: Body = { root, wheels: [], driver: null, lit: 9, skins: [] },
      tint = new Color(...b.paint);
    outfit(
      root,
      (l, n, m) => {
        if (n === "paint") undercoat(l, m, b.metal);
      },
      new Map<Material, any>(),
    );
    root.traverse((o) => {
      const q = o as Mesh;
      if (/^wheel/.test(o.name)) out.wheels.push(o);
      if (!q.isMesh) return;
      out.skins.push(q);
      q.castShadow = false;
      q.receiveShadow = true;
      if ((q.material as Material).name === "paint") {
        q.userData.tint = tint;
        q.userData.wear = worn(b.seat[2] * 7 + b.paint[0], 2.4, 0.8);
      }
    });
    if (b.hire) {
      const s = new Mesh(
        arrange(new BoxGeometry(0.42, 0.11, 0.13)),
        solid({ color: 0xffffff, lit: 0.2, glow: new Vector3(1.5, 1.25, 0.8) }, "taxi"),
      );
      s.name = "taxi_sign";
      s.position.set(0, 1.45, 0.05);
      root.add(s);
    }
    root.add(stains([{ m: new Matrix4().makeTranslation(0, 0.004, 0), w: 0.82, l: 1.85, tyres: TREAD[b.file] }]));
    if (crew) {
      out.driver = new Person(crew, b.who, "drive", i * 0.3);
      out.driver.mesh.position.set(...b.seat);
      root.add(out.driver.mesh);
    }
    await g.stage.compile(root);
    root.visible = false;
    root.name = "passing";
    place.root.add(root);
    list[i] = out;
  }
}
/** Lamps, and whatever carries them. */
export function traffic(place: Place) {
  const z = corsoOf(place);
  if (!z) return () => {};
  // whoever goes out of sight behind the monument on one side comes out on the other, sooner than he should: nobody has ever counted
  const ways = z.lines.map((l) => {
      const at = l.map(([x, y]) => new Vector3(x, 0, y)),
        len = at.slice(1).map((p, i) => p.distanceTo(at[i]));
      return { at, len, all: len.reduce((a, b) => a + b, 0) };
    }),
    spot = () => Array.from({ length: CARS * 2 }, () => new Vector3(0, -999, 0)),
    cars: (Body | null)[] = Array(CARS).fill(null);
  bodies.set(place, cars);
  const white = spot(),
    red = spot(),
    a = new Vector3(),
    side = new Vector3(),
    dir = new Vector3(),
    l = place.level,
    soft = l ? { info: l.info.probes, data: l.probes.map.image.data as Uint32Array } : null;
  let t = 40;
  /* street lamps that nobody baked for what moves: enough to tell a car from a hole */ const lamplight = (
    x: number,
    y: number,
    zz: number,
    k = 1,
  ) => {
    const c = softAt(soft!, x, y, zz);
    for (const m of c.at) m.elements.forEach((v, q) => (m.elements[q] = Math.max(v, [0.13, 0.082, 0.042][q % 3] * k)));
    return c;
  };
  for (const m of open(place, z)) {
    if (soft) m.userData.soft = lamplight(z.bus[0][0], place.ground.height(z.bus[0][0], z.bus[0][1]), z.bus[0][1], 1.5);
    place.root.add(m);
  }
  // somebody has just turned the key: one of the cars asleep by the arches has its lamps on
  const asleep = place.plan.props.find((p) => p.type === "car_panda_white"),
    one = asleep && settled(asleep),
    front = one ? place.ground.height(one.x, one.z) + 0.62 : 0;
  if (one) for (const list of [white, red]) for (let q = 0; q < 2; q++) list.push(new Vector3(0, -999, 0));
  const meshes = [flares(white, new Color(1, 0.86, 0.66), 1.6, 0.0036), flares(red, new Color(1, 0.05, 0.015), 0.8, 0.0032)];
  meshes.forEach((m) => place.root.add(m));
  return (dt: number, eye: Vector3) => {
    t += dt;
    // a lamp shines ahead: whoever stands behind the car sees the red ones, and never a white disc on its boot
    if (one) {
      const s = Math.sin(one.yaw),
        c = Math.cos(one.yaw),
        ahead = (eye.x - one.x) * s + (eye.z - one.z) * c > 0;
      for (let q = 0; q < 2; q++) {
        const w = q ? 0.52 : -0.52;
        for (const [list, long, on] of [
          [white, 1.8, ahead],
          [red, -1.68, !ahead],
        ] as const)
          list[CARS * 2 + q].set(one.x + s * long + c * w, on ? front + (long < 0 ? 0.12 : 0) : -999, one.z + c * long - s * w);
      }
    }
    for (let i = 0; i < CARS; i++) {
      // each at its own pace, half of them on the other side of the road
      const { at: ROAD, len, all } = ways[i % ways.length],
        j = Math.floor(i / ways.length),
        back = j % 2 === 1,
        v = 8.5 + ((i * 0.618) % 1) * 3;
      let s = (t * v + (j * all * ways.length) / CARS + ((i * i * 13) % 17)) % all;
      if (back) s = all - s;
      const near = Math.min(s, all - s);
      let k = 0;
      while (k < len.length - 1 && s > len[k]) s -= len[k++];
      dir.subVectors(ROAD[k + 1], ROAD[k]).normalize();
      a.copy(ROAD[k]).addScaledVector(dir, s);
      side.set(dir.z, 0, -dir.x);
      a.addScaledVector(side, back ? 1.75 : -1.75);
      if (back) dir.negate();
      const front = dir.x * (eye.x - a.x) + dir.z * (eye.z - a.z) > 0,
        ground = place.ground.height(a.x, a.z) + RISE,
        y = near < 2 ? -999 : ground + 0.7,
        long = front ? 1.8 : -1.8;
      for (let q = 0; q < 2; q++) {
        const on = front ? white : red,
          off = front ? red : white,
          w = q ? 0.6 : -0.6;
        on[i * 2 + q].set(a.x + side.x * w + dir.x * long, y, a.z + side.z * w + dir.z * long);
        off[i * 2 + q].y = -999;
      }
      const b = cars[i];
      if (!b) continue;
      const d = Math.hypot(eye.x - a.x, eye.z - a.z);
      b.root.visible = d < 260 && near > 3;
      if (!b.root.visible) continue;
      b.root.position.set(a.x, ground, a.z);
      b.root.rotation.y = Math.atan2(dir.x, dir.z);
      for (const w of b.wheels) w.rotation.x += (v * dt) / 0.29;
      b.driver?.step(dt);
      if (b.driver) b.driver.mesh.visible = d < 70;
      if ((b.lit += dt) > 0.4 && soft) {
        b.lit = 0;
        const c = lamplight(a.x, ground, a.z);
        for (const m of b.skins) m.userData.soft = c;
        if (b.driver) b.driver.soft = c;
      }
    }
  };
}
