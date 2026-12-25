// Life round the Colosseum: a few people who hardly move, as people looking up do, and headlights on the road beyond the
// trees, white towards you and red away. Without somebody at its foot nobody can tell how large the thing is.
import { BufferAttribute, BufferGeometry, CanvasTexture, Color, LinearFilter, Matrix3, Mesh, NoColorSpace, Vector3 } from "three/webgpu";
import type { Game } from "../game.ts";
import { arrange, clear, solid } from "../core/matter.ts";
import { flares } from "../fx/flares.ts";
import { under } from "../fx/patches.ts";
import type { Place } from "../world/place.ts";

/** Red is how much of the lit wall, green how much sky: the file says which point of this picture each vertex reads. */
function ramp() {
  const c = document.createElement("canvas"), x = c.getContext("2d")!, n = 64; c.width = c.height = n; const im = x.createImageData(n, n);
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const o = (j * n + i) * 4; im.data[o] = 255 * ((i + 0.5) / n) ** 2; im.data[o + 1] = 255 * (1 - (j + 0.5) / n); im.data[o + 2] = 0; im.data[o + 3] = 255; }
  x.putImageData(im, 0, 0); const t = new CanvasTexture(c); t.colorSpace = NoColorSpace; t.flipY = false; t.generateMipmaps = false; t.minFilter = LinearFilter; return t;
}
/** Dark where something touches the ground: x, y, z, half width, half depth. One mesh for all of them. */
export function shades(at: number[][]) {
  const g = new BufferGeometry(), p: number[] = [], uv: number[] = [], idx: number[] = [];
  at.forEach(([x, y, z, w, d], i) => { for (const [a, b] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { p.push(x + a * w, y, z + b * d); uv.push((a + 1) / 2, (b + 1) / 2); } idx.push(i * 4, i * 4 + 2, i * 4 + 1, i * 4 + 1, i * 4 + 2, i * 4 + 3); });
  g.setAttribute("position", new BufferAttribute(new Float32Array(p), 3)); g.setAttribute("normal", new BufferAttribute(new Float32Array(p.length).map((_, i) => (i % 3 === 1 ? 1 : 0)), 3)); g.setAttribute("uv", new BufferAttribute(new Float32Array(uv), 2)); g.setIndex(idx); g.computeBoundingSphere();
  const m = new Mesh(arrange(g), clear({ map: under(), rough: 1, specular: 0 }, "shade")); m.name = "shades"; m.castShadow = false; m.renderOrder = 1; m.userData.unseen = true; return m;
}
/** Where they stand: printed by tools/blender/colosseum/people.py. */
const FEET = [[7.04, 0, 86.2], [7.9, 0, 86.4], [-46.23, 0, 78.93], [-45.95, 0, 77.93], [-46.98, 0, 78.09], [42.9, 0, 78.9], [44, 0, 79.4], [-15, 8.33, 159.95], [-14.26, 8.33, 160.01]];
/** What the wall and the sky give to somebody at its foot. */
const WALL = [1, 0.6, 0.3], SKY = [0.1, 0.105, 0.13];

export async function gather(g: Game, place: Place) {
  const gltf = await g.assets.model("colosseum/people.glb"); if (!gltf) return; const bulbs = new Matrix3(), e = bulbs.elements; for (let i = 0; i < 3; i++) { e[i] = WALL[i] * 2.4; e[3 + i] = SKY[i] * 0.5; e[6 + i] = 0; }
  const look = solid({ bake: ramp(), bulbs, rough: 0.9, specular: 0.4 }, "people"); gltf.scene.updateMatrixWorld(true);
  gltf.scene.traverse((c) => { const m = c as Mesh; if (!m.isMesh) return; const o = new Mesh(arrange(m.geometry.clone().applyMatrix4(m.matrixWorld)), look); o.name = "people"; o.receiveShadow = true; o.castShadow = false; place.root.add(o); });
  place.root.add(shades(FEET.map(([x, , z]) => [x, place.ground.height(x, z) + 0.012, z, 0.34, 0.3])));
}

/** The road round the back, where the evening traffic goes. */
const ROAD = [[118, -150], [142, -95], [156, -40], [160, 10], [152, 52]].map(([x, z]) => new Vector3(x, 0, z)), CARS = 9;
export function traffic(place: Place) {
  const len = ROAD.slice(1).map((p, i) => p.distanceTo(ROAD[i])), all = len.reduce((a, b) => a + b, 0), spot = () => Array.from({ length: CARS * 2 }, () => new Vector3(0, -999, 0));
  const white = spot(), red = spot(), a = new Vector3(), side = new Vector3(), dir = new Vector3(); let t = 40;
  const meshes = [flares(white, new Color(1, 0.86, 0.66), 1.6, 0.0036), flares(red, new Color(1, 0.05, 0.015), 0.8, 0.0032)]; meshes.forEach((m) => place.root.add(m));
  return (dt: number, eye: Vector3) => {
    t += dt;
    for (let i = 0; i < CARS; i++) {
      // each at its own pace, half of them on the other side of the road
      const back = i % 2 === 1, v = 9.5 + ((i * 0.618) % 1) * 3; let s = (t * v + (i * all) / CARS + ((i * i * 13) % 17)) % all; if (back) s = all - s; let k = 0; while (k < len.length - 1 && s > len[k]) s -= len[k++];
      dir.subVectors(ROAD[k + 1], ROAD[k]).normalize(); a.copy(ROAD[k]).addScaledVector(dir, s); side.set(dir.z, 0, -dir.x); a.addScaledVector(side, back ? 2 : -2); if (back) dir.negate();
      const front = dir.x * (eye.x - a.x) + dir.z * (eye.z - a.z) > 0, y = place.ground.height(a.x, a.z) + 0.75;
      for (let q = 0; q < 2; q++) { const on = front ? white : red, off = front ? red : white, w = q ? 0.62 : -0.62; on[i * 2 + q].set(a.x + side.x * w, y, a.z + side.z * w); off[i * 2 + q].y = -999; }
    }
  };
}
