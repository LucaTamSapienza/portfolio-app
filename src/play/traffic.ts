// Somebody else is awake. A three-wheeler full of oranges at dawn, people driving home at sunset: they keep to their side,
// brake if you are in the way, and answer the horn.
import {
  BufferAttribute,
  BufferGeometry,
  Color,
  CylinderGeometry,
  Group,
  Matrix4,
  Mesh,
  PlaneGeometry,
  Quaternion,
  SphereGeometry,
  Vector3,
  type Material,
  type Object3D,
} from "three/webgpu";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { Folk, Person, type Look } from "../actors/folk.ts";
import { softAt } from "../actors/lit.ts";
import { arrange, clear, here, outfit, solid, type Soft } from "../core/matter.ts";
import { approach, clamp, damp, rng, smooth } from "../core/math.ts";
import type { Game, Play, PlayMaker } from "../game.ts";
import type { Oncoming } from "../actors/instinct.ts";
import { glare, pool, smear } from "../fx/patches.ts";
import { Vapour } from "../fx/vapour.ts";
import type { Passer as Voice } from "../sound/passer.ts";
import type { Route } from "../world/layout.ts";
import { otherLane } from "../world/oncoming.ts";
import { dusty, TYRES, undercoat, worn } from "../world/kerbside.ts";
import type { Place } from "../world/place.ts";
import { plateOn } from "../world/plates.ts";
import { stains } from "../world/stains.ts";
import { asMoving } from "../world/sun.ts";

interface Kind {
  file: string;
  voice: "ape" | "car";
  /** Half width, half length, between the axles, wheel. */ w: number;
  l: number;
  axle: number;
  r: number;
  /** Who sits in it: where from the middle of the van, and how he holds what he steers with. */ seat: [number, number, number];
  drives: "drive" | "drive_ape";
}
const KINDS = {
  ape: { file: "ape", voice: "ape", w: 0.64, l: 1.4, axle: 1.66, r: 0.22, seat: [0, -0.02, 0.36], drives: "drive_ape" }, // lower than the seat looks: with his head in the roof he was a pair of shoulders
  five: { file: "car_five", voice: "car", w: 0.79, l: 1.8, axle: 2.45, r: 0.271, seat: [0.33, -0.06, 0.06], drives: "drive" },
  box: { file: "car_box", voice: "car", w: 0.78, l: 1.82, axle: 2.38, r: 0.272, seat: [0.33, -0.01, 0.06], drives: "drive" },
} satisfies Record<string, Kind>;
interface Passing {
  kind: keyof typeof KINDS;
  paint: [number, number, number, number?, number?];
  /** Distance of the rider that calls him, and how far ahead he turns up. */ at: number;
  ahead: number;
  speed: number;
  who: Look;
  oranges?: boolean;
}
const DAY: Partial<Record<Place["name"], Passing[]>> = {
  borgata: [
    {
      kind: "ape",
      paint: [0.094, 0.194, 0.137],
      at: 13,
      ahead: 122,
      speed: 8.4,
      who: {
        cast: "elder",
        tall: 0.9,
        wear: { skin: [0.35, 0.2, 0.14], hair: [0.3, 0.29, 0.27], top: [0.16, 0.05, 0.03], second: [0.1, 0.1, 0.09] },
      },
      oranges: true,
    },
  ],
  martes: [
    {
      kind: "box",
      paint: [0.3, 0.31, 0.32, 1, 1],
      at: 6,
      ahead: 150,
      speed: 11.5,
      who: { cast: "suit", tall: 0.92, wear: { hair: [0.02, 0.018, 0.016], top: [0.05, 0.055, 0.07], second: [0.5, 0.48, 0.44] } },
    },
    {
      kind: "five",
      paint: [0.54, 0.52, 0.455],
      at: 128,
      ahead: 150,
      speed: 10.5,
      who: { cast: "woman", tall: 0.97, wear: { skin: [0.42, 0.265, 0.2], hair: [0.07, 0.034, 0.018], top: [0.24, 0.05, 0.05] } },
    },
  ],
};
const LIT = new Color(1, 0.8, 0.56),
  DUSTY = new Color(0.6, 0.565, 0.52);
/** Where the headlights of a model really are: the middle of each reflector. */
export function lampsOf(model: Object3D): Vector3[] {
  const lo = [new Vector3(9, 9, 9), new Vector3(9, 9, 9)],
    hi = [new Vector3(-9, -9, -9), new Vector3(-9, -9, -9)],
    v = new Vector3(),
    back = new Matrix4();
  model.updateMatrixWorld(true);
  back.copy(model.matrixWorld).invert();
  model.traverse((o) => {
    const m = o as Mesh;
    if (!m.isMesh || (m.material as Material).name !== "light_head") return;
    const p = m.geometry.attributes.position;
    for (let i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld).applyMatrix4(back);
      const k = v.x < 0 ? 1 : 0;
      lo[k].min(v);
      hi[k].max(v);
    }
  });
  const both = [0, 1].filter((k) => hi[k].x > -9).map((k) => lo[k].clone().add(hi[k]).multiplyScalar(0.5));
  return both.length === 2 && Math.abs(both[0].x - both[1].x) < 0.3 ? [both[0].add(both[1]).multiplyScalar(0.5)] : both;
}

/** A lump of a colour, or a stick. */
const lump = (rgb: readonly number[], x: number, y: number, z: number, a: number, b: number, c: number, tilt = 0) =>
  dyed(new SphereGeometry(1, 12, 8).scale(a, b, c).rotateX(tilt).translate(x, y, z), rgb);
const stick = (rgb: readonly number[], p: Vector3, q: Vector3, r0: number, r1: number) => {
  const d = q.clone().sub(p),
    l = d.length();
  return dyed(
    new CylinderGeometry(r1, r0, l, 8)
      .applyQuaternion(new Quaternion().setFromUnitVectors(new Vector3(0, 1, 0), d.divideScalar(l)))
      .translate((p.x + q.x) / 2, (p.y + q.y) / 2, (p.z + q.z) / 2),
    rgb,
  );
};
const dyed = (g: BufferGeometry, rgb: readonly number[]) =>
  g.setAttribute(
    "color",
    new BufferAttribute(
      new Float32Array(g.attributes.position.count * 3).map((_, i) => rgb[i % 3]),
      3,
    ),
  );
/** Behind a dirty windscreen, against the sun, a man is his outline: he brings the flat cap himself, these are two ears and two fists on a bar that stands higher than the dashboard. */
function outline(skin: readonly number[], sleeve: readonly number[]): [Mesh, Mesh] {
  const IRON = [0.03, 0.03, 0.032],
    m = solid({ rough: 0.9, specular: 0.3 }, "outline"),
    V = (x: number, y: number, z: number) => new Vector3(x, y, z),
    put = (l: BufferGeometry[], name: string) => {
      const o = new Mesh(arrange(mergeGeometries(l)!), m);
      o.name = name;
      o.receiveShadow = true;
      return o;
    };
  const head = put([...[-1, 1].map((s) => lump(skin, s * 0.077, 0.074, -0.01, 0.013, 0.032, 0.019, -0.2))], "ears");
  const bar = put(
    [
      stick(IRON, V(0, 0.95, 0.7), V(0, 1.02, 0.69), 0.02, 0.017),
      ...[-1, 1].flatMap((s) => [
        stick(IRON, V(0, 1.02, 0.69), V(s * 0.2, 1.05, 0.68), 0.013, 0.013),
        stick(IRON, V(s * 0.19, 1.05, 0.68), V(s * 0.35, 1.062, 0.655), 0.017, 0.018),
        lump(skin, s * 0.285, 1.066, 0.664, 0.043, 0.03, 0.034),
        lump(skin, s * 0.24, 1.068, 0.65, 0.014, 0.014, 0.03, 0.3),
        stick(sleeve, V(s * 0.37, 0.92, 0.42), V(s * 0.291, 1.055, 0.635), 0.048, 0.03),
      ]),
    ],
    "hands",
  );
  return [head, bar];
}

class Vehicle implements Oncoming {
  readonly root = new Group();
  x = 0;
  z = 0;
  vx = 0;
  vz = 0;
  r = 1.5;
  s = 0;
  v = 0;
  gone = false;
  private yaw = 0;
  private y = 0;
  private pull = 0.4;
  private wait = 0;
  private wheels: Object3D[] = [];
  private body: Object3D | null = null;
  private lamps: Mesh[] = [];
  private glow = new Vector3();
  private shade: Mesh;
  private skins: Mesh[] = [];
  private voice: Voice | null = null;
  private wide = 0.0125;
  private lightAge = 9;
  private flash = 0;
  private pitch = 0;
  private roll = 0;
  private was = 0;
  private rims: Mesh[] = [];
  private smoke: Vapour | null = null;
  private puff = 0;
  private breath = new Vector3();
  private t = 0;
  private horned = 0;
  private cap: Mesh | null = null;
  private eyes: Vector3[] = [];
  private to = new Vector3();
  readonly driver: Person | null;
  onBump: (() => void) | null = null;
  constructor(
    readonly g: Game,
    readonly place: Place,
    readonly lane: Route,
    readonly what: Passing,
    model: Object3D,
    start: number,
    crew: Folk | null,
  ) {
    const k: Kind = KINDS[what.kind],
      shape = model.clone(true);
    this.s = start;
    this.v = what.speed;
    this.r = k.w + 0.75;
    outfit(
      shape,
      (l, n, m) => {
        if (n === "paint") undercoat(l, m, what.paint[3], what.paint[4], what.kind === "ape");
        if (n === "light_head") l.glow = this.glow;
      },
      new Map<Material, any>(),
    );
    const wear = worn(what.at + 3.3, k.axle, what.kind === "ape" ? 1.7 : 0.9),
      tint = new Color(what.paint[0], what.paint[1], what.paint[2]);
    shape.traverse((o) => {
      const m = o as Mesh;
      if (/^wheel/.test(o.name)) {
        this.wheels.push(o);
        o.traverse((q) => {
          if ((q as Mesh).isMesh) {
            this.rims.push(q as Mesh);
            q.userData.tint = DUSTY;
            if (what.kind !== "ape") dusty((q as Mesh).geometry);
          } /* brake dust: a hub cap as white as the door is a car in a shop window */
        });
      }
      if (o.name === "body") this.body = o;
      if (m.isMesh) {
        this.skins.push(m);
        m.castShadow = false;
        if ((m.material as Material).name === "paint") {
          m.userData.tint = tint;
          m.userData.wear = wear;
        }
      }
    });
    plateOn(shape, this.body ?? shape, what.kind, what.kind === "ape" ? "IO|418" : what.kind === "five" ? "IQ 302 OU" : "OU 307 QI");
    this.root.add(shape);
    this.root.add(stains([{ m: new Matrix4().makeTranslation(0, 0.004, 0), w: k.w, l: k.l, tyres: TYRES[what.kind] }]));
    // lamps look at whoever is in front of them: a patch that always faces the eye
    this.wide = place.plan.sky.sunElevation > 3 ? 0.006 : 0.0125;
    const flare = clear(
      {
        map: glare(),
        lit: 0,
        specular: 0,
        glow: new Vector3(LIT.r, LIT.g, LIT.b).multiplyScalar(place.plan.sky.sunElevation > 3 ? 1.5 : 16),
      },
      "flare",
    );
    this.eyes = lampsOf(shape);
    for (const e of this.eyes) {
      const m = new Mesh(arrange(new PlaneGeometry(1, 1)), flare);
      m.position.copy(e);
      m.userData.unseen = true;
      this.lamps.push(m);
      this.root.add(m);
    }
    // and a little of what they throw reaches the road, even at sunset
    const beam = new PlaneGeometry(1, 1);
    beam.rotateX(Math.PI / 2);
    beam.translate(0, 0, 0.5);
    const reach = clear(
        {
          map: pool(),
          lit: 0,
          specular: 0,
          /* with the sun still up they are lit because the law says so, not because one needs them */ opacity:
            place.plan.sky.sunElevation > 3 ? 0.035 : 0.12,
          glow: new Vector3(LIT.r, LIT.g, LIT.b).multiplyScalar(1.3),
        },
        "flare",
      ),
      cast = new Mesh(arrange(beam), reach);
    cast.position.set(0, 0.03, k.l + 0.35);
    cast.scale.set(k.w * 3.6, 1, 11);
    cast.userData.unseen = true;
    cast.renderOrder = 1;
    this.root.add(cast);
    // a low sun throws the shadow of a van across the whole road: drawn once, by hand
    const g2 = new PlaneGeometry(1, 1, 1, 6);
    g2.rotateX(Math.PI / 2);
    g2.translate(0, 0, 0.5);
    this.shade = new Mesh(arrange(g2), clear({ map: smear(), lit: 0, specular: 0, drawn: 1 }, "stain"));
    this.shade.matrixAutoUpdate = false;
    this.shade.renderOrder = 1;
    this.shade.receiveShadow = true;
    this.shade.userData.unseen = true;
    this.shade.visible = place.plan.sky.sunElevation > 0;
    // nobody has invented the van that goes to the market by itself
    this.driver = crew ? new Person(crew, what.who, k.drives, start % 1) : null;
    if (this.driver) {
      const d = this.driver.mesh;
      d.position.set(k.seat[0], k.seat[1], k.seat[2]);
      d.userData.unseen = false;
      (this.body ?? this.root).add(d);
      if (what.kind === "ape" && g.stage.tier.lod !== 1) {
        const [cap, hands] = outline(what.who.wear?.skin ?? [0.35, 0.2, 0.14], what.who.wear?.top ?? [0.1, 0.1, 0.1]);
        cap.scale.setScalar(what.who.tall ?? 1);
        this.cap = cap;
        this.skins.push(cap, hands);
        (this.body ?? this.root).add(cap, hands);
      }
    }
    // two strokes, forty years: it announces itself, and leaves a blue thread behind
    if (what.kind === "ape") {
      this.smoke = new Vapour(g.stage.tier.lod === 1 ? 10 : 26);
      place.root.add(this.smoke.mesh);
    }
    this.move(0);
    this.voice = null;
  }
  /** Metres ahead of him and to his left, for a point on the ground. */
  private local(x: number, z: number) {
    const s = Math.sin(this.yaw),
      c = Math.cos(this.yaw),
      dx = x - this.x,
      dz = z - this.z;
    return { u: dx * c - dz * s, v: dx * s + dz * c };
  }
  update(dt: number) {
    const g = this.g,
      b = g.rider.bike,
      k: Kind = KINDS[this.what.kind],
      foot = g.rider.mode === "walk",
      px = foot ? g.rider.x : b.x,
      pz = foot ? g.rider.z : b.z,
      q = this.local(px, pz),
      blocked = Math.abs(q.u) < k.w + (foot ? 0.45 : 0.55) && q.v > 0 && q.v < k.l + 3 + this.v * this.v * 0.11;
    this.t += dt;
    const want = blocked ? 0 : this.what.speed * (1 - 0.35 * smooth(16, 6, Math.abs(this.lane.length - this.s))),
      was = this.v;
    this.v = approach(this.v, want, dt * (blocked ? 7.5 : 1.7));
    this.pull = damp(this.pull, this.v < want - 0.1 ? 1 : 0.35, 3, dt);
    this.pitch = damp(this.pitch, ((this.v - was) / Math.max(dt, 1e-3)) * -0.006, 6, dt);
    this.wait = blocked && this.v < 1 ? this.wait + dt : 0;
    this.horned -= dt;
    if (blocked && this.horned <= 0 && (this.v > 2 || this.wait > 1.6)) {
      this.horned = 4.5;
      this.answer(this.v > 2 ? 2 : 1);
    }
    this.s += this.v * dt;
    if (this.s > this.lane.length - k.l) {
      this.gone = true;
      return;
    }
    this.move(dt);
    this.push(q, k);
    for (const m of this.rims) m.userData.fast = 3.2 * smooth(2.5, 9, this.v);
    if (this.smoke) {
      const q = this.smoke,
        up = here.at[1].elements;
      q.light.set(up[3] + 0.02, up[4] + 0.022, up[5] + 0.03).multiplyScalar(0.55);
      this.puff -= dt * (0.4 + this.pull);
      if (this.puff < 0) {
        this.puff = 0.085;
        this.to.set(0.24, 0.27, -k.l - 0.02).applyMatrix4(this.root.matrixWorld);
        q.emit(
          this.to,
          this.breath.set(this.vx * 0.35 + (Math.random() - 0.5) * 0.3, 0.1, this.vz * 0.35 + (Math.random() - 0.5) * 0.3),
          0.09,
          0.75,
          1.5 + Math.random() * 0.7,
          0.12,
        );
      }
      q.update(dt, g.rig.camera);
    }
    this.voice ??= g.sound.passer(k.voice);
    this.voice?.at(this.x, this.y + 0.7, this.z, this.v, this.pull, g.rain, dt);
    const cam = g.rig.camera;
    this.flash = Math.max(0, this.flash - dt);
    const on = this.flash > 0 ? (Math.sin(this.flash * 26) > 0 ? 2.2 : 0.5) : 1;
    this.glow.set(30, 27, 21).multiplyScalar(on);
    const d = cam.position.distanceTo(this.root.position),
      front = smooth(
        0.04,
        0.6,
        (Math.sin(this.yaw) * (cam.position.x - this.x) + Math.cos(this.yaw) * (cam.position.z - this.z)) / Math.max(d, 1),
      );
    const inv = this.root.quaternion.clone().invert().multiply(cam.quaternion);
    this.lamps.forEach((m, i) => {
      m.visible = front > 0.01;
      m.quaternion.copy(inv);
      this.to.copy(cam.position);
      this.root.worldToLocal(this.to);
      m.position.copy(this.eyes[i]).add(this.to.sub(this.eyes[i]).setLength(Math.min(0.12, this.to.length() * 0.3)));
      /* in front of its own glass, along the line of sight and never aside */ m.scale.setScalar(
        (0.24 + d * this.wide) * (0.4 + 0.6 * front) * (0.7 + 0.3 * on),
      );
    });
    if (this.driver) {
      const p = this.driver;
      p.x = this.x;
      p.z = this.z;
      p.yaw = this.yaw;
      if (d < 20) p.glance(b.x, b.z, 0.75);
      else p.want = 0;
      p.detail(d, g.stage.tier.lod === 1 ? 4 : 14);
      p.step(dt);
      p.mesh.visible = d < 90;
      if (this.cap) {
        /* it goes where his head goes */ const h = p.joint(5, this.to),
          u = h.x - p.x,
          w = h.z - p.z,
          c = Math.cos(this.yaw),
          s = Math.sin(this.yaw),
          at = p.mesh.position;
        this.cap.position.set(at.x + c * u - s * w, at.y + h.y - p.y, at.z + s * u + c * w);
        this.cap.rotation.y = p.head;
      }
    }
    if ((this.lightAge += dt) > 0.12) {
      this.lightAge = 0;
      if (g.soft) {
        const soft: Soft = softAt(g.soft, this.x, this.y, this.z);
        for (const m of this.skins) m.userData.soft = soft;
        if (this.driver) {
          const s = softAt(g.soft, this.x, this.y, this.z);
          for (const q of s.at) q.multiplyScalar(0.7);
          this.driver.soft = s;
        } /* a roof takes its share of the sky */
      }
    }
  }
  private move(dt: number) {
    const k: Kind = KINDS[this.what.kind],
      G = this.place.ground,
      a = this.lane.at(this.s + k.axle / 2),
      c = this.lane.at(this.s - k.axle / 2),
      yaw = Math.atan2(a.x - c.x, a.z - c.z),
      ya = G.height(a.x, a.z),
      yc = G.height(c.x, c.z);
    this.x = (a.x + c.x) / 2;
    this.z = (a.z + c.z) / 2;
    this.y = (ya + yc) / 2;
    this.yaw = yaw;
    this.vx = Math.sin(yaw) * this.v;
    this.vz = Math.cos(yaw) * this.v;
    const o = this.root;
    o.position.set(this.x, this.y, this.z);
    o.rotation.set(-Math.atan2(ya - yc, k.axle), yaw, 0, "YXZ");
    for (const w of this.wheels) w.rotation.x += (this.v * dt) / k.r;
    if (this.body) {
      const n = this.v * 0.1;
      if (dt > 0) {
        const bend = Math.atan2(Math.sin(yaw - this.was), Math.cos(yaw - this.was)) / dt;
        this.roll = damp(this.roll, clamp(bend * this.v * 0.011, -0.05, 0.05), 3.5, dt);
      }
      this.was = yaw;
      this.body.rotation.x = this.pitch + Math.sin(this.t * 13.1) * 0.0022 * n;
      this.body.rotation.z = this.roll + Math.sin(this.t * 9.3 + 1) * 0.0032 * n;
      this.body.position.y = Math.sin(this.t * 17.7) * 0.0026 * n;
    }
    if (this.shade.visible) {
      // away from the sun, over whatever the road does
      const [sx, sz] = this.place.plan.sky.sunToward,
        l = Math.hypot(sx, sz),
        fx = -sx / l,
        fz = -sz / l,
        long = 9.5,
        wide = Math.abs(Math.cos(yaw) * fz - Math.sin(yaw) * -fx) * k.w * 2 + Math.abs(Math.sin(yaw) * fz + Math.cos(yaw) * -fx) * k.l * 2,
        y1 = G.height(this.x + fx * long, this.z + fz * long);
      this.shade.matrix.set(
        fz * wide,
        0,
        fx * long,
        this.x,
        0,
        1,
        y1 - this.y,
        this.y + 0.02,
        -fx * wide,
        0,
        fz * long,
        this.z,
        0,
        0,
        0,
        1,
      );
      this.shade.matrixWorldNeedsUpdate = true;
    }
  }
  get shadow() {
    return this.shade;
  }
  /** Two bodies cannot share a place: the lighter one goes aside. */
  private push(q: { u: number; v: number }, k: Kind) {
    const b = this.g.rider.bike;
    if (this.g.rider.mode !== "ride" || Math.abs(q.u) > k.w + 0.34 || Math.abs(q.v) > k.l + 0.5) return;
    const side = Math.sign(q.u) || 1,
      out = k.w + 0.35 - Math.abs(q.u),
      c = Math.cos(this.yaw),
      s = Math.sin(this.yaw);
    b.x += c * side * out;
    b.z -= s * side * out;
    b.vx += c * side * 1.4;
    b.vz -= s * side * 1.4;
    b.vx *= 0.9;
    b.vz *= 0.9;
    b.impact = Math.max(b.impact, 0.25);
    this.v = Math.min(this.v, 2);
  }
  /** Horn and lights. */
  answer(times = 1) {
    this.flash = 0.5;
    this.voice?.horn(times);
  }
  /** Out of sight. What it is made of goes back with the whole place, or the next one of its kind would find nothing on the graphics card. */
  leave() {
    this.voice?.rest();
    this.smoke?.dispose();
    this.root.visible = this.shade.visible = false;
  }
}

/** Oranges: some stay in the van, some decide to see the city. */
class Oranges {
  readonly heap: Mesh;
  readonly loose: { o: Group; v: Vector3; ball: Mesh; r: number; spin: Quaternion; still: number }[] = [];
  private skin = solid({ color: 0xe0660a, rough: 0.52, specular: 0.6 }, "orange");
  private r = rng(77);
  constructor(
    readonly g: Game,
    readonly place: Place,
  ) {
    const r = this.r,
      one = new SphereGeometry(1, 10, 7),
      list: BufferGeometry[] = [],
      m = new Matrix4(),
      q = new Quaternion(),
      e = new Vector3();
    // a heap that fills the back of the van: a layer, then what stays on a layer
    for (let k = 0; k < 74; k++) {
      const up = k < 40 ? 0 : k < 64 ? 1 : 2,
        R = 0.043 + r() * 0.008;
      e.set((r() - 0.5) * (0.98 - up * 0.3), 0.72 + up * 0.066 + r() * 0.012, -0.34 - r() * (0.98 - up * 0.2) - up * 0.1);
      const s = one.clone().applyMatrix4(m.compose(e, q, new Vector3(R, R * 0.94, R)));
      const n = s.getAttribute("position").count,
        c = 0.8 + r() * 0.2;
      /* never above one: colours travel as bytes, and a byte too full goes back to zero and makes a lime of an orange */ s.setAttribute(
        "color",
        new BufferAttribute(
          new Float32Array(n * 3).map((_, i) => (i % 3 === 1 ? c * 0.92 : c)),
          3,
        ),
      );
      list.push(s);
    }
    this.heap = new Mesh(arrange(mergeGeometries(list)!), this.skin);
    this.heap.name = "oranges";
    this.heap.receiveShadow = true;
    one.dispose();
    const ball = arrange(new SphereGeometry(1, 16, 11)),
      under = stains([{ m: new Matrix4(), w: 0.02, l: 0.02 }]);
    for (let k = 0; k < 11; k++) {
      const o = new Group(),
        b = new Mesh(ball, this.skin),
        R = 0.043 + r() * 0.008;
      b.scale.set(R, R * 0.95, R);
      b.castShadow = b.receiveShadow = true;
      o.add(b);
      const s = under.clone();
      s.scale.setScalar(0.13);
      s.name = "under";
      o.add(s);
      o.visible = false;
      asMoving(b);
      this.loose.push({ o, v: new Vector3(), ball: b, r: R, spin: new Quaternion(), still: 0 });
    }
  }
  /** A pothole. */
  spill(x: number, y: number, z: number, vx: number, vz: number, yaw: number) {
    const r = this.r,
      s = Math.sin(yaw),
      c = Math.cos(yaw);
    for (const f of this.loose) {
      const u = (r() - 0.5) * 0.9,
        w = -0.5 - r() * 0.8;
      f.o.position.set(x + c * u + s * w, y + 0.86, z - s * u + c * w);
      const side = (r() - 0.7) * 3.4;
      f.v.set(vx * (0.55 + r() * 0.3) + c * side, 1.7 + r() * 1.5, vz * (0.55 + r() * 0.3) - s * side);
      f.o.visible = true;
      f.still = 0;
    }
  }
  private tmp = new Vector3();
  private turn = new Quaternion();
  update(dt: number) {
    const G = this.place.ground,
      W = this.place.walls,
      b = this.g.rider.bike;
    for (const f of this.loose) {
      if (!f.o.visible || f.still > 1) continue;
      const p = f.o.position,
        v = f.v,
        n = Math.max(1, Math.ceil(dt * 90)),
        h = dt / n;
      for (let k = 0; k < n; k++) {
        v.y -= 9.81 * h;
        p.addScaledVector(v, h);
        const y = G.height(p.x, p.z) + f.r;
        if (p.y < y) {
          p.y = y;
          if (v.y < -0.6) {
            v.y *= -0.42;
            v.x *= 0.86;
            v.z *= 0.86;
            if (Math.abs(v.y) > 0.8) this.g.sound.hit("ball", 0.16);
          } else v.y = 0;
          const e = 0.5,
            gx = (G.height(p.x + e, p.z) - G.height(p.x - e, p.z)) / (2 * e),
            gz = (G.height(p.x, p.z + e) - G.height(p.x, p.z - e)) / (2 * e),
            l = Math.hypot(v.x, v.z),
            drag = Math.min(l, 0.13 * h * (1 + l * 0.35));
          v.x += (-9.81 * 0.7 * gx - (l ? v.x / l : 0) * (drag / h)) * h;
          v.z += (-9.81 * 0.7 * gz - (l ? v.z / l : 0) * (drag / h)) * h;
        }
        const w = W.hit(p.x, p.z, f.r + 0.02);
        if (w) {
          p.x += w.nx * w.depth;
          p.z += w.nz * w.depth;
          const d = v.x * w.nx + v.z * w.nz;
          if (d < 0) {
            v.x -= 1.4 * d * w.nx;
            v.z -= 1.4 * d * w.nz;
          }
        }
        // a wheel sends them flying
        const dx = p.x - b.x,
          dz = p.z - b.z,
          s = Math.sin(b.yaw),
          c = Math.cos(b.yaw),
          u = dx * c - dz * s,
          a = dx * s + dz * c;
        if (this.g.rider.mode === "ride" && Math.abs(u) < 0.13 && Math.abs(a) < 0.95 && p.y - y < 0.2 && Math.abs(b.speed) > 0.5) {
          const side = Math.sign(u) || 1;
          v.x = b.vx * 0.9 + c * side * 1.6;
          v.z = b.vz * 0.9 - s * side * 1.6;
          v.y = 1 + Math.abs(b.speed) * 0.12;
          p.x += c * side * 0.06;
          p.z -= s * side * 0.06;
        }
      }
      const l = Math.hypot(v.x, v.z);
      f.still = l < 0.03 && Math.abs(v.y) < 0.05 ? f.still + dt : 0;
      if (l > 1e-3) {
        this.turn.setFromAxisAngle(this.tmp.set(v.z / l, 0, -v.x / l), (l * dt) / f.r);
        f.ball.quaternion.premultiply(this.turn);
      }
      const u = f.o.children[1],
        high = p.y - f.r - G.height(p.x, p.z);
      u.position.y = -f.r - high + 0.004;
      u.visible = high < 0.25;
    }
  }
  /** The closest one that still rolls: a cat cannot look anywhere else. */
  rolling(x: number, z: number) {
    let best: Vector3 | null = null,
      d = 14;
    for (const f of this.loose) {
      if (!f.o.visible || f.v.length() < 0.25) continue;
      const q = Math.hypot(f.o.position.x - x, f.o.position.z - z);
      if (q < d) {
        d = q;
        best = f.o.position;
      }
    }
    return best;
  }
}

export const traffic: PlayMaker = (g: Game, place: Place): Play => {
  const list = (DAY[place.name] ?? []).map((w) => ({ w, done: false })),
    lane = otherLane(place),
    on: Vehicle[] = [],
    models = new Map<string, Object3D>();
  let crew: Folk | null = null,
    fruit: Oranges | null = null,
    spilled = false,
    off = false;
  if (!lane || !list.length) return { spots: [] };
  // drawn once out of sight, so that nobody waits for a shader when he turns up
  void g.rider.later.then(async () => {
    crew = await Folk.come();
    for (const { w } of list) {
      if (off || models.has(w.kind)) continue;
      const m = await g.assets.model(`vehicles/${KINDS[w.kind].file}.glb`);
      if (m) models.set(w.kind, m.scene);
    }
    if (!off && list.some((l) => l.w.oranges)) {
      fruit = new Oranges(g, place);
      const p = new Group();
      p.add(fruit.heap, ...fruit.loose.map((f) => f.o));
      fruit.loose.forEach((f) => (f.o.visible = true));
      await g.stage.compile(p);
      fruit.loose.forEach((f) => {
        f.o.visible = false;
        place.root.add(f.o);
      });
    }
  });
  const horn = g.input.on("horn", () => {
    for (const v of on) {
      const d = Math.hypot(v.x - g.rider.bike.x, v.z - g.rider.bike.z);
      if (d < 70) void g.clock.wait(0.35).then(() => v.gone || v.answer(d < 25 ? 2 : 1));
    }
  });
  return {
    spots: [],
    compass: () => {
      const s = g.rider.subject(),
        o = fruit?.rolling(s.x, s.z);
      if (o) return o;
      for (const v of on) {
        const d = Math.hypot(v.x - s.x, v.z - s.z);
        if (d < 24) return { x: v.x, y: v.root.position.y + 0.9, z: v.z };
      }
      return null;
    },
    update(dt) {
      const s = g.ride.s - place.open[0];
      for (const l of list)
        if (!l.done && !g.scene && s > l.w.at && s < l.w.at + 62 && models.has(l.w.kind) && (!l.w.oranges || fruit)) {
          l.done = true;
          const c = lane.project(g.rider.bike.x, g.rider.bike.z).s,
            v = new Vehicle(g, place, lane, l.w, models.get(l.w.kind)!, Math.max(3, c - l.w.ahead), crew);
          if (l.w.oranges) v.root.add(fruit!.heap);
          void g.stage.compile(v.root);
          place.root.add(v.root, v.shadow);
          on.push(v);
        }
      for (let i = on.length - 1; i >= 0; i--) {
        const v = on[i],
          b = g.rider.bike;
        v.update(dt);
        if (v.what.oranges && !spilled) {
          const d = Math.hypot(v.x - b.x, v.z - b.z);
          if (d < 34 && v.v > 3) {
            spilled = true;
            g.sound.hit("crash", 0.25);
            fruit!.spill(v.x, v.root.position.y, v.z, v.vx, v.vz, v.root.rotation.y);
          }
        }
        if (v.gone) {
          v.leave();
          on.splice(i, 1);
        }
      }
      fruit?.update(dt);
      g.coming = on;
    },
    dispose() {
      off = true;
      horn();
      on.forEach((v) => v.leave());
      on.length = 0;
      g.coming = [];
    },
  };
};
