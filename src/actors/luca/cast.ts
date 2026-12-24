// Puts Luca where the rider expects a stand-in: Object.assign(rider.cast, castOf(luca)); rider.seat().
// The rider moves simple groups around; here those groups are read, and the real body follows them.
import { Group, Matrix4, Quaternion, Vector3 } from "three/webgpu";
import { approach, clamp, smooth } from "../../core/math.ts";
import type { Cast, Rider } from "../rider.ts";
import type { Luca } from "./body.ts";

export function castOf(luca: Luca): Pick<Cast, "luca" | "ride" | "walk" | "helmet" | "backpack" | "pose"> {
  const holder = new Group(), ride = new Group(), walk = new Group(), helmet = new Group(), backpack = new Group(); holder.add(ride, walk, luca.root); ride.add(helmet);
  const m = new Matrix4(), q = new Quaternion(), v = new Vector3(), one = new Vector3(); let foot = 0, mode = "";
  return {
    luca: holder, ride, walk, helmet, backpack,
    pose(r: Rider, dt: number) {
      const b = r.bike, on = r.mode === "ride";
      if (mode !== r.mode) { mode = r.mode; luca.wear(on ? "ride" : "walk"); luca.stay(on ? "ride" : "idle", true); }
      if (on) {
        // The model has the origin of the scooter, the stand-in had the one of the saddle.
        holder.position.set(0, 0, 0); holder.rotation.set(0, 0, 0);
        foot = approach(foot, Math.abs(b.speed) < 0.35 ? 1 : 0, dt * 2.6);
        const grip = (r.body as any).grip as ((s: 1 | -1, out: Vector3) => Vector3) | undefined;
        luca.update(dt, 0, { lean: b.lean, steer: b.steerAngle, accel: clamp(b.accel, -8, 6), yawRate: b.yawRate, speed: b.speed, rattle: b.rattle, grip: grip && ((s, o) => grip.call(r.body, s, o)), foot: smooth(0, 1, foot) });
      } else { foot = 0; luca.update(dt, r.pace); }
      // The opening of the backpack moves with his back: the group that carries Lulù goes with it.
      const p = backpack.parent; if (p) { p.updateWorldMatrix(true, false); luca.nest.updateWorldMatrix(true, false); m.copy(p.matrixWorld).invert().multiply(luca.nest.matrixWorld).decompose(v, q, one); backpack.position.copy(v); backpack.quaternion.copy(q); }
    },
  };
}
