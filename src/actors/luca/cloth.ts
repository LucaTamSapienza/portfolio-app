// What Luca wears, up close: the weave comes from small tiles laid in metres, the folds from the baked maps.
import {
  BufferAttribute,
  Color,
  Matrix4,
  RepeatWrapping,
  TextureLoader,
  type Material,
  type Mesh,
  type Object3D,
  type SkinnedMesh,
  type Texture,
  Vector3,
} from "three/webgpu";
import { clamp, smooth } from "../../core/math.ts";
import type { Look } from "../../core/matter.ts";
import { crop, shaved } from "./hair.ts";

/** One tile of cloth: normal in red and green, brightness of the thread in blue. */
export type FabricName = "knit" | "denim" | "ballistic" | "webbing" | "leather";
export type Fabrics = Record<FabricName, Texture>;
export async function loadFabrics(base = "/assets/tex/fabric/", anisotropy = 8): Promise<Fabrics> {
  const load = new TextureLoader(),
    names: FabricName[] = ["knit", "denim", "ballistic", "webbing", "leather"];
  return Object.fromEntries(
    await Promise.all(
      names.map(async (n) => {
        const t = await load.loadAsync(`${base}${n}.webp`);
        t.flipY = false;
        t.wrapS = t.wrapT = RepeatWrapping;
        t.anisotropy = anisotropy;
        t.name = n;
        return [n, t];
      }),
    ),
  ) as Fabrics;
}

/** What one unit of the first UV set measures: the packer squeezes four metres into it. */
const METRES = 4;
/** cloth: which tile. size: metres one tile covers. relief, thread: strength of its bumps and of its light and dark. */
interface Weave {
  cloth: FabricName;
  size: number;
  relief: number;
  thread: number;
  fuzz?: number;
}
const WEAVES: Record<string, Weave> = {
  knit: { cloth: "knit", size: 0.032, relief: 0.8, thread: 0.45, fuzz: 0x0b1024 },
  denim: { cloth: "denim", size: 0.02, relief: 0.75, thread: 0.35, fuzz: 0x111417 },
  backpack_fabric: { cloth: "ballistic", size: 0.024, relief: 1.15, thread: 0.6 },
  strap: { cloth: "webbing", size: 0.02, relief: 0.8, thread: 0.4 },
  strap_pad: { cloth: "ballistic", size: 0.024, relief: 0.7, thread: 0.4 },
  sneaker: { cloth: "leather", size: 0.23, relief: 0.35, thread: 0.12 },
  tan: { cloth: "leather", size: 0.06, relief: 0.6, thread: 0.3 },
};

/** Finishes one material. The names come from the model: walk versions of a cloth only differ in their baked folds. */
export const tailor = (f: Fabrics | null) => (l: Look, name: string, m?: { color: Color }) => {
  const kind = name.replace(/_(walk|ride|sit|hoop)$/, ""),
    w = WEAVES[kind];
  if (w && f) {
    l.weave = f[w.cloth];
    l.weaves = METRES / w.size;
    l.relief = w.relief;
    l.thread = w.thread;
    if (w.fuzz) l.fuzz = new Color(w.fuzz).multiplyScalar(0.6);
  }
  // Cloth is a coarse grid with fine light on it: where the sun grazes, its own triangles would show up as a chessboard of
  // shadow. Asking for the shadow a finger above the cloth hides them.
  // The folds of the knit are deeper than that, and a fold that shades its neighbour on so coarse a map is a stain.
  if (kind === "denim") l.lift = 0.026;
  if (kind === "knit") l.lift = 0.024;
  // Matt wool and matt nylon: with the shine of plastic a black cloth is grey as soon as the sun comes out.
  // The oven made every fold as sharp as a crease, and each crease caught its own thread of light: from behind, two metres of satin.
  if (kind === "knit") {
    l.specular = 0.26;
    l.rough = 1.1;
    l.bump = 0.62;
  }
  if (kind === "denim") {
    l.specular = 0.07;
    l.rough = 1.3;
    l.bump = 0.3;
    /* the oven filled every fold of the standing leg with black, from the hip to the shoe: rust running down a pipe */ if (
      name === "denim_walk"
    ) {
      l.ao = 0.35;
      l.bump = 0.6;
    }
  }
  if (kind === "backpack_fabric" || kind === "strap_pad" || kind === "strap") l.specular = 0.32;
  if (kind === "tan") {
    l.map = l.orm = null;
    l.rough = 0.5;
    l.metal = 0;
    l.ao = 0;
    l.specular = 0.7;
    m?.color.setRGB(0.2, 0.078, 0.028);
  }
  if (kind === "helmet_rubber") {
    l.rough = 0.8;
    l.specular = 0.45;
  }
  // moulded, not woven: with the grain of the cloth on it and as black as the bag, a buckle was a square hole
  if (kind === "plastic") {
    l.bump = 0;
    l.rough = 0.42;
    l.specular = 1;
    m?.color.multiplyScalar(2.3);
  }
  if (kind === "helmet_shell") {
    l.coat = 0.55;
    l.coatRough = 0.18;
  }
  if (kind === "eye") l.rough = 0.12;
  if (kind === "skin") l.specular = 0.7;
};

/** Hair follows the head and nothing else, so it hangs from it instead of being bent bone by bone. What it is made of is in hair.ts. */
export function hairdresser(o: Object3D, layers: number) {
  const locks: SkinnedMesh[] = [];
  o.traverse((c) => {
    const q = c as SkinnedMesh;
    if (q.isSkinnedMesh && /^hair/.test((q.material as any)?.name)) locks.push(q);
  });
  const body = o.getObjectByName("body") as SkinnedMesh,
    all = locks.find((q) => q.name === "hair")!;
  shaved(body, all);
  const grown = locks.map((q) => {
    const g = q.geometry,
      w = g.attributes.skinWeight,
      k = [w.getX(0), w.getY(0), w.getZ(0), w.getW(0)],
      j = g.attributes.skinIndex,
      i = [j.getX(0), j.getY(0), j.getZ(0), j.getW(0)][k.indexOf(Math.max(...k))];
    return [
      q,
      q.skeleton.bones[i],
      crop(body, q, all, new Matrix4().multiplyMatrices(q.skeleton.boneInverses[i], q.bindMatrix), layers),
    ] as const;
  });
  for (const [q, bone, h] of grown) {
    q.removeFromParent();
    q.geometry.dispose();
    bone.add(h);
  }
}

/** The packer threw the sweater and the jeans into one material, because they share a picture and nothing else told them apart: whatever was written for wool
 *  went nowhere, and he wore a sweater of denim. Cloth that reaches the shoulders is wool. */
export function wool(o: Object3D) {
  const made = new Map<Material, Material>();
  o.traverse((c) => {
    const m = c as Mesh,
      was = m.material as Material;
    if (!m.isMesh || !/^denim/.test(was.name)) return;
    m.geometry.computeBoundingBox();
    if (m.geometry.boundingBox!.max.y < 1.3) return;
    let own = made.get(was);
    if (!own) {
      own = was.clone();
      own.name = was.name.replace("denim", "knit");
      made.set(was, own);
    }
    m.material = own;
  });
}

/** The sleeves were cut to the bone of the wrist, so any hand that bent came out of a sock. They end an inch earlier, and the last hand's breadth of them follows. */
export function cuffs(o: Object3D) {
  const [A, B, d, p] = [new Vector3(), new Vector3(), new Vector3(), new Vector3()],
    joint = (m: SkinnedMesh, n: string, v: Vector3) => {
      const i = m.skeleton.bones.findIndex((b) => b.name === n);
      return i < 0 ? null : v.setFromMatrixPosition(M.copy(m.skeleton.boneInverses[i]).invert());
    },
    seen = new Set<unknown>();
  o.traverse((c) => {
    const m = c as SkinnedMesh;
    if (!m.isSkinnedMesh || !/^knit/.test((m.material as Material).name)) return;
    const at = m.geometry.attributes.position as BufferAttribute;
    if (seen.has(at)) return;
    seen.add(at);
    for (const s of ["l", "r"]) {
      if (!joint(m, `lowerarm_${s}`, A) || !joint(m, `hand_${s}`, B)) continue;
      const l = d.subVectors(B, A).length();
      d.divideScalar(l);
      for (let i = 0; i < at.count; i++) {
        const t = p.fromBufferAttribute(at, i).sub(A).dot(d) - l;
        if (t < -SLEEVE || p.addScaledVector(d, -t - l).length() > 0.075) continue;
        const k = (t + SLEEVE) * (SHORT / SLEEVE);
        at.setXYZ(i, at.getX(i) - d.x * k, at.getY(i) - d.y * k, at.getZ(i) - d.z * k);
      }
    }
    at.needsUpdate = true;
  });
}
const M = new Matrix4(),
  SLEEVE = 0.12,
  SHORT = 0.026;

/** The front of the sweater lies in his lap and belongs to it: hung on the thigh, it went down with the foot at every light and opened like a sheet of cardboard.
 *  What the left thigh carried the pelvis carries, from where the cloth is while he sits: call it with the bones in that pose. */
export function lap(o: Object3D) {
  const was = new Matrix4(),
    now = new Matrix4(),
    one = new Matrix4(),
    v = new Vector3(),
    add = (to: Matrix4, m: Matrix4, w: number) => {
      for (let k = 0; k < 16; k++) to.elements[k] += m.elements[k] * w;
    };
  o.traverse((c) => {
    const m = c as SkinnedMesh;
    if (!m.isSkinnedMesh || !/^knit/.test((m.material as Material).name)) return;
    const { bones, boneInverses } = m.skeleton,
      leg = bones.findIndex((b) => b.name === "thigh_l"),
      hip = bones.findIndex((b) => b.name === "pelvis");
    if (leg < 0 || hip < 0) return;
    const { position: P, normal: N, skinIndex: J, skinWeight: W } = m.geometry.attributes as Record<string, BufferAttribute>;
    for (let i = 0; i < P.count; i++) {
      let moved = false;
      was.elements.fill(0);
      now.elements.fill(0);
      for (let k = 0; k < 4; k++) {
        const b = J.getComponent(i, k),
          w = W.getComponent(i, k);
        if (!w) continue;
        one.multiplyMatrices(bones[b].matrixWorld, boneInverses[b]);
        add(was, one, w);
        if (b === leg) {
          moved = true;
          J.setComponent(i, k, hip);
          one.multiplyMatrices(bones[hip].matrixWorld, boneInverses[hip]);
        }
        add(now, one, w);
      }
      if (!moved) continue;
      now.invert().multiply(was);
      v.fromBufferAttribute(P, i).applyMatrix4(now);
      P.setXYZ(i, v.x, v.y, v.z);
      v.fromBufferAttribute(N, i).transformDirection(now);
      N.setXYZ(i, v.x, v.y, v.z);
    }
    P.needsUpdate = N.needsUpdate = J.needsUpdate = true;
  });
}

/** The tab one pulls a sneaker on with stood three centimetres up his heel, and came through the denim as a white rag on the shin. It is folded down. */
export function heels(o: Object3D) {
  o.traverse((c) => {
    const m = c as Mesh;
    if (!m.isMesh || !/^sneaker/.test((m.material as Material).name)) return;
    const p = m.geometry.attributes.position as BufferAttribute;
    for (let i = 0; i < p.count; i++) {
      const up = p.getY(i) - 0.111;
      if (up > 0) p.setXYZ(i, p.getX(i), 0.111 + up * 0.12, p.getZ(i) + 0.55 * up * (p.getZ(i) < 0.0 ? 1 : 0));
    }
    p.needsUpdate = true;
  });
}

/** From five metres a white shoe was a white slipper: what makes it a shoe is where the light does not get, and where the street does. The parts are told apart by where
 *  they are on their picture (tools/blender/luca/shoes.py, BOX): the rubber is greyer than the leather and worn under the toe, between the two there is a line, behind the laces it is dark. */
export function soles(o: Object3D) {
  // made with the toe up, as a new shoe is. Under seventy kilos, and after a year, it lies on the road for nearly all its length
  o.traverse((c) => {
    const m = c as Mesh;
    if (!m.isMesh || !/^sneaker/.test((m.material as Material).name)) return;
    const p = m.geometry.attributes.position as BufferAttribute;
    for (let i = 0; i < p.count; i++) {
      const y = p.getY(i);
      p.setY(i, y - 0.115 * Math.max(0, p.getZ(i) - 0.165) * smooth(0.075, 0.02, y));
    }
    p.needsUpdate = true;
  });
  o.traverse((c) => {
    const m = c as Mesh;
    if (!m.isMesh || !/^sneaker/.test((m.material as Material).name)) return;
    const g = m.geometry,
      p = g.attributes.position,
      t = g.attributes.uv,
      col = new Float32Array(p.count * 3),
      wear = (i: number) => 0.5 + 0.5 * Math.sin(p.getX(i) * 90 + p.getZ(i) * 47) * Math.sin(p.getZ(i) * 71 + 1.3);
    for (let i = 0; i < p.count; i++) {
      const u = t.getX(i),
        v = 1 - t.getY(i),
        y = p.getY(i);
      let r = 1,
        gr = 1,
        b = 1;
      const set = (x: number, h: number, z: number) => {
        r = x;
        gr = h;
        b = z;
      };
      if (v > 0.458) {
        const line = smooth(0.037, 0.027, y),
          low = smooth(0.085, 0.034, y),
          k = (0.52 - 0.3 * line) * (1 - low * (0.16 + 0.26 * wear(i))) * (1 - 0.12 * wear(i + 7));
        set(k, k * 0.972, k * 0.915);
      } else if (v > 0.4) set(0.24, 0.225, 0.21);
      else if (v > 0.22) {
        const k = 0.44 - 0.36 * smooth(0.021, 0.004, y) - 0.13 * wear(i) * smooth(0.002, 0.012, y),
          gap = 1 - 0.55 * smooth(0.024, 0.03, y);
        set(k * gap, k * 0.95 * gap, k * 0.86 * gap);
      } else if (u < 0.51) set(0.4, 0.38, 0.35);
      else if (u < 0.69) set(0.52, 0.51, 0.49);
      else if (u < 0.85) set(0.86, 0.845, 0.8);
      else set(0.78, 0.76, 0.72); // laces go in the wash, shoes do not
      col.set([r, gr, b], i * 3);
    }
    g.setAttribute("color", new BufferAttribute(col, 3));
  });
}

/** An open helmet, and nothing else on it. The straps share the black nylon of the backpack, and on an ivory shell the short one at the nape reads as a hole. On a helmet like this they are leather. */
export function leather(o: Object3D) {
  o.getObjectByName("visor")?.removeFromParent(); // half of Rome rides without one, and pushed up over the forehead it was a smear of white on every picture
  o.getObjectByName("helmet")?.traverse((c) => {
    const m = c as Mesh,
      was = m.material as Material;
    if (m.isMesh && was.name === "strap") {
      m.material = was.clone();
      (m.material as Material).name = "tan";
    }
  });
}

/** A fold of denim is as round as a finger. The ones that fell on him are as thin as the points they are made of, and each caught the lamps along its ridge: satin with
 *  stripes. The light sees them rounder; the outline stays what it is. */
export function round(o: Object3D, turns = 4, which = /^(denim|knit)_walk/) {
  o.traverse((c) => {
    const m = c as Mesh;
    if (!m.isMesh || !which.test((m.material as Material).name)) return;
    const g = m.geometry,
      p = g.attributes.position,
      n = g.attributes.normal,
      I = g.index!.array,
      all = new Map<string, number>(),
      id = new Int32Array(p.count);
    for (let i = 0; i < p.count; i++) {
      const key = `${Math.round(p.getX(i) * 2e4)},${Math.round(p.getY(i) * 2e4)},${Math.round(p.getZ(i) * 2e4)}`;
      let k = all.get(key);
      if (k === undefined) all.set(key, (k = all.size));
      id[i] = k;
    }
    let N: Float32Array = new Float32Array(all.size * 3);
    for (let i = 0; i < p.count; i++) {
      const k = id[i] * 3;
      N[k] += n.getX(i);
      N[k + 1] += n.getY(i);
      N[k + 2] += n.getZ(i);
    }
    const even = (a: Float32Array) => {
      for (let k = 0; k < a.length; k += 3) {
        const l = Math.hypot(a[k], a[k + 1], a[k + 2]) || 1;
        a[k] /= l;
        a[k + 1] /= l;
        a[k + 2] /= l;
      }
      return a;
    };
    even(N);
    for (let t = 0; t < turns; t++) {
      const S = N.map((v) => v * 3);
      for (let i = 0; i < I.length; i += 3) {
        const a = id[I[i]] * 3,
          b = id[I[i + 1]] * 3,
          d = id[I[i + 2]] * 3;
        for (let q = 0; q < 3; q++) {
          const x = N[a + q],
            y = N[b + q],
            z = N[d + q];
          S[a + q] += y + z;
          S[b + q] += x + z;
          S[d + q] += x + y;
        }
      }
      N = even(S);
    }
    for (let i = 0; i < p.count; i++) {
      const k = id[i] * 3;
      n.setXYZ(i, N[k], N[k + 1], N[k + 2]);
    }
    n.needsUpdate = true;
  });
}

/** Two wide legs side by side in the same light are a skirt: where one looks at the other, and at the hem of the shirt, it is dark. */
export function legs(o: Object3D) {
  o.traverse((c) => {
    const m = c as Mesh;
    if (!m.isMesh || !/^denim_walk/.test((m.material as any).name)) return;
    const g = m.geometry,
      p = g.attributes.position,
      n = g.attributes.normal,
      k = g.attributes.color as BufferAttribute;
    for (let i = 0; i < p.count; i++) {
      const y = p.getY(i);
      if (y > 0.93) continue;
      const side = p.getX(i) > 0 ? 1 : -1,
        inward = clamp(-n.getX(i) * side, 0, 1),
        x = Math.abs(p.getX(i)),
        d =
          (1 - 0.82 * smooth(0.18, 0.8, inward) * smooth(0.13, 0.05, x) * smooth(0.12, 0.4, y)) *
          (1 - 0.8 * smooth(0.045, 0.012, x) * smooth(0.88, 0.78, y));
      k.setXYZ(i, k.getX(i) * d, k.getY(i) * d, k.getZ(i) * d);
    }
    k.needsUpdate = true;
  });
}

/** Behind a knee that was bent when the cloth fell the denim is folded twice on itself, a few very long triangles hold it together, and their weights jump from
 *  thigh to calf: with the leg straight that is a torn flap. Between a ring above the knee and one below, every point of the straight leg goes to the average of its
 *  neighbours, measured around the leg and along it: a sheet spread like that cannot lie on itself. Space of the bones at rest, metres. */
export function spread(from: ArrayLike<number>, index: ArrayLike<number>, knee: Vector3) {
  const N = from.length / 3,
    UP = 0.25,
    DOWN = 0.2,
    all = new Map<string, number>(),
    id = new Int32Array(N),
    p: number[][] = [];
  for (let i = 0; i < N; i++) {
    const q = [from[i * 3], from[i * 3 + 1], from[i * 3 + 2]],
      key = q.map((v) => Math.round(v * 2e4)).join();
    let k = all.get(key);
    if (k === undefined) {
      all.set(key, (k = p.length));
      p.push(q);
    }
    id[i] = k;
  }
  const mid = (y: number) => {
      const l = p.filter((q) => Math.abs(q[1] - y) < 0.022 && Math.abs(q[0] - knee.x) < 0.15);
      return [0, 2].map((c) => {
        const v = l.map((q) => q[c]);
        return (Math.min(...v) + Math.max(...v)) / 2;
      });
    },
    up = mid(knee.y + UP),
    down = mid(knee.y - DOWN);
  const axis = (y: number, c: number) => down[c] + (up[c] - down[c]) * clamp((y - knee.y + DOWN) / (UP + DOWN), 0, 1),
    free = p.map((q) => q[1] - knee.y < UP && knee.y - q[1] < DOWN && Math.abs(q[0] - knee.x) < 0.15);
  const x = p.map((q) => {
      const a = q[0] - axis(q[1], 0),
        b = q[2] - axis(q[1], 1);
      return [Math.atan2(a, b), q[1], Math.hypot(a, b)];
    }),
    near = p.map(() => new Map<number, number>()),
    TAU = Math.PI * 2;
  const tie = (a: number, b: number) => {
    if (a === b) return;
    const t = -TAU * Math.round((x[b][0] - x[a][0]) / TAU);
    near[a].set(b, t);
    near[b].set(a, -t);
  };
  for (let i = 0; i < index.length; i += 3) {
    const [a, b, c] = [id[index[i]], id[index[i + 1]], id[index[i + 2]]];
    if (free[a] || free[b] || free[c]) {
      tie(a, b);
      tie(b, c);
      tie(c, a);
    }
  }
  const inside = p.map((_, i) => i).filter((i) => free[i] && near[i].size);
  for (let t = 0; t < 420; t++)
    for (const i of inside) {
      let a = 0,
        y = 0,
        r = 0;
      for (const [j, turn] of near[i]) {
        a += x[j][0] + turn;
        y += x[j][1];
        r += x[j][2];
      }
      const n = near[i].size,
        q = x[i];
      q[0] += (a / n - q[0]) * 1.7;
      q[1] += (y / n - q[1]) * 1.7;
      q[2] += (r / n - q[2]) * 1.7;
    }
  for (const i of inside) {
    const [a, y, r0] = x[i],
      r = r0 + 0.003 * Math.sin((y - knee.y) * 90 + a * 1.6) * smooth(0.13, 0.05, Math.abs(y - knee.y)) * (0.5 - 0.5 * Math.cos(a));
    p[i] = [axis(y, 0) + Math.sin(a) * r, y, axis(y, 1) + Math.cos(a) * r];
  }
  const n = p.map(() => new Vector3()),
    e = new Vector3(),
    f = new Vector3(),
    v = p.map((q) => new Vector3(...(q as [number, number, number])));
  for (let i = 0; i < index.length; i += 3) {
    const [a, b, c] = [id[index[i]], id[index[i + 1]], id[index[i + 2]]];
    e.subVectors(v[b], v[a]).cross(f.subVectors(v[c], v[a]));
    n[a].add(e);
    n[b].add(e);
    n[c].add(e);
  }
  return { id, free, at: v, n: n.map((q) => q.normalize()), calf: p.map((q) => smooth(knee.y + 0.11, knee.y - 0.11, q[1])) };
}

/** Cloth that fell on a bent knee balloons when the leg goes straight: another fall brings it back to the leg. Written here
 *  and not by the graphics card, which would want a shader for every mesh that changes shape. */
export class Fold {
  private at: Float32Array;
  private by: Float32Array;
  private n: Int16Array;
  private nby: Float32Array | null;
  private now = 0;
  private hold: { at: BufferAttribute; list: number[]; bent: number[]; straight: number[] } | null = null;
  private constructor(
    private pos: BufferAttribute,
    private nor: BufferAttribute,
    by: BufferAttribute,
    nby?: BufferAttribute,
  ) {
    const list = (a: BufferAttribute) => {
      const o = new Float32Array(a.count * 3);
      for (let i = 0; i < a.count; i++) {
        o[i * 3] = a.getX(i);
        o[i * 3 + 1] = a.getY(i);
        o[i * 3 + 2] = a.getZ(i);
      }
      return o;
    };
    this.at = new Float32Array(pos.array);
    this.by = list(by);
    this.n = new Int16Array(nor.array as Int16Array);
    this.nby = nby ? list(nby) : null;
  }
  /** Takes the changing shapes of a dressed model in its own hands. */
  static take(o: Object3D, iron = false) {
    const out: Fold[] = [];
    o.traverse((c) => {
      const m = c as Mesh,
        g = m.geometry;
      if (!m.isMesh || !g.morphAttributes.position?.length) return;
      out.push(
        new Fold(
          g.attributes.position as BufferAttribute,
          g.attributes.normal as BufferAttribute,
          g.morphAttributes.position[0] as BufferAttribute,
          g.morphAttributes.normal?.[0] as BufferAttribute | undefined,
        ),
      );
      if (iron) out[out.length - 1].iron(m as SkinnedMesh);
      g.morphAttributes = {};
      m.updateMorphTargets();
    });
    return out;
  }
  /** The straight shape, wound again behind the left knee. */
  private iron(m: SkinnedMesh) {
    const { at, by } = this,
      S = m.skeleton,
      bone = (n: string) => S.bones.findIndex((b) => b.name === n),
      c = bone("calf_l"),
      t = bone("thigh_l"),
      J = m.geometry.attributes.skinIndex as BufferAttribute,
      W = m.geometry.attributes.skinWeight as BufferAttribute;
    if (c < 0 || t < 0 || !by.some((q) => Math.abs(q) > 1e-3)) return;
    const nby = (this.nby ??= new Float32Array(at.length)) /* the model brings no normals for the straight leg */,
      I = m.geometry.index!.array,
      knee = new Vector3().setFromMatrixPosition(S.boneInverses[c].clone().invert()),
      straight = at.map((q, i) => q + by[i]),
      r = spread(straight, I, knee),
      hold = (this.hold = { at: W, list: [] as number[], bent: [] as number[], straight: [] as number[] });
    r.id.forEach((q, i) => {
      if (!r.free[q]) return;
      const y = straight[i * 3 + 1] - knee.y,
        h = smooth(0.25, 0.18, y) * smooth(-0.2, -0.14, y);
      for (let k = 0; k < 3; k++) {
        const o = i * 3 + k;
        by[o] = r.at[q].getComponent(k) - at[o];
        nby[o] = r.n[q].getComponent(k) - this.n[i * 4 + k] / 32767;
      }
      const j = [0, 1, 2, 3].map((k) => J.getComponent(i, k)),
        w = [0, 1, 2, 3].map((k) => W.getComponent(i, k)),
        seat = (b: number) => {
          let k = j.findIndex((v, l) => v === b && w[l] > 0);
          if (k < 0) {
            k = w.findIndex((v) => v === 0);
            if (k >= 0) {
              j[k] = b;
              J.setComponent(i, k, b);
              w[k] = 1e-9;
            }
          }
          return k;
        },
        a = seat(c),
        b = seat(t);
      if (a < 0 || b < 0) return;
      const to = w.map((o, k) => o * (1 - h) + h * (k === a ? r.calf[q] : k === b ? 1 - r.calf[q] : 0));
      hold.list.push(i);
      hold.bent.push(...w);
      hold.straight.push(...to);
    });
    // what was sewn on afterwards does what the cloth under it does
    const sewn = m.geometry.userData.sewn as { first: number; like: number[] } | undefined,
      where = new Map(hold.list.map((i, l) => [i, l]));
    sewn?.like.forEach((o, k) => {
      const i = sewn.first + k;
      for (let c = 0; c < 3; c++) {
        by[i * 3 + c] = by[o * 3 + c];
        nby[i * 3 + c] = nby[o * 3 + c];
      }
      const l = where.get(o),
        own = where.get(i);
      if (l === undefined || own === undefined) return;
      for (let c = 0; c < 4; c++) {
        J.setComponent(i, c, J.getComponent(o, c));
        hold.bent[own * 4 + c] = hold.bent[l * 4 + c];
        hold.straight[own * 4 + c] = hold.straight[l * 4 + c];
      }
    });
  }
  /** 0 as it fell, 1 all the way to the other shape. */
  set(k: number) {
    if (Math.abs(k - this.now) < 0.004) return;
    this.now = k;
    const p = this.pos.array as Float32Array,
      { at, by, n, nby } = this;
    for (let i = 0; i < p.length; i++) p[i] = at[i] + by[i] * k;
    this.pos.needsUpdate = true;
    const h = this.hold;
    if (h) {
      h.list.forEach((i, l) => {
        for (let c = 0; c < 4; c++) h.at.setComponent(i, c, h.bent[l * 4 + c] + (h.straight[l * 4 + c] - h.bent[l * 4 + c]) * k);
      });
      h.at.needsUpdate = true;
    }
    if (nby) {
      const q = this.nor.array as Int16Array;
      for (let i = 0, j = 0; j < nby.length; i += 4, j += 3)
        for (let c = 0; c < 3; c++) q[i + c] = Math.max(-32767, Math.min(32767, n[i + c] + nby[j + c] * k * 32767));
      this.nor.needsUpdate = true;
    }
  }
}

/** Clothes with several falls in them, one for each moment of a gesture: a sleeve that climbs up an arm does not go from here to there on a straight line of
 *  bones. The first three channels of the colour are how dark the folds are: as the file has it, as the ball leaves, with the arm up. With the hands down it is the first again. */
export class Falls {
  private now: number[];
  private constructor(
    readonly mesh: Mesh,
    private pos: BufferAttribute,
    private nor: BufferAttribute,
    private ink: BufferAttribute,
    private at: Float32Array,
    private n: Float32Array,
    private shade: Float32Array,
    private by: Float32Array[],
    private nby: Float32Array[],
  ) {
    this.now = by.map(() => 0);
    this.write();
  }
  static take(o: Object3D) {
    const out: Falls[] = [],
      list = (a: BufferAttribute, z = 3) => {
        const l = new Float32Array(a.count * z);
        for (let i = 0; i < a.count; i++) for (let c = 0; c < z; c++) l[i * z + c] = a.getComponent(i, c);
        return l;
      };
    o.traverse((c) => {
      const m = c as Mesh,
        g = m.geometry;
      if (!m.isMesh || !g.morphAttributes.position?.length) return;
      const { position: P, normal: N, color: C } = g.attributes as Record<string, BufferAttribute>,
        by = g.morphAttributes.position.map((a) => list(a as BufferAttribute)),
        nby = (g.morphAttributes.normal ?? []).map((a) => list(a as BufferAttribute));
      const shade = C.itemSize === 4 ? list(C, 4) : new Float32Array(P.count * 4).fill(1),
        pos = new BufferAttribute(new Float32Array(P.count * 3), 3),
        nor = new BufferAttribute(new Int16Array(P.count * 4), 4, true),
        ink = new BufferAttribute(new Uint8Array(P.count * 4).fill(255), 4, true);
      out.push(new Falls(m, pos, nor, ink, list(P), list(N), shade, by, nby));
      g.setAttribute("position", pos);
      g.setAttribute("normal", nor);
      g.setAttribute("color", ink);
      g.morphAttributes = {};
      m.updateMorphTargets();
    });
    return out;
  }
  /** A point as it is now, and which way it looks. */
  point(i: number, at: Vector3, out: Vector3) {
    at.fromBufferAttribute(this.pos, i);
    out.fromBufferAttribute(this.nor, i);
  }
  /** Changes the falls themselves: `a` is what is done to the one with the ball held, `b` to the one with the arm up. In between, and with the hands down again, some of the first stays. */
  pull(a: { to: Float32Array; turn: Float32Array; ink: Float32Array }, b: typeof a) {
    const { at, n, by, nby, shade } = this;
    if (by.length < 3) return;
    for (let i = 0; i < a.ink.length; i++) {
      const long = Math.hypot(n[i * 3], n[i * 3 + 1], n[i * 3 + 2]) || 1;
      for (let o = i * 3; o < i * 3 + 3; o++) {
        at[o] += a.to[o];
        by[1][o] += b.to[o] - a.to[o];
        by[2][o] -= 0.6 * a.to[o];
        n[o] = a.turn[o] * long;
        if (nby[1]) nby[1][o] = b.turn[o] * long - n[o];
      }
      shade[i * 4] *= a.ink[i];
      shade[i * 4 + 1] *= (a.ink[i] + b.ink[i]) / 2;
      shade[i * 4 + 2] *= b.ink[i];
    }
    this.now = by.map(() => 0);
    this.write();
  }
  /** Moves the points of one of the falls. `how`: how much each of them now looks the way `turn` says. */
  tuck(s: number, { to, turn, how }: { to: Float32Array; turn: Float32Array; how: Float32Array }) {
    const { n, by, nby } = this;
    if (!by[s]) return;
    for (let i = 0; i < how.length; i++) {
      const long = Math.hypot(n[i * 3], n[i * 3 + 1], n[i * 3 + 2]) || 1;
      for (let o = i * 3; o < i * 3 + 3; o++) {
        by[s][o] += to[o];
        if (nby[s]) nby[s][o] += (turn[o] * long - n[o] - nby[s][o]) * how[i];
      }
    }
    this.now = by.map(() => 0);
    this.write();
  }
  /** How much of each other shape; what is left is the one in the file. */
  set(k: number[]) {
    if (k.every((v, i) => Math.abs(v - this.now[i]) < 0.004)) return;
    k.forEach((v, i) => (this.now[i] = v));
    this.write();
  }
  private write() {
    const { at, n, by, nby, now, shade } = this,
      p = this.pos.array as Float32Array,
      q = this.nor.array as Int16Array,
      c = this.ink.array as Uint8Array,
      on = now.map((_, i) => i).filter((i) => now[i] > 0),
      own = 1 - on.reduce((s, i) => s + now[i], 0);
    for (let i = 0, a = 0, b = 0; a < p.length; i++, a += 3, b += 4) {
      let x = at[a],
        y = at[a + 1],
        z = at[a + 2],
        u = n[a],
        v = n[a + 1],
        w = n[a + 2],
        d = shade[b] * own;
      for (const s of on) {
        const k = now[s],
          t = by[s],
          r = nby[s];
        x += t[a] * k;
        y += t[a + 1] * k;
        z += t[a + 2] * k;
        if (r) {
          u += r[a] * k;
          v += r[a + 1] * k;
          w += r[a + 2] * k;
        }
        d += shade[b + ((s + 1) % 3)] * k;
      }
      p[a] = x;
      p[a + 1] = y;
      p[a + 2] = z;
      const l = 32767 / (Math.hypot(u, v, w) || 1);
      q[b] = u * l;
      q[b + 1] = v * l;
      q[b + 2] = w * l;
      c[b] = c[b + 1] = c[b + 2] = d * 255;
    }
    this.pos.needsUpdate = this.nor.needsUpdate = this.ink.needsUpdate = true;
  }
}
