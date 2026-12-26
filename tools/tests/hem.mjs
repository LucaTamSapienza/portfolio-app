// His shirt over his trousers through the whole throw, also between one fall of the cloth and the next: from outside nobody sees jeans above the hem.
import { existsSync, readFileSync } from "node:fs";
import { CubeTexture, Vector3 } from "three/webgpu";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";
import { setLights } from "../../src/core/matter.ts";
import { Luca } from "../../src/actors/luca/body.ts";

const at = (f) =>
  [process.env.ACT, ".lavoro/assets/actors/", "public/assets/actors/"]
    .filter(Boolean)
    .map((d) => new URL(d.startsWith("/") ? `file://${d}${f}` : `../../${d}${f}`, import.meta.url))
    .find((u) => existsSync(u));
if (!at("luca_hoop.glb")) {
  console.log("    hem: nobody here");
  process.exit(0);
}
globalThis.self ??= globalThis;
setLights([], new CubeTexture(), 64, () => false);
console.error = console.warn = () => {};
const bare = (b) => {
  const n = b.readUInt32LE(12),
    j = JSON.parse(b.subarray(20, 20 + n).toString());
  j.materials = (j.materials ?? []).map((m) => ({ name: m.name }));
  for (const k of ["textures", "images", "samplers"]) delete j[k];
  for (const k of ["extensionsUsed", "extensionsRequired"]) j[k] = (j[k] ?? []).filter((e) => !/basisu/.test(e));
  const t = Buffer.from(JSON.stringify(j));
  return Buffer.concat([b.subarray(0, 20), t, Buffer.alloc(n - t.length, 32), b.subarray(20 + n)]);
};
const load = async (f) => {
  const b = bare(readFileSync(at(f))),
    l = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  return new Promise((ok, no) => l.parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.length), "", ok, no));
};
let bad = 0;
const BINS = 72,
  v = new Vector3();
for (const lod of ["", "_lod1"]) {
  const him = new Luca(await load(`luca${lod}.glb`), null, 4);
  him.tailored(await load(`luca_hoop${lod}.glb`));
  if (!him.suits.has("hoop")) {
    console.log("    hem: the clothes of the throw are not here yet");
    process.exit(0);
  }
  him.dress(false);
  him.play("hoop_throw", { cut: true });
  for (const a of him.clips.values()) a.setEffectiveWeight(a.getClip().name === "hoop_throw" ? 1 : 0);
  const S = him.suits.get("hoop"),
    cloth = {};
  S.on.traverse((o) => {
    if (!o.isSkinnedMesh || o.geometry.attributes.position.count < 400) return;
    let top = 0;
    const P = o.geometry.attributes.position;
    for (let i = 0; i < P.count; i++) top = Math.max(top, P.getY(i));
    (cloth[top < 1.2 ? "denim" : "knit"] ??= []).push(o);
  }); // without pictures the two cloths are one matter: by their height
  const line = [];
  for (let f = 0; f <= 74; f += 3) {
    him.mixer.setTime(f / 30);
    const k = him.shot();
    for (const q of S.falls) q.set(k);
    him.root.updateMatrixWorld(true);
    const all = (l) =>
      l.flatMap((m) => {
        m.skeleton.update();
        const P = m.geometry.attributes.position,
          out = [];
        for (let i = 0; i < P.count; i++)
          out.push(m.applyBoneTransform(i, v.fromBufferAttribute(P, i)).applyMatrix4(m.matrixWorld).clone());
        return { p: out, I: m.geometry.index.array };
      });
    // straight lines from the middle of his waist outwards: the last thing they meet must be wool, from the hem up
    const J = all(cloth.denim),
      K = all(cloth.knit),
      hips = him.root.getObjectByName("pelvis").getWorldPosition(new Vector3()),
      hit = (L, y, a) => {
        let far = 0;
        const dx = Math.sin(a),
          dz = Math.cos(a);
        for (const { p, I } of L)
          for (let t = 0; t < I.length; t += 3) {
            const A = p[I[t]],
              B = p[I[t + 1]],
              C = p[I[t + 2]];
            if (A.y > y === B.y > y && B.y > y === C.y > y) continue;
            const e = [];
            for (const [P, Q] of [
              [A, B],
              [B, C],
              [C, A],
            ])
              if (P.y > y !== Q.y > y) {
                const w = (y - P.y) / (Q.y - P.y);
                e.push([P.x + (Q.x - P.x) * w - hips.x, P.z + (Q.z - P.z) * w - hips.z]);
              }
            const [[ax, az], [bx, bz]] = e,
              s0 = ax * dz - az * dx,
              s1 = bx * dz - bz * dx;
            if (s0 > 0 === s1 > 0) continue;
            const w = s0 / (s0 - s1),
              r = (ax + (bx - ax) * w) * dx + (az + (bz - az) * w) * dz;
            if (r > far && r < 0.32) far = r;
          }
        return far;
      };
    let worst = -99,
      holes = 0,
      seen = 0;
    for (let y = hips.y - 0.02; y < hips.y + 0.16; y += 0.012)
      for (let i = 0; i < BINS; i++) {
        const a = (i / BINS) * 2 * Math.PI,
          j = hit(J, y, a),
          w = hit(K, y, a);
        if (!j || !w) continue;
        seen++;
        const d = (j - w) * 1000;
        worst = Math.max(worst, d);
        if (d > 0) holes++;
      }
    line.push([f, holes, worst.toFixed(1), seen]);
  }
  const sum = line.reduce((s, q) => s + q[1], 0);
  if (sum > 6) bad++;
  console.log(
    `${sum > 6 ? "NO" : "ok"}  ${lod || "near"}: jeans outside the wool in ${sum} places, ${line.reduce((s, q) => s + q[3], 0)} looked at in ${line.length} moments, least air ${(-Math.max(...line.map((q) => +q[2]))).toFixed(1)} mm; ${line
      .filter((q) => q[1])
      .map((q) => `${q[0]}:${q[1]}(${q[2]})`)
      .join(" ")}`,
  );
}
process.exit(bad ? 1 : 0);
