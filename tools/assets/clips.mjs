// Better moves for a finished body: every clip of the second file takes the place of the one with the same name in the first.
// node tools/assets/clips.mjs <model.glb> <clips.glb> <out.glb>      without a second model: tools/assets/luca.mjs packs a file of clips alone
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS, EXTMeshoptCompression } from "@gltf-transform/extensions";
import { resample } from "@gltf-transform/functions";
import { MeshoptDecoder, MeshoptEncoder } from "meshoptimizer";
import { statSync } from "node:fs";
await MeshoptDecoder.ready;
await MeshoptEncoder.ready;
const [src, from, out] = process.argv.slice(2),
  io = new NodeIO()
    .registerExtensions(ALL_EXTENSIONS)
    .registerDependencies({ "meshopt.decoder": MeshoptDecoder, "meshopt.encoder": MeshoptEncoder });
const doc = await io.read(src),
  fresh = await io.read(from);
await fresh.transform(resample({ tolerance: 1e-5 }));
const root = doc.getRoot(),
  buffer = root.listBuffers()[0],
  bones = new Map(root.listNodes().map((n) => [n.getName(), n]));
for (const a of fresh.getRoot().listAnimations()) {
  for (const old of root.listAnimations())
    if (old.getName() === a.getName()) {
      for (const c of old.listChannels()) c.dispose();
      for (const s of old.listSamplers()) {
        const [i, o] = [s.getInput(), s.getOutput()];
        s.dispose();
        for (const x of [i, o]) if (x && x.listParents().length <= 1) x.dispose();
      }
      old.dispose();
    }
  const b = doc.createAnimation(a.getName());
  let kept = 0;
  for (const c of a.listChannels()) {
    const name = c.getTargetNode()?.getName() ?? "",
      path = c.getTargetPath(),
      s = c.getSampler(),
      bone = bones.get(name);
    if (!bone || path === "scale" || (path === "translation" && !/^(pelvis|backpack)$/.test(name))) continue;
    const copy = (x) => doc.createAccessor().setType(x.getType()).setArray(x.getArray().slice()).setBuffer(buffer),
      t = doc.createAnimationSampler().setInput(copy(s.getInput())).setOutput(copy(s.getOutput())).setInterpolation(s.getInterpolation());
    b.addSampler(t).addChannel(doc.createAnimationChannel().setTargetNode(bone).setTargetPath(path).setSampler(t));
    kept++;
  }
  console.log(a.getName(), kept, "channels");
}
// clips are quaternions: the same sixteen bits a component as the rest of the file
for (const a of root.listAnimations())
  for (const c of a.listChannels())
    if (c.getTargetPath() === "rotation") {
      const o = c.getSampler().getOutput(),
        v = o.getArray();
      if (v instanceof Float32Array)
        o.setArray(Int16Array.from(v, (x) => Math.round(Math.max(-1, Math.min(1, x)) * 32767))).setNormalized(true);
    }
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
await io.write(out, doc);
console.log(out.split("/").pop(), (statSync(src).size / 1e6).toFixed(2), "->", (statSync(out).size / 1e6).toFixed(2), "MB");
