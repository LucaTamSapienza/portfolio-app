// Who is in the picture. Real bodies replace the stand-ins as soon as they are on disk.
import { Box3, type Color, Group, ImageLoader, NoColorSpace, Raycaster, TextureLoader, Vector3, type Object3D } from "three/webgpu";
import type { Game } from "../game.ts";
import { clamp, damp, smooth } from "../core/math.ts";
import { outfit } from "../core/matter.ts";
import { pack } from "../core/pack.ts";
import type { Room } from "../world/set.ts";
import { asMoving } from "../world/sun.ts";
import { ROWS, realScooter } from "./bodies.ts";
import { Cloths } from "./cloths.ts";
import { flap, wings } from "./flap.ts";
import { shineOn, type Glow } from "./lit.ts";
import { Luca } from "./luca/body.ts";
import { loadFabrics, tailor } from "./luca/cloth.ts";
import { Lulu } from "./lulu/body.ts";
import { within } from "../world/slats.ts";

/** Where the backpack stands on the wall, from him: to his left, in front of the arm he leans on, its bottom on the stone. */
const BESIDE: Record<"sit" | "hoop", Record<"at" | "turn", [number, number, number]>> = {
  sit: { at: [0.47, 0.931, 0.1], turn: [-0.07, 0.22, 0.02] },
  /* in a room it is on the floor, against the wood under the basket */ hoop: { at: [0.52, 0.441, 3.84], turn: [0.1, 0.32, -0.04] },
};
/** Where whoever stops has something bright in front of him that no lamp of the level knows about, from his right: the goddess under her
 *  floodlights, the arches from the wall. Without it he is a shape cut out of the picture he looks at. */
const GLOWS: Record<string, Glow> = {
  minerva: { x: -9, z: 97, near: 15, reach: 24, warm: [5.4, 3.2, 1.5], sky: [0.3, 0.38, 0.55] },
  colosseo: { x: 0, z: 0, near: 6, reach: 14, warm: [1.7, 0.92, 0.38], sky: [0.12, 0.16, 0.26] },
};
/** All that he looks at in the last picture is as wide as a hill, and some of it comes round to his back: two stops of it from the side of the longest row of arches, a tenth of that on what one
 *  sees of him, nothing from the other side. With a third of it he was an illustration laid over a photograph: who looks at something bright is dark from behind, with a line of light round him. */
const shoulder = (out: Color[]) => {
  let l = 0;
  for (const c of out) l += (0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b) / 12;
  for (const [i, k] of [
    [1, 3.4],
    [7, 4.2],
    [4, 0.3],
    [10, 0.5],
  ] as const) {
    out[i].r += l * k * 1.4;
    out[i].g += l * k * 0.95;
    out[i].b += l * k * 0.65;
  }
  // orange stone on navy wool makes grey: what faces the monument is seen as a strip of cuff between his arm and his knee, and it looked cut from another cloth
  for (const [i, k] of [
    [5, 1],
    [11, 1],
    [3, 0.6],
    [9, 0.6],
  ] as const) {
    out[i].r *= 1 - 0.62 * k;
    out[i].g *= 1 - 0.46 * k;
    out[i].b *= 1 + 0.15 * k;
  }
  return 0;
};
/** The bulb of the garage, as strong a metre away as it is on the bench under it. */
const BULB = 1.35;
/** How much more of the light around it her coat takes, place by place: she is nearly black, and so is what she likes to sit on. */
const SHADE: Record<string, number> = { borgata: 1.45, sanlorenzo: 1.75, martes: 1.3, minerva: 1.3, colosseo: 1.1 };
/** The most soft light whoever rides takes from one side (lit.ts): only where street lamps stand two metres from him in the dark. */
const MOST: Record<string, number> = { colosseo: 0.17 };
/** His bare neck beside the wool. Wool holds its colour against the floodlights (cloths.ts) and skin did not: at two hands from a dark jumper the nape was lit up pink, as if it had a lamp of its own.
 *  How much of the soft light it takes, and what is taken out of its red, place by place. */
const SKIN: Record<string, { card: number; tone: [number, number, number] }> = { minerva: { card: 0.5, tone: [0.8, 0.98, 1.1] } };
/** The cloth of what he wears, in tiles. */
let cloths: Awaited<ReturnType<typeof loadFabrics>> | null = null;
/** What has to be there before the first frame. */
export async function enrol(g: Game) {
  new TextureLoader().loadAsync(`${g.assets.base}vehicles/contact.png`).then(
    (t) => {
      t.colorSpace = NoColorSpace;
      g.contact.picture = t;
    },
    () => {},
  );
  g.light.mood = (x, z, out) => {
    const p = g.journey.place,
      a = GLOWS[p.name];
    if (!a) return 0;
    const m = p.name === "colosseo" ? p.plan.markers.muretto : null;
    if (!m) return shineOn(a, x, z, out);
    const far = Math.hypot(m.x - x, m.z - z);
    g.light.hem = clamp((far - 9) / 12, 0, 1);
    return far < 9 ? shineOn({ ...a, x: x - 5, z: z - 5 }, x, z, out) + shoulder(out) : 0;
  };
  const r = g.rider,
    far = g.stage.tier.lod === 1,
    best = async (n: string) => (far ? await g.assets.model(`${n}_lod1.glb`) : null) ?? (await g.assets.model(`${n}.glb`));
  const [symphony, cat, man, pack, cloth] = await Promise.all([
    best("vehicles/scooter"),
    best("actors/lulu"),
    best("actors/luca"),
    best("actors/backpack"),
    loadFabrics(`${g.assets.base}tex/fabric/`, g.stage.tier.aniso).catch(() => null),
  ]);
  cloths = cloth;
  if (symphony) {
    r.garage.symphony = () => realScooter(symphony, far ? ROWS.symphony : null);
    r.ride();
  }
  if (man && pack) {
    const l = new Luca(man, cloth, far ? 7 : 14),
      lid = resting(l.helmet),
      bag = pack.scene;
    let was: string | null = null,
      off: "sit" | "hoop" | null = null;
    const sight = new Vector3();
    // on a wall nobody keeps a backpack on: it stands next to him, open, the way she left it
    const drop = () => {
      if (l.wearing === off) return;
      off = l.wearing;
      hold(!off);
      if (off) {
        l.root.add(bag);
        bag.position.set(...BESIDE[off].at);
        bag.rotation.set(...BESIDE[off].turn);
      } else {
        l.socket.add(bag);
        bag.position.set(0, 0, 0);
        bag.rotation.set(0, 0, 0);
      }
    };
    l.socket.add(pack.scene);
    flap(pack.scene, pack.scene.getObjectByName("socket_lulu") ?? pack.scene, !far);
    const hold = wings(pack.scene, !far);
    outfit(pack.scene, tailor(cloth));
    const wears = new Cloths([l.root, pack.scene]);
    l.street = (x, z) => g.journey.world.ground.height(x, z);
    r.cast.luca.removeFromParent();
    lid.position.set(0, 0.8, -0.16);
    lid.rotation.set(0.05, 0.5, 0);
    r.lean.add(lid);
    asMoving(lid);
    /** Clothes for one thing he does, and how he does it. */
    const suit = async (f: string) => {
      const m = (far ? await g.assets.model(f.replace(".glb", "_lod1.glb")) : null) ?? (await g.assets.model(f)),
        on = m && l.tailored(m);
      if (!on) return;
      wears.add([on], true);
      asMoving(on);
      await g.stage.prepare(on);
      if (r.doing) {
        l.play(r.doing as "idle", { cut: true });
        drop();
      }
    };
    const bare: { m: { color: Color; userData: { look?: { card?: number } } }; own: Color }[] = [];
    l.root.traverse((o) => {
      for (const m of [(o as any).material].flat())
        if (m?.name === "skin" && !bare.some((b) => b.m === m)) bare.push({ m, own: m.color.clone() });
    });
    let ridden: unknown = null;
    r.cast = {
      ...r.cast,
      luca: l.root,
      nest: pack.scene.getObjectByName("socket_lulu") ?? pack.scene,
      tuck: new Vector3(),
      dress: (on) => {
        l.dress(on);
        drop();
      },
      step: (k) => l.play(k, { speed: 1.3 }),
      act: (n, o) => l.play(n as "idle", o),
      palms: (v) => l.palms(v),
      practise: (f) => suit(f),
      drips: (a, b) => l.drips(a, b),
      sole: (i, a) => l.sole(i, a),
      lounge: () => suit("actors/luca_sit.glb"),
      pose(rider, dt) {
        const act = rider.getting === "off" || rider.getting === "on" || rider.doing;
        if (rider.doing !== was) {
          was = rider.doing;
          if (was) l.play(was as "idle");
          drop();
        }
        l.regard(rider.cat.out ? sight.set(rider.cat.x, rider.cat.y + 0.2, rider.cat.z) : null);
        l.update(dt, act ? "act" : rider.mode === "ride" ? "ride" : "walk", rider.pace, rider.bike, rider.body);
        const eye = g.rig.camera.position,
          me = rider.subject();
        lid.visible = rider.mode !== "ride" && !rider.getting;
        const dark = Math.max(g.air.hour.power > 0 ? 0 : 1, g.air.cloud, 1 - g.journey.open);
        wears.set(
          rider.bike.wet,
          dark,
          smooth(0.2, 0.55, g.air.toSun.y),
          eye.x - me.x,
          eye.y - me.y,
          eye.z - me.z,
          !g.rig.camera.layers.isEnabled(0),
          g.light.halo,
          g.light.hem,
        );
        {
          const q = g.journey.open > 0.5 ? SKIN[g.journey.place.name] : undefined;
          for (const b of bare) {
            if (b.m.userData.look) b.m.userData.look.card = q?.card ?? 1;
            b.m.color.copy(b.own);
            if (q) {
              b.m.color.r *= q.tone[0];
              b.m.color.g *= q.tone[1];
              b.m.color.b *= q.tone[2];
            }
          }
        }
        if (rider.body.root !== ridden) wears.add([(ridden = rider.body.root)]);
      },
    };
  }
  if (cat) {
    const lamp = new Vector3(),
      l = new Lulu(cat, g.light, g.stage.tier.fur),
      before = r.cast.pose;
    if (pack) l.edge = rim(pack.scene, r.cast.nest);
    r.cast.lulu.removeFromParent();
    r.cast.lulu = l.root;
    r.cast.lift = 0;
    r.cast.look = (y, p, t) => l.look(y, p, t);
    // streets lean, kerbs stick out: every paw finds what is under it. Not through the floor of a room, which the street knows nothing about
    let press = 0;
    const street = (x: number, z: number) => {
      const y = r.cat.y,
        h = g.journey.world.ground.height(x, z);
      return Math.abs(h - y) < 0.13 ? h : y;
    };
    r.cast.pose = (rider, dt) => {
      // a stroke is two people's work: she comes up under the hand, and the fingers go into the coat instead of resting on it
      press = damp(press, rider.doing === "pet" ? 0.013 : 0, 3, dt);
      r.cast.lift = press;
      before(rider, dt);
      const b = rider.bike,
        in_ = !rider.cat.out && !rider.leap;
      l.pose(in_ ? "backpack" : rider.cat.sit > 0.6 ? "sit" : "idle");
      l.ground = in_ || rider.leap ? null : (rider.cat.ground ?? street);
      l.update(dt, rider.leap ? 1.7 : in_ ? 0 : rider.cat.pace);
      const out = g.rig.camera.layers.isEnabled(0) && !l.housed;
      /* she can be in a room while he is still at the door */ l.through(
        out ? 1 : 0.012,
        !in_ && g.journey.place.name === "borgata" ? 2.6 : 1,
      );
      /* on the piano the sun is behind her and right in front of the eye: every hair of that outline is lit */ {
        const home = g.journey.place.name,
          night = home === "colosseo";
        l.floor(
          in_ || night ? 0 : rider.cat.ground && home === "borgata" ? 2 : 0.5,
          in_ ? 0.2 : night ? 0.4 : 1,
          in_ ? 1 : night ? 0 : l.housed ? 0.3 : 0.6 * rider.cat.sit,
        );
      }
      /* white keys a hand under her belly */ l.known(
        g.air.sun.color,
        out
          ? (SHADE[g.journey.place.name] ?? 1.2) *
              (!in_ && g.journey.place.name === "borgata"
                ? 1.15 - 0.15 * rider.cat.sit
                : 1) /* on the white keys, in the shade of the pines */
          : within.value
            ? 0.72
            : 1,
        out ? 0.78 : 0.45,
        within.value ? 5 : 1,
      );
      {
        const R = out ? null : (g.journey.place.root.children.find((o) => o.visible && o.userData.room)?.userData.room as Room | undefined),
          b = R?.nodes.bulb;
        if (R && b) l.bulb(lamp.setFromMatrixPosition(b.matrixWorld), R.lamps.bulb, BULB);
        else l.bulb(null);
      }
      g.light.most = MOST[g.journey.place.name] ?? Infinity;
      const on = rider.mode === "ride";
      l.air(on ? -b.vx * 0.09 : 0, 0, on ? -b.vz * 0.09 : 0, dt);
      l.pupil(1 - Math.min(1, Math.max(0, (g.air.brightness - 0.05) * 1.1)));
    };
  }
  r.seat();
}
/** She leans to one side, and her paws go with her: under straight shoulders, not both in the middle. */
const PAWS = [0.1, -0.035];
/** Where the edge of the bag is on the side of whoever follows, a paw's width left and right of the middle. */
function rim(bag: Object3D, nest: Object3D): [Vector3, Vector3] {
  const ray = new Raycaster(),
    down = new Vector3(0, -1, 0);
  nest.updateWorldMatrix(true, false);
  bag.updateMatrixWorld(true);
  down.transformDirection(nest.matrixWorld);
  return PAWS.map((x) => {
    let best = new Vector3(x, -0.02, 0.08);
    for (let z = 0.05; z < 0.14; z += 0.006) {
      ray.set(new Vector3(x, 0.12, z).applyMatrix4(nest.matrixWorld), down);
      const h = ray.intersectObject(bag, true)[0];
      if (h && h.distance < 0.24 && 0.12 - h.distance > best.y) best = new Vector3(x, 0.12 - h.distance, z);
    }
    return best.add(new Vector3(0, 0.011, 0.004));
  }) as [Vector3, Vector3];
}
/** A copy of the helmet that sits on its own rim, for the seat. */
function resting(helmet: Object3D) {
  const c = helmet.clone(true),
    out = new Group(),
    box = new Box3();
  c.position.set(0, 0, 0);
  c.quaternion.identity();
  c.visible = true;
  c.updateMatrixWorld(true);
  box.setFromObject(c);
  const m = box.getCenter(new Vector3());
  c.position.set(-m.x, -box.min.y, -m.z);
  out.add(c);
  return out;
}

/** What can arrive while the visitor is already riding. */
export function enrolLater(g: Game) {
  for (const [n, t] of Object.entries(cloths ?? {})) {
    const f = `tex/fabric/${n}.webp`;
    if (pack.stands(f))
      pack.later(async () => {
        const s = await new ImageLoader().loadAsync(g.assets.base + f);
        t.dispose();
        t.image = s;
        t.needsUpdate = true;
      });
  }
  pack.later(async () => {
    const low = g.stage.tier.lod === 1 ? await g.assets.model("vehicles/scooter_tweet_lod1.glb") : null,
      tweet = low ?? (await g.assets.model("vehicles/scooter_tweet.glb"));
    if (tweet) g.rider.garage.tweet = () => realScooter(tweet, low ? ROWS.tweet : null, "LU|CA");
    g.rider.arrived();
  });
}
