// A finished place seen from anywhere, with the renderer of the game. Only for judging.
// ?place=borgata&cam=x,z,yaw,pitch,height&fov=50&wet=0&grey (grey boxes where the level has nothing)&set=garage&door=1 (a room behind its opening)
import {
  ACESFilmicToneMapping,
  DirectionalLight,
  Frustum,
  Matrix4,
  Mesh,
  MeshBasicNodeMaterial,
  PerspectiveCamera,
  SphereGeometry,
  BackSide,
  Vector3,
  type Texture,
  PlaneGeometry,
} from "three/webgpu";
import * as TSL from "three/tsl";
import { KTX2Loader } from "three/addons/loaders/KTX2Loader.js";
import { Stage } from "../../src/core/stage.ts";
import { Ground, type Layout } from "../../src/world/layout.ts";
import { greybox } from "../../src/world/greybox.ts";
import { loadLevel, stars, type Level } from "../../src/world/level.ts";
import { loadSet, type Moment } from "../../src/world/set.ts";
import { Surround } from "../../src/world/surround.ts";
import { setLights } from "../../src/core/matter.ts";
import { StreetKit, StreetMaterial } from "../../src/world/materials.ts";
import { SunShadow, asStatic } from "../../src/world/sun.ts";
void ACESFilmicToneMapping;
const {
  texture,
  vec2,
  vec3,
  asin,
  atan,
  positionWorldDirection,
  fog,
  exp,
  positionView,
  float,
  positionWorld,
  cameraPosition,
  mix,
  max,
  dot,
  clamp,
} = TSL as any;
const Q = new URLSearchParams(location.search),
  num = (k: string, d: number) => +(Q.get(k) ?? d),
  W = window as any;

const dome = (sky: Texture, night: boolean) => {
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
  ).level(0).rgb;
  if (night) m.colorNode = (m.colorNode as any).add(stars(d));
  const o = new Mesh(new SphereGeometry(1500, 48, 24), m);
  o.renderOrder = -10;
  o.frustumCulled = false;
  return o;
};
async function main() {
  const cam = new PerspectiveCamera(num("fov", 50), innerWidth / innerHeight, 0.08, 1800),
    stage = new Stage(document.querySelector("canvas")!);
  await stage.init(cam);
  const place = Q.get("place") ?? "borgata",
    plan = (await (await fetch(`/src/world/layouts/${place}.json`)).json()) as Layout,
    ground = new Ground(plan),
    ktx2 = new KTX2Loader().setTranscoderPath("/node_modules/three/examples/jsm/libs/basis/").detectSupport(stage.renderer),
    kit = new StreetKit(ktx2);
  if (Q.has("mirror")) {
    const r = (TSL as any).reflector({ resolutionScale: 0.5 }),
      [mx, mz] = (Q.get("cam") ?? "0,0").split(",").map(Number);
    r.target.rotateX(-Math.PI / 2);
    r.target.position.y = ground.height(mx, mz);
    r.target.updateMatrixWorld();
    stage.scene.add(r.target);
    kit.reflection = r;
  }
  const level: Level = await loadLevel(place, { ktx2, kit, light: Q.has("light") });
  kit.wet.value = num("wet", 0);
  W.level = level;
  W.stage = stage;
  W.kit = kit;
  {
    const [mx, mz] = (Q.get("cam") ?? "0.5,56").split(",").map(Number);
    level.look(mx, mz, Q.has("reach") ? num("reach", 85) : undefined);
  }
  const scene = stage.scene;
  scene.add(level.root, dome(level.sky, level.info.skyE < 0.1));
  scene.environment = level.sky;
  scene.environmentIntensity = 1;
  if (Q.has("mural")) {
    // a painted sheet on the named wall, lit by the wall's own baked light
    const S = level.info.walls!.mural,
      w = S.length * S[0].width,
      q = S[0],
      m = new StreetMaterial();
    m.metalness = 0;
    m.openNode = float(0.4);
    m.colorNode = vec3(0.12, 0.3, 0.5);
    (m as any).lightMapNode = level.wallLight("mural");
    const o = new Mesh(new PlaneGeometry(w * 0.5, 3), m),
      at = w * 0.5;
    o.position.set(q.o[0] + q.u[0] * at + q.n[0] * 0.02, q.ground + 2.6, q.o[2] + q.u[2] * at + q.n[2] * 0.02);
    o.rotation.y = Math.atan2(q.n[0], q.n[2]);
    o.receiveShadow = true;
    scene.add(o);
  }
  if (Q.has("set")) {
    // the room stands behind its opening: +z goes in, the anchor looks out
    const off = new DirectionalLight(),
      cube = new Surround(stage, 128);
    off.intensity = 0;
    scene.add(off);
    setLights([off], cube.target.texture, cube.size, () => cube.blind);
    const name = Q.get("set")!,
      [x, y, z, a] = level.info.anchors[name] as unknown as number[],
      room = await loadSet(name, { ktx2 });
    room.root.position.set(x, y, z);
    room.root.rotation.y = a + Math.PI;
    room.moment((Q.get("moment") ?? "enter") as Moment);
    if (Q.has("lamps")) for (const l of Object.values(room.lamps)) l.multiplyScalar(num("lamps", 1));
    room.relight();
    room.door(num("door", 1));
    scene.add(room.root);
    W.room = room;
    scene.updateMatrixWorld(true);
    W.paint = () => cube.all(new Vector3(x, y + 1.45, z).add(new Vector3(0, 0, 3).applyAxisAngle(new Vector3(0, 1, 0), a + Math.PI)));
  }
  if (Q.has("grey")) {
    const g = greybox(plan, ground, new Set(["ground", "buildings", "walls"]));
    asStatic(g);
    scene.add(g);
  }
  const [cx, cz, yaw, pitch, h] = (Q.get("cam") ?? "0.5,56,0,-0.02,1.6").split(",").map(Number);
  cam.position.set(cx, ground.height(cx, cz) + (h ?? 1.6), cz);
  cam.lookAt(cam.position.clone().add(new Vector3(Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch))));
  cam.updateMatrixWorld();
  const s = level.info.sun;
  {
    const z = level.info.haze,
      t = s?.toward ?? [0, 1, 0],
      v = positionWorld.sub(cameraPosition).normalize(),
      g = clamp(dot(v, vec3(...t)), 0, 1).pow(6),
      density = num("haze", z.density);
    scene.fogNode = fog(
      mix(vec3(...z.away), vec3(...z.toward), s ? g : 0).mul(num("hazelight", 0.9)),
      float(1).sub(exp(positionView.length().mul(-density))),
    );
  }
  if (Q.has("glow")) {
    const k = num("glow", 1);
    for (const [i, f] of level.info.anchors.office ?? []) if (k > 1 || f === 3) level.glow(i, 2.4, 1.7, 0.95);
  }
  if (s && !Q.has("noshadow")) {
    const sun = new DirectionalLight();
    sun.color.setRGB(...s.color);
    sun.intensity = s.intensity;
    sun.position
      .set(...s.toward)
      .multiplyScalar(100)
      .add(cam.position);
    sun.target.position.copy(cam.position);
    sun.castShadow = true;
    scene.add(sun, sun.target);
    const sh = new SunShadow(sun, { far: 4096, near: 4096, moving: 512, nearSpan: 44, movingSpan: 8 });
    (sun.shadow as any).shadowNode = sh;
    sh.attach(scene);
    sh.aim(new Vector3(...s.toward), cam.position, 260, 260);
    sh.follow(cam.position.clone().addScaledVector(new Vector3(Math.sin(yaw), 0, Math.cos(yaw)), 12));
    W.sh = sh;
  }
  (stage.look.exposure as any).value = num("exp", level.exposure(cx, cz, yaw));
  (stage.look.fade as any).value = 0;
  scene.matrixWorldAutoUpdate = true;
  W.paint?.();
  const frames = num("frames", 40);
  let n = 0,
    t0 = 0;
  stage.renderer.setAnimationLoop(() => {
    stage.render();
    if (++n === 10) t0 = performance.now();
    if (n === frames) {
      const i = stage.renderer.info.render as any;
      W.stats = {
        ms: +((performance.now() - t0) / (frames - 10)).toFixed(1),
        tris: i.triangles,
        calls: i.drawCalls ?? i.calls,
        tier: stage.tier.name,
        webgpu: stage.webgpu,
        size: stage.resolution,
        exp: +(stage.look.exposure as any).value.toFixed(2),
      };
      {
        const f: any = {};
        cam.updateMatrixWorld();
        const fr = new Frustum().setFromProjectionMatrix(new Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse));
        level.root.traverse((o: any) => {
          if (!o.isMesh || !o.visible || !fr.intersectsObject(o)) return;
          const k = (o.parent?.name || "") + "/" + o.material.name;
          f[k] = (f[k] ?? 0) + ((o.geometry.index?.count ?? 0) / 3) * (o.count ?? 1);
        });
        if (Q.has("who"))
          W.stats.who = Object.entries(f)
            .sort((a: any, b: any) => b[1] - a[1])
            .slice(0, 14)
            .map(([k, v]: any) => `${k} ${Math.round(v / 1000)}k`);
      }
      W.done = true;
    }
  });
}
main().catch((e) => {
  console.error("VIEW", e?.stack ?? e);
  W.failed = String(e?.stack ?? e);
});
