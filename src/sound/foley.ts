// Hands, feet, a cat. Everything that happens because somebody did something.
import { clamp, smooth } from "../core/math.ts";
import type { Mixer, Play } from "./mixer.ts";

export type Hit =
  | "click"
  | "thud"
  | "paper"
  | "ball"
  | "rim"
  | "net"
  | "switch"
  | "spray"
  | "brush"
  | "shake"
  | "book"
  | "sheet"
  | "visor"
  | "helmet"
  | "stand"
  | "catch"
  | "throw"
  | "crash"
  | "grate";
export type Part = "board" | "cooler" | "memory" | "disk" | "graphics" | "power";
const PARTS: Part[] = ["board", "cooler", "memory", "disk", "graphics", "power"];
const STEP: Record<string, [string, number]> = {
  asphalt: ["step", 0.5],
  sidewalk: ["step", 0.5],
  sampietrini: ["step_stone", 0.52],
  travertine: ["step_stone", 0.6],
  grass: ["step_grass", 0.55],
  dirt: ["step_grass", 0.6],
  water: ["step", 0.5],
};

export class Foley {
  private part = 0;
  private bellAt = -9;
  private purr: { gain: GainNode; until: number } | null = null;
  private purring = 0;
  private meowAt = 20;
  private fan: ReturnType<Mixer["play"]> = null;
  constructor(readonly m: Mixer) {}
  hit(kind: Hit, force = 1, place = "") {
    const m = this.m,
      f = clamp(force, 0, 1),
      r = () => 0.96 + m.r() * 0.08,
      p = (n: string, gain: number, o: Play = {}) => m.play(n, { rate: r(), ...o, gain: gain * (0.25 + 0.75 * f) });
    switch (kind) {
      case "click":
        this.pc(PARTS[this.part++ % PARTS.length], f);
        break; // whoever does not say which part gets them one after the other
      case "switch":
        this.boot();
        break;
      case "spray":
        p("spray", 0.3, { rate: 0.92 + m.r() * 0.16 });
        break;
      case "ball":
        p("ball", 0.75, { rate: 1.25 + m.r() * 0.1 });
        break;
      case "paper":
        if (place === "minerva") this.books();
        else p("sheet", 0.4);
        break;
      case "throw":
        p("sheet", 0.16, { rate: 1.5 });
        break;
      case "thud":
        p("thud", 0.6);
        break;
      case "crash":
        p("thud", 0.8, { rate: 0.85 });
        p("plastic", 0.5 * f, { when: 0.02 });
        break;
      case "grate":
        p("thud", 0.34, { rate: 1.55 });
        p("rim", 0.2, { rate: 0.6 + m.r() * 0.06, when: 0.006 });
        p("latch", 0.2, { rate: 0.55, when: 0.012 });
        break; // iron that never sat quite flat in its frame
      case "catch":
        p("ball", 0.3, { rate: 1.6 });
        break;
      default:
        p(kind, 0.5);
    }
  }
  /** A piece of the computer going home: each one has its own way of clicking in. */
  pc(part: Part, f = 1) {
    const m = this.m,
      g = 0.35 + 0.35 * f,
      p = (n: string, gain: number, when = 0, rate = 1) => m.play(n, { gain: gain * g, when, rate: rate * (0.97 + m.r() * 0.06) });
    if (part === "board") {
      p("latch", 0.9);
      p("screw", 0.45, 0.34, 1.05);
    } else if (part === "cooler") {
      p("clip", 0.6, 0, 0.8);
      p("screw", 0.75, 0.2);
    } else if (part === "memory") {
      p("snap", 0.7, 0, 1.1);
      p("snap", 0.8, 0.13, 1.22);
    } else if (part === "disk") {
      p("slide", 0.8);
    } else if (part === "graphics") {
      p("clip", 0.7, 0, 0.9);
      p("latch", 0.75, 0.12, 1.15);
    } else {
      p("thud", 0.7);
      p("screw", 0.45, 0.22, 0.9);
    }
  }
  /** The switch, the fans that find their speed, a hard disk, and the beep that says yes. */
  boot() {
    const m = this.m,
      c = m.ctx;
    this.part = 0;
    m.play("snap", { gain: 0.5, rate: 0.9 });
    this.fan = m.play("fans", { gain: 0.5, when: 0.12, fade: 0.05 });
    const t = c.currentTime + 1.35,
      o = c.createOscillator(),
      g = c.createGain(),
      b = c.createBiquadFilter();
    o.type = "square";
    o.frequency.value = 988;
    b.type = "bandpass";
    b.frequency.value = 2100;
    b.Q.value = 0.9;
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(0.055, t + 0.002);
    g.gain.setValueAtTime(0.055, t + 0.13);
    g.gain.linearRampToValueAtTime(0, t + 0.134);
    o.connect(b).connect(g).connect(m.near);
    o.start(t);
    o.stop(t + 0.16);
  }
  /** The flock turns over your head, comes down, and somebody opens a book. */
  books() {
    const m = this.m,
      e = m.ears,
      s = Math.sin(e.yaw),
      c = Math.cos(e.yaw);
    for (let i = 0; i < 5; i++) {
      const k = i / 4,
        side = (k - 0.5) * 9;
      m.play("flutter", {
        gain: 1.1 - Math.abs(k - 0.5) * 0.6,
        when: i * 0.2,
        rate: 0.9 + m.r() * 0.35,
        at: { x: e.x + s * (7 - k * 5) - c * side, y: e.y + 3.4 - k * 1.6, z: e.z + c * (7 - k * 5) + s * side },
        half: 9,
        fade: 0.12,
      });
    }
    m.play("book", { gain: 0.4, when: 1.25 });
  }
  /** A dozen pigeons leave the ground at once: hands clapping, faster than anybody can. */
  wings(at: { x: number; y: number; z: number }) {
    const m = this.m;
    for (let i = 0; i < 9; i++)
      m.play("flutter", {
        gain: (0.95 - i * 0.07) * (0.7 + m.r() * 0.3),
        when: i * 0.055 + m.r() * 0.05,
        rate: 1.45 + m.r() * 0.6,
        at: { x: at.x + (m.r() - 0.5) * 3, y: at.y + 0.6 + i * 0.25, z: at.z + (m.r() - 0.5) * 3 },
        half: 9,
      });
  }
  /** Sound takes three seconds to walk a kilometre: the delay already says how far the lightning was, and the air in between darkens it. */
  thunder(delay: number, force = 1) {
    // both recordings grumble before they strike: `from` skips it, so the crack comes when it was promised
    const m = this.m,
      e = m.ears,
      near = 1 - smooth(0.5, 1.1, delay),
      far = smooth(0.8, 4, delay),
      d = clamp(delay * 340, 60, 420),
      a = m.r() * Math.PI * 2,
      at = { x: e.x + Math.sin(a) * d, y: e.y + d * 0.5, z: e.z + Math.cos(a) * d },
      f = clamp(force, 0, 1.5),
      when = Math.max(0, delay);
    if (near > 0.02) m.play("thunder_1", { from: 0.92, gain: 0.8 * f * near, when, rate: 1.06 + m.r() * 0.1, at, half: 700 });
    if (near < 0.98)
      m.play("thunder_1", {
        from: 0.92 - 0.12 * far,
        gain: 0.62 * f * (1 - near) * (1 - 0.5 * far),
        when,
        rate: 0.86 - 0.2 * far + m.r() * 0.06,
        at,
        half: 700,
        fade: 0.05 + 0.5 * far,
      });
    m.play("thunder_2", {
      from: 0.62,
      gain: 0.5 * f * (0.6 + 0.4 * far),
      when: when + 0.25 + 0.5 * far,
      rate: 0.95 - 0.25 * far + m.r() * 0.06,
      at: { ...at, x: at.x + 40 },
      half: 700,
      fade: 0.3,
    });
  }
  /** The bell on Lulù's collar: small, alive, never twice the same. */
  bell(force = 0.5, at?: Play["at"]) {
    const t = this.m.ctx.currentTime;
    if (t - this.bellAt < 0.12) return;
    this.bellAt = t;
    this.m.play("bell", { gain: 0.05 + 0.17 * clamp(force, 0, 1), rate: 0.93 + this.m.r() * 0.13, at, half: 6 });
  }
  meow(at: Play["at"], deep = 0.8) {
    this.m.play("meow", { gain: 0.42, rate: deep + this.m.r() * 0.06, at, half: 6 });
  }
  bark(at: Play["at"]) {
    this.m.play("dog", { gain: 0.8, rate: 0.95 + this.m.r() * 0.12, at, half: 12 });
  }
  step(surface: string, wet: number, pace: number) {
    const [n, g] = STEP[surface] ?? STEP.asphalt,
      m = this.m;
    m.play(n, { gain: g * (0.55 + 0.2 * Math.min(2, pace)), rate: 0.94 + m.r() * 0.12 });
    if (wet > 0.3) m.play("splash", { gain: 0.16 * wet, rate: 0.95 + m.r() * 0.25 });
  }
  /** She purrs when Luca stands still next to her. Once in a while, and only then, she says something. */
  cat(dt: number, close: boolean, at: { x: number; y: number; z: number }) {
    const m = this.m,
      t = m.ctx.currentTime;
    this.purring = clamp(this.purring + dt * (close ? 0.3 : -1.2), -0.6, 1);
    const v = 0.34 * smooth(0, 1, this.purring);
    if (v > 0.01 && (!this.purr || t > this.purr.until - 0.55)) {
      const k = m.clip("purr");
      if (k) {
        const L = Math.min(k.dur, 3.2),
          p = m.play("purr", { from: m.r() * Math.max(0, k.dur - L), dur: L, fade: 0.5, at, half: 3.2 });
        if (p) {
          const g = m.ctx.createGain();
          g.gain.value = v;
          p.gain.disconnect();
          p.gain.connect(g).connect(p.spot!.in);
          this.purr = { gain: g, until: p.until };
        }
      }
    }
    if (this.purr) this.purr.gain.gain.setTargetAtTime(v, t, 0.25);
    this.meowAt -= dt;
    if (this.meowAt < 0 && this.purring > 0.8) {
      this.meowAt = 70 + m.r() * 80;
      m.play("meow", { gain: 0.3, rate: 1.02 + m.r() * 0.08, at, half: 5 });
    }
  }
  quiet() {
    this.fan?.gain.gain.setTargetAtTime(0, this.m.ctx.currentTime, 0.4);
    this.fan = null;
  }
}
