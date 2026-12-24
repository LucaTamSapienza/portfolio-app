// Two vehicles from before: the first scooter, outside the high school, and the car that paid for the one you ride.
import { TWEET, SYMPHONY } from "../actors/scooter.ts";
import type { Game, Play, PlayMaker } from "../game.ts";
import type { Place } from "../world/place.ts";
import { Rider } from "../actors/rider.ts";
import { asStatic } from "../world/sun.ts";
import { block, words } from "./kit.ts";

export const tweet: PlayMaker = (g: Game, place: Place): Play => {
  const m = place.plan.markers.tweet, y = place.ground.height(m.x, m.z), decoy = new Rider(); const bike = decoy.body.root; decoy.swapScooter(0x141416); const shape = decoy.body.root; void bike;
  shape.removeFromParent(); shape.position.set(m.x, y, m.z); shape.rotation.set(0, m.yaw + 0.25, 0.14); place.root.add(shape); asStatic(shape); let riding = false;
  const act = async () => {
    await g.hud.fade(true, 260); const b = g.rider.bike;
    if (!riding) { riding = true; g.rider.swapScooter(0x141416, TWEET); shape.visible = false; b.place(m.x + 1.1 * Math.cos(m.yaw), m.z - 1.1 * Math.sin(m.yaw), m.yaw, place.ground); b.engineOn = true; g.rig.snap(g.rider.subject()); }
    await g.hud.fade(false, 420); g.hud.say("My first scooter, a Peugeot Tweet 50. Yes, that's as fast as it goes.");
  };
  return { spots: [{ id: "tweet", x: m.x, z: m.z, r: 4.2, s: place.route.project(m.x, m.z).s, label: "Take the old one", act, quiet: true }], dispose() { if (riding) g.rider.swapScooter(0x4a5057, SYMPHONY); } };
};

export const panda: PlayMaker = (g: Game, place: Place): Play => {
  const p = place.plan.props.find((q) => q.type === "panda_sale")!, m = place.plan.markers.panda, sign = words([{ text: "FOR SALE", size: 0.13, weight: 800 }], { w: 0.72, h: 0.24, ink: "#171717", paper: "#f3efe2", align: "center", pad: 0.05 }); let sold = false;
  sign.position.set(p.x - Math.cos(p.yaw) * 0.86, p.y + 1.28, p.z + Math.sin(p.yaw) * 0.86); sign.rotation.y = p.yaw - Math.PI / 2; place.root.add(sign);
  const act = async () => { sold = true; g.sound.hit("paper"); const s = words([{ text: "SOLD", size: 0.15, weight: 800 }], { w: 0.72, h: 0.24, ink: "#a3170f", paper: "#f3efe2", align: "center", pad: 0.04 }); s.position.copy(sign.position); s.position.x -= Math.cos(p.yaw) * 0.006; s.rotation.copy(sign.rotation); s.rotation.z = 0.12; place.root.add(s); g.hud.say("I sold it to buy the scooter I'm on."); await g.clock.wait(1.2); };
  void block; void sold;
  return { spots: [{ id: "panda", x: m.x, z: m.z, r: 4.6, s: place.route.project(m.x, m.z).s, label: "Look at the car", act, quiet: true }] };
};
