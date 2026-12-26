// A room seen from its own cameras, with the renderer of the game. Only for judging.
// ?set=garage&cam=cam_bench | x,y,z,lookx,looky,lookz,fov &moment=enter|during|end&state=rest|home&fly=graphics&door=1&exp=1&bulb=3&screen=1&day=1&who
import { Color, DirectionalLight, Mesh, PerspectiveCamera, SphereGeometry, Vector3 } from "three/webgpu";
import { KTX2Loader } from "three/addons/loaders/KTX2Loader.js";
import { Stage } from "../../src/core/stage.ts";
import { setLights, solid } from "../../src/core/matter.ts";
import { Surround } from "../../src/world/surround.ts";
import { loadSet, type Lamp, type Moment } from "../../src/world/set.ts";
const Q = new URLSearchParams(location.search),
  num = (k: string, d: number) => +(Q.get(k) ?? d),
  W = window as any;
async function main() {
  const cam = new PerspectiveCamera(43, innerWidth / innerHeight, 0.03, 60),
    stage = new Stage(document.querySelector("canvas")!);
  await stage.init(cam);
  const ktx2 = new KTX2Loader().setTranscoderPath("/node_modules/three/examples/jsm/libs/basis/").detectSupport(stage.renderer),
    cube = new Surround(stage, 128),
    sun = new DirectionalLight();
  sun.intensity = 0;
  stage.scene.add(sun);
  setLights([sun], cube.target.texture, cube.size, () => cube.blind);
  const t0 = performance.now(),
    room = await loadSet(Q.get("set") ?? "garage", { ktx2 }),
    loaded = performance.now() - t0,
    scene = stage.scene;
  scene.add(room.root);
  W.room = room;
  const moment = (Q.get("moment") ?? "during") as Moment;
  let exposure = room.moment(moment);
  for (const l of ["bulb", "screen", "day"] as Lamp[]) if (Q.has(l)) room.lamps[l].setRGB(...room.info.lamps[l]).multiplyScalar(num(l, 1));
  room.relight();
  exposure = num("exp", exposure);
  scene.background = room.lamps.day.clone().multiplyScalar(num("sky", 0.5));
  room.door(num("door", 1));
  const home = Q.get("state") === "home",
    out = (Q.get("out") ?? "").split(",");
  for (const p of room.pieces)
    if (home && !out.includes(p.slice(5))) {
      room.lay(p, "home");
      room.wear(p, "all");
    }
  if (home && room.nodes.cables) room.nodes.cables.visible = !Q.has("nocables");
  const lamps = [
    ["bulb", room.lamps.bulb, 14],
    ["led", room.lamps.screen, 1.6],
    ["key", room.lamps.screen, 1.6],
    ["light_ceiling", room.lamps.bulb, 9],
    ...["screen", "screen_1", "screen_2", "screen_3", "screen_4"].map((k) => [k, room.lamps.screen, 0.55]),
  ] as [string, Color, number][];
  for (const [n, c, k] of lamps)
    room.nodes[n]?.traverse((o) => {
      const m = (o as Mesh).material as any;
      if (m) {
        m.emissive.copy(c);
        m.emissiveIntensity = k;
      }
    });
  if (Q.has("ball")) {
    const [x, y, z, r] = Q.get("ball")!.split(",").map(Number),
      b = new Mesh(new SphereGeometry(r || 0.1, 48, 24), solid({ color: 0x999999, rough: 0.6 }));
    b.position.set(x, y, z);
    b.receiveShadow = true;
    room.root.add(b);
    b.userData.soft = room.soft(b);
  }
  const c = Q.get("cam") ?? "cam_bench",
    e = room.info.eyes[c];
  if (e) {
    cam.position.copy(room.nodes[c].getWorldPosition(new Vector3()));
    cam.lookAt(new Vector3(...e.look));
    cam.fov = num("fov", e.fov);
  } else {
    const v = c.split(",").map(Number);
    cam.position.set(v[0], v[1], v[2]);
    cam.lookAt(v[3], v[4], v[5]);
    cam.fov = v[6] ?? 43;
  }
  cam.updateProjectionMatrix();
  cam.updateMatrixWorld();
  scene.updateMatrixWorld(true);
  const centre = (Q.get("cube") ?? "").split(",").map(Number);
  cube.all(centre.length === 3 ? new Vector3(...centre) : new Vector3(0, 1.45, 3.4));
  (stage.look.exposure as any).value = exposure;
  const frames = num("frames", 30);
  let n = 0,
    t1 = 0;
  if (Q.has("cube")) cube.all(new Vector3(0, 1.45, 3.4));
  stage.renderer.setAnimationLoop(() => {
    stage.render();
    if (++n === 10) t1 = performance.now();
    if (n === frames) {
      const i = stage.renderer.info.render as any;
      W.stats = {
        ms: +((performance.now() - t1) / (frames - 10)).toFixed(1),
        loaded: Math.round(loaded),
        tris: i.triangles,
        calls: i.drawCalls ?? i.calls,
        tier: stage.tier.name,
        webgpu: stage.webgpu,
        ...(Q.has("who") && { nodes: Object.keys(room.nodes) }),
      };
      W.done = true;
    }
  });
}
main().catch((e) => {
  console.error("VIEW", e?.stack ?? e);
  W.failed = String(e?.stack ?? e);
});
