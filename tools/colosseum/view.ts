// The monument seen from anywhere, with the renderer of the game. Only for judging.
// ?cam=x,y,z&look=x,y,z  or  ?ring=<bay>&turn=<radians from the way ahead>&out=13.5&h=1.6   &lit=0|half|1|<storey levels> &fov= &wet= &text=1
import {
  BackSide,
  CanvasTexture,
  Mesh,
  MeshBasicNodeMaterial,
  PerspectiveCamera,
  SphereGeometry,
  SRGBColorSpace,
  SpotLight,
  Vector3,
  type Texture,
} from "three/webgpu";
import * as TSL from "three/tsl";
import { KTX2Loader } from "three/addons/loaders/KTX2Loader.js";
import { Stage } from "../../src/core/stage.ts";
import { loadColosseum } from "../../src/world/colosseum.ts";
import { Ground, type Layout } from "../../src/world/layout.ts";
import { greybox } from "../../src/world/greybox.ts";
import { StreetKit } from "../../src/world/materials.ts";
const { texture, vec2, vec3, asin, atan, positionWorldDirection, float, max } = TSL as any,
  Q = new URLSearchParams(location.search),
  num = (k: string, d: number) => +(Q.get(k) ?? d),
  W = window as any;

const dome = (sky: Texture) => {
  const d = positionWorldDirection,
    m = new MeshBasicNodeMaterial({ side: BackSide, depthWrite: false, fog: false });
  m.colorNode = texture(
    sky,
    vec2(
      atan(d.z, d.x)
        .div(Math.PI * 2)
        .add(0.5),
      float(0.5).sub(asin(max(d.y, 0.004)).div(Math.PI)),
    ),
  )
    .level(0)
    .rgb.min(0.02)
    .mul(0.35)
    .add(vec3(0.0012, 0.0018, 0.0042));
  const o = new Mesh(new SphereGeometry(900, 48, 24), m);
  o.renderOrder = -10;
  o.frustumCulled = false;
  return o;
};
function writing(a: string, b: string) {
  const c = document.createElement("canvas");
  c.width = 2048;
  c.height = 540;
  const g = c.getContext("2d")!;
  g.fillStyle = "#ffe2b8";
  g.textAlign = "center";
  g.font = "600 270px Georgia, serif";
  g.fillText(a, 1024, 265);
  g.font = "500 100px Georgia, serif";
  g.fillText(b, 1024, 470);
  const t = new CanvasTexture(c);
  t.colorSpace = SRGBColorSpace;
  return t;
}
async function main() {
  const cam = new PerspectiveCamera(num("fov", 50), innerWidth / innerHeight, 0.08, 1800),
    stage = new Stage(document.querySelector("canvas")!);
  await stage.init(cam);
  const ktx2 = new KTX2Loader().setTranscoderPath("/node_modules/three/examples/jsm/libs/basis/").detectSupport(stage.renderer),
    kit = new StreetKit(ktx2);
  kit.wet.value = num("wet", 0.4);
  const t0 = performance.now(),
    C = await loadColosseum({ ktx2, kit, camera: cam, light: stage.tier.lod === 1 }),
    load = performance.now() - t0;
  W.C = C;
  const plan = (await (await fetch("/src/world/layouts/colosseo.json")).json()) as Layout,
    ground = new Ground(plan),
    sky = await ktx2.loadAsync("/assets/tex/sky_colosseo.ktx2"),
    grey = greybox(plan, ground, new Set(["colosseum", "portals"]));
  // the street belongs to somebody else: here only something dark enough to catch the light
  grey.traverse((o: any) => {
    if (o.name === "ground") {
      o.material.lightMapNode = C.groundLight.add(vec3(0.11, 0.07, 0.045).mul(0.6 * Math.PI));
      o.material.colorNode = vec3(0.075, 0.07, 0.066);
      o.material.roughness = 0.55;
    }
  });
  stage.scene.add(C.root, grey, dome(sky));
  C.base.value = num("base", 1);
  C.lamp.value = num("lamp", 1);
  const ring = Q.get("ring");
  if (ring) {
    const b = C.bayAt(+ring),
      out = num("out", 13.5),
      t = num("turn", 0),
      x = b.x + b.nx * out,
      z = b.z + b.nz * out,
      yaw = Math.atan2(b.nz, -b.nx) + t;
    cam.position.set(x, num("h", 1.6), z);
    cam.lookAt(x + Math.sin(yaw), num("h", 1.6) + Math.tan(num("pitch", 0.12)), z + Math.cos(yaw));
  } else {
    const p = (Q.get("cam") ?? "0,10,161").split(",").map(Number),
      l = (Q.get("look") ?? "0,20,0").split(",").map(Number);
    cam.position.set(p[0], p[1], p[2]);
    cam.lookAt(l[0], l[1], l[2]);
  }
  cam.updateMatrixWorld();
  const lit = Q.get("lit") ?? "1",
    at = +(Q.get("at") ?? ring ?? 20);
  for (let i = 0; i < 80; i++)
    for (let f = 0; f < 3; f++)
      C.level(
        i,
        f,
        lit === "half" ? Math.max(0, 1 - (Math.abs(i - at) + f * 1.6) / 6) : lit === "one" ? (i === at && f === 0 ? 1 : 0) : +lit,
      );
  if (Q.has("text"))
    C.projector.set(0, writing("KERBY", "it answers so people do not have to"), +(Q.get("text") || at), 2.6, num("beam", 1.6));
  if (Q.has("head")) {
    const s = new SpotLight(0xfff0d8, 300, 60, 0.5, 0.6, 2);
    s.position.copy(cam.position).add(new Vector3(0, -0.7, 0));
    cam.getWorldDirection(s.target.position).multiplyScalar(20).add(cam.position);
    s.target.position.y = 0;
    stage.scene.add(s, s.target);
  }
  (stage.look.exposure as any).value = num("exp", 1.5);
  (stage.look.bloom as any).value = 0.25;
  (stage.look.fade as any).value = 0;
  const frames = num("frames", 40);
  let n = 0,
    t1 = 0;
  stage.renderer.setAnimationLoop(() => {
    C.update(0.016);
    stage.render();
    if (++n === 10) t1 = performance.now();
    if (n === frames) {
      const i = stage.renderer.info.render as any;
      W.stats = {
        load: Math.round(load),
        ms: +((performance.now() - t1) / (frames - 10)).toFixed(1),
        tris: i.triangles,
        calls: i.drawCalls ?? i.calls,
        own: C.stats,
        tier: stage.tier.name,
        webgpu: stage.webgpu,
      };
      W.done = true;
    }
  });
}
main().catch((e) => {
  console.error("VIEW", e?.stack ?? e);
  W.failed = String(e?.stack ?? e);
});
