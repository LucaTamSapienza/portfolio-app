// There is a ginger cat. Wherever the ride goes he is already there, sitting, and he has been for a while. Lulù noticed.
import { Color, RepeatWrapping, SRGBColorSpace, TextureLoader, Vector3, type Mesh } from "three/webgpu";
import { Lulu, SUNK } from "../actors/lulu/body.ts";
import { softAt } from "../actors/lit.ts";
import { clamp, damp, smooth, wrap } from "../core/math.ts";
import { outfit } from "../core/matter.ts";
import type { Game, Play, PlayMaker, Spot } from "../game.ts";
import { perch } from "../world/perch.ts";
import type { Place, PlaceName } from "../world/place.ts";
import { asStatic, away } from "../world/sun.ts";

/** Around which point he looks for a seat, between which heights above the ground, and which way he faces: towards the road, if nobody says. */
interface Seat {
  x: number;
  z: number;
  r: number;
  lo: number;
  hi: number;
  yaw?: number;
  /** Exactly there, without looking. */ y?: number;
  /** He sits on the chair somebody keeps outside the gate, and this is where it looks. */ chair?: number;
}
/** On the wall of the last picture a lamp is close by. A pale red coat takes more of it than the eye would, and the film turns strong orange into pink. On the
 *  rim of the basin what is measured half a metre up is the light of her lamps, and he sits below it. */
const SHADE: Partial<Record<PlaceName, [number, number, number]>> = { colosseo: [0.2, 0.3, 0.33], minerva: [0.37, 0.47, 0.56] };
/** What he keeps of it on the side that faces the eye, where all that is bright is behind him. */
const BACK = 0.42;
const SEATS: Partial<Record<PlaceName, (p: Place) => Seat>> = {
  borgata: () => ({ x: -3.24, z: -3.7, r: 0, lo: 0, hi: 0, y: CHAIR, chair: 1.05, yaw: 1.75 }),
  // the roof of the car for sale. The marker is where one stops to look at it, three metres away
  sanlorenzo: (p) => {
    const q = p.plan.props.find((o) => o.type === "panda_sale") ?? p.plan.markers.panda;
    return { x: q.x, z: q.z, r: 0.45, lo: 1.15, hi: 1.8 };
  },
  // the bonnet of a car that has just been parked, which is warm
  martes: () => ({ x: -5.45, z: 53.8, r: 0.55, lo: 0.6, hi: 1.1 }),
  minerva: () => ({ x: 3.72, z: 91.58, r: 0, lo: 0, hi: 0, y: 0.562, yaw: Math.PI - 0.35 }),
  colosseo: (p) => {
    const m = p.plan.markers.muretto;
    return { x: m.x + 0.78, z: m.z - 3.15, r: 0.4, lo: 0.4, hi: 1.2, yaw: Math.PI - 0.1 };
  },
};
/** What is said the first, second, third time. The first one is just a cat. */
const LINES = [
  "",
  "Didn't we just see that cat?",
  "That cat again.",
  "He never takes the tunnel. I checked.",
  "Of course he got here first.",
];
const met = new Set<PlaceName>();
/** Height of the seat of a plastic chair. */
const CHAIR = 0.452,
  SUNNED = new Color(1.4, 1.4, 1.4);

export const ginger: PlayMaker = (g: Game, place: Place): Play => {
  const at = SEATS[place.name]?.(place);
  if (!at) return { spots: [] };
  let him: Lulu | null = null,
    gone = false,
    heed = 0,
    yaw = 0,
    pitch = 0,
    base = 0,
    t = 0,
    seen = 0,
    far = false;
  const p = new Vector3(),
    v = new Vector3(),
    spot: Spot = {
      id: "ginger",
      x: 1e6,
      z: 1e6,
      r: 4.4,
      s: 0,
      label: "Say hi to the ginger cat",
      quiet: true,
      on: () => ({ x: p.x, y: p.y + 0.52, z: p.z }),
      act: async () => {
        if (!him) return;
        g.sound.meow(p);
        him.once("blink");
        await g.clock.wait(1.4);
        g.hud.say("He's not much of a talker.");
        await g.clock.wait(1);
      },
    };
  void g.rider.later.then(async () => {
    const draw = async (n: string) => {
      const t = await new TextureLoader().loadAsync(`${g.assets.base}actors/${n}.webp`);
      t.flipY = false;
      t.colorSpace = SRGBColorSpace;
      t.wrapS = t.wrapT = RepeatWrapping;
      t.anisotropy = 4;
      return t;
    };
    const [file, map, distant] = await Promise.all([g.assets.again("actors/lulu_lod1.glb"), draw("ginger"), draw("ginger_far")]);
    if (!file || gone) return;
    const y = place.ground.height(at.x, at.z);
    let s: Vector3 | null = at.y === undefined ? null : new Vector3(at.x, at.chair === undefined ? at.y : y + at.y, at.z);
    if (at.chair !== undefined) {
      const m = (await g.assets.model("props/chair.glb"))?.scene;
      if (!m || gone) return;
      outfit(m);
      m.position.set(at.x, y, at.z);
      m.rotation.y = at.chair;
      const soft = g.soft ? softAt(g.soft, at.x, y, at.z) : null;
      m.traverse((o) => {
        o.userData.tint = SUNNED;
        if (soft) o.userData.soft = soft;
      });
      place.walls.box(at.x, at.z, 0.3, 0.3, at.chair);
      await g.stage.compile(m);
      if (gone) return;
      place.root.add(m);
      asStatic(m);
    }
    // a car can still be on its way: he waits for something to sit on
    for (let k = 0; !s && k < 20 && !gone; k++) {
      s = perch(place.root, at.x, at.z, at.r, y + at.lo, y + at.hi, 0.07);
      if (!s) await new Promise((r) => setTimeout(r, 700));
    }
    if (!s || gone) return;
    const c = new Lulu(file, g.light, g.stage.tier.lod === 1 ? 3 : 6, { map, far: distant });
    p.copy(s);
    c.root.position.copy(p).y -= 1.13 * 1.12 * SUNK;
    const q = place.route.at(place.route.project(p.x, p.z).s),
      way = Math.atan2(q.x - p.x, q.z - p.z);
    base = at.yaw ?? wrap(way + wrap(q.yaw + Math.PI - way) * 0.45);
    c.root.rotation.y = base;
    c.root.scale.setScalar(1.12);
    c.pose("sit", true);
    const soft = g.soft ? softAt(g.soft, p.x, p.y - 0.5, p.z) : null;
    const shade = SHADE[place.name];
    if (soft && shade)
      soft.at.forEach((m, k) => {
        const e = m.elements,
          back = place.name === "colosseo" && k & 1;
        for (let i = 0; i < 9; i++) e[i] *= shade[i % 3] * (back && i > 2 && i < 6 ? BACK : 1);
      });
    c.root.traverse((o) => {
      const m = o as Mesh;
      if (!m.isMesh) return;
      if (soft) m.userData.soft = soft;
    });
    c.tint(0.7, 0.56, 0.46);
    /* a whole Colosseum lit behind him, through few layers of hair, is a row of white flakes along his back */ if (
      place.name === "colosseo"
    )
      c.glow(0.22);
    c.update(1 / 60, 0);
    await g.stage.compile(c.root);
    if (gone) return;
    place.root.add(c.root);
    asStatic(c.root);
    him = c;
    /* not before: who is told to go away before he has his layers comes back with the wrong ones, and his shadow walks into the picture */ g.air.shadow.refresh();
    g.contact.guest.set(p.x, p.y, p.z, base);
    spot.x = p.x;
    spot.z = p.z;
    spot.s = place.route.project(p.x, p.z).s;
  });
  return {
    spots: [spot],
    compass: () => {
      if (!him) return null;
      const s = g.rider.subject(),
        d = Math.hypot(p.x - s.x, p.z - s.z),
        a = Math.abs(wrap(Math.atan2(p.x - s.x, p.z - s.z) - s.yaw));
      return d < 17 && a < 1.9 ? { x: p.x, y: p.y + 0.3, z: p.z } : null;
    },
    update(dt) {
      if (!him) return;
      const s = g.rider.subject(),
        cam = g.rig.camera;
      // when somebody more important is within call, he can wait: the words on the screen would seem to be about her
      spot.r = g.playing.some((q) =>
        q.spots.some(
          (o) => o !== spot && !o.quiet && !o.link && !o.done && o.r > 0 && Math.hypot(o.x - s.x, o.z - s.z) < Math.max(o.r, 26),
        ),
      )
        ? 0
        : 4.4;
      const d = Math.hypot(p.x - s.x, p.z - s.z),
        f = d > 75;
      if (f !== far) away(him.root, (far = f));
      if (f) return;
      t += dt;
      const c = g.rider.cat;
      // he watches her go by, all the way. When nobody is near he looks at nothing, which is what cats do
      const near = d < 34,
        her = c.out && c.y > p.y - 0.6 && Math.hypot(c.x - p.x, c.z - p.z) < 1.2,
        tx = her && Math.sin(t * 0.23) > -0.2 ? c.x : s.x,
        tz = her ? c.z : s.z,
        ty = c.out ? c.y + 0.3 : s.y + 1.45,
        rel = wrap(Math.atan2(tx - p.x, tz - p.z) - base),
        up = Math.atan2(ty - p.y - 0.3, Math.max(0.4, Math.hypot(tx - p.x, tz - p.z)));
      heed = damp(heed, near && (Math.abs(rel) < 2.1 || her) ? 1 : 0, 3, dt);
      yaw = damp(yaw, heed * clamp(rel, -1.3, 1.3) + (1 - heed) * 0.5 * Math.sin(t * 0.4), 4.5, dt);
      pitch = damp(pitch, heed * clamp(up, -0.6, 0.5), 4.5, dt);
      him.look(yaw, pitch, Math.sin(t * 0.7) * 0.03);
      him.pupil(1 - Math.min(1, g.air.brightness * 1.1));
      him.update(dt, 0);
      if (met.has(place.name) || g.scene) return;
      v.copy(p).project(cam);
      const inside = v.z < 1 && Math.abs(v.x) < 0.9 && Math.abs(v.y) < 0.95 && d < 15 + 4 * smooth(0, 10, s.speed);
      seen = inside ? seen + dt : 0;
      if (seen > 0.35) {
        met.add(place.name);
        const line = LINES[Math.min(met.size, LINES.length) - 1];
        if (line) g.hud.say(place.name === "colosseo" ? LINES[4] : line);
      }
    },
    dispose() {
      gone = true;
      g.contact.guest.off();
      him?.dispose();
      him = null;
    } /* he and his chair stay where they are: the place takes them away with everything else */,
  };
};
