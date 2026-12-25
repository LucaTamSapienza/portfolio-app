// Who is in the picture. Real bodies replace the stand-ins as soon as they are on disk.
import { Box3, Group, NoColorSpace, TextureLoader, Vector3, type Object3D } from "three/webgpu";
import type { Game } from "../game.ts";
import { outfit } from "../core/matter.ts";
import { asMoving } from "../world/sun.ts";
import { realScooter } from "./bodies.ts";
import { Luca } from "./luca/body.ts";
import { loadFabrics, tailor } from "./luca/cloth.ts";
import { Lulu } from "./lulu/body.ts";

/** What has to be there before the first frame. */
export async function enrol(g: Game) {
  new TextureLoader().loadAsync(`${g.assets.base}vehicles/contact.png`).then((t) => { t.colorSpace = NoColorSpace; g.contact.picture = t; }, () => {});
  const r = g.rider, far = g.stage.tier.lod === 1, best = async (n: string) => (far ? await g.assets.model(`${n}_lod1.glb`) : null) ?? (await g.assets.model(`${n}.glb`));
  const [symphony, cat, man, pack, cloth] = await Promise.all([best("vehicles/scooter"), best("actors/lulu"), best("actors/luca"), best("actors/backpack"), loadFabrics(`${g.assets.base}tex/fabric/`, g.stage.tier.aniso).catch(() => null)]);
  if (symphony) { r.garage.symphony = () => realScooter(symphony); r.ride(); }
  if (man && pack) {
    const l = new Luca(man, cloth), lid = resting(l.helmet); outfit(pack.scene, tailor(cloth)); l.socket.add(pack.scene); r.cast.luca.removeFromParent(); lid.position.set(0, 0.8, -0.16); lid.rotation.set(0.05, 0.5, 0); r.lean.add(lid); asMoving(lid);
    r.cast = {
      ...r.cast, luca: l.root, nest: pack.scene.getObjectByName("socket_lulu") ?? pack.scene, tuck: new Vector3(), dress: (on) => l.dress(on), step: (k) => l.play(k, { speed: 1.3 }),
      pose(rider, dt) {
        const act = rider.getting === "off" || rider.getting === "on" || rider.doing; if (rider.doing) l.play(rider.doing as "idle"); l.update(dt, act ? "act" : rider.mode === "ride" ? "ride" : "walk", rider.pace, rider.bike, rider.body);
        lid.visible = rider.mode !== "ride" && !rider.getting;
      },
    };
  }
  if (cat) {
    const l = new Lulu(cat, g.light, g.stage.tier.fur), before = r.cast.pose; r.cast.lulu.removeFromParent(); r.cast.lulu = l.root; r.cast.lift = 0; r.cast.look = (y, p, t) => l.look(y, p, t);
    r.cast.pose = (rider, dt) => {
      before(rider, dt); const b = rider.bike, in_ = !rider.cat.out && !rider.leap; l.pose(in_ ? "backpack" : rider.cat.sit > 0.6 ? "sit" : "idle"); l.update(dt, rider.leap ? 1.7 : in_ ? 0 : rider.cat.pace);
      const on = rider.mode === "ride"; l.air(on ? -b.vx * 0.09 : 0, 0, on ? -b.vz * 0.09 : 0, dt); l.pupil(1 - Math.min(1, Math.max(0, (g.air.brightness - 0.05) * 1.1)));
    };
  }
  r.seat();
}
/** A copy of the helmet that sits on its own rim, for the seat. */
function resting(helmet: Object3D) { const c = helmet.clone(true), out = new Group(), box = new Box3(); c.position.set(0, 0, 0); c.quaternion.identity(); c.visible = true; c.updateMatrixWorld(true); box.setFromObject(c); const m = box.getCenter(new Vector3()); c.position.set(-m.x, -box.min.y, -m.z); out.add(c); return out; }

/** What can arrive while the visitor is already riding. */
export async function enrolLater(g: Game) {
  const tweet = await g.assets.model("vehicles/scooter_tweet.glb"); if (tweet) g.rider.garage.tweet = () => realScooter(tweet); g.rider.arrived();
}
