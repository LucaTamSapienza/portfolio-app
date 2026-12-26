// The street belongs to them until somebody comes. They peck in the first patch of sun, walk out of the way as late as they
// can, and then go up all together, against the light. At night, over the lit stones, the gulls take their turn.
import { BufferAttribute, BufferGeometry, CatmullRomCurve3, Color, Mesh, Vector3 } from "three/webgpu";
import { softAt } from "../actors/lit.ts";
import { grain } from "../core/grain.ts";
import { arrange, clear, tintOf, type Soft } from "../core/matter.ts";
import { clamp, damp, dampAngle, lerp, rng, smooth, wrap } from "../core/math.ts";
import { Bird } from "../fx/birds.ts";
import { smear } from "../fx/patches.ts";
import type { Game, Play, PlayMaker } from "../game.ts";
import type { Place, PlaceName } from "../world/place.ts";
import { asMoving } from "../world/sun.ts";

/** Where they are, in metres along the ride and to its left, and which way they go when it is time: ahead, left, up. */
interface Group {
  at: number;
  side: number;
  long: number;
  wide: number;
  n: number;
  way: [number, number, number][];
  /** They come down again further on. */ lands?: number;
}
const WHERE: Partial<Record<PlaceName, Group[]>> = {
  borgata: [
    {
      at: 41,
      side: 0.3,
      long: 5.5,
      wide: 1.9,
      n: 13,
      way: [
        [6, 0.3, 1.9],
        [18, -0.6, 3.5],
        [32, -1.6, 5.6],
        [47, -5, 8],
        [59, -16, 10.5],
        [60, -34, 12.5],
        [68, -64, 16],
      ],
    },
    {
      at: 172,
      side: 1.2,
      long: 6,
      wide: 1.8,
      n: 9,
      way: [
        [6, 0.8, 2],
        [18, 2.5, 4],
        [33, 8, 7],
        [46, 22, 10.5],
        [42, 50, 15],
      ],
    },
  ],
  sanlorenzo: [
    {
      at: 27,
      side: -0.6,
      long: 5,
      wide: 1.5,
      n: 10,
      way: [
        [6, 0, 2.2],
        [18, 0.5, 5],
        [32, 1, 9],
        [46, -2, 14.5],
        [60, -14, 22],
      ],
    },
  ],
  martes: [
    {
      at: 172,
      side: -0.8,
      long: 6,
      wide: 1.8,
      n: 10,
      way: [
        [6, 0, 2.1],
        [19, 1, 4.2],
        [35, 4, 7.4],
        [50, 14, 11],
        [56, 40, 16],
      ],
    },
  ],
};
/** Grey as the street, most of them: a dark one, a brown one, a white one that thinks a lot of itself. */
const COATS = [0xffffff, 0xf2f4f8, 0xffffff, 0x8f9098, 0xf6f6ff, 0xc89a78, 0xffffff, 0x77787f];

class Pigeon {
  readonly bird: Bird;
  private coat: number;
  readonly p = new Vector3();
  private v = new Vector3();
  yaw = 0;
  mode: "ground" | "air" | "gone" = "ground";
  private doing = 0;
  private left = 0;
  private beats = 0;
  private to = 0;
  private late = -1;
  private t = 0;
  private off = new Vector3();
  private pitch = 0;
  private roll = 0;
  private lit = 9;
  private tmp = new Vector3();
  constructor(
    readonly own: Flock,
    x: number,
    z: number,
    readonly r: () => number,
    i: number,
  ) {
    this.coat = COATS[i % COATS.length];
    this.bird = new Bird("pigeon", 0.9 + r() * 0.12, COATS[i % COATS.length]);
    this.p.set(x, own.place.ground.height(x, z), z);
    this.yaw = this.to = r() * 6.28;
    this.off.set((r() - 0.5) * 4.4, (r() - 0.5) * 2.6, (r() - 0.5) * 4.4);
    this.left = r() * 2;
    own.place.root.add(this.bird.mesh);
    asMoving(this.bird.mesh);
    this.put();
  }
  /** Against the sky a grey bird is a dark one, from afar. Near by it is grey: too dark, it was the shape of a dolphin. */
  dim(far: number) {
    (this.bird.mesh.userData.tint as Color)
      .set(this.coat)
      .multiplyScalar(lerp(1, this.own.dark, smooth(0.1, 0.8, this.t) * (0.4 + 0.6 * far)));
  }
  flee(wait: number) {
    if (this.mode === "ground" && (this.late < 0 || wait < this.late)) this.late = wait;
  }
  /** `threat`: how far and where from is whoever comes. */
  update(dt: number, d: number, tx: number, tz: number, haste: number) {
    const b = this.bird,
      f = this.own;
    if (this.mode === "gone") return;
    this.t += dt;
    if (this.mode === "ground") {
      if (d < 3.6 + haste * 0.44 + (this.off.x + 2.2) * 0.6) this.flee(this.r() * 0.08);
      if (this.late >= 0 && (this.late -= dt) < 0) {
        this.rise(tx, tz, haste);
        return;
      }
      const wary = d < 27 + this.off.z * 2;
      this.left -= dt;
      if (wary && this.doing !== 2) {
        this.doing = 2;
        this.left = 1 + this.r();
        this.to = Math.atan2(this.p.x - tx, this.p.z - tz) + (this.r() < 0.5 ? 0.9 : -0.9);
      }
      if (this.left < 0) {
        const k = this.r();
        this.doing = wary ? 2 : k < 0.62 ? 0 : k < 0.86 ? 2 : 1;
        this.left = this.doing === 0 ? 1.2 + this.r() * 2.2 : 0.6 + this.r() * 1.5;
        if (!wary) this.to = this.yaw + (this.r() - 0.5) * 3.4;
        this.beats = 0;
      }
      let pace = 0;
      if (this.doing === 2) {
        pace = wary ? 0.62 : 0.3;
        this.yaw = dampAngle(this.yaw, this.to, 5, dt);
      }
      this.beats += dt * (this.doing === 0 ? 2.6 : 0);
      const down =
        this.doing === 0 ? smooth(0.12, 0.42, Math.abs(Math.sin(this.beats * Math.PI))) * (Math.sin(this.beats * 0.9) > -0.72 ? 1 : 0) : 0;
      b.peck = damp(b.peck, down, 26, dt);
      b.air = 0;
      b.open = 0;
      b.fan = 0;
      b.stride = pace ? 0.026 : 0;
      b.step += (pace * dt) / 0.105;
      const q = (b.step * 2) % 1;
      b.bob = pace ? 0.02 * (q < 0.28 ? q / 0.28 : 1 - (q - 0.28) / 0.72) - 0.008 : damp(b.bob, 0, 8, dt);
      if (pace) {
        const x = this.p.x + Math.sin(this.yaw) * pace * dt,
          z = this.p.z + Math.cos(this.yaw) * pace * dt;
        if (f.place.walls.hit(x, z, 0.16)) this.to = this.yaw + 2.2;
        else this.p.set(x, f.place.ground.height(x, z), z);
      }
    } else {
      // everybody follows the same way in the air, each from his own place in it
      const g = this.tmp
          .copy(f.lead)
          .add(this.off.clone().multiplyScalar(smooth(0, 1.6, this.t) * 1.15))
          .addScaledVector(
            WOBBLE.set(
              Math.sin(this.t * 1.7 + this.off.x * 3),
              Math.sin(this.t * 2.3 + this.off.y * 5) * 0.7,
              Math.cos(this.t * 1.4 + this.off.z * 3),
            ),
            0.55,
          ),
        want = g.sub(this.p).multiplyScalar(1.7).add(f.pace),
        top = 15;
      if (want.length() > top) want.setLength(top);
      const push = want.sub(this.v),
        most = (24 - 10 * smooth(0.4, 1.4, this.t)) * dt;
      if (push.length() > most) push.setLength(most);
      const s = Math.sin(this.yaw),
        c = Math.cos(this.yaw),
        aside = (push.x * c - push.z * s) / dt;
      this.v.add(push);
      const low = f.place.ground.height(this.p.x, this.p.z) + 0.5;
      if (this.p.y < low && this.t > 0.3) this.v.y = Math.max(this.v.y, 1.5);
      this.p.addScaledVector(this.v, dt);
      const flat = Math.hypot(this.v.x, this.v.z),
        up = smooth(0.9, 0.1, this.t);
      this.yaw = dampAngle(this.yaw, Math.atan2(this.v.x, this.v.z), 9, dt);
      this.pitch = damp(this.pitch, -0.55 * Math.atan2(this.v.y, flat) - 0.5 * up - 0.26, 9, dt);
      this.roll = damp(this.roll, clamp(-aside * 0.055, -1.1, 1.1), 6, dt);
      // wings that almost touch to get off the ground, then an easier beat, and a rest in the turns
      const rest = smooth(0.6, 0.95, Math.sin(this.t * 1.9 + this.off.x * 4)) * smooth(1.6, 2.4, this.t) * smooth(1.5, -0.5, this.v.y);
      b.air = damp(b.air, 1, 9, dt);
      b.open = damp(b.open, 1, 24, dt);
      b.beat += dt * lerp(9.4, 6.2, smooth(0.5, 1.8, this.t)) * (1 + this.off.x * 0.07) * (1 - 0.75 * rest);
      b.droop = 0.16 * smooth(0.5, 1.8, this.t);
      /* nobody beats in time with his neighbour */ b.reach = lerp(lerp(1.22, 0.78, smooth(0.4, 1.8, this.t)), 0.05, rest);
      b.held = lerp(0.14, 0.24, rest);
      b.fan = damp(b.fan, 0.5 + 0.7 * up + 0.35 * Math.abs(this.roll), 8, dt);
      b.bob = 0;
      b.peck = 0;
      if (f.done > 1.5 + (this.off.y + 1.3) * 0.5) {
        this.mode = "gone";
        b.mesh.visible = false;
      }
    }
    if ((this.lit += dt) > (this.mode === "air" ? 0.12 : 1.5) && f.g.soft) {
      this.lit = this.r() * 0.05;
      b.mesh.userData.soft = softAt(f.g.soft, this.p.x, Math.min(this.p.y, f.floor + 4), this.p.z);
    }
    b.shape();
    this.put();
  }
  private rise(tx: number, tz: number, haste: number) {
    this.mode = "air";
    this.t = 0;
    const dx = this.p.x - tx,
      dz = this.p.z - tz,
      l = Math.hypot(dx, dz) || 1,
      k = 1.4 + haste * 0.22;
    this.v.set((dx / l) * k + (this.r() - 0.5) * 2, 3.1 + this.r() * 1.2, (dz / l) * k + (this.r() - 0.5) * 2);
    this.pitch = -0.7;
    this.bird.beat = 0.1 + this.r() * 0.3;
    this.own.alarm(this);
  }
  private put() {
    const m = this.bird.mesh;
    m.position.copy(this.p);
    m.rotation.set(this.mode === "air" ? this.pitch : 0, this.yaw, this.mode === "air" ? this.roll : 0);
  }
}
const WOBBLE = new Vector3();

class Flock {
  readonly birds: Pigeon[] = [];
  readonly lead = new Vector3();
  readonly pace = new Vector3();
  readonly home = new Vector3();
  /** Seconds since the leader got where it was going. */ done = 0;
  floor = 0;
  /** What is left of a coat with the sky behind it: against a low sun, next to nothing. */ readonly dark: number;
  private way: CatmullRomCurve3;
  private t = -1;
  private along = 0;
  private shade: Mesh;
  private sun: [number, number, number] | null = null;
  private was = new Vector3();
  constructor(
    readonly g: Game,
    readonly place: Place,
    readonly what: Group,
    seed: number,
  ) {
    this.dark = (place.plan.sky.sunElevation ?? 90) < 15 ? 0.13 : 0.35;
    const r = rng(seed),
      s0 = what.at + place.open[0],
      a = place.route.at(s0),
      left = { x: Math.cos(a.yaw), z: -Math.sin(a.yaw) },
      n = Math.max(4, Math.round(what.n * (g.stage.tier.lod === 1 ? 0.55 : 1)));
    this.home.set(a.x + left.x * what.side, place.ground.height(a.x, a.z), a.z + left.z * what.side);
    this.floor = this.home.y;
    for (let i = 0, tries = 0; i < n && tries < 200; tries++) {
      const u = (r() + r() - 1) * what.long,
        v = what.side + (r() + r() - 1) * what.wide,
        q = place.route.at(s0 + u),
        x = q.x + Math.cos(q.yaw) * v,
        z = q.z - Math.sin(q.yaw) * v;
      if (place.walls.hit(x, z, 0.25) || this.birds.some((b) => Math.hypot(b.p.x - x, b.p.z - z) < 0.42)) continue;
      this.birds.push(new Pigeon(this, x, z, r, i++));
    }
    this.way = new CatmullRomCurve3(
      [[0, what.side, 0.6] as const, ...what.way].map(([d, l, h]) => {
        const q = place.route.at(s0 + d);
        return new Vector3(q.x + Math.cos(q.yaw) * l, this.floor + h, q.z - Math.sin(q.yaw) * l);
      }),
      false,
      "centripetal",
    );
    this.lead.copy(this.way.points[0]);
    const e = place.plan.sky,
      [sx, sz] = e.sunToward ?? [0, 1],
      l = Math.hypot(sx, sz) || 1;
    if (e.sunElevation > 1) this.sun = [-sx / l, -sz / l, Math.min(4.2, 0.24 / Math.tan((e.sunElevation * Math.PI) / 180))];
    const g2 = new BufferGeometry(),
      uv: number[] = [],
      idx: number[] = [];
    for (let i = 0; i < n; i++) {
      uv.push(0, 0, 1, 0, 0, 1, 1, 1);
      const o = i * 4;
      idx.push(o, o + 1, o + 2, o + 2, o + 1, o + 3);
    }
    g2.setAttribute("position", new BufferAttribute(new Float32Array(n * 12), 3));
    g2.setAttribute("uv", new BufferAttribute(new Float32Array(uv), 2));
    g2.setAttribute(
      "normal",
      new BufferAttribute(
        new Float32Array(n * 12).fill(0).map((_, i) => (i % 3 === 1 ? 1 : 0)),
        3,
      ),
    );
    g2.setIndex(idx);
    this.shade = new Mesh(arrange(g2), clear({ map: smear(), lit: 0, specular: 0, drawn: 1 }, "stain"));
    this.shade.name = "bird-shade";
    this.shade.frustumCulled = false;
    this.shade.renderOrder = 1;
    this.shade.userData.unseen = true;
    this.shade.receiveShadow = true;
    place.root.add(this.shade);
    this.update(0);
  }
  get up() {
    return this.t >= 0;
  }
  get over() {
    return this.birds.every((b) => b.mode === "gone");
  }
  /** One goes, and the others go because it went. */
  alarm(first: Pigeon) {
    if (this.t < 0) {
      this.t = 0;
      this.g.sound.wings(first.p);
    }
    for (const b of this.birds)
      if (b !== first) b.flee(0.04 + Math.hypot(b.p.x - first.p.x, b.p.z - first.p.z) * 0.045 + Math.random() * 0.16);
  }
  update(dt: number) {
    const { g } = this,
      b = g.rider.bike,
      foot = g.rider.mode === "walk",
      x = foot ? g.rider.x : b.x,
      z = foot ? g.rider.z : b.z,
      fast = foot ? 0 : Math.abs(b.speed);
    if (this.t >= 0) {
      this.t += dt;
      const L = this.way.getLength(),
        v = lerp(3.5, 12.5, smooth(0, 1.5, this.t));
      this.along = Math.min(L, this.along + v * dt);
      this.was.copy(this.lead);
      this.way.getPointAt(this.along / L, this.lead);
      if (dt > 0) this.pace.copy(this.lead).sub(this.was).divideScalar(dt);
      if (this.along >= L) this.done += dt;
    }
    const P = this.shade.geometry.attributes.position,
      G = this.place.ground;
    const cam = g.rig.camera.position;
    this.birds.forEach((q, i) => {
      let d = Math.hypot(q.p.x - x, q.p.z - z),
        tx = x,
        tz = z,
        h = fast;
      if (foot) d += 4.2;
      for (const o of g.coming) {
        const k = Math.hypot(q.p.x - o.x, q.p.z - o.z),
          v = Math.hypot(o.vx, o.vz);
        if (v > 1 && k - 2 < d) {
          d = k - 2;
          tx = o.x;
          tz = o.z;
          h = v;
        }
      }
      const off = Math.hypot(q.p.x - cam.x, q.p.z - cam.z),
        far = smooth(8, 32, off);
      q.bird.twist = q.mode === "air" ? lerp(0.12, 0.3, far) : 0;
      q.bird.wide = 1 + 0.12 * far;
      q.bird.plump = q.mode === "air" ? 1 + 0.3 * far : 1;
      if (dt > 0) q.update(dt, d, tx, tz, h);
      const m = q.bird.mesh;
      if (q.mode === "air") q.dim(far);
      m.castShadow = off < 13;
      m.visible = q.mode !== "gone" && off < (q.mode === "air" ? 95 : 62); // the shadow that moves only reaches a few metres around the scooter
      const s = q.bird.size,
        on = q.mode === "ground" && this.sun;
      if (!on) {
        for (let k = 0; k < 4; k++) P.setXYZ(i * 4 + k, q.p.x, this.floor - 3, q.p.z);
        return;
      }
      const [fx, fz, l] = this.sun!,
        w = 0.075 * s,
        ex = q.p.x + fx * l * s,
        ez = q.p.z + fz * l * s,
        y0 = q.p.y + 0.012,
        y1 = G.height(ex, ez) + 0.016;
      P.setXYZ(i * 4, q.p.x + fz * w, y0, q.p.z - fx * w);
      P.setXYZ(i * 4 + 1, q.p.x - fz * w, y0, q.p.z + fx * w);
      P.setXYZ(i * 4 + 2, ex + fz * w * 1.6, y1, ez - fx * w * 1.6);
      P.setXYZ(i * 4 + 3, ex - fz * w * 1.6, y1, ez + fx * w * 1.6);
    });
    P.needsUpdate = true;
  }
  /** Where a cat looks. */
  get middle() {
    return this.up ? this.lead : this.home;
  }
  dispose() {
    this.birds.forEach((b) => b.bird.dispose());
    this.shade.removeFromParent();
    this.shade.geometry.dispose();
  }
}

export const pigeons: PlayMaker = (g: Game, place: Place): Play => {
  const list = (WHERE[place.name] ?? []).map((w, i) => new Flock(g, place, w, 40 + i * 7)),
    horn = g.input.on("horn", () => {
      for (const f of list)
        if (!f.up)
          for (const b of f.birds) {
            const d = Math.hypot(b.p.x - g.rider.bike.x, b.p.z - g.rider.bike.z);
            if (d < 42) b.flee(0.12 + d * 0.006 + Math.random() * 0.2);
          }
    });
  return {
    spots: [],
    compass: () => {
      const s = g.rider.subject();
      for (const f of list) {
        if (f.over) continue;
        const m = f.middle,
          d = Math.hypot(m.x - s.x, m.z - s.z),
          a = Math.abs(wrap(Math.atan2(m.x - s.x, m.z - s.z) - s.yaw));
        if (d < (f.up ? 30 : 34) && a < 1.9) return { x: m.x, y: m.y + (f.up ? 0 : 0.2), z: m.z };
      }
      return null;
    },
    update(dt) {
      const s = g.rider.subject();
      for (const f of list) if (!f.over && Math.hypot(f.home.x - s.x, f.home.z - s.z) < 130) f.update(dt);
    },
    dispose() {
      horn();
      list.forEach((f) => f.dispose());
    },
  };
};

/** Rome at night: the gulls sail over whatever is lit, white from below, and never seem to sleep. */
export const gulls: PlayMaker = (g: Game, place: Place): Play => {
  const r = rng(12),
    glow = (l: Soft, much: number) => {
      for (let i = 0; i < 12; i++) {
        const k = i % 6;
        if (k === 3) tintOf(l, i, 0.62 * much, 0.47 * much, 0.34 * much);
        else if (k === 2) tintOf(l, i, 0.012, 0.016, 0.03);
        else tintOf(l, i, 0.13 * much, 0.1 * much, 0.075 * much);
      }
    };
  const c = { x: 0, z: 52 },
    list = Array.from({ length: g.stage.tier.lod === 1 ? 5 : 9 }, (_, i) => {
      const b = new Bird("gull", 1.9 + r() * 0.35);
      glow(b.soft, 1);
      b.mesh.castShadow = false;
      b.mesh.userData.shutter = 0.3;
      b.air = 1;
      b.open = 1;
      b.droop = 0.5;
      place.root.add(b.mesh);
      return {
        b,
        a: r() * 6.28,
        way: i % 4 === 3 ? -1 : 1,
        R: 34 + r() * 40,
        h: 37 + r() * 22,
        wide: 0.72 + r() * 0.5,
        v: 7.5 + r() * 2.5,
        next: r() * 5,
        burst: 0,
        t: r() * 50,
      };
    });
  return {
    spots: [],
    update(dt) {
      for (const q of list) {
        q.t += dt;
        const R = q.R * (1 + 0.16 * Math.sin(q.t * 0.13)),
          w = (q.v / R) * q.way;
        q.a += w * dt;
        const x = c.x + Math.cos(q.a) * R * 1.25,
          z = c.z + Math.sin(q.a) * R * q.wide,
          dx = -Math.sin(q.a) * 1.25 * q.way,
          dz = Math.cos(q.a) * q.wide * q.way;
        q.next -= dt;
        if (q.next < 0) {
          q.burst = 1 + r() * 1.6;
          q.next = 4 + r() * 7;
        }
        q.burst = Math.max(0, q.burst - dt);
        const k = smooth(0, 0.35, q.burst),
          b = q.b;
        // as big as a comma it is not a bird, it is a scratch of light: the less of it there is, the less it shines, and the more its wings open to the eye
        const eye = g.stage.camera.position,
          px = (1.25 * b.size) / (Math.hypot(eye.x - x, eye.y - q.h, eye.z - z) * grain.value),
          tiny = smooth(30, 12, px);
        b.mesh.visible = px > 9;
        b.wide = 1 + 0.2 * tiny;
        b.twist = 0.25 * tiny;
        b.plump = 1 + 0.35 * tiny;
        b.droop = 0.5 + 0.15 * tiny;
        glow(b.soft, smooth(9, 16, px) * (1 - 0.4 * tiny));
        b.beat += dt * 2.5 * k;
        b.reach = damp(b.reach, 0.52 * k + 0.015, 6, dt);
        b.held = damp(b.held, k ? 0.2 : 0.36, 4, dt);
        b.fan = 0.2;
        b.mesh.position.set(x, q.h + Math.sin(q.t * 0.31) * 3.5, z);
        b.mesh.rotation.set(-0.04 - 0.12 * k, Math.atan2(dx, dz), q.way * -0.3 + Math.sin(q.t * 0.7) * 0.05);
        b.shape();
      }
    },
    dispose() {
      list.forEach((q) => q.b.dispose());
    },
  };
};
