// Everything you hear. The engine is a small physical idea of a single cylinder: one bang every two turns, a pipe, a muffler.
import { clamp, lerp, smooth } from "./math.ts";

const ENGINE = `
class Single extends AudioWorkletProcessor {
  static get parameterDescriptors() { return [{ name: "rpm", defaultValue: 0 }, { name: "load", defaultValue: 0 }]; }
  constructor() { super(); this.ph = 0; this.rev = 0; this.env = 0; this.thump = 0; this.tph = 0; this.amp = 1; this.jit = 1; this.a = [0, 0]; this.b = [0, 0]; this.c = [0, 0]; this.lp = 0; this.lp2 = 0; this.hp = 0; this.tick = 0; this.seed = 1; }
  rnd() { this.seed = (this.seed * 1664525 + 1013904223) >>> 0; return this.seed / 2147483648 - 1; }
  res(s, x, f, q) { const w = 2 * Math.PI * f / sampleRate, r = Math.exp(-w / (2 * q)), y = x + 2 * r * Math.cos(w) * s[0] - r * r * s[1]; s[1] = s[0]; s[0] = y; return y * (1 - r); }
  process(_, outs, p) {
    const o = outs[0][0], n = o.length, R = p.rpm, L = p.load;
    for (let i = 0; i < n; i++) {
      const rpm = R.length > 1 ? R[i] : R[0], load = L.length > 1 ? L[i] : L[0];
      if (rpm < 150) { o[i] = 0; continue; }
      const f = rpm / 120, slow = Math.max(0, 1 - rpm / 4200);
      this.ph += (f * this.jit) / sampleRate; this.rev += (f * 2) / sampleRate;
      if (this.ph >= 1) { this.ph -= 1; this.jit = 1 + this.rnd() * (0.012 + 0.05 * slow); this.amp = 0.8 + 0.2 * this.rnd() * (0.4 + slow); this.env = this.amp; this.thump = this.amp; this.tph = 0; }
      if (this.rev >= 1) { this.rev -= 1; this.tick = 0.5 + 0.2 * this.rnd(); }
      this.env *= Math.exp(-1 / (sampleRate * (0.0042 + 0.004 * slow))); this.thump *= Math.exp(-1 / (sampleRate * 0.012)); this.tick *= Math.exp(-1 / (sampleRate * 0.0011)); this.tph += (62 + rpm * 0.006) / sampleRate;
      const noise = this.rnd(), bang = this.env * (0.55 + 0.45 * noise) * (0.42 + 0.75 * load) + Math.sin(6.2832 * this.tph) * this.thump * 0.7;
      const pipe = this.res(this.a, bang, 128 + rpm * 0.008, 5) * 1.5 + this.res(this.b, bang, 292 + rpm * 0.012, 6) * 0.9 + this.res(this.c, bang, 910, 4) * 0.35 * (0.4 + load) + bang * 0.25;
      const k = Math.min(0.9, (0.055 + 0.16 * load + rpm * 0.000016)); this.lp += (pipe - this.lp) * k; this.lp2 += (this.lp - this.lp2) * Math.min(0.95, k * 1.9);
      const mech = (this.tick * noise * 0.09 + noise * 0.012 * Math.min(1, rpm / 7000)), y = this.lp2 * 2.1 + mech; this.hp += (y - this.hp) * 0.0035; o[i] = Math.tanh((y - this.hp) * (1.15 + load * 0.5)) * 0.8;
    }
    return true;
  }
}
registerProcessor("single", Single);`;

export class Sound {
  ctx: AudioContext | null = null; on = true; private out!: GainNode; private dry!: GainNode; private wet!: GainNode; private bus!: GainNode;
  private engine: AudioWorkletNode | null = null; private eng!: GainNode; private noise!: AudioBuffer; private tyre!: { g: GainNode; f: BiquadFilterNode }; private setts!: { g: GainNode; f: BiquadFilterNode; lfo: OscillatorNode; amp: GainNode }; private wind!: { g: GainNode; f: BiquadFilterNode }; private rain!: GainNode; private air!: { g: GainNode; f: BiquadFilterNode }; private belt!: { o: OscillatorNode; g: GainNode }; private lastBell = 0;
  async start() {
    if (this.ctx) return; const c = (this.ctx = new AudioContext({ latencyHint: "interactive" })), t = c.currentTime;
    this.out = c.createGain(); this.out.gain.value = this.on ? 0.9 : 0; const lim = c.createDynamicsCompressor(); lim.threshold.value = -10; lim.ratio.value = 6; lim.release.value = 0.18; this.out.connect(lim).connect(c.destination);
    this.bus = c.createGain(); this.dry = c.createGain(); this.wet = c.createGain(); this.wet.gain.value = 0; this.bus.connect(this.dry).connect(this.out); const rev = c.createConvolver(); rev.buffer = this.hall(2.6); this.bus.connect(rev).connect(this.wet).connect(this.out);
    this.noise = c.createBuffer(1, c.sampleRate * 3, c.sampleRate); const d = this.noise.getChannelData(0); let b0 = 0, b1 = 0, b2 = 0; for (let i = 0; i < d.length; i++) { const w = Math.random() * 2 - 1; b0 = 0.99765 * b0 + w * 0.099046; b1 = 0.963 * b1 + w * 0.2965164; b2 = 0.57 * b2 + w * 1.0526913; d[i] = (b0 + b1 + b2 + w * 0.1848) * 0.16; }
    const bed = (type: BiquadFilterType, f: number, q = 0.7) => { const s = c.createBufferSource(), fl = c.createBiquadFilter(), g = c.createGain(); s.buffer = this.noise; s.loop = true; s.start(t, Math.random() * 2); fl.type = type; fl.frequency.value = f; fl.Q.value = q; g.gain.value = 0; s.connect(fl).connect(g).connect(this.bus); return { g, f: fl }; };
    this.tyre = bed("lowpass", 500); this.wind = bed("bandpass", 700, 0.5); this.air = bed("lowpass", 240); this.rain = bed("highpass", 1400, 0.4).g;
    const st = bed("bandpass", 420, 0.8), amp = c.createGain(), lfo = c.createOscillator(); lfo.type = "sawtooth"; lfo.frequency.value = 20; amp.gain.value = 0; lfo.connect(amp).connect(st.g.gain); lfo.start(); this.setts = { ...st, lfo, amp };
    const o = c.createOscillator(), bg = c.createGain(); o.type = "triangle"; o.frequency.value = 400; bg.gain.value = 0; o.connect(bg).connect(this.bus); o.start(); this.belt = { o, g: bg };
    this.eng = c.createGain(); this.eng.gain.value = 0.34; this.eng.connect(this.bus);
    try { const u = URL.createObjectURL(new Blob([ENGINE], { type: "text/javascript" })); await c.audioWorklet.addModule(u); this.engine = new AudioWorkletNode(c, "single", { outputChannelCount: [1] }); this.engine.connect(this.eng); } catch { /* silence is better than an error */ }
    if (c.state === "suspended") await c.resume().catch(() => {});
  }
  private hall(s: number) { const c = this.ctx!, b = c.createBuffer(2, c.sampleRate * s, c.sampleRate); for (let k = 0; k < 2; k++) { const d = b.getChannelData(k); let l = 0; for (let i = 0; i < d.length; i++) { const t = i / c.sampleRate; l += ((Math.random() * 2 - 1) - l) * lerp(0.6, 0.08, sat(t / s)); d[i] = l * Math.exp(-t * 2.6) * (t < 0.012 ? 0.2 : 1); } } return b; }
  mute(off: boolean) { this.on = !off; if (this.ctx) this.out.gain.setTargetAtTime(off ? 0 : 0.9, this.ctx.currentTime, 0.08); }
  /** Once per frame. */
  ride(r: { rpm: number; load: number; speed: number; rattle: number; surface: string; skid: number; wet: number; engineOn: boolean }, open: number, rain: number) {
    const c = this.ctx; if (!c) return; const t = c.currentTime, to = (p: AudioParam, v: number, k = 0.05) => p.setTargetAtTime(v, t, k), v = Math.abs(r.speed), setts = r.surface === "sampietrini" ? 1 : r.surface === "travertine" ? 0.35 : 0;
    if (this.engine) { to(this.engine.parameters.get("rpm")!, r.engineOn ? r.rpm : 0, 0.02); to(this.engine.parameters.get("load")!, r.load, 0.03); }
    to(this.belt.o.frequency, 180 + r.rpm * 0.11 + v * 18); to(this.belt.g.gain, r.engineOn ? 0.0035 * smooth(2000, 6000, r.rpm) : 0);
    to(this.tyre.g.gain, 0.24 * smooth(0.5, 16, v) * (1 - setts * 0.4) + r.skid * 0.12); to(this.tyre.f.frequency, 260 + v * 46 + r.skid * 900);
    to(this.setts.lfo.frequency, clamp(v / 0.11, 1, 190)); to(this.setts.g.gain, 0.16 * setts * smooth(0.4, 7, v)); to(this.setts.amp.gain, 0.15 * setts * smooth(0.4, 5, v)); to(this.setts.f.frequency, 240 + v * 26);
    to(this.wind.g.gain, 0.2 * (v / 21) ** 2 * open); to(this.wind.f.frequency, 380 + v * 40); to(this.air.g.gain, 0.06 * open); to(this.rain.gain, 0.1 * rain * open + r.wet * 0.05 * smooth(1, 12, v)); to(this.wet.gain, 0.62 * (1 - open), 0.25); to(this.dry.gain, lerp(0.75, 1, open), 0.25);
  }
  private tone(f: number, t: number, d: number, g: number, type: OscillatorType = "sine", to: AudioNode = this.bus) { const c = this.ctx!, o = c.createOscillator(), a = c.createGain(); o.type = type; o.frequency.value = f; a.gain.setValueAtTime(0, t); a.gain.linearRampToValueAtTime(g, t + 0.002); a.gain.exponentialRampToValueAtTime(1e-4, t + d); o.connect(a).connect(to); o.start(t); o.stop(t + d + 0.05); return o; }
  /** The bell on Lulù's collar. */
  /** A bolt has just struck: its voice comes `delay` seconds later. */
  thunder(_delay: number, _force = 1) {}
  bell(force = 0.5) { const c = this.ctx; if (!c || c.currentTime - this.lastBell < 0.07) return; const t = (this.lastBell = c.currentTime), k = 1 + (Math.random() - 0.5) * 0.02; for (const [f, d, g] of [[4186, 0.5, 0.02], [6930, 0.32, 0.013], [9730, 0.2, 0.008], [3010, 0.14, 0.006]]) this.tone(f * k, t, d, g * force); }
  /** One piano note, until the real piano is loaded. */
  note(midi: number, vel = 0.7, when = 0) { const c = this.ctx; if (!c) return; const t = c.currentTime + when, f = 440 * 2 ** ((midi - 69) / 12), g = c.createGain(), lp = c.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.setValueAtTime(f * (4 + vel * 6), t); lp.frequency.exponentialRampToValueAtTime(f * 1.6, t + 1.6); lp.connect(g).connect(this.bus); g.gain.value = 0.16 * vel; for (let n = 1; n <= 7; n++) this.tone(f * n * Math.sqrt(1 + 0.0004 * n * n), t, 2.6 / n ** 0.55, 0.6 / n ** 1.25, "sine", lp); const s = c.createBufferSource(); s.buffer = this.noise; const a = c.createGain(); a.gain.setValueAtTime(0.14, t); a.gain.exponentialRampToValueAtTime(1e-4, t + 0.035); s.connect(a).connect(g); s.start(t, 0.3, 0.05); }
  /** Short dry sounds: a part that clicks in, a page, a ball on the floor. */
  hit(kind: "click" | "thud" | "paper" | "ball" | "net" | "switch" | "spray", force = 1) {
    const c = this.ctx; if (!c) return; const t = c.currentTime, n = (f: number, q: number, d: number, g: number, type: BiquadFilterType = "bandpass", at = 0) => { const s = c.createBufferSource(), fl = c.createBiquadFilter(), a = c.createGain(); s.buffer = this.noise; fl.type = type; fl.frequency.value = f; fl.Q.value = q; a.gain.setValueAtTime(g * force, t + at); a.gain.exponentialRampToValueAtTime(1e-4, t + at + d); s.connect(fl).connect(a).connect(this.bus); s.start(t + at, Math.random() * 2, d + 0.05); };
    if (kind === "click") { n(2600, 3, 0.03, 0.9); n(900, 4, 0.05, 0.8, "bandpass", 0.022); this.tone(210, t + 0.02, 0.07, 0.12 * force); }
    if (kind === "switch") { n(3400, 4, 0.02, 0.8); n(1500, 5, 0.03, 0.7, "bandpass", 0.05); }
    if (kind === "thud") { this.tone(82, t, 0.18, 0.4 * force); n(300, 0.8, 0.09, 0.8, "lowpass"); }
    if (kind === "ball") { this.tone(132, t, 0.13, 0.4 * force); this.tone(264, t, 0.07, 0.14 * force); n(800, 0.7, 0.03, 0.35); }
    if (kind === "net") { n(3200, 0.9, 0.16, 0.5); n(5200, 0.8, 0.22, 0.25, "bandpass", 0.05); }
    if (kind === "paper") { n(4200, 0.5, 0.12, 0.25); n(2600, 0.6, 0.2, 0.16, "bandpass", 0.06); }
    if (kind === "spray") n(6200, 0.5, 0.35, 0.16);
  }
}
const sat = (x: number) => clamp(x, 0, 1);
