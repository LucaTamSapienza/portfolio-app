// Two vehicles from before: the first scooter, outside the high school, and the car that paid for the one you ride.
import { Box3, Matrix4, Vector3, type Object3D } from "three/webgpu";
import { RESTING } from "../actors/bodies.ts";
import { TWEET, SYMPHONY } from "../actors/scooter.ts";
import type { Game, Play, PlayMaker } from "../game.ts";
import type { Place } from "../world/place.ts";
import { stains } from "../world/stains.ts";
import { asStatic, away } from "../world/sun.ts";
import { upright, words } from "./kit.ts";

export const tweet: PlayMaker = (g: Game, place: Place): Play => {
  const m = place.plan.markers.tweet,
    y = place.ground.height(m.x, m.z);
  let riding = false,
    gone = false,
    here = false,
    hide = () => {},
    it: Object3D | null = null,
    far = false;
  const under = stains([
    { m: new Matrix4().makeRotationY(m.yaw + 0.25).setPosition(m.x, y, m.z), w: 0.3, l: 0.86 },
    { m: new Matrix4().makeRotationY(m.yaw + 0.25).setPosition(m.x, y + 0.001, m.z), w: 0.16, l: 0.72 },
  ]);
  // it arrives when the visitor is already riding: until then nobody is close enough to miss it
  void g.rider.later.then(async () => {
    const body = g.rider.garage.tweet?.();
    if (!body || gone) return;
    const shape = body.root;
    body.pose({ steerAngle: 0.45, fork: 0, shock: 0, wheelF: 0, wheelR: 0, stand: 1, engineOn: false, braking: 0 } as any, 9);
    shape.position.set(m.x, y, m.z);
    shape.rotation.set(0, m.yaw + 0.25, -RESTING);
    await g.stage.compile(shape);
    if (gone || riding) return;
    place.root.add(shape, under);
    here = true;
    asStatic(shape);
    it = shape;
    g.air.shadow.refresh();
    hide = () => {
      shape.visible = under.visible = false;
      g.air.shadow.refresh();
    };
  });
  const act = async () => {
    if (!g.rider.garage.tweet) return;
    await g.fade(true, 0.26);
    const b = g.rider.bike;
    if (!riding) {
      riding = true;
      g.rider.ride(TWEET);
      hide();
      b.place(m.x + 1.1 * Math.cos(m.yaw), m.z - 1.1 * Math.sin(m.yaw), m.yaw, place.ground);
      b.engineOn = true;
      g.rig.snap(g.rider.subject());
    }
    await g.fade(false, 0.42);
    g.hud.say("My first scooter, a Peugeot Tweet 50. Yes, that's as fast as it goes.");
  };
  return {
    spots: [
      {
        id: "tweet",
        x: m.x,
        z: m.z,
        get r() {
          return here ? 4.2 : 0;
        },
        s: place.route.project(m.x, m.z).s,
        label: "Ride my first scooter",
        act,
        quiet: true,
        on: () => ({ x: m.x, y: y + 1.16, z: m.z }),
      },
    ],
    update() {
      const s = g.rider.subject(),
        f = Math.hypot(s.x - m.x, s.z - m.z) > 90;
      if (it && f !== far) away(it, (far = f));
    },
    dispose() {
      gone = true;
      under.geometry.dispose();
      if (riding) g.rider.ride(SYMPHONY);
    },
  };
};

export const panda: PlayMaker = (g: Game, place: Place): Play => {
  const m = place.plan.markers.panda,
    card = new Vector3();
  let sold = false;
  const act = async () => {
    if (!sold) {
      sold = true;
      g.sound.hit("paper");
      const car = place.spots.get("sale"),
        model = await g.assets.model("vehicles/panda.glb"),
        card = model?.scene.getObjectByName("sign_for_sale");
      if (car && card) {
        // stuck across the card on the rear window, a little crooked, the way people do it
        model!.scene.updateMatrixWorld(true);
        const box = new Box3().setFromObject(card),
          c = box.getCenter(new Vector3()),
          d = box.getSize(new Vector3()),
          up = new Vector3(0, d.y, d.z).normalize(),
          out = new Vector3(0, d.z, -d.y).normalize(),
          s = words([{ text: "SOLD", size: 0.075, weight: 800 }], {
            w: 0.3,
            h: 0.11,
            ink: "#a3170f",
            paper: "#f3efe2",
            align: "center",
            pad: 0.012,
            px: 1200,
          });
        s.matrixAutoUpdate = false;
        s.matrix
          .makeBasis(up.clone().cross(out), up, out)
          .multiply(new Matrix4().makeRotationZ(0.13))
          .setPosition(c.addScaledVector(out, 0.006))
          .premultiply(car);
        s.matrixWorldNeedsUpdate = true;
        place.root.add(s);
        // on a tall screen the car stands outside the frame: the eye goes and reads the card
        if (upright()) {
          const look = c.clone().applyMatrix4(car),
            pos = c
              .clone()
              .add(new Vector3(0.55, 0.42, -2.9))
              .applyMatrix4(car);
          g.rig.play({ pos, look: look.setY(look.y - 0.12), fov: 42 }, 1.3);
          await g.clock.wait(1.1);
        }
      }
    }
    g.hud.say("I sold it to buy the scooter I'm on.");
    await g.clock.wait(1.2);
  };
  return {
    spots: [
      {
        id: "panda",
        x: m.x,
        z: m.z,
        r: 4.6,
        s: place.route.project(m.x, m.z).s,
        label: "Look at my old car",
        act,
        quiet: true,
        on: () => {
          const car = place.spots.get("sale");
          return car ? card.set(0.18, 1.55, -1.1).applyMatrix4(car) : card.set(m.x, place.ground.height(m.x, m.z) + 1.55, m.z);
        } /* over the card on the rear window, and not on the piece of road where he stops to read it */,
      },
    ],
  };
};
