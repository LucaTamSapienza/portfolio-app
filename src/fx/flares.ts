// Street lamps where the picture has no halos of its own, or few pixels to draw them with: a patch of light for each, always
// turned to who looks and never smaller than an eye would make it. By night they are the brightest things in the street.
import { BufferAttribute, BufferGeometry, Mesh, Vector3, type Color } from "three/webgpu";
import { arrange, clear } from "../core/matter.ts";
import { DRY, MIRRORED } from "../world/sun.ts";
import { glare } from "./patches.ts";

/** Half the side of a patch, for every metre of distance, and at least. */
const WIDE = 0.0125,
  LEAST = 0.3;

export function flares(at: Vector3[], light: Color, power: number, wide = WIDE, least = LEAST, map = glare()): Mesh {
  const g = new BufferGeometry(),
    n = at.length,
    idx: number[] = [],
    uv = new Float32Array(n * 8),
    X = new Vector3(),
    Y = new Vector3(),
    Z = new Vector3();
  for (let i = 0; i < n; i++) {
    idx.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 2, i * 4 + 1, i * 4 + 3);
    uv.set([0, 0, 1, 0, 0, 1, 1, 1], i * 8);
  }
  g.setAttribute("position", new BufferAttribute(new Float32Array(n * 12), 3));
  g.setAttribute(
    "normal",
    new BufferAttribute(
      new Float32Array(n * 12).map((_, i) => (i % 3 === 1 ? 1 : 0)),
      3,
    ),
  );
  g.setAttribute("uv", new BufferAttribute(uv, 2));
  g.setIndex(idx);
  arrange(g);
  const m = new Mesh(g, clear({ map, lit: 0, specular: 0, glow: new Vector3(light.r, light.g, light.b).multiplyScalar(power) }, "flare")),
    pos = g.attributes.position as BufferAttribute;
  m.name = "flares";
  m.frustumCulled = false;
  m.castShadow = false;
  m.renderOrder = 3;
  m.userData.unseen = true;
  m.layers.enable(DRY);
  m.layers.enable(MIRRORED);
  m.onBeforeRender = (_r, _s, eye) => {
    X.setFromMatrixColumn(eye.matrixWorld, 0);
    Y.setFromMatrixColumn(eye.matrixWorld, 1);
    Z.setFromMatrixColumn(eye.matrixWorld, 2);
    at.forEach((p, i) => {
      const d = Math.hypot(p.x - eye.position.x, p.y - eye.position.y, p.z - eye.position.z),
        h = Math.max(least, d * wide);
      for (let k = 0; k < 4; k++) {
        const a = k & 1 ? h : -h,
          b = k & 2 ? h : -h;
        pos.setXYZ(
          i * 4 + k,
          p.x + X.x * a + Y.x * b + Z.x * 0.2,
          p.y + X.y * a + Y.y * b + Z.y * 0.2,
          p.z + X.z * a + Y.z * b + Z.z * 0.2,
        );
      }
    });
    pos.needsUpdate = true;
  };
  return m;
}
