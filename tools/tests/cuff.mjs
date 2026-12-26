// The end of his sleeves, in every set of clothes and in the poses one looks at: nothing of the sleeve hangs over the cuff, no skin comes through it, and there is an arm inside.
import { existsSync, readFileSync } from "node:fs";
import { AnimationMixer, CubeTexture, Vector3 } from "three/webgpu";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";
import { setLights } from "../../src/core/matter.ts";
import { Luca } from "../../src/actors/luca/body.ts";

// ACT is a folder of files still to be judged, looked at before the others
const at = (f) =>
  [process.env.ACT, ".lavoro/assets/actors/", "public/assets/actors/"]
    .filter(Boolean)
    .map((d) => new URL(d.startsWith("/") ? `file://${d}${f}` : `../../${d}${f}`, import.meta.url))
    .find((u) => existsSync(u));
if (!at("luca.glb")) {
  console.log("    cuff: nobody here");
  process.exit(0);
}
globalThis.self ??= globalThis;
setLights([], new CubeTexture(), 64, () => false);
console.error = console.warn = () => {};
// his pictures want a graphics card: here he comes without
const bare = (b) => {
  const n = b.readUInt32LE(12),
    j = JSON.parse(b.subarray(20, 20 + n).toString());
  j.materials = j.materials.map((m) => ({ name: m.name }));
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
const v = new Vector3();
for (const lod of ["", "_lod1"]) {
  const him = new Luca(await load(`luca${lod}.glb`), null, 4),
    extra = at(`luca_sit${lod}.glb`);
  if (extra) him.tailored(await load(`luca_sit${lod}.glb`));
  if (at(`luca_hoop${lod}.glb`)) him.tailored(await load(`luca_hoop${lod}.glb`));
  him.root.updateMatrixWorld(true);
  for (const [clip, dress] of [
    ["ride", "ride"],
    ["idle", "walk"],
    ["hoop_throw", him.suits.has("hoop") ? "hoop" : "walk"],
    ["sit_wall", "sit"],
    ["pet", "sit"],
  ]) {
    him.dress(dress === "ride");
    him.play(clip, { cut: true });
    for (const a of him.clips.values()) a.setEffectiveWeight(a.getClip().name === clip ? 1 : 0);
    him.mixer.setTime(him.seconds[clip] * (clip === "hoop_throw" ? 0.45 : 0.3));
    for (const u of him.suits.values()) {
      for (const f of u.turns) f.set(clip === "pet" ? 1 : 0);
      for (const f of u.falls) f.set([0, 1, 0]);
    }
    him.root.updateMatrixWorld(true);
    const wool = [];
    him.root.traverse((o) => {
      if (
        o.isSkinnedMesh &&
        /^knit/.test(o.material.name) &&
        (dress === "sit" ? /_sit/ : dress === "hoop" ? /_hoop/ : dress === "walk" ? /_walk/ : /^knit$/).test(o.material.name)
      )
        wool.push(o);
    });
    const skin = him.root.getObjectByName("body");
    for (const s of ["l", "r"]) {
      const B = new Vector3().setFromMatrixPosition(him.root.getObjectByName(`hand_${s}`).matrixWorld),
        d = B.clone()
          .sub(new Vector3().setFromMatrixPosition(him.root.getObjectByName(`lowerarm_${s}`).matrixWorld))
          .normalize();
      const ring = (m, from) => {
        const out = [],
          P = m.geometry.attributes.position;
        m.skeleton.update();
        for (let i = from(P.count); i < P.count; i++) {
          m.applyBoneTransform(i, v.fromBufferAttribute(P, i)).applyMatrix4(m.matrixWorld).sub(B);
          const t = v.dot(d);
          if (Math.abs(t) < 0.12 && v.addScaledVector(d, -t).length() < 0.07) out.push([t, v.clone()]);
        }
        return out;
      };
      const cloth = wool.flatMap((m) => ring(m, () => 0)),
        arm = ring(skin, () => 0),
        end = Math.max(...cloth.map((q) => q[0])),
        under = Math.min(...arm.map((q) => q[0]));
      const cuff = cloth.filter((q) => q[0] > end - 0.03).map((q) => q[1]),
        mid = cuff.reduce((a, q) => a.add(q), new Vector3()).divideScalar(cuff.length);
      // skin inside the cuff: along every direction the wool is further out than the arm
      let out = -99;
      for (const [t, q] of arm) {
        if (t > end - 0.004 || t < end - 0.03) continue;
        const w = q.clone().sub(mid),
          l = w.length();
        w.normalize();
        let far = 0;
        for (const c of cuff) {
          const p = c.clone().sub(mid);
          if (p.angleTo(w) < 0.35) far = Math.max(far, p.length());
        }
        out = Math.max(out, (l - far) * 1000);
      }
      const no = out > 0.5 || under > end - 0.03 || !cloth.length;
      if (no) bad++;
      console.log(
        `${no ? "NO" : "ok"}  ${lod || "near"} ${clip} ${s}: sleeve ends ${(end * 1000).toFixed(0)} mm from the wrist, the arm goes in ${((end - under) * 1000).toFixed(0)} mm, skin over wool ${out.toFixed(1)} mm`,
      );
    }
  }
}
process.exit(bad ? 1 : 0);
