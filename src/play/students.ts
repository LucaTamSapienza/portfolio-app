// Three people at the end of the square, who tell how large everything else is. They hardly move: from thirty metres nobody
// does. One mesh, colour on its points, and the light of the evening and of one laptop written in its second UV set.
import { CanvasTexture, LinearFilter, Matrix3, Mesh, NoColorSpace } from "three/webgpu";
import type { Game } from "../game.ts";
import { softAt } from "../actors/lit.ts";
import { arrange, solid } from "../core/matter.ts";
import type { Place } from "../world/place.ts";

/** Red is how much sky, green how much of the screen: the file says which point of this picture each vertex reads. */
function ramp() {
  const c = document.createElement("canvas"),
    x = c.getContext("2d")!,
    n = 64;
  c.width = c.height = n;
  const im = x.createImageData(n, n);
  for (let j = 0; j < n; j++)
    for (let i = 0; i < n; i++) {
      const o = (j * n + i) * 4;
      im.data[o] = 255 * (1 - (j + 0.5) / n);
      im.data[o + 1] = 255 * ((i + 0.5) / n) ** 2;
      im.data[o + 2] = 0;
      im.data[o + 3] = 255;
    }
  x.putImageData(im, 0, 0);
  const t = new CanvasTexture(c);
  t.colorSpace = NoColorSpace;
  t.flipY = false;
  t.generateMipmaps = false;
  t.minFilter = LinearFilter;
  return t;
}
const LAPTOP = [0.62, 0.86, 1.25] as const;

export async function sitDown(g: Game, place: Place) {
  const gltf = await g.assets.model("minerva/students.glb");
  if (!gltf) return;
  const l = place.level,
    bulbs = new Matrix3().multiplyScalar(0),
    e = bulbs.elements;
  // the evening on the steps, as the level knows it
  if (l) {
    const s = softAt({ info: l.info.probes, data: l.probes.map.image.data as Uint32Array }, 11.8, 1, 138.6);
    for (const m of s.at) for (let i = 0; i < 9; i++) e[i % 3] += m.elements[i] / 12;
    for (let i = 0; i < 3; i++) e[i] *= 2.6;
  }
  for (let i = 0; i < 3; i++) e[3 + i] = LAPTOP[i] * 13;
  const look = solid({ bake: ramp(), bulbs, rough: 0.9, specular: 0.4 }, "students");
  gltf.scene.updateMatrixWorld(true);
  gltf.scene.traverse((c) => {
    const m = c as Mesh;
    if (!m.isMesh) return;
    const o = new Mesh(arrange(m.geometry.clone().applyMatrix4(m.matrixWorld)), look);
    o.name = "students";
    o.receiveShadow = true;
    o.castShadow = false;
    place.root.add(o);
  });
}
