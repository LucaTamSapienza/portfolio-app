// The eye behind the rider: it lags, breathes with the speed, looks into the corner before the nose does.
import { PerspectiveCamera, Quaternion, Vector3 } from "three/webgpu";
import { gentle } from "../core/gentle.ts";
import { Spring, clamp, damp, dampAngle, lerp, noise1, smooth, wrap } from "../core/math.ts";
import type { Input } from "../core/input.ts";
import type { Colliders } from "../world/collide.ts";
import type { Ground } from "../world/layout.ts";

export interface Subject {
  x: number;
  y: number;
  z: number;
  yaw: number;
  speed: number;
  yawRate: number;
  lean: number;
  accel: number;
  rattle: number;
  walking: boolean;
}
/** `shutter`: how much of the open shutter is left, for a take that walks along with whoever it films and wants his feet sharp. */
export interface Shot {
  pos: Vector3;
  look: Vector3;
  fov?: number;
  shutter?: number;
}

/** The rider stands a third of the way in, seen from low, wheels on the ground: the road and what waits at the end of it keep the middle. */
const FRAME = { side: 0.5, yaw: 0.06, dist: 1.12, up: 0.05 };
/** The same on a phone held upright: further back and a little higher, so that the end of the road passes beside the helmet and not behind it.
 *  `third` is how much of the step aside is left, `rise` radians from above, `drop` how far the picture looks over his head. */
export const TALL = { third: 0.75, yaw: 1.4, dist: 1.18, rise: 0.07, drop: 0.02, slow: 60, fast: 70 };

/** How much of its distance the eye wants to keep from the rider when something stands behind it. */
const ROOM = 0.7;
/** How far ahead in time it looks for what is about to stand behind it, in seconds, on the road and while it goes round him. */
const SOON = 0.3,
  SWING = 0.5;
/** Where the wheels touch the ground, metres from the middle, and how far down the picture they may go: 1 is the edge. */
const AXLES = [0.82, -0.82],
  SILL = 0.95;
/** Air it leaves above a parked roof, in metres. Upright the picture reaches much further down, and a roof would fill it. */
const ROOF = { wide: 0.42, tall: 0.95 },
  RISE = 4;

export class CameraRig {
  readonly camera = new PerspectiveCamera(50, 1, 0.08, 1800);
  /** For the test driver: tries other frames on the fly. */
  readonly tall = TALL;
  /** Drag offsets the visitor has asked for. They fade away once the ride goes on. */
  yawOff = 0;
  pitchOff = 0;
  /** A place can ask for a different framing: yaw in radians, shift to the side, distance factor, eyes lifted by some radians. */
  bias = { yaw: 0, side: 0, dist: 1, height: 0, fov: 0, up: 0 };
  /** The same, from whoever holds the camera while nobody rides: slower to begin and to end. */
  cine: { yaw: number; side: number; dist: number; height: number; fov: number; up: number } | null = null;
  private c1 = { yaw: 0, side: 0, dist: 0, height: 0, fov: 0, up: 0 };
  private c2 = { ...this.c1 };
  /** Something beside the road that is worth the view, and how much: the eye goes round the rider until it stands in the picture too. */
  toward: {
    x: number;
    z: number;
    k: number;
    /** How far it looks up once he has been standing there for a while, in radians. */ up?: number;
  } | null = null;
  private turned = 0;
  private raised = 0;
  /** He waits beside something: how far the eye has already gone towards it. */ private drawn = 0;
  private pull = new Vector3();
  shake = 0;
  /** Which side of the rider the eye would rather stand on: -1 right, 1 left. Walls and parked cars have the last word. */
  side = -1;
  private at = -1;
  private want = -1;
  private since = 9;
  private fair = 9;
  private b = { yaw: 0, side: 0, dist: 1, height: 0, fov: 0, up: 0 };
  /** Somebody has the bars in his hands. */
  riding = false;
  private now = { yaw: 0, side: 0, dist: 1, height: 0, fov: 0, up: 0 };
  /** Radians the picture looks down so as not to cut his wheels. */
  private tuck = 0;
  /** Seconds he has been standing there, up to seven, and how far the eye has wandered meanwhile. */
  private rest = 0;
  private wander = 0;
  private yaw = 0;
  private idle = 9;
  private y = 0;
  private dist = 3.4;
  private zoom = 1;
  private fov = 50;
  private roll = 0;
  private round = 0;
  private reach = 1;
  private above = 0;
  private climb = 0;
  private lift = new Spring(0, 1.7, 0.75);
  private t = 0;
  private shot: Shot | null = null;
  private mix = 1;
  private mixRate = 1;
  private a = new Vector3();
  private qa = new Quaternion();
  private p0 = new Vector3();
  private q0 = new Quaternion();
  private f0 = 50;
  private tgt = new Vector3();
  private pos = new Vector3();

  snap(s: Subject) {
    this.yaw = s.yaw;
    this.y = s.y;
    this.yawOff = this.pitchOff = 0;
    this.lift.set(0);
    this.dist = 3.4;
    Object.assign(this.b, this.bias);
    for (const k in this.c1) this.c1[k as "yaw"] = this.c2[k as "yaw"] = 0;
    this.at = this.want = this.side;
    this.round = this.above = this.climb = this.turned = this.raised = this.rest = this.drawn = this.tuck = 0;
    this.pull.set(0, 0, 0);
    this.reach = 1;
    if (!this.shot) this.mix = 1;
  }
  /** Follows a sudden change of place without anybody noticing. */
  carry(dyaw: number, y: number) {
    this.yaw = wrap(this.yaw + dyaw);
    this.y += y - this.y;
  }
  play(shot: Shot | null, seconds = 1.6) {
    if (shot === this.shot) return;
    this.p0.copy(this.camera.position);
    this.q0.copy(this.camera.quaternion);
    this.f0 = this.camera.fov;
    this.shot = shot;
    this.mix = 0;
    this.mixRate = 1 / Math.max(0.01, seconds);
  }
  get staged() {
    return this.shot !== null;
  }
  get shutter() {
    return this.shot?.shutter ?? 1;
  }
  /** Where the eye points on the plan: walking follows it. */
  get heading() {
    return this.yaw + this.yawOff + this.b.yaw - this.at * FRAME.yaw;
  }

  update(dt: number, s: Subject, input: Input, ground: Ground | null, walls: Colliders | null, aspect: number) {
    this.t += dt;
    const [lx, ly, lz] = input.look();
    // twice through the same softness: what a hand does with a camera never starts all at once. Taking the bars brings it home quicker
    for (const k of ["yaw", "side", "dist", "height", "fov", "up"] as const) {
      this.b[k] = damp(this.b[k], this.bias[k], 1.6, dt);
      const want = this.cine ? this.cine[k] - (k === "dist" ? 1 : 0) : 0,
        rate = this.riding ? 3.4 : 1.9;
      this.c1[k] = damp(this.c1[k], want, rate, dt);
      this.c2[k] = damp(this.c2[k], this.c1[k], rate, dt);
    }
    const b = this.now;
    for (const k in b) b[k as keyof typeof b] = this.b[k as keyof typeof b] + this.c2[k as keyof typeof b];
    if (Math.abs(lx) + Math.abs(ly) > 1e-5 || input.dragging) this.idle = 0;
    else this.idle += dt;
    this.yawOff = wrap(this.yawOff - lx);
    this.pitchOff = clamp(this.pitchOff + ly * 0.7, -0.5, 0.95);
    this.zoom = clamp(this.zoom + lz, 0.62, 2.1);
    const home = smooth(1.1, 2.4, this.idle) * smooth(0.5, 5, Math.abs(s.speed));
    this.yawOff = damp(this.yawOff, 0, 2.6 * home, dt);
    this.pitchOff = damp(this.pitchOff, 0, 2.2 * home, dt);

    const v = Math.abs(s.speed),
      fast = smooth(3, 20, v);
    // the camera turns after the scooter, and looks a touch further into the bend
    this.yaw = dampAngle(this.yaw, s.yaw + clamp(s.yawRate * 0.16, -0.2, 0.2), lerp(2.6, 4.6, smooth(1, 9, v)), dt);
    this.y = damp(this.y, s.y, 9, dt);
    const lift = this.lift.step(clamp(-s.accel * 0.012, -0.05, 0.09), dt);
    this.dist = damp(this.dist, (s.walking ? 3.1 : lerp(3.05, 3.65, fast)) + clamp(s.accel * 0.05, -0.3, 0.3), 3.5, dt);
    const portrait = smooth(1.25, 0.55, aspect),
      far = this.dist * this.zoom * b.dist * FRAME.dist * lerp(1, TALL.dist, portrait);
    const t = this.toward,
      aside = t && !s.walking ? wrap(Math.atan2(t.x - s.x, t.z - s.z) - this.yaw) : 0;
    const was = this.turned;
    this.turned = damp(
      this.turned,
      t
        ? Math.sign(aside) * clamp(Math.abs(aside) - /* upright the picture is a third as wide */ lerp(0.42, 0.14, portrait), 0, 1.4) * t.k
        : 0,
      this.riding ? 1.7 : 1.3,
      dt,
    );
    const swing = clamp((this.turned - was) / dt, -1.6, 1.6) * SWING,
      like = Math.abs(this.turned) > 0.1 ? Math.sign(this.turned) : this.side;
    // the eye goes round to the other shoulder when somebody parked where it wanted to be
    if (walls && (this.since += dt) > 1.2) {
      const c = Math.cos(s.yaw),
        n = Math.sin(s.yaw),
        room = (k: number) =>
          [-3.4, 0.4, 5].every((f) => walls.clear(s.x + n * f, s.z + c * f, s.x + n * f + c * k * 1.5, s.z + c * f - n * k * 1.5) === 1),
        fair = room(like);
      this.fair = fair ? this.fair + dt : 0;
      // and comes back only when his own shoulder has been free for a while: a row of poles must not rock the picture
      const to = fair ? (this.want === like || this.fair > 2.4 ? like : -like) : room(-like) ? -like : like;
      if (to !== this.want) {
        this.want = to;
        this.since = 0;
      }
    }
    this.at = damp(this.at, this.want, 1.1, dt);
    // whoever films a man who waits does not hold his breath: the eye drifts round him, closer and back, slower than anybody notices
    this.rest = v < 0.3 && this.idle > 1.5 && !s.walking && !this.shot ? Math.min(7, this.rest + dt) : Math.max(0, this.rest - dt * 2.5);
    const calm = smooth(0.2, 5, this.rest);
    this.wander = calm ? this.wander + dt * 0.24 * calm : 0;
    const door = t && !s.walking ? t.k : 0,
      stroll =
        lerp(Math.sin(this.wander) * 0.2, /* never away from what he waits for */ (1 - Math.cos(this.wander)) * 0.04, door) *
        calm *
        (this.turned < 0 ? -1 : 1),
      nearer = 1 - lerp(0.1, 0.05, door) * smooth(0.2, 7, this.rest) - (1 - Math.cos(this.wander * 0.8)) * 0.03 * calm;
    this.raised = damp(this.raised, t && !s.walking ? (t.up ?? 0) * t.k * smooth(0.3, 2.4, this.rest) : 0, 1.2, dt);
    const third = this.at * lerp(1, TALL.third, portrait),
      yaw = this.yaw + this.yawOff + b.yaw + this.turned + stroll - this.at * FRAME.yaw * lerp(1, TALL.yaw, portrait),
      pitch = clamp(lerp(0.12, 0.09, fast) + TALL.rise * portrait + this.pitchOff + b.height * 0.1, -0.12, 1.25);
    const pivot = (s.walking ? 1.06 : lerp(1, 1.04, fast)) + lift + b.height;
    const sx = Math.cos(yaw),
      sz = -Math.sin(yaw);
    let side = b.side + third * FRAME.side * (1 - Math.min(1, Math.abs(this.c2.yaw) * 1.4));
    if (walls && side) side *= Math.max(0, walls.clear(s.x, s.z, s.x + sx * side * 1.5, s.z + sz * side * 1.5) * 1.5 - 0.5);
    this.tgt.set(s.x + sx * side, this.y + pivot, s.z + sz * side);
    // while he waits in front of a door the picture is about the door: the eye takes half a step towards it and he stays on one side, whole. A whole step, and all that was left of him was a backpack at the edge
    const near_ = t && !s.walking && !this.shot ? t.k * smooth(0.6, 5.5, this.rest) * (1 - portrait * 0.6) : 0,
      L = t ? Math.hypot(t.x - s.x, t.z - s.z) || 1 : 1,
      step = Math.min(0.55, L * 0.12) * near_;
    this.drawn = damp(this.drawn, near_, 1.4, dt);
    const drawn = this.drawn;
    let px = t ? ((t.x - s.x) / L) * step : 0,
      pz = t ? ((t.z - s.z) / L) * step : 0;
    if (walls && step > 0.01) {
      const f = walls.clear(this.tgt.x, this.tgt.z, this.tgt.x + px * 1.6, this.tgt.z + pz * 1.6);
      px *= f;
      pz *= f;
    }
    this.pull.x = damp(this.pull.x, px, 1.4, dt);
    this.pull.z = damp(this.pull.z, pz, 1.4, dt);
    this.tgt.add(this.pull);
    const cp = Math.cos(pitch),
      d = far * nearer * (1 - 0.04 * drawn);
    // `soon`: the same line where it will be in a moment, so that a corner never makes the eye jump
    const go = s.speed * SOON;
    let gx = Math.sin(s.yaw) * go,
      gz = Math.cos(s.yaw) * go;
    if (walls && walls.clear(this.tgt.x, this.tgt.z, this.tgt.x + gx * 1.4, this.tgt.z + gz * 1.4) < 1) gx = gz = 0; // he is about to turn, not to go through
    const from = (o: number) => {
      const back = d * cp;
      this.pos.set(this.tgt.x - Math.sin(yaw + o) * back, this.tgt.y + Math.sin(pitch) * d, this.tgt.z - Math.cos(yaw + o) * back);
      if (!walls) return 1;
      const { x, z } = this.tgt;
      let roof = 0;
      const free = (a: number, k: number) => {
          const f = walls.clear(x + gx * k, z + gz * k, x + gx * k - Math.sin(a) * back, z + gz * k - Math.cos(a) * back, true);
          roof = Math.max(roof, walls.over);
          return f;
        },
        open = Math.min(free(yaw + o, 0), free(yaw + o, 1));
      // climbing a roof takes longer than dodging a wall: it is looked for further ahead, and on the way round him too
      free(yaw + o, 2.2);
      if (Math.abs(swing) > 0.03) free(yaw + o + swing, 1);
      walls.over = roof;
      return open;
    };
    let k = from(0);
    if (walls) {
      // a wall at his shoulder: before breathing down his neck the eye goes round him, to where there is air
      let want = 0;
      if (k < ROOM) {
        const w = this.round < 0 ? -1 : 1;
        for (let o = 0.12; o < 1.2 && !want; o += 0.12) want = from(o * w) > ROOM ? o * w : from(-o * w) > ROOM ? -o * w : 0;
      }
      this.round = damp(this.round, want, 4, dt);
      k = from(this.round);
      const f = k < 1 ? Math.max(0.22, k - 0.09) : 1;
      this.reach = damp(this.reach, f, f < this.reach ? 13 : 2.6, dt);
      this.pos.lerpVectors(this.tgt, this.pos, this.reach);
      this.pos.y += (1 - this.reach) * 0.35;
      // a parked car is not a wall: the eye rises above its roof
      this.above = damp(
        this.above,
        walls.over ? Math.max(0, this.y + walls.over + lerp(ROOF.wide, ROOF.tall, portrait) - this.pos.y) : 0,
        walls.over ? RISE : 3,
        dt,
      );
      this.climb = damp(this.climb, this.above, RISE, dt);
      this.pos.y += this.climb;
    }
    if (ground) this.pos.y = Math.max(this.pos.y, ground.height(this.pos.x, this.pos.z) + 0.28);

    // hand-held, and rougher on cobbles
    this.shake = damp(this.shake, 0, 5, dt);
    const n = (k: number, f: number) => (noise1(this.t * f + k * 17.3) - 0.5) * 2;
    const amp = gentle ? 0 : 0.0016 + s.rattle * 0.0042 * smooth(2, 14, v) + this.shake * 0.05;
    this.a.set(n(1, 13), n(2, 15), n(3, 11)).multiplyScalar(amp);
    this.pos.add(this.a);
    this.tgt.y += 0.06;
    this.tgt.x += n(4, 0.35) * 0.012;
    this.tgt.y += n(5, 0.3) * 0.01;

    const cam = this.camera;
    this.fov = damp(this.fov, lerp(lerp(46, 58, fast), lerp(TALL.slow, TALL.fast, fast), portrait) + b.fov - 4 * drawn, 2.8, dt);
    this.roll = damp(this.roll, -s.lean * 0.13, 5, dt);
    cam.position.copy(this.pos);
    cam.up.set(0, 1, 0);
    cam.lookAt(this.tgt);
    cam.rotateX(b.up + this.raised - FRAME.up + TALL.drop * portrait);
    cam.rotateZ(-this.roll);
    cam.fov = this.fov;
    // wheels cut off by a finger look like a mistake: while it films, either the whole scooter is in the picture or the frame ends well above the axles
    let tuck = 0;
    if (this.cine && !this.riding && !s.walking && !t) {
      const T = Math.tan((this.fov * Math.PI) / 360),
        back = this.qa.copy(cam.quaternion).invert();
      let low = 0;
      for (const k of AXLES) {
        this.a
          .set(s.x + Math.sin(s.yaw) * k, this.y, s.z + Math.cos(s.yaw) * k)
          .sub(cam.position)
          .applyQuaternion(back);
        if (this.a.z < -0.3) low = Math.min(low, this.a.y / -this.a.z / T);
      }
      if (low < -SILL) tuck = (Math.atan(-low * T) - Math.atan(SILL * T)) * smooth(-1.5, -1.24, low);
    }
    this.tuck = damp(this.tuck, tuck, 1.6, dt);
    if (this.tuck > 1e-4) cam.rotateX(-this.tuck);
    // upright the eye rides over the kerb: a pole that brushes the lens would black out half the screen, so what is closer than an arm is not drawn
    let near = 0.08;
    if (portrait > 0 && !s.walking)
      near = Math.max(0.08, Math.min(0.9, this.pos.distanceTo(this.tgt) * 0.3, (this.pos.y - this.y) * 0.7) * portrait);
    // except a parked car: cut open, it shows that it is a shell
    if (near > 0.08 && walls) {
      const roof = walls.over || this.climb > 0.02 ? Math.max(0.08, this.pos.y - this.y - Math.max(walls.over, 1.5)) : 1,
        side = walls.hit(this.pos.x, this.pos.z, 1.1, true);
      near = Math.max(0.08, Math.min(near, roof, side ? 1 - side.depth : 1));
    }

    // staged views blend in and out of the ride
    if (this.shot || this.mix < 1) {
      near = 0.08;
      this.mix = Math.min(1, this.mix + dt * this.mixRate);
      const k = this.mix * this.mix * this.mix * (this.mix * (this.mix * 6 - 15) + 10);
      if (this.shot) {
        this.a.copy(this.shot.pos);
        cam.position.copy(this.shot.pos);
        cam.lookAt(this.shot.look);
        cam.rotateY(-this.yawOff * 0.12);
        cam.rotateX(-this.pitchOff * 0.1);
        this.qa.copy(cam.quaternion);
        cam.position.lerpVectors(this.p0, this.a, k);
        cam.quaternion.slerpQuaternions(this.q0, this.qa, k);
        cam.fov = lerp(this.f0, (this.shot.fov ?? 45) * lerp(1, 1.25, portrait), k);
      } else {
        this.a.copy(cam.position);
        this.qa.copy(cam.quaternion);
        cam.position.lerpVectors(this.p0, this.a, k);
        cam.quaternion.slerpQuaternions(this.q0, this.qa, k);
        cam.fov = lerp(this.f0, this.fov, k);
      }
    }
    cam.near = near;
    cam.aspect = aspect;
    cam.updateProjectionMatrix();
    cam.updateMatrixWorld();
  }
}
