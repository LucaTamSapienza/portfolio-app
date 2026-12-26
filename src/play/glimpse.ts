// The room behind the lit window, as somebody in the street sees it. It is the room there is upstairs, photographed by Cycles from where the eye of the game
// stands (tools/blender/sets/window.py): the ceiling with its lamps, him at a desk with his work on the screen, the blind half pulled up. Three plates, one behind
// the other, so that they slide when the eye moves; what stands in front of the room is cut out along its outline. One mesh that shines with its own colours.
import { BoxGeometry, BufferAttribute, BufferGeometry, Mesh, SRGBColorSpace, type MeshStandardMaterial, type Vector3 } from "three/webgpu";
import type { Assets } from "../core/assets.ts";
import { arrange, solid } from "../core/matter.ts";
import { smooth } from "../core/math.ts";
import { asStatic } from "../world/sun.ts";

type P = [number, number, number];
/** Half the opening, and where the wall ends and the room begins. */
const W = 0.55,
  H = 0.725,
  WALL = 0.3,
  SHINE = 1.65,
  /** The film of the game takes the lamps of the ceiling as whiter than who sits under them does. */ LAMP = 0xfff0d6;
/** Metres in from the glass where his plate stands, and a white spot of the picture. */
const HIM = 0.8,
  DIM = 0.6,
  WHITE = [0.6695, 0.006] as const;

/** +z goes into the building, as in the rooms of `world/set.ts`, and the origin is the middle of the opening. */
export class Glimpse {
  readonly mesh: Mesh;
  private at: BufferAttribute | null = null;
  private still = new Float32Array(0);
  private readonly his: [number, number][] = [];
  private t = 0;
  constructor(where: Vector3, yaw: number, assets: Assets) {
    const m = (this.mesh = new Mesh(new BufferGeometry(), solid({ color: LAMP, lit: 0, shine: SHINE, specular: 0 }, "glimpse")));
    m.name = "glimpse";
    m.castShadow = m.receiveShadow = m.visible = false;
    m.position.copy(where);
    m.rotation.y = yaw;
    m.updateMatrixWorld(true);
    m.add(this.shade);
    m.updateMatrixWorld(true);
    void assets.model("props/window.glb").then((f) => {
      const q = f?.scene.getObjectByProperty("isMesh", true) as Mesh | undefined;
      if (q) this.open(q);
    });
  }
  /** The sill stops a finger short of its frame, and the last sun drew a bright tooth under it: this closes the gap, for the sun alone. */
  readonly shade = (() => {
    const o = new Mesh(arrange(new BoxGeometry(2 * W + 0.62, 0.42, 0.32)), solid({ color: 0 }, "shade"));
    o.name = "sill_shade";
    o.castShadow = true;
    o.userData.shadeOnly = true;
    o.position.set(0, -H - 0.215, -0.02);
    asStatic(o);
    return o;
  })();
  private open(photo: Mesh) {
    const g = photo.geometry,
      A = g.attributes.position,
      U = g.attributes.uv,
      p: number[] = [],
      u: number[] = [],
      c: number[] = [],
      ix = Array.from(g.index!.array);
    for (let i = 0; i < A.count; i++) {
      p.push(A.getX(i), A.getY(i), A.getZ(i));
      u.push(U.getX(i), U.getY(i));
      /* the lamps that make a ceiling white burn a face: he takes less of them */ const k = Math.abs(A.getZ(i) - HIM) < 0.05 ? DIM : 1;
      c.push(k, k, k);
    }
    // the thickness of the wall takes the light, less and less towards the street. Sunset does the rest: here it ends in the colour of plaster in shade
    const quad = (o: P, a: P, b: P, na: number, nb: number, gain: number) => {
        const s = p.length / 3;
        for (let j = 0; j <= nb; j++)
          for (let i = 0; i <= na; i++) {
            const q = [0, 1, 2].map((k) => o[k] + (a[k] * i) / na + (b[k] * j) / nb),
              k = Math.max(0, q[2] / WALL) ** 1.6;
            p.push(...q);
            u.push(...WHITE);
            c.push((0.022 + 0.2 * k) * gain, (0.017 + 0.135 * k) * gain, (0.015 + 0.075 * k) * gain);
          }
        for (let j = 0; j < nb; j++)
          for (let i = 0; i < na; i++) {
            const k = s + j * (na + 1) + i;
            ix.push(k, k + 1, k + na + 2, k, k + na + 2, k + na + 1);
          }
      },
      D = WALL - 0.17;
    quad([-W, H - 0.004, 0.17], [2 * W, 0, 0], [0, 0, D], 4, 5, 1.5);
    for (const s of [-1, 1]) quad([s * (W - 0.004), -H, 0.17], [0, 0, D], [0, 2 * H, 0], 5, 6, 1.1);
    quad([-W, -H + 0.004, 0.17], [2 * W, 0, 0], [0, 0, D], 4, 5, 1.8);
    const n = new BufferGeometry();
    n.setAttribute("position", new BufferAttribute(new Float32Array(p), 3));
    n.setAttribute(
      "normal",
      new BufferAttribute(
        new Float32Array(p.length).map((_, i) => (i % 3 === 2 ? -1 : 0)),
        3,
      ),
    );
    n.setAttribute("uv", new BufferAttribute(new Float32Array(u), 2));
    n.setAttribute("color", new BufferAttribute(new Float32Array(c), 3));
    n.setIndex(ix);
    arrange(n);
    n.computeBoundingSphere();
    this.at = n.getAttribute("position") as BufferAttribute;
    this.still = (this.at.array as Float32Array).slice();
    for (let i = 0; i < A.count; i++)
      if (Math.abs(A.getZ(i) - HIM) < 0.05) {
        const k = smooth(0.02, -0.22, A.getX(i)) * smooth(-0.75, 0.1, A.getY(i));
        if (k > 0) this.his.push([i, k]);
      }
    const map = (photo.material as MeshStandardMaterial).map!;
    map.colorSpace = SRGBColorSpace;
    map.anisotropy = 4;
    this.mesh.geometry.dispose();
    this.mesh.geometry = n;
    (this.mesh.material as any).userData.look.map = map;
    this.ready = true;
  }
  private ready = false;
  /** Nobody at work is a photograph: he leans in to read, and back again. */
  update(dt: number, near: boolean) {
    this.mesh.visible = near && this.ready;
    if (!this.mesh.visible) return;
    this.t += dt;
    const a = this.at!.array as Float32Array,
      lean = 0.007 * Math.sin(this.t * 0.61) + 0.003 * Math.sin(this.t * 1.43),
      nod = 0.0016 * Math.sin(this.t * 1.7);
    for (const [i, k] of this.his) {
      a[i * 3] = this.still[i * 3] + lean * k;
      a[i * 3 + 1] = this.still[i * 3 + 1] + nod * k;
    }
    this.at!.needsUpdate = true;
  }
  dispose() {
    this.mesh.removeFromParent();
    this.mesh.geometry.dispose();
    (this.mesh.material as { dispose(): void }).dispose();
  }
}
