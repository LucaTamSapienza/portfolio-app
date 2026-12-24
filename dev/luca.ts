// The bench for Luca. Everything is in the address, so a script can take the same picture twice:
// ?clip=ride&t=0.4&cam=x,y,z&at=x,y,z&fov=35&light=dawn|day|dusk|night&sun=az,el&lod=1&gl=1&lean=.2&steer=.1&foot=1&pace=1.2&bare=1&noscooter=1&nocat=1&play=1
import { AgXToneMapping, Color, DirectionalLight, Mesh, PCFShadowMap, PerspectiveCamera, PlaneGeometry, Scene, SphereGeometry, Vector3, MeshBasicNodeMaterial, MeshPhysicalNodeMaterial, MeshStandardNodeMaterial, PMREMGenerator, WebGPURenderer, type Material, type Object3D } from "three/webgpu";
import * as TSL from "three/tsl";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { KTX2Loader } from "three/addons/loaders/KTX2Loader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { Luca, type Clip, type Dresser } from "../src/actors/luca/body.ts";
import { loadFabrics } from "../src/actors/luca/cloth.ts";

const { color, dot, mix, positionWorld, smoothstep, vec3 } = TSL as any;
const q = new URLSearchParams(location.search), num = (k: string, d: number) => (q.has(k) ? Number(q.get(k)) : d), vec = (k: string, d: number[]) => new Vector3(...((q.get(k)?.split(",").map(Number) ?? d) as [number, number, number]));
const renderer = new WebGPURenderer({ antialias: true, forceWebGL: q.has("gl") });
renderer.setPixelRatio(num("dpr", 1)); renderer.setSize(innerWidth, innerHeight); renderer.toneMapping = AgXToneMapping; renderer.toneMappingExposure = num("exposure", 1); renderer.shadowMap.enabled = true; renderer.shadowMap.type = PCFShadowMap;
document.body.appendChild(renderer.domElement); await renderer.init();

const L = {
  day: { sky: "#6f97c8", hor: "#cfd8de", gnd: "#7d766b", sun: "#fff0dc", power: 5.5, env: 1.0, at: "150,48" },
  dawn: { sky: "#6f86ad", hor: "#ffb98a", gnd: "#4d4844", sun: "#ffb06a", power: 6.0, env: 0.9, at: "-24,9" },
  dusk: { sky: "#5f7399", hor: "#e8c0a4", gnd: "#4b4644", sun: "#ffc79a", power: 1.3, env: 1.0, at: "205,14" },
  night: { sky: "#0a0f1c", hor: "#2a2018", gnd: "#0b0a09", sun: "#ffa95a", power: 2.2, env: 0.8, at: "160,55" },
}[q.get("light") ?? "day"]!;
const scene = new Scene(), [az, el] = (q.get("sun") ?? L.at).split(",").map((x) => (Number(x) * Math.PI) / 180), toSun = new Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el));
const sky = new Mesh(new SphereGeometry(60, 48, 32), new MeshBasicNodeMaterial({ side: 1 }));
{ const d = positionWorld.normalize(), near = dot(d, vec3(toSun.x, toSun.y, toSun.z)).max(0); (sky.material as any).colorNode = mix(mix(color(L.hor), color(L.sky), smoothstep(0, 0.45, d.y)).add(color(L.sun).mul(near.pow(20).mul(0.9))), color(L.gnd), smoothstep(0.0, -0.05, d.y)); }
const around = new Scene(); around.add(sky); scene.environment = new PMREMGenerator(renderer).fromScene(around, 0, 0.1, 100).texture; scene.environmentIntensity = L.env; scene.add(sky);
const sun = new DirectionalLight(new Color(L.sun), L.power); sun.position.copy(toSun).multiplyScalar(6); sun.target.position.set(0, 0.9, 0); sun.position.y += 0.9; scene.add(sun, sun.target); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -1.6, right: 1.6, top: 1.6, bottom: -1.6, near: 0.5, far: 14 }); sun.shadow.normalBias = 0.006; sun.shadow.radius = 2.5;
const floor = new Mesh(new PlaneGeometry(120, 120), new MeshStandardNodeMaterial({ color: 0x5d5a57, roughness: 0.92 })); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);

const ktx = new KTX2Loader().setTranscoderPath("/node_modules/three/examples/jsm/libs/basis/").detectSupport(renderer), gltf = new GLTFLoader().setKTX2Loader(ktx).setMeshoptDecoder(MeshoptDecoder);
const load = (p: string) => gltf.loadAsync(`/assets/${p}.glb`), low = q.has("lod") ? "_lod1" : "";
const [man, bag, bike, cat, fabrics] = await Promise.all([load("actors/luca" + low), load("actors/backpack" + low), q.has("noscooter") ? null : load("vehicles/scooter").catch(() => null), q.has("nocat") ? null : load("actors/lulu").catch(() => null), loadFabrics("/assets/tex/fabric/")]);
const made = new Map<Material, Material>();
const light: Dresser = { dress(o: Object3D, tweak) { o.traverse((c) => { const m = c as Mesh; if (!m.isMesh) return; let n = made.get(m.material as Material); if (!n) { const p = new MeshPhysicalNodeMaterial() as any, s = m.material as any; for (const k in s) if (!["uuid", "id", "type"].includes(k)) p[k] = s[k]; tweak?.(p, s.name); made.set(s, (n = p)); made.set(p, p); } m.material = n as any; }); } };
const luca = new Luca(man, bag, light, fabrics); scene.add(luca.root);
if (cat) { luca.nest.add(cat.scene); cat.scene.traverse((o: any) => { if (o.isMesh) { o.castShadow = true; o.frustumCulled = false; } }); }
const clip = (q.get("clip") ?? "ride") as Clip, seated = ["ride", "mount", "dismount"].includes(clip);
if (bike && seated) { scene.add(bike.scene); bike.scene.traverse((o: any) => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; } }); }
if (clip !== "ride") luca.wear("walk"); if (q.has("bare")) luca.helmet(false);
const cam = new PerspectiveCamera(num("fov", 35), innerWidth / innerHeight, 0.05, 200); cam.position.copy(vec("cam", [0, 1.6, -3.6])); const at = vec("at", [0, 0.95, 0]); cam.lookAt(at);
const ride = () => ({ lean: num("lean", 0), steer: num("steer", 0), accel: num("accel", 0), yawRate: num("yaw", 0), speed: 8, rattle: 0, foot: num("foot", 0) });
luca.stay(clip, true); const pace = num("pace", 0);
const step = (dt: number) => luca.update(dt, pace, clip === "ride" ? ride() : undefined);
Object.assign(window as any, { luca, step, info: renderer.info });
let orbit: OrbitControls | null = null;
if (q.has("play")) { orbit = new OrbitControls(cam, renderer.domElement); orbit.target.copy(at); let last = performance.now(); renderer.setAnimationLoop((t) => { const dt = Math.min(0.05, (t - last) / 1000); last = t; step(dt); orbit!.update(); renderer.render(scene, cam); }); }
else { for (let i = 0, n = Math.round(num("t", 0.5) * 30); i <= n; i++) step(1 / 30); for (let i = 0; i < 4; i++) { renderer.render(scene, cam); await new Promise((r) => requestAnimationFrame(r)); } }
(window as any).ready = true; document.title = "ready";
