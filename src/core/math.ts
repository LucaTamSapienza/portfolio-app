export const TAU = Math.PI * 2;
export const clamp = (v: number, lo: number, hi: number) => (v < lo ? lo : v > hi ? hi : v);
export const sat = (v: number) => clamp(v, 0, 1);
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const invLerp = (a: number, b: number, v: number) => sat((v - a) / (b - a));
export const smooth = (a: number, b: number, v: number) => {
  const t = invLerp(a, b, v);
  return t * t * (3 - 2 * t);
};
/** Frame-rate independent approach: `rate` is how fast, in 1/s. */
export const damp = (a: number, b: number, rate: number, dt: number) => b + (a - b) * Math.exp(-rate * dt);
export const wrap = (a: number) => {
  a = (a + Math.PI) % TAU;
  return a < 0 ? a + Math.PI : a - Math.PI;
};
export const dampAngle = (a: number, b: number, rate: number, dt: number) => a + wrap(b - a) * (1 - Math.exp(-rate * dt));
export const approach = (v: number, target: number, step: number) => (v < target ? Math.min(target, v + step) : Math.max(target, v - step));

/** Damped spring, integrated semi-implicitly. `freq` in Hz, `zeta` 1 is critical. */
export class Spring {
  v = 0;
  constructor(
    public x = 0,
    public freq = 2,
    public zeta = 0.5,
  ) {}
  step(target: number, dt: number, push = 0) {
    const w = TAU * this.freq,
      n = Math.max(1, Math.ceil(dt * this.freq * 12)),
      h = dt / n;
    for (let i = 0; i < n; i++) {
      this.v += (w * w * (target - this.x) - 2 * this.zeta * w * this.v + push) * h;
      this.x += this.v * h;
    }
    return this.x;
  }
  set(x: number) {
    this.x = x;
    this.v = 0;
  }
}

/** Small deterministic random generator: the same seed always draws the same street. */
export function rng(seed: number) {
  let a = seed >>> 0 || 1;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const hash = (n: number) => {
  const s = Math.sin(n) * 43758.5453;
  return s - Math.floor(s);
};
/** Smooth value noise in one and two dimensions, 0 to 1. */
export const noise1 = (x: number) => {
  const i = Math.floor(x),
    f = x - i,
    u = f * f * (3 - 2 * f);
  return lerp(hash(i * 12.9898), hash((i + 1) * 12.9898), u);
};
export const noise2 = (x: number, y: number) => {
  const i = Math.floor(x),
    j = Math.floor(y),
    f = x - i,
    g = y - j,
    u = f * f * (3 - 2 * f),
    v = g * g * (3 - 2 * g);
  const h = (a: number, b: number) => hash(a * 127.1 + b * 311.7);
  return lerp(lerp(h(i, j), h(i + 1, j), u), lerp(h(i, j + 1), h(i + 1, j + 1), u), v);
};
