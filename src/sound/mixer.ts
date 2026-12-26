// The desk: where every sound goes, the rooms it can be in, and the files it comes from.
import { clamp, lerp, rng, smooth } from "../core/math.ts";
import BANK from "./bank.json";

export type FileName = keyof typeof BANK.files;
/** Whoever listens, and which way they look (yaw as in the game: along sin, cos). */
export interface Ears {
  x: number;
  y: number;
  z: number;
  yaw: number;
}
export interface Play {
  gain?: number;
  rate?: number;
  /** Seconds from now. */ when?: number;
  to?: AudioNode;
  /** Somewhere in the world. */ at?: { x: number; y?: number; z: number };
  /** Metres at which it has lost half of its strength. */ half?: number;
  from?: number;
  dur?: number;
  fade?: number;
}
const clips = BANK.clips as unknown as Record<string, [FileName, number, number]>;

export class Mixer {
  /** Muted or not lives here. */
  readonly out: GainNode;
  /** The scooter, hands and feet: what the walls send back. */
  readonly near: GainNode;
  /** Everything outside. Tunnels shut it. */
  readonly air: GainNode;
  readonly noise: AudioBuffer;
  readonly ears: Ears = { x: 0, y: 0, z: 0, yaw: 0 };
  private shut: BiquadFilterNode;
  private rooms: { in: GainNode; rev: ConvolverNode; on: boolean; amount: number }[] = [];
  private files = new Map<FileName, { buffer: AudioBuffer; from: number }>();
  private asked = new Map<FileName, Promise<void>>();
  private last = new Map<string, string>();
  private kin = new Map<string, string[]>();
  readonly r = rng(20261225);
  constructor(
    readonly ctx: BaseAudioContext,
    readonly base = "/assets/sound/",
  ) {
    const c = ctx;
    this.out = c.createGain();
    const lim = c.createDynamicsCompressor();
    lim.threshold.value = -9;
    lim.knee.value = 6;
    lim.ratio.value = 12;
    lim.attack.value = 0.002;
    lim.release.value = 0.16;
    const trim = c.createGain();
    trim.gain.value = 0.8;
    this.out.connect(lim).connect(trim).connect(c.destination);
    this.near = c.createGain();
    this.near.connect(this.out);
    this.air = c.createGain();
    this.shut = c.createBiquadFilter();
    this.shut.type = "lowpass";
    this.shut.frequency.value = 20000;
    this.shut.Q.value = 0.3;
    this.air.connect(this.shut).connect(this.out);
    // pink noise, the paint of tyres and wind
    const n = Math.floor(c.sampleRate * 4),
      d = (this.noise = c.createBuffer(1, n, c.sampleRate)).getChannelData(0);
    let a = 0,
      b = 0,
      e = 0;
    for (let i = 0; i < n; i++) {
      const w = this.r() * 2 - 1;
      a = 0.99765 * a + w * 0.099046;
      b = 0.963 * b + w * 0.2965164;
      e = 0.57 * e + w * 1.0526913;
      d[i] = (a + b + e + w * 0.1848) * 0.16;
    }
  }
  /** Two rooms: a narrow street, short and hard, and the tunnel, long and warm. Built a slice at a time, so no frame waits for them. */
  async build() {
    const c = this.ctx,
      sr = c.sampleRate,
      rest = () => new Promise<void>((r) => setTimeout(r, 0));
    const room = async (
      seconds: number,
      draw: (t: number, k: number, noise: () => number) => number,
      warm: number,
      low = 120,
      chest = 0,
    ) => {
      const n = Math.floor(sr * seconds),
        b = c.createBuffer(2, n, sr);
      for (let k = 0; k < 2; k++) {
        const d = b.getChannelData(k);
        for (let i = 0; i < n; i++) {
          d[i] = draw(i / sr, k, () => this.r() * 2 - 1);
          if (i % 12000 === 11999) await rest();
        }
      }
      const g = c.createGain(),
        rev = c.createConvolver(),
        lp = c.createBiquadFilter();
      rev.buffer = b;
      g.gain.value = 0;
      lp.type = "lowpass";
      lp.frequency.value = warm;
      const hp = c.createBiquadFilter();
      hp.type = "highpass";
      hp.frequency.value = low;
      hp.Q.value = 0.5;
      const mid = c.createBiquadFilter();
      mid.type = "peaking";
      mid.frequency.value = 680;
      mid.Q.value = 0.55;
      mid.gain.value = chest;
      g.connect(hp).connect(mid).connect(rev).connect(lp).connect(this.out);
      this.rooms.push({ in: g, rev, on: false, amount: 0 });
    };
    // walls four and seven metres away on the two sides, then what is left bouncing between them
    const taps = [
      [0.0235, 0.8],
      [0.041, 0.62],
      [0.0605, 0.42],
      [0.083, 0.34],
      [0.104, 0.24],
      [0.131, 0.17],
    ];
    let l = [0, 0];
    await room(
      0.7,
      (t, k, w) => {
        l[k] += (w() - l[k]) * lerp(0.75, 0.2, clamp(t / 0.5, 0, 1));
        let y = t > 0.012 ? l[k] * 0.16 * Math.exp(-t * 11) : 0;
        for (const [at, g] of taps) {
          const d = t - at * (k ? 1.13 : 1);
          if (d >= 0 && d < 0.0016) y += g * l[k] * 1.6;
        }
        return y;
      },
      6500,
    );
    const lo = [0, 0],
      mid = [0, 0],
      hi = [0, 0];
    await room(
      3.4,
      (t, k, w) => {
        const x = w();
        lo[k] += (x - lo[k]) * 0.035;
        mid[k] += (x - mid[k]) * 0.16;
        hi[k] += (x - hi[k]) * 0.6;
        const rise = smooth(0.004, 0.05, t) * 0.75 + 0.25;
        return (
          rise *
          (lo[k] * 1.5 * Math.exp(-t * 1.55) + (mid[k] - lo[k]) * 0.8 * Math.exp(-t * 2.15) + (hi[k] - mid[k]) * 0.42 * Math.exp(-t * 5.2))
        );
      },
      5200,
      210,
      9,
    ); // a real tunnel sings between 400 and 1000 Hz, not underneath
  }
  /** `open` 1 under the sky, 0 deep inside. `narrow` 1 between close walls. */
  space(open: number, narrow: number) {
    const t = this.ctx.currentTime,
      set = (k: number, v: number) => {
        const r = this.rooms[k];
        if (!r) return;
        if (v > 0.004 && !r.on) {
          this.near.connect(r.in);
          r.on = true;
        } else if (v <= 0.004 && r.on && r.amount < 0.004) {
          this.near.disconnect(r.in);
          r.on = false;
        }
        r.amount += (v - r.amount) * 0.05;
        r.in.gain.setTargetAtTime(v, t, 0.12);
      };
    set(0, 0.5 * narrow * open);
    set(1, 0.42 * (1 - open));
    this.shut.frequency.setTargetAtTime(lerp(260, 20000, open ** 2.2), t, 0.12);
    this.air.gain.setTargetAtTime(lerp(0.0, 1, Math.min(1, open * 1.15)), t, 0.15);
  }

  /** A file of clips. Asked once, decoded away from the page; if it is missing the world is simply quieter. */
  load(name: FileName) {
    let p = this.asked.get(name);
    if (!p)
      this.asked.set(
        name,
        (p = (async () => {
          const r = await fetch(this.base + BANK.files[name]);
          if (!r.ok || /html/.test(r.headers.get("content-type") ?? "")) return;
          const buffer = await this.ctx.decodeAudioData(await r.arrayBuffer());
          // browsers disagree on the silence that AAC adds in front: a tick at a known place tells where the file really begins
          const d = buffer.getChannelData(0),
            n = Math.min(d.length, buffer.sampleRate * 0.16);
          let top = 0,
            at = 0;
          for (let i = 0; i < n; i++)
            if (Math.abs(d[i]) > top) {
              top = Math.abs(d[i]);
              at = i;
            }
          this.files.set(name, { buffer, from: top > 0.1 ? at / buffer.sampleRate - BANK.tick : 0 });
        })().catch(() => {
          /* silence is better than an error */
        })),
      );
    return p;
  }
  raw(name: FileName) {
    return this.files.get(name) ?? null;
  }
  has(clip: string) {
    const c = clips[clip];
    return !!c && this.files.has(c[0]);
  }
  /** One of `name_1`, `name_2`…, never the same twice in a row. */
  one(name: string): string {
    let k = this.kin.get(name);
    if (!k)
      this.kin.set(
        name,
        (k = Object.keys(clips).filter((c) => c === name || (c.startsWith(name + "_") && /^\d+$/.test(c.slice(name.length + 1))))),
      );
    if (k.length < 2) return k[0] ?? name;
    let c = "";
    do c = k[Math.floor(this.r() * k.length)];
    while (c === this.last.get(name));
    this.last.set(name, c);
    return c;
  }
  clip(name: string) {
    const c = clips[name],
      f = c && this.files.get(c[0]);
    return f ? { buffer: f.buffer, from: f.from + c[1], dur: c[2] } : null;
  }
  /** Plays a clip once. Returns null when it is not here (yet). */
  play(name: string, o: Play = {}) {
    const k = this.clip(this.one(name));
    if (!k) return null;
    const c = this.ctx,
      t = c.currentTime + (o.when ?? 0),
      s = c.createBufferSource(),
      g = c.createGain(),
      rate = o.rate ?? 1,
      off = o.from ?? 0,
      dur = Math.min(o.dur ?? 1e9, k.dur - off);
    s.buffer = k.buffer;
    s.playbackRate.value = rate;
    const v = o.gain ?? 1,
      len = dur / rate,
      f = Math.min(o.fade ?? 0.004, len / 2);
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(v, t + f);
    g.gain.setValueAtTime(v, t + len - f);
    g.gain.linearRampToValueAtTime(0, t + len);
    s.connect(g);
    let spot: Spot | null = null;
    if (o.at) {
      spot = new Spot(this, o.at.x, o.at.y ?? 1.5, o.at.z, o.half ?? 12);
      g.connect(spot.in);
      s.onended = () => spot!.free();
    } else g.connect(o.to ?? this.near);
    s.start(t, k.from + off, dur + 0.02);
    return { source: s, gain: g, spot, until: t + len };
  }
}

/** A place in the world that makes a sound: left or right, near or far, in front or behind. */
export class Spot {
  static all = new Set<Spot>();
  readonly in: GainNode;
  private lp: BiquadFilterNode;
  private pan: StereoPannerNode;
  near = 0;
  dist = 0;
  constructor(
    readonly m: Mixer,
    public x: number,
    public y: number,
    public z: number,
    public half = 12,
    to: AudioNode = m.air,
  ) {
    const c = m.ctx;
    this.in = c.createGain();
    this.lp = c.createBiquadFilter();
    this.lp.type = "lowpass";
    this.lp.Q.value = 0.2;
    this.pan = c.createStereoPanner();
    this.in
      .connect(this.lp)
      .connect((this.vol = c.createGain()))
      .connect(this.pan)
      .connect(to);
    this.set(true);
    Spot.all.add(this);
  }
  private vol: GainNode;
  /** Follows the ears. Air takes the high notes first, and a head hides what is behind. */
  set(now = false) {
    const e = this.m.ears,
      dx = this.x - e.x,
      dy = this.y - e.y,
      dz = this.z - e.z,
      d = (this.dist = Math.hypot(dx, dy, dz)),
      s = Math.sin(e.yaw),
      c = Math.cos(e.yaw),
      ahead = (dx * s + dz * c) / Math.max(d, 0.5),
      right = (-dx * c + dz * s) / Math.max(d, 0.5),
      t = this.m.ctx.currentTime;
    this.near = 1 / (1 + (d / this.half) ** 1.7);
    const cut = clamp(19000 * Math.exp(-d / 85) * (ahead < 0 ? 1 + ahead * 0.45 : 1), 500, 19000),
      p = clamp(right * smooth(0, 4, d) * 0.85, -0.85, 0.85);
    if (now) {
      this.vol.gain.value = this.near;
      this.lp.frequency.value = cut;
      this.pan.pan.value = p;
    } else {
      this.vol.gain.setTargetAtTime(this.near, t, 0.06);
      this.lp.frequency.setTargetAtTime(cut, t, 0.08);
      this.pan.pan.setTargetAtTime(p, t, 0.06);
    }
  }
  free() {
    this.pan.disconnect();
    Spot.all.delete(this);
  }
}
