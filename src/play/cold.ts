// It is winter, and it is early. The exhaust smokes, and so do a man in a helmet and a cat in a bag.
import { Vector3, type Object3D } from "three/webgpu";
import { here } from "../core/matter.ts";
import { clamp, smooth } from "../core/math.ts";
import { Vapour } from "../fx/vapour.ts";
import type { Game, Play, PlayMaker } from "../game.ts";
import type { Place } from "../world/place.ts";

/** Seconds between a breath and the next, and how long one takes. */
const MAN = [3.7, 0.55, 0.05, 0.34] as const,
  CAT = [2.3, 0.3, 0.018, 0.13] as const;

export const cold: PlayMaker = (g: Game, place: Place): Play => {
  const much = g.air.hour.cold ?? 0;
  if (!much) return { spots: [] };
  const air = new Vapour(g.stage.tier.lod === 1 ? 32 : 56),
    at = new Vector3(),
    v = new Vector3(),
    pipe = { t: 0, on: false, burst: 0 },
    breath = [
      { who: () => g.rider.cast.luca, of: MAN, t: 1.1, head: null as Object3D | null, next: 0 },
      { who: () => g.rider.cast.lulu, of: CAT, t: 0.4, head: null as Object3D | null, next: 0 },
    ];
  place.root.add(air.mesh);
  return {
    spots: [],
    update(dt) {
      const b = g.rider.bike,
        s = Math.sin(b.yaw),
        c = Math.cos(b.yaw),
        speed = Math.abs(b.speed);
      if (b.engineOn && !pipe.on) pipe.burst = 0.35;
      pipe.on = b.engineOn;
      pipe.burst -= dt;
      pipe.t -= dt;
      if (b.engineOn && pipe.t < 0) {
        // the pipe points back, down a little and to the right
        const first = pipe.burst > 0;
        pipe.t = first ? 0.03 : 0.065 / (1 + b.load * 0.5);
        const tip = g.rider.body.root.getObjectByName("socket_exhaust");
        if (tip) tip.getWorldPosition(at);
        else at.set(b.x + c * -0.19 - s * 0.86, b.y + 0.27, b.z + s * 0.19 - c * 0.86);
        const push = (first ? 2.4 : 1.5) + b.load * 1.1,
          w = () => (Math.random() - 0.5) * 0.62;
        v.set(-s * push - c * 0.5 + b.vx * 0.3 + w(), -0.05 + w() * 0.4, -c * push + s * 0.5 + b.vz * 0.3 + w());
        air.emit(
          at,
          v,
          0.04,
          0.27 + Math.random() * 0.25 + 0.34 * b.load,
          0.8 + Math.random() * 0.7,
          clamp(1 - much + (first ? 0.04 : 0.27) + smooth(1.2, 6.5, speed) * 0.6, 0, 0.94),
          1,
        ); // away from the wheel, and gone with the wind of the ride: a cloud behind it looks like a wheel that burns. This engine is new and in order: standing there it gives off a wisp
      }
      for (const q of breath) {
        const [every, long, from, to] = q.of,
          near = q.who();
        q.head ??= near.getObjectByName("head") ?? null;
        q.t -= dt;
        if (q.t < -long) {
          q.t = every * (0.85 + Math.random() * 0.3);
          continue;
        }
        if (q.t > 0 || !q.head || speed > 5 || (q.next -= dt) > 0) continue;
        q.next = 0.07;
        q.head.getWorldPosition(at);
        const e = q.head.matrixWorld.elements,
          l = Math.hypot(e[8], e[9], e[10]) || 1,
          reach = from * 1.6 + (q.of === MAN ? 0.15 : 0.05);
        near.getWorldDirection(v);
        const fx = q.of === MAN ? v.x : v.x * 0.5 + (e[8] / l) * 0.5,
          fz = q.of === MAN ? v.z : v.z * 0.5 + (e[10] / l) * 0.5;
        at.x += fx * reach;
        at.z += fz * reach;
        at.y += q.of === MAN ? 0.03 : 0.01;
        v.set(fx * 0.5 + b.vx * 0.5, -0.06, fz * 0.5 + b.vz * 0.5);
        air.emit(at, v, from, to, 0.95, clamp(1 - much + 0.3 + speed * 0.06, 0, 0.9));
      }
      // as bright as the haze behind it: gold against the sun, grey the other way, red behind a tail lamp
      const cam = g.rig.camera,
        u = g.air.u,
        toward =
          clamp(
            at
              .set(b.x - cam.position.x, b.y + 0.4 - cam.position.y, b.z - cam.position.z)
              .normalize()
              .dot(u.dir.value),
            0,
            1,
          ) ** 4,
        sun = g.air.hour.power > 0 ? 1 : 0;
      let r = 0,
        gr = 0,
        bl = 0;
      for (const m of here.at)
        for (let k = 0; k < 9; k += 3) {
          r += m.elements[k];
          gr += m.elements[k + 1];
          bl += m.elements[k + 2];
        }
      const k = 0.24 / 12,
        H = u.haze.value,
        G = u.gold.value,
        t = toward * sun,
        tail = b.engineOn && !sun ? (0.012 + b.braking * 0.05) * g.journey.open : 0;
      air.tail.set(tail, tail * 0.1, tail * 0.03);
      air.light
        .set(r * k + H.r * 0.2 + G.r * t * 0.85, gr * k + H.g * 0.2 + G.g * t * 0.85, bl * k + H.b * 0.2 + G.b * t * 0.85)
        .multiplyScalar(g.journey.open); // water in the air is white: it takes the light of a lamp but only half of its colour, or it would pass for sand
      const L = air.light,
        grey = L.x * 0.21 + L.y * 0.72 + L.z * 0.07,
        pale = sun ? 0.15 : 0.95,
        thin = sun ? 1 : 0.42;
      L.set(
        (L.x + (grey - L.x) * pale) * thin * (sun ? 1 : 0.86),
        (L.y + (grey - L.y) * pale) * thin,
        (L.z + (grey - L.z) * pale) * thin * (sun ? 1 : 1.16),
      );
      /* at night it is a breath of the sky, never a yellow cloud */ air.update(dt, cam);
    },
    dispose() {
      air.dispose();
    },
  };
};
