// Everything you hear, behind one door. Close your eyes: you should know where you are and what time it is.
//
//   start()                          first touch or key: nothing is made or downloaded before
//   mute(off)
//   enter(name, plan) · leave()      a place opens and closes; `leave` is a tunnel
//   ride(scooter, open, rain)        once per frame: engine, wheels, wind, the rooms around them
//   hear(camera, rider, walls)       once per frame, after `ride`: ears, air, sources in space, steps, the cat
//   hit(kind, force)                 click thud paper ball rim net switch spray brush shake book sheet visor helmet stand catch throw crash grate
//   part(id)                         a piece of the computer goes in: board cooler memory disk graphics power
//   books()                          the flock of Minerva passes over your head and one opens (hit("paper") there does the same)
//   wings(at)                        pigeons go up from a point in the street
//   thunder(delay, force)            after a lightning: under 0.8 s it cracks, further away it rolls, longer and darker
//   bell(force) · note(midi, vel, when) · finale() · horn()
//   passer(kind)                     somebody else's engine: at(x, y, z, speed, load, wet, dt), horn(), rest()
//
// If there is no audio, or a file is missing, every one of these does nothing.
import { smooth } from "../core/math.ts";
import type { Layout } from "../world/layout.ts";
import { Air } from "./air.ts";
import BANK from "./bank.json";
import { Engine, type Running } from "./engine.ts";
import { Foley, type Hit, type Part } from "./foley.ts";
import { Mixer, Spot, type FileName } from "./mixer.ts";
import { Passer, type VoiceName } from "./passer.ts";
import { Piano } from "./piano.ts";

/** What `hear` needs of the camera and of the rider. */
export interface Eye {
  position: { x: number; y: number; z: number };
  matrixWorld: { elements: ArrayLike<number> };
}
export interface Somebody {
  mode: string;
  x: number;
  y: number;
  z: number;
  step: number;
  pace: number;
  doing: string | null;
  getting?: string | null;
  bike: { x: number; y: number; z: number; speed: number; surface: string; wet: number; impact: number; rattle: number };
  cat: { x: number; y: number; z: number; step: number; pace: number; out: boolean };
}
export interface Walls {
  hit(x: number, z: number, r: number): { depth: number } | null;
}
export interface Floor {
  surface(x: number, z: number): string;
}

export class Sound {
  ctx: BaseAudioContext | null = null;
  on = true;
  private m: Mixer | null = null;
  private engine!: Engine;
  private foley!: Foley;
  private air!: Air;
  private piano!: Piano;
  private place: { name: string; plan: Layout } | null = null;
  private was = { mode: "ride", getting: null as string | null, doing: null as string | null, foot: 0, paw: 0, rattle: 0 };
  private open = 1;
  private rain = 0;
  private narrow = 0;
  private at = 0;
  private look = 0;
  private ready = false;
  /** `ctx` is only given by whoever records the game faster than it plays. */
  async start(ctx?: BaseAudioContext) {
    if (this.ctx) return;
    try {
      const c = (this.ctx = ctx ?? new AudioContext({ latencyHint: "interactive" })),
        m = (this.m = new Mixer(c));
      m.out.gain.value = this.on ? 1 : 0;
      this.engine = new Engine(m);
      this.foley = new Foley(m);
      this.air = new Air(m);
      this.piano = new Piano(m);
      if (this.place) this.air.enter(this.place.name, this.place.plan);
      if (!ctx && c.state === "suspended") this.hush(false);
      await Promise.all([this.engine.start(), m.load("ride")]);
      const r = m.raw("ride");
      if (r) {
        const b = r.buffer,
          k = b.sampleRate / BANK.engine.rate,
          e = BANK.clips.engine as unknown as [string, number, number],
          a = Math.max(0, Math.floor((r.from + e[1]) * b.sampleRate));
        const pcm = b.getChannelData(0).subarray(a, a + Math.ceil(e[2] * b.sampleRate)),
          marks = BANK.engine.marks.flat();
        this.engine.feed(pcm, marks, k, 0);
        this.feed = (n) => {
          const p = pcm.slice();
          n.port.postMessage({ pcm: p, marks, scale: k, from: 0 }, [p.buffer]);
        };
      }
      this.ready = true;
      await this.air.fetch();
      await m.load("hands");
      await m.build();
      await m.load("piano");
    } catch {
      this.m = this.ready ? this.m : null; /* silence is better than an error */
    }
  }
  /** Something can be heard right now. Browsers keep quiet until the first touch, whatever the button says. */
  get live() {
    return this.on && this.ctx?.state === "running";
  }
  private feed: ((n: AudioWorkletNode) => void) | null = null;
  private others = new Map<VoiceName, Passer>();
  /** The voice of whoever comes the other way. One of each kind is enough: they take turns. */
  passer(name: VoiceName): Passer | null {
    if (!this.m || !this.ready) return null;
    let p = this.others.get(name);
    if (!p) this.others.set(name, (p = new Passer(this.m, name, this.feed)));
    return p;
  }
  mute(off: boolean) {
    this.on = !off;
    if (this.m) this.m.out.gain.setTargetAtTime(off ? 0 : 1, this.m.ctx.currentTime, 0.08);
    const c = this.ctx;
    if (c && !off && c.state !== "running" && "resume" in c) void (c as AudioContext).resume().catch(() => {});
  }
  /** The game stops when nobody looks, and so does its engine. */
  hush(on: boolean) {
    const c = this.ctx;
    if (c && "suspend" in c) void ((on ? (c as AudioContext).suspend() : (c as AudioContext).resume()) as Promise<void>).catch(() => {});
  }
  enter(name: string, plan: Layout) {
    this.place = { name, plan };
    this.air?.enter(name, plan);
    if (this.ready) void this.air.fetch();
  }
  /** Into the tunnel. The next place is fetched while nobody can see the sky. */
  leave(next?: string) {
    this.air?.leave();
    this.foley?.quiet();
    if (next && this.m) void this.air.fetch(next);
  }
  ride(r: Running, open: number, rain: number) {
    if (!this.ready || !this.m) return;
    const t = this.m.ctx.currentTime,
      dt = Math.min(0.1, Math.max(0.001, t - this.at));
    this.at = t;
    this.open = open;
    this.rain = rain;
    this.engine.ride(r, open, dt);
    this.m.space(open, this.narrow);
  }
  hear(eye: Eye, w: Somebody, walls: Walls, floor: Floor) {
    const m = this.m;
    if (!m || !this.ready) return;
    const t = m.ctx.currentTime,
      dt = Math.min(0.1, Math.max(0.001, t - this.look));
    this.look = t;
    const e = eye.matrixWorld.elements,
      p = eye.position,
      b = w.bike,
      foot = w.mode !== "ride",
      x = foot ? w.x : b.x,
      z = foot ? w.z : b.z,
      s = this.was;
    // the ears are halfway between the camera and Luca: you hear the scooter where you see it, and the street around both
    Object.assign(m.ears, { x: (p.x + x) / 2, y: p.y, z: (p.z + z) / 2, yaw: Math.atan2(-e[8], -e[10]) });
    for (const q of Spot.all) q.set();
    const h = walls.hit(x, z, 5.5);
    this.narrow += ((h ? smooth(0.2, 3.6, h.depth) : 0) - this.narrow) * Math.min(1, dt * 2.5);
    this.air.update(dt, this.open, this.rain, Math.abs(b.speed));
    if (b.impact > 0.12) this.foley.hit("crash", b.impact);
    if (b.rattle > 0.3 && Math.abs(b.speed) > 2 && m.r() < dt * b.rattle * 1.6) this.foley.bell(0.12 + 0.2 * b.rattle);
    if (foot && !w.doing) {
      const n = Math.floor(w.step / 0.72 + 0.25);
      if (n !== s.foot && w.pace > 0.15) this.foley.step(floor.surface(x, z), b.wet, w.pace);
      s.foot = n;
    }
    if (w.cat.out) {
      const n = Math.floor(w.cat.step / 0.42);
      if (n !== s.paw && w.cat.pace > 0.3) this.foley.bell(0.2 + 0.25 * m.r(), { x: w.cat.x, y: w.cat.y + 0.2, z: w.cat.z });
      s.paw = n;
    }
    this.foley.cat(dt, foot && w.cat.out && w.pace < 0.1 && w.cat.pace < 0.1 && Math.hypot(w.cat.x - w.x, w.cat.z - w.z) < 2.6, {
      x: w.cat.x,
      y: w.cat.y + 0.2,
      z: w.cat.z,
    });
    // the helmet goes with the saddle
    if (s.mode !== w.mode) {
      if (w.mode === "ride") this.foley.hit("visor", 0.8);
      else this.foley.hit("helmet", 0.7);
      s.mode = w.mode;
    }
    if (w.doing !== s.doing) {
      s.doing = w.doing;
      if (w.doing === "sit_wall") this.finale();
    }
  }
  hit(kind: Hit, force = 1) {
    if (this.ready) this.foley.hit(kind, force, this.place?.name);
  }
  part(id: Part) {
    if (this.ready) this.foley.pc(id);
  }
  books() {
    if (this.ready) this.foley.books();
  }
  wings(at: { x: number; y: number; z: number }) {
    if (this.ready) this.foley.wings(at);
  }
  thunder(delay: number, force = 1) {
    if (!this.ready) return;
    this.air.hold(Math.max(0, delay) + 10);
    this.foley.thunder(delay, force);
  }
  meow(at: { x: number; y: number; z: number }) {
    if (this.ready) this.foley.meow(at);
  }
  /** A dog behind a gate, who has an opinion. */
  bark(at: { x: number; y: number; z: number }) {
    if (this.ready) this.foley.bark(at);
  }
  bell(force = 0.5) {
    if (this.ready) this.foley.bell(force);
  }
  note(midi: number, vel = 0.7, when = 0) {
    if (this.ready) this.piano.note(midi, vel, when);
  }
  finale() {
    if (this.ready) this.piano.finale();
  }
  /** A small horn, a little out of tune. Two of them never agree. */
  horn() {
    const m = this.m;
    if (!m || !this.ready) return;
    const c = m.ctx,
      t = c.currentTime,
      g = c.createGain(),
      f = c.createBiquadFilter();
    f.type = "bandpass";
    f.frequency.value = 1900;
    f.Q.value = 0.8;
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(0.2, t + 0.012);
    g.gain.setValueAtTime(0.2, t + 0.2);
    g.gain.exponentialRampToValueAtTime(1e-4, t + 0.27);
    f.connect(g).connect(m.near);
    for (const q of [415, 419.5]) {
      const o = c.createOscillator();
      o.type = "sawtooth";
      o.frequency.setValueAtTime(q * 0.95, t);
      o.frequency.linearRampToValueAtTime(q, t + 0.02);
      o.connect(f);
      o.start(t);
      o.stop(t + 0.3);
    }
  }
  /** For the test driver: a peek at the files. */
  get loaded() {
    return (Object.keys(BANK.files) as FileName[]).filter((f) => this.m?.raw(f));
  }
}
