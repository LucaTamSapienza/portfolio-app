// A murmuration of books. Each one follows its seven nearest neighbours, as starlings do, and all of them circle a roost
// that never stops moving. They flap their covers: a few beats, then a glide. Six of them are close enough to be books, the others stay
// over the roofs, where they are a flock, and a few fell into the fountain long ago. When somebody asks, two come down to sit. One mesh with
// a skeleton of eight bones a book: it is drawn by the shader people already wear, and it knows where every page was a frame ago, or the picture
// rebuilt over time would eat them against the sky.
import { Bone, BufferAttribute, BufferGeometry, Color, Matrix4, Skeleton, SkinnedMesh, Vector3, type Texture } from "three/webgpu";
import { arrange, solid, type Soft } from "../core/matter.ts";
import { clamp, damp, lerp, smooth } from "../core/math.ts";
import { COVERS, coverAt, sheet, type Patch } from "./bindery.ts";

/** Half a book, open: width of a cover, half its height, half its spine, the paper on one side, how thick a board is. Metres. */
/** The covers of the ones that come close: red, ochre, green, blue, sea, brown. And how each of them leans. */
const SEEN = [2, 6, 1, 4, 12, 10],
  ROLL = [0.25, 1.35, -0.7, 2.5, -1.75, 0.9];
const W = 0.235,
  L = 0.165,
  HINGE = 0.013,
  BLOCK = 0.026,
  BOARD = 0.0045;
/** Of every book, left and right: the board, the paper that follows it late, two pages that follow even later. */
const BONES = 8;
export interface Perch {
  at: Vector3;
  /** Which way it looks once it is down. */ yaw: number;
  /** On water it floats. */ wet?: boolean;
}
export interface Roost {
  /** Middle of the cloud, how wide it is, how fast they go. */ at: Vector3;
  wide: number;
  tall: number;
  pace: number;
}

/** Bones nobody has to walk through: the flock writes where they are. */
export class Wings extends Skeleton {
  write: (m: Float32Array) => void = () => {};
  constructor(n: number) {
    const b = new Bone(),
      i = new Matrix4();
    super(Array(n).fill(b), Array(n).fill(i));
  }
  update() {
    this.write(this.boneMatrices as Float32Array);
    if (this.boneTexture) this.boneTexture.needsUpdate = true;
  }
}

export class Flock {
  readonly mesh: SkinnedMesh;
  readonly roost: Roost = { at: new Vector3(0, 20, 100), wide: 11, tall: 5, pace: 7.5 };
  /** Something large in the way: they go round it. */
  readonly shun = new Vector3(0, -99, 0);
  /** 0 a loose cloud, 1 a tight one. A question squeezes it, an empty answer throws it open. */
  tight = 0;
  /** From far away a real book is a speck: they are drawn larger than they are. */ grown = 1;
  /** Whoever looks, and how many pixels a metre is one metre away from him: a book too small to be one is not drawn. */ readonly eye =
    new Vector3();
  sharp = 900;
  /** 1 the silhouette of a bird, long wings and a short body; 0 the book it is. */ bird = 0;
  /** The others, who never come down: a cloud of their own, too far to be read. */ readonly beyond: Roost = {
    at: new Vector3(0, 34, 160),
    wide: 11,
    tall: 3.4,
    pace: 8,
  };
  readonly count: number;
  /** Where a book can sit, and whether they may. */ readonly perches: Perch[] = [];
  calm = false;
  private seat: Int8Array;
  private sat: Float32Array;
  /** Larger than life in the sky, its own size next to a cat. */ private fit: Float32Array;
  private call = 0;
  private squeeze = 0;
  private burst = 0;
  private t = 0;
  private p: Float32Array;
  private v: Float32Array;
  private up: Float32Array;
  private size: Float32Array;
  private beat: Float32Array;
  private phase: Float32Array;
  private rate: Float32Array;
  private near: Int16Array;
  private kind: Uint8Array;
  private gone: Float32Array;
  private own: Float32Array;
  private turn = 0;
  private heart = new Vector3();
  private flee = new Vector3();
  private scare = 0;
  private nextScare = 6;
  /** `close` ones that are books, `floats` that fell into the water, `far` ones that are a flock. In this order. */
  constructor(
    readonly close: number,
    readonly floats: number,
    far: number,
    map: Texture,
    readonly soft: Soft,
    /** For a phone: the same books with half the points. */ lean = false,
  ) {
    const n = (this.count = close + floats + far);
    this.p = new Float32Array(n * 3);
    this.v = new Float32Array(n * 3);
    this.up = new Float32Array(n * 3);
    this.size = new Float32Array(n);
    this.beat = new Float32Array(n);
    this.phase = new Float32Array(n);
    this.rate = new Float32Array(n);
    this.near = new Int16Array(n * 7);
    this.kind = new Uint8Array(n);
    this.gone = new Float32Array(n);
    this.seat = new Int8Array(n).fill(-1);
    this.sat = new Float32Array(n);
    this.fit = new Float32Array(n);
    this.own = new Float32Array(n);
    let s = 7;
    const rnd = () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646,
      shape = new Shape();
    for (let i = 0; i < n; i++) {
      const a = rnd() * 6.283,
        r = Math.sqrt(rnd()) * 9;
      this.p.set([Math.cos(a) * r, 20 + (rnd() - 0.5) * 6, 100 + Math.sin(a) * r], i * 3);
      this.v.set([-Math.sin(a) * 6, 0, Math.cos(a) * 6], i * 3);
      this.up[i * 3 + 1] = 1;
      this.size[i] = this.far(i) ? lerp(0.95, 1.35, rnd()) : this.wet(i) ? lerp(1.15, 1.45, rnd()) : lerp(1.15, 1.6, rnd());
      this.phase[i] = rnd() * 6.283;
      this.rate[i] = lerp(5.4, 3.1, (this.size[i] - 0.8) / 0.7);
      this.kind[i] = this.close > i ? SEEN[i % SEEN.length] : Math.floor(rnd() * COVERS);
      this.own[i] = (i < close ? [0.03, 0.98, 0.46][i % 3] : [0.04, 0.16, 0.3, 0.46][Math.floor(rnd() * 4)]) + (rnd() - 0.5) * 0.1;
      /* flat, nearly shut, half way: three ways of being open, and no two of the same next to each other */ for (let k = 0; k < 7; k++)
        this.near[i * 7 + k] = this.far(i) ? close + floats + Math.floor(rnd() * far) : Math.floor(rnd() * close);
      if (this.far(i)) {
        this.p[i * 3 + 1] += 14;
        this.p[i * 3 + 2] += 60;
      }
      shape.book(
        i * BONES,
        coverAt(this.kind[i]),
        this.wet(i) ? lerp(1.15, 1.5, rnd()) : lerp(0.75, 1.25, rnd()),
        this.far(i) ? 2 : this.wet(i) ? 1 : 0,
        rnd,
        lean,
      );
    }
    const bones = new Wings(n * BONES),
      o = (this.mesh = new SkinnedMesh(shape.done(), solid({ map, rough: 0.78, specular: 0.5, card: 0.7 }, "books")));
    bones.write = (m) => this.write(m);
    o.bindMode = "detached";
    o.bind(bones, new Matrix4());
    o.castShadow = false;
    o.receiveShadow = true;
    o.frustumCulled = false;
    o.userData.soft = soft;
    o.name = "flock";
    o.userData.shutter = 0.3;
    o.userData.fast = 0.4;
    /* thin things that turn quickly: a long shutter drew them as stairs */ o.userData.tint = new Color(1, 1, 1);
    for (let i = 0; i < 90; i++) this.step(1 / 30);
  }
  private far(i: number) {
    return i >= this.close + this.floats;
  }
  private wet(i: number) {
    return i >= this.close && !this.far(i);
  }
  /** Lays the ones that fell in where they have been floating since. Asked once, when the places on the water are known. */
  drown(at: Perch[]) {
    for (let k = 0; k < this.floats; k++) {
      const i = this.close + k,
        P = at[k % at.length],
        o = i * 3;
      this.afloat[i] = P;
      P.at.toArray(this.p, o);
      this.v[o] = Math.sin(P.yaw) * 0.01;
      this.v[o + 1] = 0;
      this.v[o + 2] = Math.cos(P.yaw) * 0.01;
      this.sat[i] = 9;
      this.beat[i] = 0;
    }
  }
  private afloat: Perch[] = [];
  /** Throws them open, as when a hawk goes through. */
  scatter() {
    this.burst = 1;
  }
  gather() {
    this.squeeze = 1;
  }
  /** The one closest to a point leaves the cloud, and says where it was. It comes back by itself later. */
  take(to: Vector3): { at: Vector3; v: Vector3; kind: number; i: number } {
    let b = 0,
      bd = Infinity;
    for (let i = 0; i < this.close; i++) {
      if (this.gone[i] || this.seat[i] >= 0) continue;
      const d = Math.hypot(this.p[i * 3] - to.x, this.p[i * 3 + 1] - to.y, this.p[i * 3 + 2] - to.z);
      if (d < bd) {
        bd = d;
        b = i;
      }
    }
    this.gone[b] = 1;
    return { at: new Vector3().fromArray(this.p, b * 3), v: new Vector3().fromArray(this.v, b * 3), kind: this.kind[b], i: b };
  }
  give(i: number, at: Vector3, v: Vector3) {
    this.gone[i] = 0;
    at.toArray(this.p, i * 3);
    v.toArray(this.v, i * 3);
  }

  update(dt: number) {
    for (let left = Math.min(dt, 0.1); left > 0; left -= 1 / 60) this.step(Math.min(left, 1 / 60));
  }
  private step(dt: number) {
    const { p, v, near, count: n } = this;
    this.t += dt;
    const t = this.t;
    this.squeeze = damp(this.squeeze, 0, 0.55, dt);
    this.burst = damp(this.burst, 0, 0.8, dt);
    const tight = clamp(this.tight + this.squeeze * 0.55, 0, 1);
    // every so often something frightens one side of it, and a dark fold runs through
    if ((this.nextScare -= dt) < 0) {
      this.nextScare = 4 + Math.random() * 6;
      this.scare = 1;
      const i = Math.floor(Math.random() * n) * 3;
      this.flee.set(p[i], p[i + 1], p[i + 2]);
    }
    this.scare = damp(this.scare, 0, 1.6, dt);
    // a few of them look for their neighbours again at every step
    for (let q = 0; q < 10; q++) {
      this.turn = (this.turn + 1) % n;
      if (!this.wet(this.turn)) this.meet(this.turn);
    }
    this.invite(dt);
    let R = this.roost,
      W = 1,
      H = 1,
      pace = 1,
      apart = 1,
      swirl = 1;
    const fly = (r: Roost, far: number) => {
      // the heart of the cloud wanders on a path that never closes, so nobody can call it a carousel
      R = r;
      W = r.wide * lerp(1, 0.62, tight) * (1 + this.burst * 1.4);
      H = r.tall * lerp(1, 0.75, tight) * (1 + this.burst);
      pace = r.pace * (1 + this.burst * 0.7 + this.squeeze * 0.25);
      apart = lerp(2.1, 1.25, tight) * lerp(1.15, 1.5, this.bird) * (1 + this.burst * 0.8) * lerp(1, 0.9, far);
      swirl = lerp(this.swirl, 0.32, far);
      const q = t + far * 31;
      this.heart.set(
        r.at.x + (Math.sin(q * 0.31) * 0.26 + Math.sin(q * 0.193 + 1.3) * 0.2) * W,
        r.at.y + (Math.sin(q * 0.43 + 0.7) * 0.6 + Math.sin(q * 0.27) * 0.4) * H,
        r.at.z + (Math.cos(q * 0.257) * 0.24 + Math.sin(q * 0.37 + 2.1) * 0.2) * W,
      );
    };
    fly(this.roost, 0);
    for (let i = 0; i < n; i++) {
      if (this.wet(i)) {
        this.drift(i);
        continue;
      }
      if (this.far(i) && R !== this.beyond) fly(this.beyond, 1);
      if (this.gone[i]) continue;
      this.fit[i] = damp(
        this.fit[i],
        this.seat[i] >= 0 &&
          Math.hypot(
            this.perches[this.seat[i]].at.x - p[i * 3],
            this.perches[this.seat[i]].at.y - p[i * 3 + 1],
            this.perches[this.seat[i]].at.z - p[i * 3 + 2],
          ) < 4
          ? 1
          : 0,
        2.5,
        dt,
      );
      if (this.seat[i] >= 0) {
        this.alight(i, dt);
        continue;
      }
      const o = i * 3,
        x = p[o],
        y = p[o + 1],
        z = p[o + 2];
      let cx = 0,
        cy = 0,
        cz = 0,
        ax = 0,
        ay = 0,
        az = 0,
        sx = 0,
        sy = 0,
        sz = 0;
      for (let k = 0; k < 7; k++) {
        const j = near[i * 7 + k] * 3,
          dx = p[j] - x,
          dy = p[j + 1] - y,
          dz = p[j + 2] - z,
          d2 = dx * dx + dy * dy + dz * dz + 1e-4;
        cx += dx;
        cy += dy;
        cz += dz;
        ax += v[j];
        ay += v[j + 1];
        az += v[j + 2];
        if (d2 < apart * apart * 2.2) {
          const f = (apart * apart) / d2;
          sx -= dx * f;
          sy -= dy * f;
          sz -= dz * f;
        }
      }
      const hx = this.heart.x - x,
        hy = this.heart.y - y,
        hz = this.heart.z - z,
        hd = Math.hypot(hx / W, (hy / H) * 1.1, hz / W),
        pull = smooth(0.35, 1.5, hd) * lerp(1.1, 1.8, tight) + 0.14;
      let fx = cx * 0.16 + (ax / 7 - v[o]) * 1.25 + sx * 1.25 + hx * pull * 0.62,
        fy = cy * 0.13 + (ay / 7 - v[o + 1]) * 1.1 + sy * 1.1 + hy * pull * 0.9,
        fz = cz * 0.16 + (az / 7 - v[o + 2]) * 1.25 + sz * 1.25 + hz * pull * 0.62;
      // round and round the point of the spear, as jackdaws go round a tower
      {
        const rx = x - R.at.x,
          rz = z - R.at.z,
          q = Math.hypot(rx, rz) + 0.4,
          k = swirl * smooth(0, 1.5, q);
        fx += ((-rz / q) * pace - v[o]) * k;
        fz += ((rx / q) * pace - v[o + 2]) * k;
        const past = this.bank - x;
        if (past > 0 && R === this.roost) fx += Math.min(past, 4) * 14;
      }
      if (this.scare > 0.03) {
        const dx = x - this.flee.x,
          dy = y - this.flee.y,
          dz = z - this.flee.z,
          d = Math.hypot(dx, dy, dz) + 0.3,
          k = (this.scare * 34) / (d * (1 + d * 0.32));
        fx += (dx / d) * k;
        fy += (dy / d) * k * 0.6;
        fz += (dz / d) * k;
      }
      if (this.burst > 0.05) {
        const dx = x - this.heart.x,
          dz = z - this.heart.z,
          d = Math.hypot(dx, dz) + 0.5;
        fx += (dx / d) * this.burst * 26;
        fz += (dz / d) * this.burst * 26;
        fy += this.burst * 11;
      }
      {
        const dx = x - this.shun.x,
          dy = y - this.shun.y,
          dz = z - this.shun.z,
          d = Math.hypot(dx, dy * 0.85, dz),
          k = 3.6 - d;
        if (k > 0) {
          fx += (dx / d) * k * 24;
          fy += (dy / d) * k * 14;
          fz += (dz / d) * k * 24;
        }
      }
      const low = 3.2 - y;
      if (low > 0) fy += low * 16;
      const f = Math.hypot(fx, fy, fz),
        most = 30;
      if (f > most) {
        fx *= most / f;
        fy *= most / f;
        fz *= most / f;
      }
      const sp = Math.hypot(v[o], v[o + 1], v[o + 2]) || 1,
        drive = (pace * (0.9 + 0.2 * Math.sin(this.phase[i] * 3)) - sp) * 2.2;
      v[o] += (fx + (v[o] / sp) * drive) * dt;
      v[o + 1] += (fy + (v[o + 1] / sp) * drive - v[o + 1] * 0.5) * dt;
      v[o + 2] += (fz + (v[o + 2] / sp) * drive) * dt;
      p[o] += v[o] * dt;
      p[o + 1] += v[o + 1] * dt;
      p[o + 2] += v[o + 2] * dt;
      // wings lean into the turn: up is where the pull comes from
      const s2 = 1 / (Math.hypot(v[o], v[o + 1], v[o + 2]) || 1),
        dx = v[o] * s2,
        dy = v[o + 1] * s2,
        dz = v[o + 2] * s2,
        al = fx * dx + fy * dy + fz * dz;
      let ux = (fx - al * dx) * 0.12,
        uy = 1 + (fy - al * dy) * 0.04,
        uz = (fz - al * dz) * 0.12;
      const ul = Math.hypot(ux, uy, uz) || 1,
        k = 1 - Math.exp(-6 * dt),
        U = this.up;
      U[o] += (ux / ul - U[o]) * k;
      U[o + 1] += (uy / ul - U[o + 1]) * k;
      U[o + 2] += (uz / ul - U[o + 2]) * k;
      // climbing and turning cost more beats than gliding down
      const work = clamp(0.35 + dy * 1.6 + f * 0.022 + 0.45 * Math.sin(t * 0.8 + this.phase[i] * 5), 0.06, 1);
      this.beat[i] += (work - this.beat[i]) * (1 - Math.exp(-5 * dt));
      this.phase[i] += this.rate[i] * (0.55 + 0.6 * this.beat[i]) * 2 * Math.PI * 0.5 * dt * (0.6 + this.beat[i]);
    }
  }
  /** How strongly they turn around the roost. */ swirl = 0.5;
  /** They do not come past this line, towards the middle: there is something to read there. */ bank = -99;
  /** One at a time, the nearest book is called down to the next free place; when it is over they all go. */
  private invite(dt: number) {
    if ((this.call -= dt) > 0) return;
    this.call = 0.28;
    const { p, v, seat } = this;
    if (!this.calm) {
      for (let i = 0; i < this.close; i++)
        if (seat[i] >= 0) {
          seat[i] = -1;
          this.sat[i] = 0;
          const o = i * 3,
            s = Math.hypot(v[o], v[o + 2]) || 1;
          v[o] = (v[o] / s) * 2.4;
          v[o + 1] = 4.6;
          v[o + 2] = (v[o + 2] / s) * 2.4;
          this.beat[i] = 1;
          this.call = 0.09;
          return;
        }
      return;
    }
    const free = this.perches.findIndex((_, k) => !seat.includes(k));
    if (free < 0) return;
    const a = this.perches[free].at;
    let b = -1,
      bd = Infinity;
    for (let i = 0; i < this.close; i++) {
      if (this.gone[i] || seat[i] >= 0) continue;
      const o = i * 3,
        d = Math.hypot(p[o] - a.x, p[o + 1] - a.y, p[o + 2] - a.z);
      if (d < bd) {
        bd = d;
        b = i;
      }
    }
    if (b >= 0) {
      seat[b] = free;
      this.sat[b] = 0;
    }
  }
  /** Wood that has drunk all it could: it rocks by a degree or two, turns by a hand in a minute, and never quite sinks. */
  private drift(i: number) {
    const { p, v, up: U, t } = this,
      o = i * 3,
      P = this.afloat[i];
    if (!P) return;
    const yaw = P.yaw + Math.sin(t * 0.11 + i * 1.7) * 0.22;
    v[o] = Math.sin(yaw) * 0.01;
    v[o + 1] = 0;
    v[o + 2] = Math.cos(yaw) * 0.01;
    p[o] = P.at.x + Math.sin(t * 0.17 + i) * 0.07;
    p[o + 1] = P.at.y + Math.sin(t * 1.25 + i * 2.3) * 0.0035;
    p[o + 2] = P.at.z + Math.cos(t * 0.13 + i * 2) * 0.09;
    U[o] = Math.sin(t * 0.9 + i) * 0.022 + 0.012;
    U[o + 1] = 1;
    U[o + 2] = Math.sin(t * 0.73 + i * 3) * 0.02;
  }
  /** Coming down as a bird does: a long slope, wings thrown back to brake, a drop of a hand, and the whole weight at once. */
  private alight(i: number, dt: number) {
    const { p, v, up: U } = this,
      o = i * 3,
      P = this.perches[this.seat[i]],
      a = P.at;
    if (this.sat[i] > 0) {
      const t = (this.sat[i] += dt);
      this.beat[i] = Math.max(0, 0.5 * Math.exp(-t * 2.2)) + (Math.sin(this.t * 0.7 + i * 2.1) > 0.965 ? 0.16 : 0);
      this.phase[i] += dt * 9 * (0.3 + this.beat[i]);
      const turn = 1 - Math.exp(-2 * dt);
      v[o] += (Math.sin(P.yaw) * 0.01 - v[o]) * turn;
      v[o + 1] = 0;
      v[o + 2] += (Math.cos(P.yaw) * 0.01 - v[o + 2]) * turn;
      p[o] = a.x;
      p[o + 1] = a.y - 0.055 * this.size[i] * Math.exp(-t * 5) * Math.sin(t * 15);
      p[o + 2] = a.z;
      const k = 1 - Math.exp(-7 * dt);
      U[o] -= U[o] * k;
      U[o + 1] += (1 - U[o + 1]) * k;
      U[o + 2] -= U[o + 2] * k;
      return;
    }
    const dx = a.x - p[o],
      dy = a.y - p[o + 1],
      dz = a.z - p[o + 2],
      flat = Math.hypot(dx, dz),
      d = Math.hypot(flat, dy),
      brake = smooth(2.6, 0.5, d),
      fast = clamp(d * 2.1, 0.75, 9),
      rise = Math.min(flat * 0.32, 1.6) * smooth(0.25, 1.2, flat),
      l = Math.hypot(dx, dy + rise, dz) || 1,
      k = 1 - Math.exp(-lerp(3, 9, brake) * dt);
    v[o] += ((dx / l) * fast - v[o]) * k;
    v[o + 1] += (((dy + rise) / l) * fast - v[o + 1]) * k;
    v[o + 2] += ((dz / l) * fast - v[o + 2]) * k;
    for (let q = 0; q < 3; q++) p[o + q] += v[o + q] * dt;
    const s = 1 / (Math.hypot(v[o], v[o + 2]) || 1),
      e = 1 - Math.exp(-8 * dt);
    U[o] += (-v[o] * s * brake * 1.1 - U[o]) * e;
    U[o + 1] += (1 - U[o + 1]) * e;
    U[o + 2] += (-v[o + 2] * s * brake * 1.1 - U[o + 2]) * e;
    this.beat[i] += (lerp(0.25, 1.15, brake) - this.beat[i]) * e;
    this.phase[i] += this.rate[i] * lerp(1.2, 3.1, brake) * Math.PI * dt;
    if (d < 0.09) this.sat[i] = 1e-3;
  }
  private meet(i: number) {
    const { p, near } = this,
      a = this.far(i) ? this.close + this.floats : 0,
      n = this.far(i) ? this.count : this.close,
      o = i * 3,
      best = [1e9, 1e9, 1e9, 1e9, 1e9, 1e9, 1e9],
      id = [i, i, i, i, i, i, i];
    for (let j = a; j < n; j++) {
      if (j === i || this.gone[j] || this.seat[j] >= 0) continue;
      const dx = p[j * 3] - p[o],
        dy = p[j * 3 + 1] - p[o + 1],
        dz = p[j * 3 + 2] - p[o + 2],
        d = dx * dx + dy * dy + dz * dz;
      if (d >= best[6]) continue;
      let k = 6;
      while (k > 0 && best[k - 1] > d) {
        best[k] = best[k - 1];
        id[k] = id[k - 1];
        k--;
      }
      best[k] = d;
      id[k] = j;
    }
    for (let k = 0; k < 7; k++) near[i * 7 + k] = id[k];
  }
  /** Every book as it beats: the boards row, the paper follows a moment later and opens like a fan. */
  private write(M: Float32Array) {
    const { p, v, up } = this,
      shade = lerp(1, 0.6, this.bird);
    this.mesh.userData.tint.setRGB(shade, shade, shade * 1.1);
    for (let i = 0; i < this.count; i++) {
      const wet = this.wet(i),
        far = this.far(i),
        B = wet ? 0 : far ? 1 : this.bird,
        long = far ? 1.75 : lerp(1, 1.5, B),
        chord = far ? 0.62 : lerp(1, 0.86, B),
        /* two thin leaves of a V: as thick as it is, a book this far is a crumb */ flat = far ? 0.3 : 1;
      const q = i * 3,
        away = far ? Math.hypot(p[q] - this.eye.x, p[q + 1] - this.eye.y, p[q + 2] - this.eye.z) : 1,
        s = this.gone[i]
          ? 0
          : this.size[i] *
            (wet
              ? 1
              : far
                ? 2.6 * smooth(12, 17, (this.size[i] * 2.6 * 1.75 * 2 * W * this.sharp) / away)
                : lerp(this.grown, 0.8, this.fit[i])),
        ph = this.phase[i],
        b = this.beat[i],
        a = Math.sin(ph),
        rest = this.sat[i] > 0 ? smooth(0, 0.35, this.sat[i]) : 0,
        root = far
          ? 0.42 + a * lerp(0.16, 0.5, b)
          : clamp(
              lerp(lerp(this.own[i], 0.2, B), wet ? 0 : 0.045, rest) +
                a * lerp(0.74, 0.98, B) * b * (wet ? 1 : lerp(0.72, 0.3, this.own[i])),
              -0.6,
              1.3,
            ),
        sl = 1 / (Math.hypot(v[q], v[q + 1], v[q + 2]) || 1);
      let fx = v[q] * sl,
        fy = v[q + 1] * sl,
        fz = v[q + 2] * sl;
      if (far) {
        /* side on, a V is one leaf and a stump: they go away from the eye or come to it, and only while they turn does one see them from the side */ const ex =
            (p[q] - this.eye.x) / away,
          ez = (p[q + 2] - this.eye.z) / away,
          k = 25 * (fx * ex + fz * ez);
        fx += ex * k;
        fz += ez * k;
        fy *= 0.4;
        const l = 1 / (Math.hypot(fx, fy, fz) || 1);
        fx *= l;
        fy *= l;
        fz *= l;
      }
      /* a book is not a bird: each one rolls round its own back, at its own pace, some show the cover and one is seen from the edge */ const tip =
        wet || far
          ? 0
          : (1 - rest) * (1 - this.fit[i]) * (ROLL[i % ROLL.length] + 0.5 * Math.sin(this.t * (0.31 + 0.07 * (i % 5)) + i * 2.4));
      /* seen from the avenue a wing that stands on its edge is a square: those far away hardly lean */ const lean = far ? 0.16 : 1,
        Ux = up[q] * lean,
        Uy = far ? 1 : up[q + 1],
        Uz = up[q + 2] * lean;
      let rx = Uy * fz - Uz * fy,
        ry = Uz * fx - Ux * fz,
        rz = Ux * fy - Uy * fx;
      const rl = 1 / (Math.hypot(rx, ry, rz) || 1);
      rx *= rl;
      ry *= rl;
      rz *= rl;
      let ux = fy * rz - fz * ry,
        uy = fz * rx - fx * rz,
        uz = fx * ry - fy * rx;
      if (tip) {
        const c = Math.cos(tip),
          k = Math.sin(tip),
          [a, b, e] = [rx, ry, rz];
        rx = a * c + ux * k;
        ry = b * c + uy * k;
        rz = e * c + uz * k;
        ux = ux * c - a * k;
        uy = uy * c - b * k;
        uz = uz * c - e * k;
      }
      const px = p[q],
        py = p[q + 1] - a * b * 0.05 * s,
        pz = p[q + 2];
      // everything turns around one line, the gutter: that is what keeps a book in one piece
      let o = i * BONES * 16;
      const put = (ang: number) => {
        const c = Math.cos(ang) * s,
          k = Math.sin(ang) * s;
        M[o] = (rx * c + ux * k) * long;
        M[o + 1] = (ry * c + uy * k) * long;
        M[o + 2] = (rz * c + uz * k) * long;
        M[o + 3] = 0;
        M[o + 4] = (ux * c - rx * k) * flat;
        M[o + 5] = (uy * c - ry * k) * flat;
        M[o + 6] = (uz * c - rz * k) * flat;
        M[o + 7] = 0;
        M[o + 8] = fx * s * chord;
        M[o + 9] = fy * s * chord;
        M[o + 10] = fz * s * chord;
        M[o + 11] = 0;
        M[o + 12] = px;
        M[o + 13] = py;
        M[o + 14] = pz;
        M[o + 15] = 1;
        o += 16;
      };
      // on the way up the paper is pressed against the board, on the way down it stays in the air a little longer
      const air = 1 - rest,
        late = (d: number) => Math.max(0, Math.sin(ph - d) - a),
        paper = Math.min(root + (0.03 + late(0.75) * 0.5 * b) * air, 1.28),
        page = (k: number) =>
          Math.min(
            paper +
              (0.05 + 0.05 * k + late(0.9 + 0.5 * k) * (0.42 + 0.2 * k) * b + (0.02 + 0.05 * b) * Math.sin(this.t * 3.1 + i + k * 2)) *
                lerp(1, 0.35, rest),
            1.36,
          );
      for (const l of wet ? [0, 0, 0] : [paper, page(0), page(1)]) {
        if (o === i * BONES * 16) {
          put(-root);
          put(root);
        }
        put(-l);
        put(l);
      }
    }
  }
}

/** Gathers the points of all the books, each tied to the bones that carry it. */
class Shape {
  private p: number[] = [];
  private n: number[] = [];
  private u: number[] = [];
  private c: number[] = [];
  private b: number[] = [];
  private w: number[] = [];
  private i: number[] = [];
  private hue = 1;
  private dot(
    x: number,
    y: number,
    z: number,
    nx: number,
    ny: number,
    nz: number,
    u: number,
    v: number,
    a: number,
    b = a,
    k = 0,
    dye?: readonly number[],
  ) {
    const l = Math.hypot(nx, ny, nz) || 1;
    this.p.push(x, y, z);
    this.n.push(nx / l, ny / l, nz / l);
    this.u.push(u, v);
    this.c.push(...(dye ?? [this.hue, this.hue, this.hue]));
    this.b.push(a, b, 0, 0);
    this.w.push(1 - k, k, 0, 0);
    return this.p.length / 3 - 1;
  }
  /** Sewn so that its front is where its normals say: inside out, a page would be lit from below. */
  private quad(a: number, b: number, c: number, d: number) {
    for (const [q, w, e] of [
      [a, b, c],
      [c, b, d],
    ]) {
      const { p, n } = this,
        D = (i: number, k: number) => p[i * 3 + k] - p[q * 3 + k],
        x = D(w, 1) * D(e, 2) - D(w, 2) * D(e, 1),
        y = D(w, 2) * D(e, 0) - D(w, 0) * D(e, 2),
        z = D(w, 0) * D(e, 1) - D(w, 1) * D(e, 0),
        out = [q, w, e].reduce((s, i) => s + x * n[i * 3] + y * n[i * 3 + 1] + z * n[i * 3 + 2], 0);
      if (out < 0) this.i.push(q, e, w);
      else this.i.push(q, w, e);
    }
  }
  /** `thick`: how many pages, more or less. `how`: 0 a book, 1 one that has been in the water for years, 2 one that nobody will see from close by. */
  book(b0: number, c: Patch, thick: number, how: 0 | 1 | 2, rnd: () => number, lean = false) {
    const pg = sheet.page,
      ed = sheet.edge,
      T = BLOCK * thick,
      wet = how === 1,
      NU = wet ? (lean ? 5 : 9) : how ? (lean ? 3 : 4) : lean ? 5 : 7,
      NV = wet ? (lean ? 4 : 8) : 2,
      X = W * 0.955,
      Z = L * 0.955,
      turn = rnd() * 6.3;
    this.hue = wet ? 0.42 : how ? 0.3 : 1;
    // the paper swells out of the gutter and comes down slowly to the edge. When it has drunk it swells more, and nothing keeps it flat
    const rise = (u: number) => T * (1 - Math.exp(-u * 9)) * (1 - (wet ? 0.62 : 0.34) * u ** 1.6) + 0.0012,
      wave = (u: number, z: number, side: number) =>
        wet ? u * (0.0052 * Math.sin(z * 33 + turn + u * 3.1 + side) + 0.0034 * Math.sin(z * 71 - turn * 2 + u * 5)) : 0,
      top = (u: number, z: number, side: number) => Math.max(0.0005, rise(u) + wave(u, z, side));
    /** Dark and brown where the water climbs, never in a straight line; the middle has dried in the evening air. */
    const damp_ = (u: number, z: number, y: number) => {
      if (!wet) return undefined;
      const near =
          Math.min(1 - u, (1 - Math.abs(z) / Z) * 0.8, (y / T) * 0.62) +
          0.035 * Math.sin(z * 58 + turn) +
          0.03 * Math.sin(u * 23 + z * 31 + turn),
        k = smooth(0.02, 0.3, near);
      return [lerp(0.17, 0.56, k), lerp(0.145, 0.53, k), lerp(0.115, 0.47, k)];
    };
    for (const side of [-1, 1]) {
      const r = side < 0 ? 0 : 1,
        cover = b0 + r,
        paper = b0 + 2 + r,
        put = (
          x: number,
          y: number,
          z: number,
          nx: number,
          ny: number,
          nz: number,
          u: number,
          v: number,
          a = cover,
          b = a,
          k = 0,
          dye?: readonly number[],
        ) => this.dot(x * side, y, z, nx * side, ny, nz, u, v, a, b, k, dye);
      const cu = (x: number) => lerp(c.x0, c.x1, 0.5 + side * lerp(0.03, 0.5, x / W)),
        cv = (z: number) => lerp(c.y0, c.y1, 0.5 + (z / L) * 0.5),
        soft = (u: number) => smooth(0.05, 0.9, u);
      // the board: outside, inside, and the three edges one sees
      const board = (y: number, ny: number) => {
        const a = [
          [HINGE, -L],
          [HINGE, L],
          [W, -L],
          [W, L],
        ].map(([x, z]) => put(x, y, z, 0, ny, 0, cu(x), cv(z)));
        this.quad(a[0], a[1], a[2], a[3]);
      };
      board(-BOARD, -1);
      board(0, 1);
      for (const [x1, z1, x2, z2, nx, nz] of [
        [W, -L, W, L, 1, 0],
        [HINGE, -L, W, -L, 0, -1],
        [HINGE, L, W, L, 0, 1],
      ]) {
        const a = [
          [x1, 0, z1],
          [x2, 0, z2],
          [x1, -BOARD, z1],
          [x2, -BOARD, z2],
        ].map(([x, y, z]) => put(x, y, z, nx, 0, nz, cu(x * 0.985), cv(z * 0.97)));
        this.quad(a[0], a[1], a[2], a[3]);
      }
      // the page on top, tied to the board in the gutter and free at the edge
      let was: number[] = [];
      for (let i = 0; i < NU; i++) {
        const u = (i / (NU - 1)) ** 1.55,
          now: number[] = [],
          d = 0.004;
        for (let j = 0; j < NV; j++) {
          const z = lerp(-Z, Z, j / (NV - 1)),
            y = top(u, z, side),
            sx = (top(Math.min(1, u + d), z, side) - top(Math.max(0, u - d), z, side)) / ((Math.min(1, u + d) - Math.max(0, u - d)) * X),
            sz = wet ? (wave(u, z + d, side) - wave(u, z - d, side)) / (2 * d) : 0;
          now.push(
            put(
              u * X,
              y,
              z,
              -Math.min(sx, 1.2),
              1,
              -sz,
              lerp(pg.x0, pg.x1, 0.5 + side * 0.5 * lerp(0.01, 0.995, u)),
              lerp(pg.y0, pg.y1, 0.5 + (z / Z) * 0.495),
              cover,
              paper,
              soft(u),
              damp_(u, z, y),
            ),
          );
        }
        if (i) for (let j = 0; j + 1 < NV; j++) this.quad(was[j], was[j + 1], now[j], now[j + 1]);
        was = now;
      }
      // the three edges of the block: many sheets, that open like a fan when the paper leaves the board
      const wall = (n: number, at: (k: number) => [u: number, z: number], nx: number, nz: number) => {
        let was: number[] = [];
        for (let i = 0; i < n; i++) {
          const [u, z] = at(i / (n - 1)),
            y = top(u, z, side),
            e = lerp(ed.x0, ed.x1, i / (n - 1)),
            now = [
              put(u * X, 0.0004, z, nx, 0, nz, e, ed.y0, cover, cover, 0, damp_(u, z, 0)),
              put(u * X, y, z, nx, 0, nz, e, lerp(ed.y0, ed.y1, Math.min(1, y / 0.03)), cover, paper, soft(u), damp_(u, z, y)),
            ];
          if (i) this.quad(was[0], was[1], now[0], now[1]);
          was = now;
        }
      };
      wall(wet ? NV : 2, (k) => [1, lerp(-Z, Z, k)], 1, 0);
      for (const z of [-Z, Z]) wall(how === 2 ? 3 : lean ? 4 : 7, (k) => [k ** 1.55, z], 0, Math.sign(z));
      // two pages that the air has got hold of. They lie on the block and only their free edge is anywhere else
      if (!how)
        for (const l of [0, 1]) {
          let was: number[] = [];
          for (let i = 0; i < NU; i++) {
            const u = (i / (NU - 1)) ** 1.55,
              k = smooth(0.02, 1, u),
              now = [-1, 1].map((z) =>
                put(
                  u * X,
                  top(u, 0, side) + 0.0012 * (l + 1) * Math.min(1, u * 8),
                  z * Z,
                  -0.25,
                  1,
                  0,
                  lerp(pg.x0, pg.x1, 0.5 + side * 0.5 * lerp(0.01, 0.995, u)),
                  lerp(pg.y0, pg.y1, 0.5 + z * 0.495),
                  paper,
                  b0 + 4 + l * 2 + r,
                  k,
                ),
              );
            if (i) this.quad(was[0], was[1], now[0], now[1]);
            was = now;
          }
        }
    }
    // the back: rounded, one piece from board to board, whatever the boards do
    let was: number[] = [];
    for (const [x, k] of [
      [-1, 0],
      [-0.5, 0.2],
      [0, 0.5],
      [0.5, 0.8],
      [1, 1],
    ]) {
      const now = [-L, L].map((z) =>
        this.dot(
          x * HINGE,
          -BOARD - 0.006 * (1 - x * x),
          z,
          x * 0.7,
          -1,
          0,
          lerp(c.x0, c.x1, 0.5 + x * 0.03),
          z < 0 ? c.y0 : c.y1,
          b0,
          b0 + 1,
          k,
        ),
      );
      if (was.length) this.quad(was[0], was[1], now[0], now[1]);
      was = now;
    }
    // and its lining, or whoever looks along the gutter would see the evening through it
    const s = [-1, 1].flatMap((x) =>
      [-L, L].map((z) => this.dot(x * HINGE, 0, z, 0, 1, 0, lerp(c.x0, c.x1, 0.5 + x * 0.03), z < 0 ? c.y0 : c.y1, b0 + (x < 0 ? 0 : 1))),
    );
    this.quad(s[0], s[1], s[2], s[3]);
  }
  done() {
    const g = new BufferGeometry();
    g.setAttribute("position", new BufferAttribute(new Float32Array(this.p), 3));
    g.setAttribute("normal", new BufferAttribute(new Float32Array(this.n), 3));
    g.setAttribute("uv", new BufferAttribute(new Float32Array(this.u), 2));
    g.setAttribute("color", new BufferAttribute(new Float32Array(this.c), 3));
    g.setAttribute("skinIndex", new BufferAttribute(new Uint16Array(this.b), 4));
    g.setAttribute("skinWeight", new BufferAttribute(new Float32Array(this.w), 4));
    g.setIndex(this.i);
    return arrange(g);
  }
}
