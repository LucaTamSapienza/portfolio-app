// A real piano, fourteen notes of it. The others are its neighbours, tuned by at most two semitones.
import type { Mixer } from "./mixer.ts";

const KEYS = [36, 42, 48, 54, 60, 62, 64, 66, 68, 70, 72, 76, 80, 84];
export class Piano {
  constructor(readonly m: Mixer) {}
  /** `vel` 0 to 1: softer notes are also darker, as they are under a finger. */
  note(midi: number, vel = 0.7, when = 0, gain = 1) {
    const c = this.m.ctx,
      k = KEYS.reduce((a, b) => (Math.abs(b - midi) < Math.abs(a - midi) ? b : a)),
      lp = c.createBiquadFilter(),
      t = c.currentTime + when;
    lp.type = "lowpass";
    lp.Q.value = 0.3;
    lp.frequency.setValueAtTime(700 + 11000 * vel ** 1.6, t);
    lp.connect(this.m.near);
    const p = this.m.play(`piano_${k}`, { rate: 2 ** ((midi - k) / 12), gain: 0.62 * gain * (0.22 + 0.78 * vel ** 1.3), when, to: lp });
    if (p) p.source.onended = () => lp.disconnect();
    return !!p;
  }
  /** The end of the day, on the terrace, while the arches light up: two chords, and one more note that does not hurry. */
  finale() {
    // F with its ninth left open, then C over E: nothing resolves too loudly
    const bar: [number, number, number][] = [
      [0, 41, 0.42],
      [0.05, 53, 0.34],
      [0.62, 60, 0.36],
      [1.18, 67, 0.4],
      [1.74, 69, 0.36],
      [2.9, 72, 0.44],
      [3.75, 67, 0.3],
      [5.4, 40, 0.4],
      [5.46, 52, 0.32],
      [6.02, 60, 0.34],
      [6.6, 67, 0.38],
      [7.2, 71, 0.4],
      [8.5, 74, 0.42],
      [9.5, 72, 0.32],
      [11.6, 41, 0.36],
      [11.66, 48, 0.28],
      [12.3, 57, 0.3],
      [12.9, 64, 0.34],
      [13.6, 67, 0.32],
      [15.0, 76, 0.36],
      [16.4, 74, 0.26],
      [18.3, 36, 0.36],
      [18.36, 43, 0.28],
      [19.0, 55, 0.28],
      [19.7, 64, 0.3],
      [20.6, 67, 0.28],
      [22.2, 72, 0.3],
      [24.6, 84, 0.16],
    ];
    for (const [t, n, v] of bar) this.note(n, v * (0.94 + this.m.r() * 0.12), t + 0.5 + this.m.r() * 0.018, 1.05);
  }
}
