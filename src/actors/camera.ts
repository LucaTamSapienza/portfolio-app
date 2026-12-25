// The eye behind the rider: it lags, breathes with the speed, looks into the corner before the nose does.
import { PerspectiveCamera, Quaternion, Vector3 } from "three/webgpu";
import { Spring, clamp, damp, dampAngle, lerp, noise1, smooth, wrap } from "../core/math.ts";
import type { Input } from "../core/input.ts";
import type { Colliders } from "../world/collide.ts";
import type { Ground } from "../world/layout.ts";

export interface Subject { x: number; y: number; z: number; yaw: number; speed: number; yawRate: number; lean: number; accel: number; rattle: number; walking: boolean }
export interface Shot { pos: Vector3; look: Vector3; fov?: number }

export class CameraRig {
  readonly camera = new PerspectiveCamera(50, 1, 0.08, 1800);
  /** Drag offsets the visitor has asked for. They fade away once the ride goes on. */
  yawOff = 0; pitchOff = 0;
  /** A place can ask for a different framing: yaw in radians, shift to the side, distance factor, eyes lifted by some radians. */
  bias = { yaw: 0, side: 0, dist: 1, height: 0, fov: 0, up: 0 };
  shake = 0;
  private b = { yaw: 0, side: 0, dist: 1, height: 0, fov: 0, up: 0 };
  private yaw = 0; private idle = 9; private y = 0; private dist = 3.4; private zoom = 1; private fov = 50; private roll = 0;
  private lift = new Spring(0, 1.7, 0.75); private t = 0;
  private shot: Shot | null = null; private mix = 1; private mixRate = 1;
  private a = new Vector3(); private qa = new Quaternion(); private p0 = new Vector3(); private q0 = new Quaternion(); private f0 = 50;
  private tgt = new Vector3(); private pos = new Vector3();

  snap(s: Subject) { this.yaw = s.yaw; this.y = s.y; this.yawOff = this.pitchOff = 0; this.lift.set(0); this.dist = 3.4; Object.assign(this.b, this.bias); if (!this.shot) this.mix = 1; }
  /** Follows a sudden change of place without anybody noticing. */
  carry(dyaw: number, y: number) { this.yaw = wrap(this.yaw + dyaw); this.y += y - this.y; }
  play(shot: Shot | null, seconds = 1.6) {
    if (shot === this.shot) return;
    this.p0.copy(this.camera.position); this.q0.copy(this.camera.quaternion); this.f0 = this.camera.fov;
    this.shot = shot; this.mix = 0; this.mixRate = 1 / Math.max(0.01, seconds);
  }
  get staged() { return this.shot !== null; }
  /** Where the eye points on the plan: walking follows it. */
  get heading() { return this.yaw + this.yawOff + this.b.yaw; }

  update(dt: number, s: Subject, input: Input, ground: Ground | null, walls: Colliders | null, aspect: number) {
    this.t += dt;
    const [lx, ly, lz] = input.look();
    for (const k of ["yaw", "side", "dist", "height", "fov", "up"] as const) this.b[k] = damp(this.b[k], this.bias[k], 1.6, dt);
    if (Math.abs(lx) + Math.abs(ly) > 1e-5 || input.dragging) this.idle = 0; else this.idle += dt;
    this.yawOff = wrap(this.yawOff - lx); this.pitchOff = clamp(this.pitchOff + ly * 0.7, -0.5, 0.95);
    this.zoom = clamp(this.zoom + lz, 0.62, 2.1);
    const home = smooth(1.1, 2.4, this.idle) * smooth(0.5, 5, Math.abs(s.speed));
    this.yawOff = damp(this.yawOff, 0, 2.6 * home, dt); this.pitchOff = damp(this.pitchOff, 0, 2.2 * home, dt);

    const v = Math.abs(s.speed), fast = smooth(3, 20, v);
    // the camera turns after the scooter, and looks a touch further into the bend
    this.yaw = dampAngle(this.yaw, s.yaw + clamp(s.yawRate * 0.16, -0.2, 0.2), lerp(2.6, 4.6, smooth(1, 9, v)), dt);
    this.y = damp(this.y, s.y, 9, dt);
    const lift = this.lift.step(clamp(-s.accel * 0.012, -0.05, 0.09), dt);
    this.dist = damp(this.dist, (s.walking ? 3.1 : lerp(3.05, 3.65, fast)) + clamp(s.accel * 0.05, -0.3, 0.3), 3.5, dt);
    const portrait = smooth(1.25, 0.55, aspect), d = this.dist * this.zoom * this.b.dist * lerp(1, 1.12, portrait);
    const yaw = this.yaw + this.yawOff + this.b.yaw, pitch = clamp(lerp(0.15, 0.12, fast) + this.pitchOff + this.b.height * 0.1, -0.12, 1.25);
    const pivot = (s.walking ? 1.24 : lerp(1.3, 1.34, fast)) + lift + this.b.height;
    const sx = Math.cos(yaw), sz = -Math.sin(yaw), side = this.b.side;
    this.tgt.set(s.x + sx * side, this.y + pivot, s.z + sz * side);
    const cp = Math.cos(pitch);
    this.pos.set(this.tgt.x - Math.sin(yaw) * d * cp, this.tgt.y + Math.sin(pitch) * d, this.tgt.z - Math.cos(yaw) * d * cp);
    if (walls) {
      const k = walls.clear(this.tgt.x, this.tgt.z, this.pos.x, this.pos.z);
      if (k < 1) { const f = Math.max(0.22, k - 0.09); this.pos.lerpVectors(this.tgt, this.pos, f); this.pos.y += (1 - f) * 0.35; }
    }
    if (ground) this.pos.y = Math.max(this.pos.y, ground.height(this.pos.x, this.pos.z) + 0.28);

    // hand-held, and rougher on cobbles
    this.shake = damp(this.shake, 0, 5, dt);
    const n = (k: number, f: number) => (noise1(this.t * f + k * 17.3) - 0.5) * 2;
    const amp = 0.0016 + s.rattle * 0.0042 * smooth(2, 14, v) + this.shake * 0.05;
    this.a.set(n(1, 13), n(2, 15), n(3, 11)).multiplyScalar(amp); this.pos.add(this.a);
    this.tgt.y += 0.06; this.tgt.x += n(4, 0.35) * 0.012; this.tgt.y += n(5, 0.3) * 0.01;

    const cam = this.camera;
    this.fov = damp(this.fov, lerp(lerp(46, 58, fast), lerp(60, 70, fast), portrait) + this.b.fov, 2.8, dt);
    this.roll = damp(this.roll, -s.lean * 0.13, 5, dt);
    cam.position.copy(this.pos); cam.up.set(0, 1, 0); cam.lookAt(this.tgt); cam.rotateX(this.b.up); cam.rotateZ(-this.roll);
    cam.fov = this.fov;

    // staged views blend in and out of the ride
    if (this.shot || this.mix < 1) {
      this.mix = Math.min(1, this.mix + dt * this.mixRate);
      const k = this.mix * this.mix * this.mix * (this.mix * (this.mix * 6 - 15) + 10);
      if (this.shot) {
        this.a.copy(this.shot.pos);
        cam.position.copy(this.shot.pos); cam.lookAt(this.shot.look); cam.rotateY(-this.yawOff * 0.12); cam.rotateX(-this.pitchOff * 0.1); this.qa.copy(cam.quaternion);
        cam.position.lerpVectors(this.p0, this.a, k); cam.quaternion.slerpQuaternions(this.q0, this.qa, k);
        cam.fov = lerp(this.f0, (this.shot.fov ?? 45) * lerp(1, 1.25, portrait), k);
      } else {
        this.a.copy(cam.position); this.qa.copy(cam.quaternion);
        cam.position.lerpVectors(this.p0, this.a, k); cam.quaternion.slerpQuaternions(this.q0, this.qa, k);
        cam.fov = lerp(this.f0, this.fov, k);
      }
    }
    cam.aspect = aspect; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
  }
}
