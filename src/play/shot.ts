// A small ball, a small hoop, a low ceiling. Everything the flight needs and nothing else, so that a test can throw it a
// thousand times: when the line of chalk lights up, the ball goes in. Metres and seconds, in the room.
import { Vector3 } from "three/webgpu";

export const RIM = 0.135,
  BALL = 0.07,
  BOARD = 6.33,
  WALL = 6.38,
  CEILING = 2.79,
  HOOP = new Vector3(0, 2.12, 6.15);
/** How strong a hand has to be, and how far from it one may be: hands get steadier with every try. */
export const RIGHT = 0.66,
  slack = (tries: number) => 0.07 + tries * 0.05;
const G = 9.81,
  /** The top of the flight: a hand below the ceiling. A flatter throw meets the front of the rim. */ TOP = 2.68,
  /** The rim forgives a finger: the ball is as wide as half the hoop, and comes in low. */ GIVES = 0.01;

/** Speed of a ball that leaves `from` with strength `k`. */
export function launch(from: Vector3, k: number, tries: number, out: Vector3) {
  const up = Math.sqrt(2 * G * Math.max(0.1, TOP - from.y)),
    T = (up + Math.sqrt(Math.max(0, up * up - 2 * G * (HOOP.y - from.y)))) / G,
    tol = slack(tries),
    e = k - RIGHT,
    miss = Math.abs(e) < tol ? (e / tol) * 0.001 : (e - Math.sign(e) * tol) * 0.62;
  return out.set((HOOP.x - from.x) / T, up, (HOOP.z + 0.015 - from.z) / T).multiplyScalar(1 + miss);
}
export type Touch = "ball" | "rim" | "thud";
/** One small step (4 ms at most). `above`: it was over the hoop. Says whether it is over it now, and calls `went` when it drops through. */
export function fly(
  pos: Vector3,
  vel: Vector3,
  h: number,
  above: boolean,
  hit: (force: number, what: Touch) => void,
  went: () => void,
): boolean {
  vel.y -= G * h;
  pos.addScaledVector(vel, h);
  if (pos.z > BOARD - BALL && Math.abs(pos.x) < 0.25 && pos.y > 2.09 && pos.y < 2.47 && vel.z > 0) {
    hit(vel.z, "thud");
    vel.z *= -0.6;
    pos.z = BOARD - BALL;
  }
  if (pos.z > WALL - BALL && vel.z > 0) {
    hit(vel.z, "ball");
    vel.z *= -0.6;
    pos.z = WALL - BALL;
  }
  if (pos.y > CEILING - BALL && vel.y > 0) {
    hit(vel.y, "thud");
    vel.y *= -0.5;
    pos.y = CEILING - BALL;
  }
  if (pos.y < BALL && vel.y < 0) {
    hit(vel.y, "ball");
    vel.y *= -0.7;
    pos.y = BALL;
    vel.x *= 0.86;
    vel.z *= 0.86;
  }
  const dx = pos.x - HOOP.x,
    dz = pos.z - HOOP.z,
    r = Math.hypot(dx, dz) || 1e-6,
    rx = HOOP.x + (dx / r) * RIM,
    rz = HOOP.z + (dz / r) * RIM,
    ox = pos.x - rx,
    oy = pos.y - HOOP.y,
    oz = pos.z - rz,
    d = Math.hypot(ox, oy, oz) || 1e-6,
    near = BALL - GIVES;
  if (d < near) {
    const nx = ox / d,
      ny = oy / d,
      nz = oz / d,
      vn = vel.x * nx + vel.y * ny + vel.z * nz;
    if (vn < 0) {
      vel.x -= nx * vn * 1.55;
      vel.y -= ny * vn * 1.55;
      vel.z -= nz * vn * 1.55;
      hit(vn, "rim");
    }
    pos.set(rx + nx * near, HOOP.y + ny * near, rz + nz * near);
  }
  const over = pos.y > HOOP.y;
  if (above && !over && r < RIM - 0.02) went();
  return over;
}
