// Who is in the picture. Real bodies replace the stand-ins as soon as they are on disk.
import { NoColorSpace, TextureLoader } from "three/webgpu";
import type { Game } from "../game.ts";
import { realScooter } from "./bodies.ts";
import { Lulu } from "./lulu/body.ts";

/** What has to be there before the first frame. */
export async function enrol(g: Game) {
  new TextureLoader().loadAsync(`${g.assets.base}vehicles/contact.png`).then((t) => { t.colorSpace = NoColorSpace; g.contact.picture = t; }, () => {});
  const [symphony, cat] = await Promise.all([g.assets.model("vehicles/scooter.glb"), g.assets.model("actors/lulu.glb")]);
  if (symphony) { g.rider.garage.symphony = () => realScooter(symphony, g.light, { beam: true }); g.rider.ride(); }
  if (cat) {
    const l = new Lulu(cat, g.light, g.stage.tier.fur), r = g.rider; r.cast.lulu.removeFromParent(); r.cast.lulu = l.root; r.cast.lift = 0; r.cast.look = (y, p, t) => l.look(y, p, t); const before = r.cast.pose;
    r.cast.pose = (rider, dt) => {
      before?.(rider, dt); const b = rider.bike, on = rider.mode === "ride"; l.pose(on ? "backpack" : rider.cat.sit > 0.6 ? "sit" : "idle"); l.update(dt, on ? 0 : rider.cat.pace);
      l.air(on ? -b.vx * 0.09 : 0, 0, on ? -b.vz * 0.09 : 0, dt); l.pupil(1 - Math.min(1, Math.max(0, (g.air.brightness - 0.05) * 1.1)));
    };
    r.seat();
  }
}
/** What can arrive while the visitor is already riding. */
export async function enrolLater(g: Game) {
  const tweet = await g.assets.model("vehicles/scooter_tweet.glb"); if (tweet) g.rider.garage.tweet = () => realScooter(tweet, g.light, { beam: true });
}
