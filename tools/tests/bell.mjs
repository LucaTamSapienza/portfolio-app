// Her bell and her collar, in the poses she is seen in: the bell rests on the fur of her chest and never drowns in it, the strap is round and has no corners.
import { existsSync, readFileSync } from "node:fs";
import { AnimationMixer, CubeTexture, Matrix4, Texture, Vector3 } from "three/webgpu";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";
import { setLights } from "../../src/core/matter.ts";
import { Collar } from "../../src/actors/lulu/collar.ts";

const file = [".lavoro/assets/actors/lulu.glb", "public/assets/actors/lulu.glb"]
  .map((f) => new URL(`../../${f}`, import.meta.url))
  .find((f) => existsSync(f));
if (!file) {
  console.log("    bell: no cat here");
  process.exit(0);
}
globalThis.self ??= globalThis;
setLights([], new CubeTexture(), 64, () => false);
console.error = console.warn = () => {}; // her pictures want a browser: here she comes without
const b = readFileSync(file),
  loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
loader.register(() => ({ name: "blank", loadTexture: async () => new Texture() }));
const g = await new Promise((ok, no) => loader.parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.length), "", ok, no)),
  cat = g.scene,
  body = cat.getObjectByName("body"),
  collar = Collar.on(cat, body),
  mixer = new AnimationMixer(cat),
  v = new Vector3(),
  back = new Matrix4();
const { position: P, color: C } = body.geometry.attributes;
let bad = 0;
for (const [pose, most] of [
  ["sit", 6],
  ["idle", 6],
  ["walk", 6],
  ["trot", 6],
  ["jump", 6],
  ["backpack", 10],
]) {
  const clip = g.animations.find((a) => a.name === pose);
  if (!clip) continue;
  mixer.stopAllAction();
  mixer.clipAction(clip).play();
  let deep = -99,
    bend = 0;
  for (const t of [0.1, 0.5, 0.8]) {
    mixer.setTime(clip.duration * t);
    cat.updateMatrixWorld(true);
    for (let k = 0; k < 30; k++) collar.lay();
    back.copy(cat.matrixWorld).invert();
    const o = collar.bell.position,
      ring = collar.at;
    ring.forEach((q, j) => {
      bend = Math.max(
        bend,
        (q
          .clone()
          .sub(ring.at(j - 1))
          .angleTo(ring[(j + 1) % ring.length].clone().sub(q)) *
          180) /
          Math.PI,
      );
    });
    // how far the wool right under the bell reaches in front of the middle of it, in millimetres
    for (let i = 0; i < P.count; i++) {
      body.applyBoneTransform(i, v.fromBufferAttribute(P, i)).applyMatrix4(body.matrixWorld).applyMatrix4(back);
      if (Math.abs(v.x - o.x) < 0.008 && v.y < o.y && v.y > o.y - 0.022) deep = Math.max(deep, (v.z - o.z) * 1000 + C.getX(i) * 11);
    }
  }
  const no = deep > most || bend > 26;
  if (no) bad++;
  console.log(
    `${no ? "NO" : "ok"}  ${pose}: the fur reaches ${deep.toFixed(0)} mm over the middle of the bell, sharpest corner of the strap ${bend.toFixed(0)} deg`,
  );
}
process.exit(bad ? 1 : 0);
