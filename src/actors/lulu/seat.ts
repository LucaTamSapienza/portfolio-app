// What a sitting cat keeps for herself. Her coat closes the gap between her and the stone, and in there it is night: the soft
// patch that goes with every step is half a metre of dusk, and over it alone she hovered on the wall of the last picture.
import { BufferAttribute, BufferGeometry, DataTexture, LinearFilter, Mesh, RGBAFormat } from "three/webgpu";
import { smooth } from "../../core/math.ts";
import { arrange, clear } from "../../core/matter.ts";

/** Measured on the pose: half of what she covers, across and along, where its middle is, and how far out the dark gets lost. */
const HALF = [0.082, 0.112], MID = [0.02, 0.04], LOST = 0.05, HIGH = 0.0125, N = 48;
let drawn: DataTexture | null = null;
const draw = () => {
  if (drawn) return drawn; const px = new Uint8Array(N * N * 4), w = HALF[0] + LOST, d = HALF[1] + LOST;
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const x = ((i + 0.5) / N - 0.5) * 2 * w, z = ((j + 0.5) / N - 0.5) * 2 * d, r = Math.hypot(x / HALF[0], z / HALF[1]), far = (r - 1) * Math.min(HALF[0], HALF[1]);
    px[(j * N + i) * 4 + 3] = 255 * (0.86 * smooth(0.016, -0.012, far) + 0.34 * smooth(LOST, -0.01, far) * (1 - smooth(0.016, -0.012, far)));
  }
  drawn = new DataTexture(px, N, N, RGBAFormat); drawn.minFilter = drawn.magFilter = LinearFilter; drawn.needsUpdate = true; drawn.userData.shared = true; return drawn;
};
export function seat(size: number) {
  const g = new BufferGeometry(), w = (HALF[0] + LOST) * size, d = (HALF[1] + LOST) * size, x = MID[0] * size, z = MID[1] * size;
  g.setAttribute("position", new BufferAttribute(new Float32Array([x - w, 0, z - d, x + w, 0, z - d, x - w, 0, z + d, x + w, 0, z + d]), 3)); g.setAttribute("normal", new BufferAttribute(new Float32Array([0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0]), 3));
  g.setAttribute("uv", new BufferAttribute(new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), 2)); g.setIndex([0, 2, 1, 1, 2, 3]); g.computeBoundingSphere();
  const m = new Mesh(arrange(g), clear({ map: draw(), rough: 1, specular: 0 }, "shade")); m.name = "seat"; m.position.y = HIGH; m.castShadow = false; m.renderOrder = 1; m.userData.unseen = true; m.visible = false;
  /** How much of her sits, 0 to 1. */
  return Object.assign(m, { rest(k: number) { m.visible = k > 0.3; m.scale.set(0.6 + 0.4 * k, 1, 0.6 + 0.4 * k); } });
}
