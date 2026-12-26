// Somebody else's engine: far, near, gone. The note drops as he passes because it does.
import { clamp, lerp, noise1, smooth } from "../core/math.ts";
import { Spot, type Mixer } from "./mixer.ts";

/** How each one sounds: revs per metre a second, body, loudness, and the two notes of the horn. */
const VOICES = {
  ape: { idle: 1500, rev: 330, chest: 520, open: 2600, gain: 1.15, tyre: 0.16, horn: [523, 531] },
  car: { idle: 820, rev: 120, chest: 160, open: 900, gain: 0.5, tyre: 0.5, horn: [392, 494] },
} as const;
export type VoiceName = keyof typeof VOICES;

export class Passer {
  private spot: Spot;
  private engine: AudioWorkletNode | null = null;
  private tone: BiquadFilterNode;
  private body: BiquadFilterNode;
  private level: GainNode;
  private tyre: GainNode;
  private tyreTone: BiquadFilterNode;
  private hum: OscillatorNode;
  private humG: GainNode;
  private noise: AudioBufferSourceNode;
  private t = 0;
  private was = 0;
  private v: (typeof VOICES)[VoiceName];
  constructor(
    readonly m: Mixer,
    name: VoiceName,
    feed: ((n: AudioWorkletNode) => void) | null,
  ) {
    const c = m.ctx,
      v = (this.v = VOICES[name]);
    this.spot = new Spot(m, 1e4, 0, 1e4, 11);
    this.level = c.createGain();
    this.level.gain.value = 0;
    this.tone = c.createBiquadFilter();
    this.tone.type = "lowpass";
    this.tone.frequency.value = v.open;
    this.tone.Q.value = 0.6;
    this.body = c.createBiquadFilter();
    this.body.type = "peaking";
    this.body.frequency.value = v.chest;
    this.body.Q.value = 1.1;
    this.body.gain.value = 7;
    // the same bangs as the scooter, from a smaller and angrier cylinder
    if (feed) {
      this.engine = new AudioWorkletNode(c, "engine", { numberOfInputs: 0, numberOfOutputs: 2, outputChannelCount: [1, 1] });
      feed(this.engine);
      const thin = c.createBiquadFilter();
      thin.type = "highpass";
      thin.frequency.value = name === "ape" ? 190 : 60;
      this.engine.connect(thin, 0).connect(this.body).connect(this.tone).connect(this.level);
      const rasp = c.createGain();
      rasp.gain.value = name === "ape" ? 0.09 : 0.015;
      this.engine.connect(rasp, 1).connect(this.tone);
    }
    this.level.connect(this.spot.in);
    this.noise = c.createBufferSource();
    this.noise.buffer = m.noise;
    this.noise.loop = true;
    this.tyreTone = c.createBiquadFilter();
    this.tyreTone.type = "bandpass";
    this.tyreTone.frequency.value = 760;
    this.tyreTone.Q.value = 0.5;
    this.tyre = c.createGain();
    this.tyre.gain.value = 0;
    this.noise.connect(this.tyreTone).connect(this.tyre).connect(this.spot.in);
    this.noise.start(0, 1.7);
    this.hum = c.createOscillator();
    this.hum.type = "triangle";
    this.humG = c.createGain();
    this.humG.gain.value = 0;
    this.hum.connect(this.humG).connect(this.spot.in);
    this.hum.start();
  }
  /** Where he is, how fast, how much he pulls, and how wet the road is. Once per frame. */
  at(x: number, y: number, z: number, speed: number, load: number, wet: number, dt: number) {
    const s = this.spot,
      e = this.m.ears,
      t = this.m.ctx.currentTime,
      d = Math.hypot(x - e.x, z - e.z),
      v = this.v;
    s.x = x;
    s.y = y;
    s.z = z;
    this.t += dt;
    const towards = this.was ? clamp((this.was - d) / Math.max(dt, 1e-3), -45, 45) : 0;
    this.was = d;
    const shift = 343 / (343 - towards),
      rev = (v.idle + v.rev * speed) * (0.94 + 0.12 * load) * (1 + (noise1(this.t * 2.3) - 0.5) * 0.05) * shift,
      to = (p: AudioParam, q: number, k = 0.06) => p.setTargetAtTime(q, t, k);
    if (this.engine) {
      to(this.engine.parameters.get("rpm")!, rev, 0.05);
      to(this.engine.parameters.get("load")!, 0.25 + 0.7 * load);
    }
    to(this.level.gain, v.gain * lerp(0.7, 1, load));
    to(this.tone.frequency, v.open * (0.7 + 0.5 * load));
    to(this.tyre.gain, v.tyre * smooth(0.5, 14, speed) * (1 + wet * 1.4));
    to(this.tyreTone.frequency, (620 + speed * 26 + wet * 1500) * shift);
    to(this.hum.frequency, (54 + speed * 5.5) * shift);
    to(this.humG.gain, 0.05 * smooth(1, 9, speed) * (v.tyre > 0.3 ? 1 : 0.2));
  }
  /** He answers. */
  horn(times = 1) {
    const c = this.m.ctx,
      f = c.createBiquadFilter();
    f.type = "bandpass";
    f.frequency.value = 1700;
    f.Q.value = 0.7;
    f.connect(this.spot.in);
    for (let k = 0; k < times; k++) {
      const t = c.currentTime + 0.05 + k * 0.24,
        long = k === times - 1 ? 0.26 : 0.12,
        g = c.createGain();
      g.gain.setValueAtTime(0, t);
      g.gain.linearRampToValueAtTime(0.5, t + 0.012);
      g.gain.setValueAtTime(0.5, t + long);
      g.gain.exponentialRampToValueAtTime(1e-4, t + long + 0.07);
      g.connect(f);
      for (const q of this.v.horn) {
        const o = c.createOscillator();
        o.type = "sawtooth";
        o.frequency.value = q;
        o.connect(g);
        o.start(t);
        o.stop(t + long + 0.1);
      }
    }
  }
  /** Out of earshot. The voice is kept for the next one: a worklet that is thrown away never really goes. */
  rest() {
    const t = this.m.ctx.currentTime;
    this.was = 0;
    for (const g of [this.level, this.tyre, this.humG]) g.gain.setTargetAtTime(0, t, 0.12);
    this.engine?.parameters.get("rpm")!.setTargetAtTime(0, t + 0.5, 0.05);
  }
}
