// The air of each place. A bed that breathes underneath, and on top of it the things that live there, each at its own time and from its own side.
// Nothing loops: beds are read by two hands that cross at random points, calls are drawn one by one.
import { clamp, damp, lerp, noise1, smooth } from "../core/math.ts";
import type { Layout, Prop } from "../world/layout.ts";
import { Spot, type FileName, type Mixer } from "./mixer.ts";

const UP = Float32Array.from({ length: 17 }, (_, i) => Math.sin((i / 16) * Math.PI * 0.5)),
  DOWN = UP.slice().reverse();
/** A clip read for ever: a piece from somewhere, then a piece from somewhere else, and nobody hears the change. */
class Bed {
  private next = 0;
  private g: GainNode;
  private seen = 0;
  constructor(
    readonly m: Mixer,
    readonly clip: string,
    to: AudioNode,
    readonly piece = 8,
    readonly cross = 2.4,
  ) {
    this.g = m.ctx.createGain();
    this.g.gain.value = 0;
    this.g.connect(to);
  }
  update(v: number, k = 0.5) {
    const m = this.m,
      t = m.ctx.currentTime;
    this.g.gain.setTargetAtTime(v, t, k);
    if (v < 0.001 || t < this.next - 0.4) return;
    const c = m.clip(this.clip);
    if (!c) return;
    // the next piece starts well away from the last one, so the same second never comes back soon
    const n = Math.min(this.piece * (0.75 + 0.5 * m.r()), c.dur - 0.05),
      room = Math.max(0, c.dur - n);
    let from = m.r() * room;
    if (Math.abs(from - this.seen) < room * 0.25) from = (from + room * (0.35 + 0.3 * m.r())) % Math.max(room, 1e-3);
    this.seen = from;
    const s = m.ctx.createBufferSource(),
      g = m.ctx.createGain(),
      at = Math.max(t, this.next),
      x = Math.min(this.cross, n * 0.45);
    s.buffer = c.buffer;
    g.gain.setValueAtTime(0, at);
    g.gain.setValueCurveAtTime(UP, at, x);
    g.gain.setValueCurveAtTime(DOWN, at + n - x, x);
    s.connect(g).connect(this.g);
    s.start(at, c.from + from, n + 0.02);
    s.onended = () => g.disconnect();
    this.next = at + n - x;
  }
  stop() {
    const g = this.g;
    g.gain.setTargetAtTime(0, this.m.ctx.currentTime, 0.25);
    setTimeout(() => g.disconnect(), 1800);
  }
}
interface P3 {
  x: number;
  y: number;
  z: number;
}
/** Something that calls now and then. `where` says from which side, `when` can hush it, `to` makes it pass by. */
interface Call {
  clip: string;
  every: [number, number];
  first?: [number, number];
  gain: number;
  half: number;
  where(a: Air): P3 & { to?: P3 };
  when?(a: Air): number;
  rate?: number;
  secs?: number;
}
interface Source {
  bed: Bed;
  spot: Spot;
  gain: number;
  level?: (a: Air) => number;
}
interface Scene {
  files: FileName[];
  beds: [clip: string, gain: (a: Air) => number][];
  sources?(a: Air, plan: Layout): Source[];
  calls: Call[];
}

const around = (near: number, far: number, y0: number, y1: number) => (a: Air) => {
  const e = a.m.ears,
    r = lerp(near, far, a.m.r()),
    t = a.m.r() * Math.PI * 2;
  return { x: e.x + Math.sin(t) * r, y: e.y + lerp(y0, y1, a.m.r()), z: e.z + Math.cos(t) * r };
};
/** Past you, from one side to the other, `off` metres ahead. */
const across = (off: number, half: number, y: number) => (a: Air) => {
  const e = a.m.ears,
    d = a.m.r() < 0.5 ? 1 : -1,
    t = e.yaw + (a.m.r() - 0.5) * 1.2,
    s = Math.sin(t),
    c = Math.cos(t),
    o = off * (0.6 + 0.8 * a.m.r());
  return {
    x: e.x + s * o + c * half * d,
    y: e.y + y,
    z: e.z + c * o - s * half * d,
    to: { x: e.x + s * o - c * half * d, y: e.y + y, z: e.z + c * o + s * half * d },
  };
};
const pick = (a: Air, l: P3[], lift: number, near = 8, far = 60) => {
  const e = a.m.ears,
    k = l.filter((p) => {
      const d = Math.hypot(p.x - e.x, p.z - e.z);
      return d > near && d < far;
    }),
    q = k.length ? k : l,
    p = q[Math.floor(a.m.r() * q.length)] ?? { ...e, z: e.z + 20 };
  return { x: p.x, y: p.y + lift, z: p.z };
};
const props = (plan: Layout, ...types: string[]): P3[] => plan.props.filter((p: Prop) => types.some((t) => p.type.startsWith(t)));
const trees = (h: number) => (a: Air) => pick(a, a.trees, h);
/** One bed that belongs to several places at once: it lives in the closest of them. */
const nearest = (
  a: Air,
  clip: string,
  at: P3[],
  lift: number,
  half: number,
  gain: number,
  level?: Source["level"],
  piece?: number,
): Source[] => {
  if (!at.length) return [];
  const spot = new Spot(a.m, at[0].x, at[0].y + lift, at[0].z, half);
  a.roam.push({ spot, at, lift });
  return [{ spot, gain, level, bed: new Bed(a.m, clip, spot.in, piece) }];
};
const dry = (a: Air) => 1 - smooth(0.08, 0.5, a.rain);

const SCENES: Record<string, Scene> = {
  borgata: {
    files: ["bed_a", "dawn", "town"],
    beds: [
      ["bed_dawn", () => 0.42],
      ["bed_road", () => 0.26],
    ],
    sources: (a, p) => [...nearest(a, "nasone", props(p, "nasone"), 0.6, 3.2, 0.5), ...nearest(a, "pines", props(p, "pine"), 7, 9, 0.24)],
    calls: [
      { clip: "blackbird", every: [5, 11], first: [1.2, 2.5], gain: 0.95, half: 20, where: trees(7) },
      { clip: "sparrow", every: [0.7, 4], gain: 0.6, half: 9, where: (a) => pick(a, a.roofs, 0, 4, 32), rate: 0.08 },
      { clip: "dove", every: [9, 21], first: [5, 9], gain: 0.62, half: 26, where: trees(9) },
      { clip: "dog", every: [14, 38], first: [9, 14], gain: 0.75, half: 24, where: around(45, 90, 0, 1), rate: 0.05 },
      { clip: "dog", every: [55, 120], first: [18, 30], gain: 0.8, half: 8, where: (a) => pick(a, a.gates, 0.6, 6, 26), rate: 0.1 },
      { clip: "shutter", every: [80, 160], first: [24, 40], gain: 0.42, half: 15, where: (a) => pick(a, a.doors, 1.2, 14, 45) },
      { clip: "scooter_far", every: [40, 90], first: [30, 50], gain: 0.4, half: 40, where: across(60, 70, 0), secs: 9 },
    ],
  },
  sanlorenzo: {
    files: ["bed_c", "storm", "town"],
    beds: [
      ["bed_town", (a) => 0.34 * lerp(1, 0.4, a.rain)],
      ["rain", (a) => 0.6 * smooth(0.28, 0.95, a.rain) ** 1.3],
      ["drops", (a) => 0.7 * smooth(0.02, 0.22, a.rain) * (1 - 0.75 * smooth(0.5, 1, a.rain))],
    ],
    sources: (a, p) => [
      ...nearest(a, "voices", props(p, "chair", "crate"), 1.2, 14, 0.8, (q) => 0.35 + 0.65 * dry(q)),
      ...nearest(a, "nasone", props(p, "nasone"), 0.6, 3.2, 0.6, dry),
      ...nearest(
        a,
        "gutter",
        [...props(p, "lamp_wall"), ...a.doors.slice(0, 24)].map((q) => ({ x: q.x, y: 0, z: q.z })),
        0.6,
        5,
        0.42,
        (q) => smooth(0.45, 0.9, q.rain),
      ),
    ],
    calls: [
      { clip: "dishes", every: [1.8, 7], gain: 0.9, half: 14, where: (a) => pick(a, a.tables, 1, 2, 40), when: dry, rate: 0.06 },
      { clip: "scooter_far", every: [16, 40], first: [6, 12], gain: 0.42, half: 38, where: across(45, 70, 0), secs: 8, rate: 0.1 },
      { clip: "train", every: [60, 110], first: [10, 18], gain: 0.75, half: 45, where: across(75, 95, 7), secs: 15 },
      { clip: "sparrow", every: [2, 8], gain: 0.42, half: 9, where: (a) => pick(a, a.roofs, 0, 5, 32), when: dry, rate: 0.08 },
      {
        clip: "thunder",
        every: [13, 28],
        first: [0.2, 0.6],
        gain: 0.6,
        half: 260,
        where: around(120, 240, 60, 120),
        when: (a) => (a.rain > 0.035 ? 1 : 0),
        rate: 0.15,
      },
      {
        clip: "sheet",
        every: [0.5, 2.4],
        gain: 0.4,
        half: 5,
        where: around(2, 9, -1, 1),
        when: (a) => smooth(0.4, 0.8, a.rain),
        rate: 0.18,
      },
    ],
  },
  martes: {
    files: ["bed_b", "dusk", "town"],
    beds: [["bed_avenue", () => 0.46]],
    sources: (a, p) => [...nearest(a, "aircon", a.units(p), 3, 4.5, 0.3), ...nearest(a, "pines", props(p, "pine"), 7, 8, 0.2)],
    calls: [
      { clip: "swift", every: [0.8, 4.2], first: [0.4, 1], gain: 0.7, half: 22, where: across(16, 34, 17), secs: 2.6, rate: 0.12 },
      { clip: "swift", every: [2, 7], gain: 0.36, half: 30, where: around(30, 60, 18, 40), rate: 0.1 },
      { clip: "bus", every: [30, 60], first: [7, 13], gain: 0.6, half: 26, where: across(26, 60, 0), secs: 10 },
      { clip: "scooter_far", every: [18, 44], first: [14, 22], gain: 0.42, half: 36, where: across(34, 70, 0), secs: 7, rate: 0.1 },
    ],
  },
  minerva: {
    files: ["bed_b", "night", "town"],
    beds: [
      ["bed_crickets", () => 0.62],
      ["bed_avenue", () => 0.17],
    ],
    sources: (a, p) => {
      const g = props(p, "minerva"),
        pool = g.length ? g : [{ x: 0, y: 0, z: 100 }],
        s = new Spot(a.m, pool[0].x, 7, pool[0].z, 11);
      a.flock = { spot: s, x: pool[0].x, z: pool[0].z };
      return [
        ...nearest(a, "water", pool, 0.4, 13, 0.55),
        {
          spot: s,
          gain: 0.42,
          bed: new Bed(a.m, "flock", s.in, 5, 1.2),
          level: () => 0.55 + 0.45 * Math.sin(a.t * 0.43) * Math.sin(a.t * 0.17),
        },
      ];
    },
    calls: [
      {
        clip: "scops",
        every: [3.1, 3.7],
        first: [3, 5],
        gain: 0.2,
        half: 40,
        where: (a) => a.owl,
        when: (a) => (Math.sin(a.t * 0.105) > -0.35 ? 1 : 0),
      },
      { clip: "walk", every: [26, 60], first: [6, 12], gain: 0.34, half: 14, where: around(20, 32, -1.5, -1.4) },
    ],
  },
  colosseo: {
    files: ["bed_b", "night", "town"],
    beds: [
      ["bed_crickets", () => 0.46],
      ["bed_avenue", () => 0.26],
    ],
    sources: (a, p) => {
      const m = p.markers.muretto,
        s = new Spot(a.m, (m?.x ?? 0) - 58, (m?.y ?? 8) + 1, (m?.z ?? 160) + 26, 26);
      return [{ spot: s, gain: 0.7, bed: new Bed(a.m, "organ", s.in, 99, 0.6) }];
    },
    calls: [
      {
        clip: "church",
        every: [120, 200],
        first: [8, 14],
        gain: 0.8,
        half: 130,
        where: (a) => ({ x: a.m.ears.x - 120, y: 30, z: a.m.ears.z - 60 }),
      },
      {
        clip: "scops",
        every: [3.1, 3.7],
        first: [20, 30],
        gain: 0.13,
        half: 44,
        where: (a) => a.owl,
        when: (a) => (Math.sin(a.t * 0.08 + 1) > 0.2 ? 1 : 0),
      },
      { clip: "scooter_far", every: [30, 70], first: [24, 40], gain: 0.34, half: 40, where: across(60, 80, -3), secs: 9, rate: 0.1 },
    ],
  },
};

export class Air {
  t = 0;
  rain = 0;
  trees: P3[] = [];
  roofs: P3[] = [];
  doors: P3[] = [];
  gates: P3[] = [];
  tables: P3[] = [];
  owl: P3 = { x: 0, y: 0, z: 0 };
  flock: { spot: Spot; x: number; z: number } | null = null;
  roam: { spot: Spot; at: P3[]; lift: number }[] = [];
  private scene: Scene | null = null;
  private beds: { b: Bed; g: (a: Air) => number }[] = [];
  private src: Source[] = [];
  private due: number[] = [];
  private moving: { spot: Spot; a: P3; b: P3; from: number; to: number }[] = [];
  private name = "";
  /** The thread of air that is always there above 3 kHz. Without it every bird would bring its own silence along. */
  private thread: { s: AudioBufferSourceNode; g: GainNode };
  constructor(readonly m: Mixer) {
    const c = m.ctx,
      s = c.createBufferSource(),
      h = c.createBiquadFilter(),
      l = c.createBiquadFilter(),
      g = c.createGain();
    s.buffer = m.noise;
    s.loop = true;
    h.type = "highpass";
    h.frequency.value = 2400;
    h.Q.value = 0.3;
    l.type = "lowpass";
    l.frequency.value = 8500;
    l.Q.value = 0.3;
    g.gain.value = 0;
    s.connect(h).connect(l).connect(g).connect(m.air);
    s.start();
    this.thread = { s, g };
  }
  /** The files of a place, the ones that matter first. */
  async fetch(name = this.name) {
    for (const f of SCENES[name]?.files ?? []) await this.m.load(f);
  }
  /** Where the machines hang: high on the fronts of the blocks along the road. */
  units(p: Layout): P3[] {
    return p.buildings
      .filter((b) => b.floors > 1)
      .flatMap((b) =>
        b.fronts.slice(0, 2).map((i) => {
          const u = b.poly[i],
            v = b.poly[(i + 1) % b.poly.length];
          return { x: lerp(u[0], v[0], 0.3), y: b.y, z: lerp(u[1], v[1], 0.3) };
        }),
      );
  }
  enter(name: string, p: Layout) {
    this.leave();
    this.name = name;
    const S = (this.scene = SCENES[name] ?? null);
    if (!S) return;
    this.t = 0;
    this.rain = 0;
    const front = (b: Layout["buildings"][number], k: number) => {
      const i = b.fronts[0] ?? 0,
        u = b.poly[i],
        v = b.poly[(i + 1) % b.poly.length];
      return { x: lerp(u[0], v[0], k), y: b.y, z: lerp(u[1], v[1], k) };
    };
    this.trees = props(p, "pine", "cypress", "tree", "lemon", "oleander");
    this.doors = p.buildings.map((b) => front(b, 0.5));
    this.roofs = p.buildings.map((b) => ({ ...front(b, 0.7), y: b.y + Math.min(b.floors, 4) * 3.1 + 0.5 }));
    this.tables = props(p, "chair", "crate");
    this.gates = p.walls.filter((w) => w.gates).map((w) => ({ x: w.pts[0][0], y: this.m.ears.y - 1.2, z: w.pts[0][1] }));
    if (!this.gates.length) this.gates = this.doors;
    const far = this.trees.at(-1) ?? { x: 30, y: 0, z: 60 };
    this.owl = { x: far.x + 6, y: far.y + 9, z: far.z + 4 };
    this.beds = S.beds.map(([c, g]) => ({ b: new Bed(this.m, c, this.m.air), g }));
    this.src = S.sources?.(this, p) ?? [];
    this.due = S.calls.map((c) => {
      const [a, b] = c.first ?? c.every;
      return lerp(a, b, this.m.r());
    });
  }
  /** A lightning somebody saw has its own thunder: the ones that come by chance stay quiet for a while. */
  hold(seconds: number) {
    this.scene?.calls.forEach((c, i) => {
      if (c.clip === "thunder") this.due[i] = Math.max(this.due[i], seconds + this.m.r() * 12);
    });
  }
  leave() {
    this.beds.forEach((b) => b.b.stop());
    for (const s of this.src) {
      s.bed.stop();
      setTimeout(() => s.spot.free(), 2000);
    }
    this.beds = [];
    this.src = [];
    this.due = [];
    this.roam = [];
    this.flock = null;
    this.scene = null;
  }
  update(dt: number, open: number, rain: number, speed: number) {
    const m = this.m,
      S = this.scene,
      now = m.ctx.currentTime;
    for (let i = this.moving.length - 1; i >= 0; i--) {
      const q = this.moving[i],
        k = clamp((now - q.from) / (q.to - q.from), 0, 1);
      q.spot.x = lerp(q.a.x, q.b.x, k);
      q.spot.y = lerp(q.a.y, q.b.y, k);
      q.spot.z = lerp(q.a.z, q.b.z, k);
      if (k >= 1) this.moving.splice(i, 1);
    }
    this.thread.g.gain.setTargetAtTime(S ? 0.03 * (0.6 + 0.8 * noise1(this.t * 0.21)) : 0, now, 0.4);
    this.thread.s.playbackRate.value = 0.82 + 0.4 * noise1(now * 0.7);
    if (!S) return;
    this.t += dt;
    this.rain = damp(this.rain, rain, 2, dt);
    const hush = 1 - 0.3 * smooth(6, 18, speed);
    this.beds.forEach((b, i) => b.b.update(b.g(this) * hush * (0.68 + 0.64 * noise1(this.t * 0.13 + i * 31))));
    for (const r of this.roam) {
      let best = Infinity,
        p = r.at[0];
      for (const q of r.at) {
        const d = (q.x - m.ears.x) ** 2 + (q.z - m.ears.z) ** 2;
        if (d < best) {
          best = d;
          p = q;
        }
      }
      r.spot.x = damp(r.spot.x, p.x, 1.8, dt);
      r.spot.z = damp(r.spot.z, p.z, 1.8, dt);
      r.spot.y = p.y + r.lift;
    }
    if (this.flock) {
      const f = this.flock,
        a = this.t * 0.55,
        r = 9 + 4 * Math.sin(this.t * 0.31);
      f.spot.x = f.x + Math.sin(a) * r;
      f.spot.z = f.z + Math.cos(a) * r;
      f.spot.y = 9 + 3 * Math.sin(this.t * 0.4);
    }
    for (const s of this.src) s.bed.update(s.spot.dist > s.spot.half * 9 ? 0 : s.gain * (s.level?.(this) ?? 1), 0.3);
    if (open < 0.25) return;
    S.calls.forEach((c, i) => {
      if ((this.due[i] -= dt) > 0) return;
      const v = c.when?.(this) ?? 1;
      if (v < 0.05) {
        this.due[i] = c.first ? lerp(c.first[0], c.first[1], m.r()) * 0.5 : 1;
        return;
      }
      this.due[i] = lerp(c.every[0], c.every[1], m.r());
      const p = c.where(this),
        q = m.play(c.clip, {
          gain: c.gain * v * (0.75 + 0.35 * m.r()),
          rate: 1 + (m.r() - 0.5) * 2 * (c.rate ?? 0.03),
          at: p,
          half: c.half,
          fade: 0.03,
        });
      if (q?.spot && p.to) this.moving.push({ spot: q.spot, a: p, b: p.to, from: now, to: now + Math.min(c.secs ?? 6, q.until - now) });
    });
  }
}
