// The scooter's voice. Every bang you hear was a real one: a single-cylinder engine cut into its cycles (tools/sound/engine.py),
// put back together one after the other at the speed the game asks for. Two sets, pulling and coasting, always struck together.
import { clamp, lerp, noise1, sat, smooth } from "../core/math.ts";
import type { Mixer } from "./mixer.ts";

// The same worklet knows the road: stones hit one by one by two wheels, because a rattle that follows the ground cannot be a loop.
const WORKLET = `
const TAU = 6.283185307;
class Rnd { constructor(s) { this.s = s; } next() { this.s = (Math.imul(this.s, 1664525) + 1013904223) >>> 0; return this.s / 4294967296; } }
class Engine extends AudioWorkletProcessor {
  static get parameterDescriptors() { return [{ name: "rpm", defaultValue: 0 }, { name: "load", defaultValue: 0 }, { name: "pop", defaultValue: 0 }]; }
  constructor() { super(); this.r = new Rnd(7); this.pcm = null; this.v = []; this.next = 0; this.q = 0; this.tap = 0; this.taps = 0; this.per = 2000; this.n1 = 0; this.last = [-1, -1]; this.run = [0, 0]; this.walk = 0;
    this.port.onmessage = ({ data }) => { this.sets = [0, 1].map((p) => { const all = []; for (let i = 0; i < data.marks.length; i += 3) if (data.marks[i + 2] === p) all.push({ at: data.marks[i] * data.scale + data.from, per: data.marks[i + 1] * data.scale }); const by = all.map((_, i) => i).sort((a, b) => all[a].per - all[b].per); return { all, by }; }); this.pcm = data.pcm; }; }
  /** A cycle about as long as asked. A few in a row come from the same stretch, so the small irregularities stay true. */
  pick(k, per) {
    const { all, by } = this.sets[k], n = this.last[k] + 1;
    if (this.run[k] > 0 && n < all.length && Math.abs(all[n].at - all[n - 1].at - all[n - 1].per) < 9 && Math.abs(all[n].per / per - 1) < 0.045) { this.run[k]--; this.last[k] = n; return all[n]; }
    let lo = 0, hi = by.length - 1; while (lo < hi) { const m = (lo + hi) >> 1; if (all[by[m]].per < per) lo = m + 1; else hi = m; }
    let c = by[0]; for (let t = 0; t < 5; t++) { c = by[Math.max(0, Math.min(by.length - 1, lo + Math.floor(this.r.next() * 17) - 8))]; if (Math.abs(c - this.last[k]) > 1) break; }
    this.last[k] = c; this.run[k] = 2 + Math.floor(this.r.next() * 5); return all[c];
  }
  strike(k, per, gain, delay, size) { const c = this.pick(k, per * size), rate = c.per / per, pre = 0.2 * c.per, x = 0.14 * per; this.v.push({ p: c.at - pre, rate, t: -delay, in: x, out: per, x, g: gain }); }
  process(_, outs, P) {
    const o = outs[0][0], q = outs[1][0], n = o.length; if (!this.pcm) return true; const rpm = P.rpm[0], load = P.load[0], pop = P.pop[0];
    for (let i = 0; i < n; i++) {
      if (--this.next <= 0) {
        if (rpm < 500) { this.next = 64; } else {
          const slow = Math.max(0, 1 - rpm / 3600); this.walk = this.walk * 0.82 + (this.r.next() - 0.5) * (0.012 + 0.075 * slow); const per = (sampleRate * 120 / rpm) * (1 + this.walk), a = Math.min(1, Math.max(0, load)), w = 1 - slow * 0.25 * this.r.next();
          if (a > 0.02) this.strike(1, per, Math.sqrt(a) * w, 0, 1.13); if (a < 0.98) this.strike(0, per, Math.sqrt(1 - a) * w, 0, 1.13);
          if (this.r.next() < pop * 0.34) { const late = (0.25 + 0.5 * this.r.next()) * per; this.strike(0, sampleRate * 0.05, pop * (0.5 + 0.9 * this.r.next()), late, 1.5); }
          this.next = Math.round(per); this.per = per; this.taps = 0; this.tap = 1;
        }
      }
      let y = 0;
      for (let k = this.v.length - 1; k >= 0; k--) {
        const g = this.v[k]; if (g.t++ < 0) continue; const j = g.p | 0, f = g.p - j; let e = 1; if (g.t < g.in) e = Math.sin((g.t / g.in) * 1.5708); else if (g.t > g.out) { e = Math.cos(((g.t - g.out) / g.x) * 1.5708); if (g.t >= g.out + g.x) { this.v.splice(k, 1); continue; } }
        const p = this.pcm; if (j > 0 && j + 2 < p.length) { const a = p[j - 1], b = p[j], c = p[j + 1], d = p[j + 2]; y += g.g * e * (b + 0.5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)))); } g.p += g.rate;
      }
      o[i] = y;
      // valves, chain and belt: the dry clatter that a microphone near the pipe does not hear
      if (++this.q >= this.per * 0.25) { this.q = 0; this.tap = Math.max(this.tap, 0.35 + 0.3 * this.r.next()); } this.tap *= 0.9965; const w = this.r.next() * 2 - 1; this.n1 += (w - this.n1) * 0.42; q[i] = rpm < 500 ? 0 : this.n1 * (0.3 + this.tap);
    }
    return true;
  }
}
class Road extends AudioWorkletProcessor {
  static get parameterDescriptors() { return [{ name: "speed", defaultValue: 0 }, { name: "stones", defaultValue: 0 }, { name: "rough", defaultValue: 0 }]; }
  constructor() { super(); this.r = new Rnd(3); this.d = [0.03, 0.09]; this.hit = 0; this.push = [0, 0]; this.s = Array.from({ length: 6 }, () => [0, 0]); this.lp = 0; this.w = [[84, 2, 0.12], [140, 2.4, 0.3], [255, 3, 0.62], [470, 4, 0.8], [920, 4, 0.95], [1850, 3, 0.8]].map(([f, q, g]) => { const w = TAU * f / sampleRate, r = Math.exp(-w / (2 * q)); return [2 * r * Math.cos(w), r * r, g * (1 - r)]; }); }
  process(_, outs, P) {
    const o = outs[0][0], v = P.speed[0], c = P.stones[0], u = P.rough[0], ds = v / sampleRate; if (v < 0.2 || c + u < 0.01) { this.idle = (this.idle || 0) + 1; if (this.idle > 200) { o.fill(0); return true; } } else this.idle = 0;
    for (let i = 0; i < o.length; i++) {
      let hit = 0; for (let k = 0; k < 2; k++) { this.d[k] -= ds; if (this.d[k] <= 0) { const a = this.r.next(); this.d[k] = c > 0.05 ? 0.075 + 0.07 * this.r.next() : 0.35 + 1.4 * this.r.next(); this.push[k] = (0.25 + a * a * a * 1.15) * Math.min(1, 0.22 + v / 9) * (c > 0.05 ? c : u * 0.7) * (k ? 1 : 0.8); hit += this.push[k]; } }
      const e = this.push[0] + this.push[1], n = e * (this.r.next() * 2 - 1); this.push[0] *= 0.9955; this.push[1] *= 0.9955; const x = hit * (this.r.next() < 0.5 ? -14 : 14) + n * 0.9; let y = 0;
      for (let k = 0; k < 6; k++) { const s = this.s[k], [a, b, g] = this.w[k], z = x + a * s[0] - b * s[1]; s[1] = s[0]; s[0] = z; y += z * g; }
      o[i] = y * 0.5;
    }
    return true;
  }
}
registerProcessor("engine", Engine); registerProcessor("road", Road);`;

/** What the ride tells the ear, once per frame. The scooter itself fits. */
export interface Running {
  rpm: number;
  load: number;
  speed: number;
  rattle: number;
  surface: string;
  skid: number;
  wet: number;
  engineOn: boolean;
  braking?: number;
  accel?: number;
}

/** Cruising sits around -22 LUFS, with the air of the place around -30. */
const LEVEL = 0.36;
export class Engine {
  private engine: AudioWorkletNode | null = null;
  private road: AudioWorkletNode | null = null;
  private level!: GainNode;
  private clatter!: GainNode;
  private tone!: BiquadFilterNode;
  private bright!: BiquadFilterNode;
  private bite!: GainNode;
  private chest!: BiquadFilterNode;
  private whine!: { a: OscillatorNode; b: OscillatorNode; ga: GainNode; gb: GainNode };
  private tyre!: { g: GainNode; f: BiquadFilterNode };
  private hiss!: { g: GainNode; f: BiquadFilterNode };
  private wind!: { g: GainNode; f: BiquadFilterNode };
  private skid!: { g: GainNode; f: BiquadFilterNode };
  private drag!: { g: GainNode; f: BiquadFilterNode };
  private on = false;
  private ran = false;
  private t = 0;
  private caught = 0;
  private pop = 0;
  private was = 0;
  private ready = false;
  constructor(readonly m: Mixer) {}
  async start() {
    const { ctx: c } = this.m,
      u = URL.createObjectURL(new Blob([WORKLET], { type: "text/javascript" }));
    await c.audioWorklet.addModule(u);
    URL.revokeObjectURL(u);
    this.engine = new AudioWorkletNode(c, "engine", { numberOfInputs: 0, numberOfOutputs: 2, outputChannelCount: [1, 1] });
    this.road = new AudioWorkletNode(c, "road", { numberOfInputs: 0, outputChannelCount: [1] });
    // the body of a small scooter: little below 80 Hz, a chest at 200, a muffler that opens with the throttle
    const hp = c.createBiquadFilter();
    hp.type = "highpass";
    hp.frequency.value = 75;
    const chest = (this.chest = c.createBiquadFilter());
    chest.type = "peaking";
    chest.frequency.value = 235;
    chest.Q.value = 0.8;
    chest.gain.value = 4;
    this.tone = c.createBiquadFilter();
    this.tone.type = "lowpass";
    this.tone.Q.value = 0.5;
    this.tone.frequency.value = 3000;
    this.bright = c.createBiquadFilter();
    this.bright.type = "peaking";
    this.bright.frequency.value = 850;
    this.bright.Q.value = 0.7;
    this.level = c.createGain();
    this.level.gain.value = 0;
    this.clatter = c.createGain();
    this.clatter.gain.value = 0;
    const rasp = c.createBiquadFilter();
    rasp.type = "highpass";
    rasp.frequency.value = 1300;
    rasp.Q.value = 0.4;
    this.engine.connect(rasp, 1).connect(this.clatter).connect(this.m.near);
    this.engine.connect(hp, 0).connect(chest).connect(this.bright).connect(this.tone).connect(this.level).connect(this.m.near);
    // the recording ends at 1 kHz: what is above grows out of the bangs themselves, bent a little, as a tired muffler does. It is also what a laptop can play
    const mid = c.createBiquadFilter(),
      drive = c.createGain(),
      bend = c.createWaveShaper(),
      top = c.createBiquadFilter();
    mid.type = "highpass";
    mid.frequency.value = 260;
    drive.gain.value = 2.6;
    bend.curve = Float32Array.from({ length: 1025 }, (_, i) => {
      const x = (i / 512 - 1) * 1.6 + 0.12;
      return Math.tanh(x * 1.7) - 0.35 * Math.max(0, x - 0.3);
    });
    bend.oversample = "2x";
    top.type = "highpass";
    top.frequency.value = 950;
    top.Q.value = 0.5;
    this.bite = c.createGain();
    this.bite.gain.value = 0;
    this.engine.connect(mid, 0).connect(drive).connect(bend).connect(top).connect(this.bite).connect(this.tone);
    const osc = (type: OscillatorType) => {
        const o = c.createOscillator(),
          g = c.createGain();
        o.type = type;
        g.gain.value = 0;
        o.connect(g).connect(this.m.near);
        o.start();
        return [o, g] as const;
      },
      [a, ga] = osc("triangle"),
      [b, gb] = osc("sine");
    this.whine = { a, b, ga, gb };
    const under = c.createGain();
    under.gain.value = 0.1;
    const thin = c.createBiquadFilter();
    thin.type = "highpass";
    thin.frequency.value = 150;
    this.road.connect(thin).connect(under).connect(this.m.near);
    const bed = (type: BiquadFilterType, f: number, q: number) => {
      const s = c.createBufferSource(),
        fl = c.createBiquadFilter(),
        g = c.createGain();
      s.buffer = this.m.noise;
      s.loop = true;
      s.start(0, Math.random() * 3);
      fl.type = type;
      fl.frequency.value = f;
      fl.Q.value = q;
      g.gain.value = 0;
      s.connect(fl).connect(g).connect(this.m.near);
      return { g, f: fl };
    };
    this.tyre = bed("bandpass", 600, 0.5);
    this.hiss = bed("highpass", 2600, 0.3);
    this.wind = bed("bandpass", 500, 0.45);
    this.skid = bed("bandpass", 1050, 9);
    this.drag = bed("bandpass", 3100, 14);
    this.ready = true;
  }
  /** The recordings have arrived. */
  feed(pcm: Float32Array, marks: number[], scale: number, from: number) {
    const p = pcm.slice();
    this.engine?.port.postMessage({ pcm: p, marks, scale, from }, [p.buffer]);
    this.fed = true;
  }
  private fed = false;
  ride(r: Running, open: number, dt: number) {
    if (!this.ready) return;
    const c = this.m.ctx,
      t = c.currentTime,
      to = (p: AudioParam, v: number, k = 0.04) => p.setTargetAtTime(v, t, k),
      v = Math.abs(r.speed),
      par = (n: AudioWorkletNode, k: string) => n.parameters.get(k)!;
    if (r.engineOn !== this.on && this.fed) {
      this.on = r.engineOn;
      if (this.on) {
        this.caught = t + (this.m.play("starter", { gain: 0.32 }) ? 0.86 : 0);
      } else if (t > 1) this.m.play("stand", { when: 0.45, gain: 0.35 });
    }
    const alive = this.on && t >= this.caught;
    if (alive) this.ran = true;
    if (!this.on && r.rpm < 500) this.ran = false;
    const first = alive ? 1 - sat((t - this.caught) / 0.7) : 0,
      pull = smooth(0.05, 0.6, r.load);
    // a belt drive: the clutch bites low, the revs climb with the speed, and nothing ever stands perfectly still
    this.t += dt;
    const drift = 1 + (noise1(this.t * 3.1) - 0.5) * 0.022 + (noise1(this.t * 11) - 0.5) * 0.03 * r.rattle,
      rpm = this.on ? Math.max(900, r.rpm * lerp(1, 0.8 + 0.3 * smooth(0, 19, v), pull) * drift * (1 + first * 0.25)) : r.rpm;
    // letting go at speed: unburnt petrol goes off in the pipe
    const fall = (this.was - r.load) / Math.max(dt, 1e-3);
    this.was = r.load;
    if (fall > 1.2 && r.rpm > 3800) this.pop = 1;
    this.pop *= Math.exp(-dt / 0.55);
    if (r.load > 0.3) this.pop = 0;
    to(par(this.engine!, "rpm"), rpm, 0.02);
    to(par(this.engine!, "load"), r.engineOn ? clamp(r.load * 1.15 + first * 0.4, 0, 1) : 0, 0.03);
    to(par(this.engine!, "pop"), alive ? this.pop * smooth(2600, 4200, rpm) : 0, 0.01);
    const push = clamp(r.load, 0, 1),
      fast = smooth(1500, 7000, rpm);
    to(
      this.level.gain,
      alive || (this.ran && !this.on) ? LEVEL * lerp(0.74, 0.72, fast) * lerp(0.64, 0.84, push) * smooth(500, 1100, rpm) : 0,
      alive ? 0.05 : 0.03,
    );
    to(this.clatter.gain, alive ? LEVEL * (0.052 + 0.07 * fast + 0.06 * push) : 0);
    to(this.bite.gain, 0.16 + 0.26 * push);
    to(this.chest.gain, 4 + 4 * push);
    to(this.chest.frequency, 235 - 75 * push);
    to(this.tone.frequency, 1500 + 2600 * fast + 5200 * push);
    to(this.bright.gain, -2 + 3.5 * push + 2 * fast);
    const spin = this.on ? smooth(2200, 6000, rpm) : 0;
    to(this.whine.a.frequency, 210 + rpm * 0.128 + v * 9);
    to(this.whine.ga.gain, 0.0032 * spin * (0.5 + push));
    to(this.whine.b.frequency, 60 + v * 66);
    to(this.whine.gb.gain, 0.0038 * smooth(2, 9, v) * (1 - push * 0.75));
    const stones = r.surface === "sampietrini" ? 1 : r.surface === "travertine" ? 0.4 : 0;
    to(par(this.road!, "speed"), v, 0.03);
    to(par(this.road!, "stones"), stones * smooth(0.3, 3, v), 0.05);
    to(par(this.road!, "rough"), stones ? 0 : (r.surface === "asphalt" || r.surface === "sidewalk" ? 0.3 : 0.9) * smooth(1, 8, v), 0.05);
    const soft = r.surface === "grass" || r.surface === "dirt" ? 1 : 0;
    to(this.tyre.g.gain, (0.11 + soft * 0.12) * smooth(0.5, 18, v) * (1 - stones * 0.3));
    to(this.tyre.f.frequency, 420 + v * 34 + soft * 900);
    to(this.hiss.g.gain, 0.09 * r.wet * smooth(1, 13, v));
    to(this.hiss.f.frequency, 3400 - v * 60);
    to(this.wind.g.gain, 0.3 * (v / 21) ** 2 * lerp(0.6, 1, open));
    to(this.wind.f.frequency, 320 + v * 30);
    to(this.skid.g.gain, 0.3 * r.skid * smooth(1.5, 7, v) * (1 - r.wet * 0.7));
    to(this.skid.f.frequency, 820 + v * 24 + r.skid * 160);
    to(this.drag.g.gain, 0.05 * (r.braking ?? 0) * smooth(0.2, 1.4, v) * smooth(4.5, 1.5, v));
    to(this.drag.f.frequency, 2700 + v * 160);
  }
}
