// Where a body rests on something there is a dark that belongs to it alone, and what is soft goes flat. One oval under a cat was a black plate she was served on, and a
// man on a wall was cut out of it. So the body itself is asked, once, in its pose: every point of its skin that comes down to the stone leaves a mark there, tight and
// dark where it rests, wide and faint where it is a finger above. Paws, thighs, tail and fingertips come out by themselves, each with its own.
import {
  BufferAttribute,
  BufferGeometry,
  DataTexture,
  LinearFilter,
  Matrix4,
  Mesh,
  RGBAFormat,
  Vector3,
  type Material,
  type Object3D,
  type SkinnedMesh,
} from "three/webgpu";
import { smooth } from "../core/math.ts";
import { arrange, clear } from "../core/matter.ts";

export interface Touch {
  /** Middle and half sides of the patch, across and along, in the frame of the body; how high the stone is there. */
  mid: [number, number];
  half: [number, number];
  floor: number;
  /** Metres between two points; how far a contact spreads, and the shade of what hangs low; from how high each of the two begins; how dark they get. */
  cell: number;
  near: [number, number];
  wide: [number, number];
  dark: [number, number];
}
/** The marks of bodies in the pose they have now, on a sheet of their own. `frame`: feet at zero, front to +Z. Nothing to see until `rest` says so. */
export function touch(bodies: SkinnedMesh[], frame: Object3D, t: Touch, lift = 0.004) {
  const w = Math.round((2 * t.half[0]) / t.cell),
    h = Math.round((2 * t.half[1]) / t.cell),
    low = new Float32Array(w * h).fill(9),
    v = new Vector3(),
    back = new Matrix4().copy(frame.matrixWorld).invert();
  for (const b of bodies) {
    const P = b.geometry.attributes.position;
    b.skeleton.update();
    for (let i = 0; i < P.count; i++) {
      b.applyBoneTransform(i, v.fromBufferAttribute(P, i)).applyMatrix4(b.matrixWorld).applyMatrix4(back);
      const x = Math.floor((v.x - t.mid[0] + t.half[0]) / t.cell),
        z = Math.floor((v.z - t.mid[1] + t.half[1]) / t.cell);
      if (x >= 0 && z >= 0 && x < w && z < h) low[z * w + x] = Math.min(low[z * w + x], Math.max(0, v.y - t.floor));
    }
  }
  const light = new Float32Array(w * h).fill(1);
  for (const [[r, up], dark] of [
    [t.near, t.dark[0]],
    [t.wide, t.dark[1]],
  ] as const) {
    const s = r / t.cell,
      R = Math.ceil(s * 2),
      most = new Float32Array(w * h);
    for (let j = 0; j < h; j++)
      for (let i = 0; i < w; i++) {
        const k = 1 - low[j * w + i] / up;
        if (k <= 0) continue;
        for (let y = Math.max(0, j - R); y <= Math.min(h - 1, j + R); y++)
          for (let x = Math.max(0, i - R); x <= Math.min(w - 1, i + R); x++) {
            const d = ((x - i) ** 2 + (y - j) ** 2) / (s * s),
              q = k * Math.exp(-d);
            if (q > most[y * w + x]) most[y * w + x] = q;
          }
      }
    for (let i = 0; i < light.length; i++) light[i] *= 1 - dark * most[i];
  }
  const px = new Uint8Array(w * h * 4);
  for (let j = 0; j < h; j++)
    for (let i = 0; i < w; i++) {
      /* the edge of the sheet is never seen */ const e = Math.min(1, Math.min(i, j, w - 1 - i, h - 1 - j) / 5);
      px[(j * w + i) * 4 + 3] = 255 * e * (1 - light[j * w + i]);
    }
  const map = new DataTexture(px, w, h, RGBAFormat);
  map.minFilter = map.magFilter = LinearFilter;
  map.needsUpdate = true;
  const g = new BufferGeometry(),
    [x, z] = t.mid,
    [a, b] = t.half;
  g.setAttribute(
    "position",
    new BufferAttribute(new Float32Array([x - a, 0, z - b, x + a, 0, z - b, x - a, 0, z + b, x + a, 0, z + b]), 3),
  );
  g.setAttribute("normal", new BufferAttribute(new Float32Array([0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0]), 3));
  g.setAttribute("uv", new BufferAttribute(new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), 2));
  g.setIndex([0, 2, 1, 1, 2, 3]);
  g.computeBoundingSphere();
  const m = new Mesh(arrange(g), clear({ map, lit: 0, rough: 1, specular: 0 }, "shade"));
  m.name = "touch";
  m.position.y = t.floor + lift;
  m.castShadow = false;
  m.renderOrder = 1;
  m.userData.unseen = true;
  m.visible = false;
  return Object.assign(m, {
    /** How much of the pose is there, 0 to 1: the marks belong to the end of it. */ rest(k: number) {
      m.visible = k > 0.55;
      (m.material.userData.look as { opacity?: number }).opacity = smooth(0.55, 0.95, k);
    },
    dispose() {
      map.dispose();
    },
  });
}

/** A man on a stone is flat underneath, and what goes flat goes sideways. `cloth` has the pose now; `floor` is where the stone is in the frame of `frame`, `edge` where it ends in front. */
export function weigh(cloth: Object3D, frame: Object3D, floor: number, back: number, front: number) {
  const v = new Vector3(),
    n = new Vector3(),
    sum = new Matrix4(),
    one = new Matrix4(),
    into = new Matrix4().copy(frame.matrixWorld).invert(),
    HIGH = 0.085;
  cloth.traverse((o) => {
    const m = o as SkinnedMesh;
    if (!m.isSkinnedMesh || !/^denim/.test((m.material as Material).name)) return;
    const { position: P, skinIndex: J, skinWeight: W } = m.geometry.attributes as Record<string, BufferAttribute>,
      { bones, boneInverses } = m.skeleton;
    for (let i = 0; i < P.count; i++) {
      sum.elements.fill(0);
      let all = 0;
      for (let k = 0; k < 4; k++) {
        const w = W.getComponent(i, k);
        if (!w) continue;
        all += w;
        one.multiplyMatrices(bones[J.getComponent(i, k)].matrixWorld, boneInverses[J.getComponent(i, k)]).premultiply(into);
        for (let e = 0; e < 16; e++) sum.elements[e] += one.elements[e] * w;
      }
      for (let e = 0; e < 16; e++) sum.elements[e] /= all;
      v.fromBufferAttribute(P, i).applyMatrix4(sum);
      const up = v.y - floor;
      if (up > HIGH || v.z < back || v.z > front || up < -0.06) continue;
      // the closer to the stone, the flatter; the ring just above it bulges by a finger, backwards and to the sides
      const t = Math.max(0, up / HIGH),
        out = 0.014 * Math.sin(Math.PI * Math.min(1, t * 1.15 + 0.12)),
        l = Math.hypot(v.x, v.z - 0.1) || 1,
        near = smooth(front, front - 0.05, v.z);
      n.set((v.x / l) * out * near, (-0.004 + (HIGH + 0.004) * t ** 2.1 - up) * near, Math.min(0, (v.z - 0.1) / l) * out * near);
      v.add(n).applyMatrix4(one.copy(sum).invert());
      P.setXYZ(i, v.x, v.y, v.z);
    }
    P.needsUpdate = true;
  });
}

let print: DataTexture | null = null;
/** The dark under a sole that carries weight: a line as thin as a finger all around it, darkest under the heel and under the ball of the foot. The ground dims its own soft light there
 *  (../world/contact.ts), but a low sun paid no attention, and a shoe with light under it floats. `set` in the world, sole to sole. */
export function tread() {
  if (!print) {
    const W = 48,
      H = 96,
      px = new Uint8Array(W * H * 4);
    for (let j = 0; j < H; j++)
      for (let i = 0; i < W; i++) {
        const x = ((i + 0.5) / W - 0.5) * 0.2,
          z = ((j + 0.5) / H - 0.5) * 0.42,
          t = Math.min(1, Math.max(-1, z / 0.105)),
          half = 0.036 + 0.009 * t,
          d = Math.max(0, Math.hypot(x, Math.max(0, Math.abs(z) - 0.105)) - half),
          rest = 0.8 + 0.2 * Math.cos(z * 30);
        px[(j * W + i) * 4 + 3] =
          255 *
          Math.min(1, 0.9 * rest * Math.exp(-((d / 0.021) ** 2)) + 0.24 * Math.exp(-((d / 0.046) ** 2))) *
          smooth(0, 6, Math.min(i, j, W - 1 - i, H - 1 - j));
      }
    print = new DataTexture(px, W, H, RGBAFormat);
    print.minFilter = print.magFilter = LinearFilter;
    print.needsUpdate = true;
    print.userData.shared = true;
  }
  const g = new BufferGeometry();
  g.setAttribute("position", new BufferAttribute(new Float32Array([-0.1, 0, -0.21, 0.1, 0, -0.21, -0.1, 0, 0.21, 0.1, 0, 0.21]), 3));
  g.setAttribute("normal", new BufferAttribute(new Float32Array([0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0]), 3));
  g.setAttribute("uv", new BufferAttribute(new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), 2));
  g.setIndex([0, 2, 1, 1, 2, 3]);
  g.computeBoundingSphere();
  const m = new Mesh(arrange(g), clear({ map: print, lit: 0, rough: 1, specular: 0 }, "shade"));
  m.name = "tread";
  m.castShadow = false;
  m.renderOrder = 1;
  m.userData.unseen = true;
  m.visible = false;
  m.matrixAutoUpdate = false;
  const w = new Matrix4(),
    X = new Vector3(),
    Y = new Vector3(),
    Z = new Vector3();
  return Object.assign(m, {
    set(x: number, z: number, yaw: number, k: number, ground: (x: number, z: number) => number) {
      m.visible = k > 0.02;
      if (!m.visible || !m.parent) return;
      (m.material.userData.look as { opacity?: number }).opacity = k;
      const s = Math.sin(yaw),
        c = Math.cos(yaw),
        a = ground(x + s * 0.12, z + c * 0.12),
        b = ground(x - s * 0.12, z - c * 0.12),
        l = ground(x + c * 0.05, z - s * 0.05),
        r = ground(x - c * 0.05, z + s * 0.05);
      Z.set(s, (a - b) / 0.24, c);
      X.set(c, (l - r) / 0.1, -s);
      Y.crossVectors(Z, X).normalize();
      w.makeBasis(X, Y, Z).setPosition(x, (a + b) / 2 + 0.009, z);
      m.matrix.copy(m.parent.matrixWorld).invert().multiply(w);
      m.matrixWorldNeedsUpdate = true;
    },
  });
}
