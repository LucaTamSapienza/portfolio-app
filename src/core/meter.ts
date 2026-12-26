// A light meter: a stamp-sized copy of the picture, read back a few times a second, tells how much light the eye is getting.
import {
  DataUtils,
  HalfFloatType,
  NearestFilter,
  NodeMaterial,
  type PerspectiveCamera,
  QuadMesh,
  RenderTarget,
  Vector2,
  Vector3,
  type WebGPURenderer,
} from "three/webgpu";
import * as TSL from "three/tsl";
import { clamp, damp } from "./math.ts";

const { dot, float, log2, max, uniform, uv, vec2, vec3, vec4 } = TSL as any;
type N = any;
const W = 32,
  H = 18;

export class Meter {
  /** Middle brightness of the picture before exposure. Null until something has been read. */
  level: number | null = null;
  /** How bright the brightest walls are, before exposure: one part of the picture in fifteen is brighter than this. */
  bright = 0;
  /** How bright the picture is behind the words in the two corners at the top, before exposure: left, right. */
  readonly corners: [number, number] = [0, 0];
  private target = new RenderTarget(W, H, { type: HalfFloatType, depthBuffer: false, minFilter: NearestFilter, magFilter: NearestFilter });
  private quad: QuadMesh;
  private mat = new NodeMaterial();
  private wait = 0;
  private busy = false;
  private gain = 1;
  private fresh = true;
  private up = false;
  /** A reading that was on its way when the scene changed belongs to the old one. */ private turn = 0;
  constructor() {
    this.quad = new QuadMesh(this.mat);
  }
  /** A point of the world somebody is about to talk about. */
  readonly aim = new Vector3();
  /** Is anybody asking? */ asks = false;
  /** Can it be seen from here, or is there a wall in between? Null until the picture has been looked at. */ sees: boolean | null = null;
  private at = uniform(new Vector2()) as N;
  private deep: N = null;
  private p = new Vector3();
  /** Sixteen taps for every pixel of the stamp, averaged as film would: in stops. `deep`: how many metres in front of the eye the picture is at a point of it. */
  watch(t: N, deep: ((at: N) => N) | null) {
    let sum: N = float(0);
    for (let i = 0; i < 4; i++)
      for (let j = 0; j < 4; j++)
        sum = sum.add(
          log2(max(dot(t.sample(uv().add(vec2((i - 1.5) / 4 / W, (j - 1.5) / 4 / H))).rgb, vec3(0.2126, 0.7152, 0.0722)), 1e-4)),
        );
    this.deep = deep;
    const around: [number, number][] = [
      [0, 0],
      [0.004, 0.003],
      [-0.004, 0.003],
      [0.004, -0.007],
      [-0.004, -0.007],
    ];
    this.mat.fragmentNode = vec4(
      sum.div(16),
      deep ? around.reduce((m: N, [x, y]) => max(m, deep(this.at.add(vec2(x, y)))), float(0)) : 0,
      0,
      1,
    );
    this.mat.needsUpdate = true;
  }
  /** The stamp is drawn, nobody reads it: rehearsals. */
  blind = false;
  /** After a cut the eye has already got used to the new light. */
  reset() {
    this.fresh = true;
    this.level = null;
    this.turn++;
  }
  /** Somebody asks about another point: what was known of the last one is not worth anything. */
  ask(p: { x: number; y: number; z: number } | null) {
    if (!p) {
      this.asks = false;
      this.sees = null;
      return;
    }
    if (!this.asks || this.aim.distanceToSquared(this.p.set(p.x, p.y, p.z)) > 1) {
      this.asks = true;
      this.sees = null;
      this.wait = Math.min(this.wait, 1);
      this.asked++;
    }
    this.aim.set(p.x, p.y, p.z);
  }
  private asked = 0;
  read(r: WebGPURenderer, camera: PerspectiveCamera) {
    if (this.busy || this.wait-- > 0) return;
    this.wait = 6;
    this.busy = true;
    const about = this.asked,
      q = this.p.copy(this.aim).applyMatrix4(camera.matrixWorldInverse),
      far = -q.z;
    q.applyMatrix4(camera.projectionMatrix);
    const inside = this.asks && !!this.deep && far > 0 && Math.abs(q.x) < 1 && Math.abs(q.y) < 1;
    if (inside) this.at.value.set(q.x * 0.5 + 0.5, 0.5 - q.y * 0.5);
    this.up = !(r.backend as any).isWebGPUBackend;
    const turn = this.turn,
      t = r.getRenderTarget(),
      m = r.getMRT();
    r.setMRT(null);
    r.setRenderTarget(this.target);
    this.quad.render(r);
    r.setRenderTarget(t);
    r.setMRT(m);
    if (this.blind) {
      this.busy = false;
      this.wait = 0;
      return;
    }
    void (r.readRenderTargetPixelsAsync(this.target, 0, 0, W, H) as Promise<Uint16Array>)
      .then(
        (px) => {
          if (turn !== this.turn) return;
          if (this.asks && about === this.asked && this.deep)
            this.sees = inside && DataUtils.fromHalfFloat(px[1]) > far - 0.35 - far * 0.02;
          // the rider and the road ahead count more, lamps and black corners do not count at all
          const v: [number, number][] = [],
            top: [number[], number[]] = [[], []];
          for (let y = 0; y < H; y++)
            for (let x = 0; x < W; x++) {
              const s = DataUtils.fromHalfFloat(px[(y * W + x) * 4]),
                a = (x + 0.5) / W - 0.5,
                b = ((this.up ? H - 1 - y : y) + 0.5) / H - 0.62;
              if (b + 0.62 < 0.25 && Math.abs(a) > 0.08) top[a < 0 ? 0 : 1].push(s);
              v.push([s, Math.exp(-(a * a * 5 + b * b * 9))]);
            }
          // not the middle: a pale sky between two black trees is what makes words disappear, and so does a single lamp
          for (const k of [0, 1] as const) {
            const t = top[k].sort((a, b) => a - b);
            const at = (q: number) => 2 ** t[Math.floor(t.length * q)];
            this.corners[k] = Math.max(at(0.9), at(0.97) * 0.9);
          }
          v.sort((a, b) => a[0] - b[0]);
          this.bright = 2 ** v[Math.floor(v.length * 0.93)][0];
          const all = v.reduce((s, q) => s + q[1], 0);
          let seen = 0,
            sum = 0,
            w = 0;
          for (const [s, k] of v) {
            seen += k;
            if (seen > all * 0.08 && seen < all * 0.86) {
              sum += s * k;
              w += k;
            }
          }
          this.level = 2 ** (sum / Math.max(w, 1e-6));
        },
        () => {},
      )
      .finally(() => {
        this.busy = false;
      });
  }
  /** How much to open or close the eye, given the exposure somebody chose for the place and how bright they like it. `most`: as far as a wall in the sun may go.
   *  From the shade of a street the eye opened so much that the paint at the end of it, in full sun, was washed out: a photographer keeps the wall and lets the shade be dark. */
  adapt(dt: number, exposure: number, key: number, most = Infinity, strength = 0.55) {
    if (this.level === null) return this.gain;
    const want = clamp(
      Math.min((key / Math.max(this.level * exposure, 1e-4)) ** strength, most / Math.max(this.bright * exposure, 1e-4)),
      0.55,
      2.4,
    );
    if (this.fresh) {
      this.gain = want;
      this.fresh = false;
    } else this.gain = Math.exp(damp(Math.log(this.gain), Math.log(want), want > this.gain ? 1.3 : 3.2, dt));
    return this.gain;
  }
}
