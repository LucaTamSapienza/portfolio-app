// Hands on the bars, feet on the ground: two bones that reach a point without changing the way the elbow points.
import { Matrix4, Quaternion, Vector3, type Object3D } from "three/webgpu";

const A = new Vector3(),
  B = new Vector3(),
  C = new Vector3(),
  ab = new Vector3(),
  ac = new Vector3(),
  at = new Vector3(),
  bc = new Vector3(),
  axis = new Vector3(),
  q = new Quaternion(),
  p = new Quaternion(),
  M = new Matrix4(),
  S = new Vector3();
const angle = (u: Vector3, v: Vector3) => Math.acos(Math.min(1, Math.max(-1, u.dot(v) / (u.length() * v.length() || 1))));

/** Turns a bone by a rotation given in world space. Its parents have to be up to date. */
export function turn(o: Object3D, world: Quaternion) {
  o.parent!.getWorldQuaternion(p);
  o.quaternion.premultiply(p).premultiply(world).premultiply(p.invert());
  o.updateWorldMatrix(false, false);
}
/** Gives a bone a whole orientation in world space. */
export function orient(o: Object3D, world: Quaternion) {
  o.parent!.getWorldQuaternion(p);
  o.quaternion.copy(p.invert()).multiply(world);
  o.updateWorldMatrix(false, false);
}

/** Bends `upper` and `lower` until `end` is on `target`. `hold` keeps the hand turned as asked. */
export function reach(upper: Object3D, lower: Object3D, end: Object3D, target: Vector3, hold?: Quaternion) {
  upper.updateWorldMatrix(true, false);
  lower.updateWorldMatrix(false, false);
  end.updateWorldMatrix(false, false);
  A.setFromMatrixPosition(upper.matrixWorld);
  B.setFromMatrixPosition(lower.matrixWorld);
  C.setFromMatrixPosition(end.matrixWorld);
  ab.subVectors(B, A);
  ac.subVectors(C, A);
  at.subVectors(target, A);
  bc.subVectors(C, B);
  const a = ab.length(),
    b = bc.length(),
    d = Math.min(Math.max(at.length(), Math.abs(a - b) + 0.004), (a + b) * 0.9985);
  const u0 = angle(ac, ab),
    l0 = Math.PI - angle(ab, bc),
    u1 = Math.acos(Math.min(1, Math.max(-1, (a * a + d * d - b * b) / (2 * a * d)))),
    l1 = Math.acos(Math.min(1, Math.max(-1, (a * a + b * b - d * d) / (2 * a * b))));
  axis.crossVectors(ac, ab);
  if (axis.lengthSq() < 1e-9) axis.set(1, 0, 0);
  axis.normalize();
  turn(upper, q.setFromAxisAngle(axis, u1 - u0));
  lower.updateWorldMatrix(false, false);
  turn(lower, q.setFromAxisAngle(axis, l1 - l0));
  end.updateWorldMatrix(false, false);
  C.setFromMatrixPosition(end.matrixWorld);
  ac.subVectors(C, A);
  q.setFromUnitVectors(ac.normalize(), at.normalize());
  turn(upper, q);
  lower.updateWorldMatrix(false, false);
  end.updateWorldMatrix(false, false);
  if (hold) orient(end, hold);
}

/** A place remembered in the frame of something that moves: where a hand sits on a grip. */
export class Grip {
  private m = new Matrix4();
  readonly position = new Vector3();
  readonly quaternion = new Quaternion();
  constructor(frame: Object3D, thing: Object3D) {
    frame.updateWorldMatrix(true, false);
    thing.updateWorldMatrix(true, false);
    this.m.copy(frame.matrixWorld).invert().multiply(thing.matrixWorld);
  }
  /** Where it is now, given where the frame is. */
  follow(frame: Object3D) {
    frame.updateWorldMatrix(true, false);
    M.multiplyMatrices(frame.matrixWorld, this.m).decompose(this.position, this.quaternion, S);
    return this;
  }
}
