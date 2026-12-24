// The bench for Lulù. Everything is in the address, so a script can take the same picture twice:
// ?clip=sit&t=0.4&cam=x,y,z&at=x,y,z&fov=20&sun=az,el&light=day|dawn|night|flat&shells=24&gl=1&pupil=.3&push=x,y,z&play=1
import {
  AgXToneMapping, AnimationMixer, AnimationUtils, Color, CylinderGeometry, TorusGeometry, DirectionalLight, HemisphereLight, Mesh, PCFShadowMap, PerspectiveCamera, PlaneGeometry, Scene, SphereGeometry,
  Vector3, type AnimationClip, type SkinnedMesh,
} from "three";
import { GPUTimer, MeshBasicNodeMaterial, MeshStandardNodeMaterial, PMREMGenerator, WebGPURenderer } from "three/webgpu";
import { color, mix, normalWorldGeometry, positionWorld, smoothstep, vec3, dot, float } from "three/tsl";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { corneaMaterial, eyeMaterial } from "../src/actors/lulu/eye.ts";
import { growFur } from "../src/actors/lulu/fur.ts";

const q = new URLSearchParams(location.search);
const num = (k: string, d: number) => (q.has(k) ? Number(q.get(k)) : d);
const vec = (k: string, d: [number, number, number]) => new Vector3(...((q.get(k)?.split(",").map(Number) as [number, number, number]) ?? d));

const renderer = new WebGPURenderer({ antialias: true, forceWebGL: q.has("gl") });
renderer.setPixelRatio(num("dpr", 1));
renderer.setSize(innerWidth, innerHeight);
renderer.toneMapping = AgXToneMapping;
renderer.toneMappingExposure = num("exposure", 1);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = PCFShadowMap;
document.body.appendChild(renderer.domElement);
await renderer.init();

console.log("backend", (renderer.backend as any).isWebGPUBackend ? "WebGPU" : "WebGL 2");
const look = q.get("light") ?? "day";
const L = {
  day: { sky: "#86a8d0", hor: "#d5dbdf", gnd: "#7d766b", sun: "#fff0dc", power: 5.5, env: 1.0 },
  dawn: { sky: "#6f86ad", hor: "#ffb277", gnd: "#4d4844", sun: "#ffb06a", power: 6.5, env: 0.75 },
  night: { sky: "#0a0f1c", hor: "#2a2018", gnd: "#0b0a09", sun: "#ffa95a", power: 2.2, env: 0.8 },
  flat: { sky: "#cfd3d6", hor: "#cfcfca", gnd: "#8d8880", sun: "#ffffff", power: 1.2, env: 1.0 },
}[look]!;

const scene = new Scene();
const [az, el] = (q.get("sun") ?? "35,45").split(",").map((x) => (Number(x) * Math.PI) / 180);
const toSun = new Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el));
const sky = new Mesh(new SphereGeometry(20, 48, 32), new MeshBasicNodeMaterial({ side: 1 }));
{
  const d = positionWorld.normalize(), y = d.y;
  const s = mix(color(L.hor), color(L.sky), smoothstep(0, 0.45, y));
  const near = dot(d, vec3(toSun.x, toSun.y, toSun.z)).max(0);
  (sky.material as any).colorNode = mix(s.add(color(L.sun).mul(near.pow(24).mul(look === "dawn" ? 2.5 : 0.8))), color(L.gnd), smoothstep(0.0, -0.06, y)).mul(float(1));
}
const envScene = new Scene(); envScene.add(sky);
const pm = new PMREMGenerator(renderer);
scene.environment = pm.fromScene(envScene, 0, 0.1, 50).texture;
scene.environmentIntensity = L.env;
scene.add(sky);
void HemisphereLight; void normalWorldGeometry;

const sun = new DirectionalLight(new Color(L.sun), L.power);
sun.position.copy(toSun).multiplyScalar(3);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -0.6, right: 0.6, top: 0.6, bottom: -0.6, near: 0.5, far: 6 });
sun.shadow.normalBias = 0.002; sun.shadow.radius = 3;
scene.add(sun);

const floor = new Mesh(new PlaneGeometry(40, 40), new MeshStandardNodeMaterial({ color: 0x6d6862, roughness: 0.9 }));
floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true;
if (!q.has("nofloor")) scene.add(floor);

const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(`/assets/actors/${q.get("file") ?? "lulu"}.glb`);
const cat = gltf.scene; scene.add(cat);
const get = (n: string) => cat.getObjectByName(n) as SkinnedMesh;
const fur = growFur(get("body"), { shells: num("shells", 24), coverage: !q.has("hard") });
if (q.has("nofur")) fur.shells.visible = false;
fur.uniforms.push.value.copy(vec("push", [0, 0, 0]));
for (const k of ["length", "lift", "backlight", "shine", "thinning"] as const) if (q.has(k)) (fur.uniforms[k] as any).value = num(k, 1);
const eye = eyeMaterial((get("eyeball_l").material as any).map); eye.pupil.value = num("pupil", 0.3);
const clear = corneaMaterial();
for (const s of ["l", "r"]) { get(`eyeball_${s}`).material = eye.material; get(`cornea_${s}`).material = clear; }
cat.traverse((o) => { o.frustumCulled = false; if ((o as Mesh).isMesh && !/cornea|shells/.test(o.name)) o.castShadow = true; });

if (q.has("rim")) { // the opening of the backpack, 0.26 by 0.18
  const bag = new Mesh(new CylinderGeometry(1, 0.8, 0.4, 48, 1, true), new MeshStandardNodeMaterial({ color: 0x2b2f36, roughness: 0.9, side: 2 })); bag.scale.set(0.13, 1, 0.09); bag.position.y = -0.2;
  const rim = new Mesh(new TorusGeometry(1, 0.06, 12, 64), new MeshStandardNodeMaterial({ color: 0x1c1f24, roughness: 0.8 })); rim.rotation.x = Math.PI / 2; rim.scale.set(0.13, 0.09, 0.09);
  for (const m of [bag, rim]) { m.castShadow = m.receiveShadow = true; scene.add(m); }
  floor.position.y = -0.4;
}
const mixer = new AnimationMixer(cat);
const play = (name: string, t: number, w = 1, small = false) => {
  let clip = gltf.animations.find((c: AnimationClip) => c.name === name); if (clip && small) clip = AnimationUtils.makeClipAdditive(clip.clone()); if (!clip) { console.error("no clip " + name); return; }
  const a = mixer.clipAction(clip); a.play(); a.weight = w; a.time = t * clip.duration;
};
if (q.get("clip") !== "none") play(q.get("clip") ?? "idle", num("t", 0));
for (const e of q.get("add")?.split(";") ?? []) { const [n, t] = e.split("@"); play(n, Number(t), 1, true); }
mixer.update(0);

const cam = new PerspectiveCamera(num("fov", 20), innerWidth / innerHeight, 0.01, 60);
cam.position.copy(vec("cam", [0.9, 0.35, 1.3]));
const target = vec("at", [0, 0.15, 0]);
cam.lookAt(target);
const orbit = new OrbitControls(cam, renderer.domElement); orbit.target.copy(target); orbit.update();
addEventListener("resize", () => { renderer.setSize(innerWidth, innerHeight); cam.aspect = innerWidth / innerHeight; cam.updateProjectionMatrix(); });

if (q.has("info")) { const v = new Vector3(), lo = new Vector3(9, 9, 9), hi = lo.clone().negate(); cat.updateMatrixWorld(true); const b = fur.skin; for (let i = 0; i < b.geometry.attributes.position.count; i += 7) { b.getVertexPosition(i, v); v.applyMatrix4(b.matrixWorld); lo.min(v); hi.max(v); } console.log("box", lo.toArray().map((x) => x.toFixed(3)).join(), hi.toArray().map((x) => x.toFixed(3)).join()); }
let last = performance.now(), frames = 0;
Object.assign(window, { lulu: { fur, eye, mixer, cam, renderer, scene } });
const timer = q.has("time") ? new GPUTimer(renderer) : null, costs: number[] = [];
renderer.setAnimationLoop(() => {
  const now = performance.now(), dt = (now - last) / 1000; last = now;
  if (q.has("play")) mixer.update(dt);
  if (timer && frames > 20 && frames < 120) {
    timer.begin(); renderer.render(scene, cam);
    void timer.end().then((r) => { if (r) costs.push(r.delta); });
  } else renderer.render(scene, cam);
  if (timer && frames === 128) { costs.sort((a, b) => a - b); console.log("gpu ms, middle and worst tenth", costs[costs.length >> 1]?.toFixed(2), costs[Math.floor(costs.length * 0.9)]?.toFixed(2), location.search); }
  if (++frames === (timer ? 130 : 4)) document.title = "ready";
});
