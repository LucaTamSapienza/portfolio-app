// Four levels of quality, chosen alone and corrected while you ride.
export type TierName = "low" | "medium" | "high" | "ultra";
export interface Tier {
  name: TierName;
  /** Rendered pixels per CSS pixel before temporal upscaling, and the output cap. `room`: how much sharper than planned it may get when the machine has margin.
   *  `pixels`: millions of them in the finished picture. What puts the frames together costs the same for every pixel, and on a large screen twice as dense as
   *  the eye can tell that was half of the whole frame. */
  scale: number;
  maxDpr: number;
  pixels: number;
  room: number;
  /** Milliseconds a frame may cost when the ride begins. A phone is asked for half of what it can do: it has to do it for ten minutes without getting hot. */ budget: number;
  temporal: boolean;
  ao: boolean;
  bloom: boolean;
  dof: boolean;
  shafts: boolean;
  shadow: number;
  dynShadow: number;
  cube: number;
  cubeRest: number;
  reflect: number;
  fur: number;
  lod: 0 | 1;
  crowd: number;
  aniso: number;
}
export const TIERS: Record<TierName, Tier> = {
  low: {
    name: "low",
    scale: 0.85,
    maxDpr: 2,
    pixels: 2.4,
    room: 1.4,
    budget: 8,
    temporal: false,
    ao: false,
    bloom: false,
    dof: false,
    shafts: false,
    shadow: 1024,
    dynShadow: 512,
    cube: 32,
    cubeRest: 10,
    reflect: 0.2,
    fur: 4,
    lod: 1,
    crowd: 0.25,
    aniso: 2,
  },
  medium: {
    name: "medium",
    scale: 0.85,
    maxDpr: 2,
    pixels: 3.2,
    room: 1.4,
    budget: 8,
    temporal: false,
    ao: false,
    bloom: true,
    dof: false,
    shafts: false,
    shadow: 2048,
    dynShadow: 512,
    cube: 64,
    cubeRest: 2,
    reflect: 0.3,
    fur: 8,
    lod: 1,
    crowd: 0.5,
    aniso: 4,
  },
  high: {
    name: "high",
    scale: 0.9,
    maxDpr: 2,
    pixels: 3,
    room: 1.25,
    budget: 12,
    temporal: true,
    ao: true,
    bloom: true,
    dof: false,
    shafts: false,
    shadow: 4096,
    dynShadow: 1024,
    cube: 128,
    cubeRest: 1,
    reflect: 0.34,
    fur: 18,
    lod: 0,
    crowd: 1,
    aniso: 8,
  },
  ultra: {
    name: "ultra",
    scale: 1.1,
    maxDpr: 2,
    pixels: 9,
    room: 1,
    budget: 12,
    temporal: true,
    ao: true,
    bloom: true,
    dof: true,
    shafts: true,
    shadow: 4096,
    dynShadow: 1024,
    cube: 128,
    cubeRest: 0,
    reflect: 0.6,
    fur: 26,
    lod: 0,
    crowd: 1,
    aniso: 16,
  },
};

export function guessTier(webgpu: boolean): TierName {
  const q = new URLSearchParams(location.search).get("q") as TierName | null;
  if (q && q in TIERS) return q;
  const phone = matchMedia("(pointer: coarse)").matches && Math.min(screen.width, screen.height) < 900;
  const cores = navigator.hardwareConcurrency || 4,
    mem = (navigator as any).deviceMemory ?? 8;
  if (phone) return webgpu && cores >= 6 && mem >= 4 ? "medium" : "low";
  if (!webgpu) return cores >= 8 ? "medium" : "low";
  return cores >= 8 ? "high" : "medium";
}

/** The same guess before the graphics card has answered, for whoever has files to send for. */
export const likelyTier = () => TIERS[guessTier("gpu" in navigator && !new URLSearchParams(location.search).has("webgl"))];

/** Watches the frame time. First the picture gets a little softer, then the extras go, one level at a time. It gets sharper only when the graphics
 *  card says it has time to spare: a screen that waits for its turn always looks punctual, and proves nothing. */
export class Governor {
  private slow = 0;
  private fine = 0;
  private avg = 16;
  private hold = 3;
  private thrift = 0;
  /** Extra resolution factor. */
  factor = 1;
  floor = 0.55;
  room = 1;
  budget = 12;
  /** Milliseconds of work in a frame, 0 while nobody knows. */
  cost = 0;
  /** Where to start from, given what a frame costs at the planned sharpness: well inside the budget, there is time to rise. */
  begin(ms: number) {
    const k = Math.sqrt(this.budget / ms);
    this.factor = k > 1 ? Math.min(1.1, this.room, k) : k > 0.96 ? 1 : Math.max(0.6, k);
    return this.factor;
  }
  sample(ms: number, dt: number, target = 16.7): number | null {
    if (ms > 200) return null;
    this.avg += (ms - this.avg) * 0.05;
    if ((this.hold -= dt) > 0) return null;
    // Late because the graphics card is: a little every time, before anybody sees it stumble. A screen held back to save the battery is late too, and there a softer picture is no help
    const full = this.cost > target,
      late = this.avg > target * (full ? 1.03 : 1.22) && !(this.cost && this.cost < target * 0.8);
    if (late) {
      this.slow += dt;
      this.fine = 0;
    } else if (this.avg < target * 1.06) {
      this.fine += dt;
      this.slow = 0;
    } else this.slow = this.fine = 0;
    if (this.slow > (full ? 0.7 : 1.2)) {
      this.slow = 0;
      this.hold = full ? 0.8 : 1.2;
      const much = this.avg > target * 1.22 ? 0.12 : 0.06;
      if (this.factor > (this.thrift < 3 ? 0.74 : this.floor)) {
        this.factor = Math.max(this.floor, this.factor - much);
        return null;
      }
      if (this.thrift < 3) return ++this.thrift;
    }
    const more = Math.min(this.room, this.factor + 0.06),
      spare = this.cost ? this.cost * (more / this.factor) ** 2 < target * 0.6 : more <= 1;
    if (this.fine > (this.cost ? 4 : 8) && more > this.factor && spare) {
      this.fine = 0;
      this.hold = 2;
      this.factor = more;
    }
    return null;
  }
}
