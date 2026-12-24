// Stand-ins made of capsules: the ride can be played and tested before anybody has a body.
import { BoxGeometry, CapsuleGeometry, CylinderGeometry, Group, Mesh, MeshStandardNodeMaterial, Object3D, SphereGeometry, Vector3 } from "three/webgpu";
import { clamp, lerp, noise1, smooth } from "../core/math.ts";
import type { Cast } from "./rider.ts";

const mat = (c: number, r = 0.8) => new MeshStandardNodeMaterial({ color: c, roughness: r });
const add = (p: Object3D, g: any, m: any, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) => { const o = new Mesh(g, m); o.position.set(x, y, z); o.rotation.set(rx, ry, rz); o.castShadow = o.receiveShadow = true; p.add(o); return o; };

export function greyCast(): Cast {
  const luca = new Group(), ride = new Group(), walk = new Group(), blue = mat(0x27324a), jean = mat(0x9fb0c4), skin = mat(0xc79a7c), white = mat(0xdddddd), dark = mat(0x232326, 0.5), cap = (r: number, l: number) => new CapsuleGeometry(r, l, 4, 10);
  luca.add(ride, walk); ride.position.set(0, 0.79, -0.25);
  add(ride, cap(0.155, 0.34), blue, 0, 0.29, 0.07, 0.16);
  for (const s of [-1, 1]) { add(ride, cap(0.075, 0.36), jean, 0.1 * s, 0.03, 0.2, 1.45); add(ride, cap(0.06, 0.34), jean, 0.12 * s, -0.22, 0.38, 0.12); add(ride, new BoxGeometry(0.1, 0.08, 0.27), white, 0.12 * s, -0.45, 0.4); add(ride, cap(0.05, 0.24), blue, 0.225 * s, 0.4, 0.16, -0.75, 0, 0.12 * s); add(ride, cap(0.042, 0.22), blue, 0.27 * s, 0.3, 0.36, -1.35); }
  const helmet = new Group(); helmet.position.set(0, 0.77, 0.15); ride.add(helmet); add(helmet, new SphereGeometry(0.15, 18, 14), dark); add(ride, cap(0.055, 0.06), skin, 0, 0.6, 0.12);
  add(walk, cap(0.16, 0.36), blue, 0, 1.22); add(walk, new SphereGeometry(0.11, 16, 12), skin, 0, 1.68); add(walk, new SphereGeometry(0.118, 16, 12, 0, 6.3, 0, 1.4), mat(0x1d1713), 0, 1.7, -0.01);
  for (const s of [-1, 1]) { const leg = new Group(); leg.name = `leg${s}`; leg.position.set(0.1 * s, 0.95, 0); walk.add(leg); add(leg, cap(0.085, 0.7), jean, 0, -0.44); add(leg, new BoxGeometry(0.1, 0.09, 0.28), white, 0, -0.9, 0.05); const arm = new Group(); arm.name = `arm${s}`; arm.position.set(0.22 * s, 1.42, 0); walk.add(arm); add(arm, cap(0.05, 0.5), blue, 0, -0.3); }
  const backpack = new Group(); add(backpack, new BoxGeometry(0.3, 0.44, 0.17), mat(0x17171a), 0, -0.2, 0); add(backpack, new BoxGeometry(0.24, 0.16, 0.05), mat(0x1f1f22), 0, -0.28, 0.1);
  const lulu = new Group(), fur = mat(0x6e6355), head = new Group(); add(lulu, new SphereGeometry(0.075, 12, 10), fur, 0, 0.01, 0); lulu.add(head); head.position.set(0, 0.1, 0.02); add(head, new SphereGeometry(0.062, 14, 12), fur); for (const s of [-1, 1]) { const e = add(head, new CylinderGeometry(0.001, 0.028, 0.06, 4), fur, 0.036 * s, 0.062, 0); e.rotation.z = -0.25 * s; }
  let t = 0;
  return {
    luca, lulu, nest: backpack, tuck: new Vector3(0, 0.03, 0), lift: 0.16, look(y, p, r) { head.rotation.set(-p, y, r, "YXZ"); }, step: () => 0,
    dress(on) { ride.visible = on; walk.visible = !on; (on ? ride : walk).add(backpack); backpack.position.set(0, on ? 0.52 : 1.5, on ? -0.15 : -0.24); backpack.rotation.set(on ? -0.12 : 0, Math.PI, 0); },
    pose(r, dt) {
      t += dt; const b = r.bike; if (r.mode === "ride") { ride.rotation.z = b.lean * 0.16; ride.rotation.x = clamp(-b.accel * 0.012, -0.07, 0.05) + Math.sin(t * 1.7) * 0.004; ride.position.y = 0.79 + b.rattle * (noise1(t * 21) - 0.5) * 0.008; helmet.rotation.z = b.lean * 0.55; helmet.rotation.y = clamp(b.yawRate * 0.25, -0.5, 0.5); return; }
      const a = Math.sin(r.step * 4.1) * smooth(0, 1.2, r.pace) * lerp(0.42, 0.7, smooth(1.6, 3.7, r.pace)); for (const s of [-1, 1]) { const l = walk.getObjectByName(`leg${s}`), q = walk.getObjectByName(`arm${s}`); if (l) l.rotation.x = a * s; if (q) q.rotation.x = -a * s * 0.7; }
    },
  };
}
