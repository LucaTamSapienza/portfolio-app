// The scooter's body. The physics only knows how to pose it.
import {
  Color,
  Box3,
  BufferAttribute,
  BufferGeometry,
  DataTexture,
  Group,
  LinearFilter,
  Mesh,
  Object3D,
  Quaternion,
  Raycaster,
  RepeatWrapping,
  RGBAFormat,
  SRGBColorSpace,
  Vector3,
  type Material,
} from "three/webgpu";
import type { GLTF } from "three/addons/loaders/GLTFLoader.js";
import { clamp, damp, smooth } from "../core/math.ts";
import { arrange, clear, outfit, solid, type Look } from "../core/matter.ts";
import { plateOn } from "../world/plates.ts";
import type { Scooter } from "./scooter.ts";

/** The scooter's moving parts, whatever model they come from. */
export interface ScooterBody {
  root: Object3D;
  pose(b: Scooter, dt: number): void;
  /** Bars straight, as they were modelled: hands learn their place from here. */
  straight?(): void;
  /** Where the headlight is and points (+z). */
  lamp?: Object3D;
}
export const noBody = (): ScooterBody => ({ root: new Group(), pose() {} });

/** How far the side stand swings to touch the ground, and how far the scooter leans on it. */
const STAND = -1.99;
export const RESTING = 0.122;
const RAKE = Math.cos((26.5 * Math.PI) / 180),
  SWING = 0.452,
  Y = new Vector3(0, 1, 0),
  X = new Vector3(1, 0, 0),
  V = new Vector3();
/** `stand` goes from 0 to 1 in a third of a second: the leg swings first, the weight follows and settles. */
export const legOut = (k: number) => clamp(k / 0.42, 0, 1);
export function leaning(k: number) {
  const t = clamp((k - 0.42) / 0.58, 0, 1);
  return t < 1 ? 1 - Math.exp(-5.2 * t) * Math.cos(t * 8.5) : 1;
}

/** The row of small lights in a tail lamp: how many, half its width, its height in the middle, how much it drops to the sides. */
type Row = readonly [number, number, number, number];
export const ROWS = { symphony: [9, 0.066, 0.803, 0.1], tweet: [7, 0.05, 0.806, 0] } as const;
/** The same lamp for the far model, whose lens is one flat face: without this it is a red square, and on a phone it is the middle of the picture. A cushion
 *  of moulded plastic, dark where it meets the frame, lit from inside around each of its lights and cut in small prisms below them. */
function row(root: Object3D, [n, half, y, drop]: Row): Look | null {
  const lens = root.getObjectsByProperty("isMesh", true).find((o) => ((o as Mesh).material as Material).name === "light_tail") as
    | Mesh
    | undefined;
  if (!lens) return null;
  root.updateMatrixWorld(true);
  const ray = new Raycaster(),
    P: number[] = [],
    C: number[] = [],
    I: number[] = [],
    box = new Box3().setFromObject(lens),
    W = 28,
    H = 12,
    back = new Vector3(0, 0, 1),
    at = (x: number, h: number) => {
      ray.set(V.set(x, h, -1.6), back);
      return ray.intersectObject(lens, false)[0]?.point.z ?? null;
    };
  const lamps = Array.from({ length: n }, (_, i) => {
      const x = half * ((2 * i) / (n - 1) - 1);
      return [x, y - drop * Math.abs(x)];
    }),
    put = (x: number, h: number, z: number, k: number) => {
      P.push(x, h, z);
      C.push(k, k * 0.03, k * 0.012);
      return P.length / 3 - 1;
    };
  // how far the lens goes to each side at every height, asked of the lens
  const ids = Array.from({ length: H + 1 }, (_, j) => {
    const v = j / H,
      h = box.min.y + 0.0025 + (box.max.y - box.min.y - 0.005) * v;
    let w = box.max.x;
    while (w > 0.01 && at(w, h) === null) w -= 0.001;
    return Array.from({ length: W + 1 }, (_, i) => {
      const u = (i / W) * 2 - 1,
        x = u * w;
      let hot = 0;
      for (const [a, b] of lamps) hot += Math.exp(-((x - a) ** 2 + (h - b) ** 2) / 0.00009);
      const rim = smooth(0, 0.16, 1 - Math.abs(u)) * smooth(0, 0.14, v) * smooth(0, 0.08, 1 - v),
        prism = 0.72 + 0.28 * ((i + j) % 2),
        seam = i === W / 2 ? 0.35 : 1,
        z = at(x * 0.995, h) ?? -0.87;
      return put(x, h, z - 0.0012, 0.006 + rim * (0.02 * prism * (0.35 + 0.65 * v) + 0.12 * Math.min(1, hot)) * seam);
    });
  });
  for (let j = 0; j < H; j++)
    for (let i = 0; i < W; i++) {
      const a = ids[j][i],
        b = ids[j][i + 1],
        c = ids[j + 1][i],
        d = ids[j + 1][i + 1];
      I.push(a, c, b, b, c, d);
    }
  for (const [x, h] of lamps) {
    const z = (at(x, h) ?? -0.88) - 0.0024,
      o = put(x, h, z, 1);
    for (let k = 0; k < 8; k++) {
      put(x + Math.cos((k * Math.PI) / 4) * 0.0044, h + Math.sin((k * Math.PI) / 4) * 0.0044, z, 0.75);
      I.push(o, o + 1 + ((k + 1) % 8), o + 1 + k);
    }
  }
  const g = new BufferGeometry()
    .setAttribute("position", new BufferAttribute(new Float32Array(P), 3))
    .setAttribute("color", new BufferAttribute(new Float32Array(C), 3));
  g.setIndex(I);
  g.computeVertexNormals();
  const m = new Mesh(arrange(g), solid({ glow: new Vector3(), shine: LAMP, rough: 0.2, specular: 0.5 }, "light_row"));
  m.name = "light_row";
  root.add(m);
  return m.material.userData.look;
}

/** Where a wheel is mostly air, in metres from its axis: from the hub to the rim. The tyre begins a little further out. */
const HUB = 0.046,
  RIM = 0.2,
  TYRE = 0.211;
/** How far a spoke travels while the shutter is open, and how fast a wheel seems to turn when it goes too fast to be seen: radians, and radians a second. */
const OPEN = 0.44,
  SEEMS = 2.4;
/** What a photograph shows between the hub and the rim of a wheel that turns: a grey veil, closer where the spokes meet, with the rings drawn by whatever sticks out of them, a valve, a bolt, the weights;
 *  and in it each spoke as a fan, as dense as the spoke is wide on that ring. With the fans alone one looked through an empty hoop. */
function fans(p: BufferAttribute, tris: number[]) {
  const W = 180,
    H = 24,
    hit = new Float32Array(W * H),
    px = new Uint8Array(W * H * 4),
    n = Math.round((OPEN / (Math.PI * 4)) * W),
    RINGS = [
      0.9, 1.06, 0.97, 1.12, 0.92, 1, 1.09, 0.94, 0.88, 1.04, 0.98, 1.14, 1, 0.91, 1.05, 0.96, 1.1, 0.93, 1.02, 0.9, 1.07, 1.2, 1.32, 1.4,
    ];
  for (let t = 0; t < tris.length; t += 3) {
    const [a, b, c] = [tris[t], tris[t + 1], tris[t + 2]],
      ay = p.getY(a),
      az = p.getZ(a),
      by = p.getY(b) - ay,
      bz = p.getZ(b) - az,
      cy = p.getY(c) - ay,
      cz = p.getZ(c) - az,
      k = Math.min(40, Math.ceil(Math.max(Math.hypot(by, bz), Math.hypot(cy, cz)) / 0.0018));
    for (let i = 0; i <= k; i++)
      for (let j = 0; j <= k - i; j++) {
        const y = ay + (by * i + cy * j) / k,
          z = az + (bz * i + cz * j) / k,
          v = (Math.hypot(y, z) - HUB) / (RIM - HUB);
        if (v >= 0 && v < 1) hit[Math.floor(v * H) * W + (Math.floor((Math.atan2(y, z) / (Math.PI * 2) + 1) * W) % W)] = 1;
      }
  }
  for (let j = 0; j < H; j++)
    for (let i = 0; i < W; i++) {
      let q = 0,
        w = 0;
      for (let k = -n; k <= n; k++) {
        const f = smooth(1, 0.5, Math.abs(k) / n);
        q += f * hit[j * W + ((i + k + W) % W)];
        w += f;
      }
      // spokes are satin black, and so is what they leave in the air: a shade over the road, grey only where the light finds an edge. Painted grey it was the colour of the tarmac by day, and nobody saw it, and a biscuit under the lamps
      const v = j / (H - 1),
        veil = (0.48 - 0.17 * smooth(0, 0.8, v)) * (1 + (RINGS[j] - 1) * 0.55),
        o = (j * W + i) * 4,
        tone = 25 + 7 * smooth(0.7, 1, v);
      px[o] = tone;
      px[o + 1] = tone * 1.01;
      px[o + 2] = tone * 1.05;
      px[o + 3] = 255 * (1 - (1 - veil) * (1 - Math.min(0.34, (q / w) * 0.42)));
    }
  const m = new DataTexture(px, W, H, RGBAFormat);
  m.minFilter = m.magFilter = LinearFilter;
  m.wrapS = RepeatWrapping;
  m.colorSpace = SRGBColorSpace;
  m.needsUpdate = true;
  return m;
}
/** The tyre without its cuts: on the road they run into each other, and all that a picture keeps of them is a comb of white dashes. */
function bald(p: BufferAttribute, tris: number[]) {
  const K = 36,
    S = 72,
    reach = new Float32Array(K),
    P: number[] = [],
    C: number[] = [],
    I: number[] = [];
  let far = 0;
  for (const i of tris) far = Math.max(far, Math.hypot(p.getY(i), p.getZ(i)));
  const mid = (far + TYRE) / 2;
  for (const i of tris) {
    const x = p.getX(i),
      r = Math.hypot(p.getY(i), p.getZ(i)) - mid,
      k = Math.round((Math.atan2(r, Math.abs(x)) / (Math.PI * 2) + 1) * K) % K;
    reach[k] = Math.max(reach[k], Math.hypot(x, r));
    reach[(K * 1.5 - k) % K] = reach[k];
  }
  // a slice where the model has no point is as far out as its neighbours are
  const full = Array.from(reach, (v, k) => {
    if (v) return v;
    let a = 1,
      b = 1;
    while (!reach[(k + a) % K]) a++;
    while (!reach[(k - b + K) % K]) b++;
    return (reach[(k + a) % K] * b + reach[(k - b + K) % K] * a) / (a + b);
  });
  // where the cuts were there is a line all the way round, a little darker, and dust between one and the next
  for (let s = 0; s <= S; s++)
    for (let k = 0; k <= K; k++) {
      const a = (k / K) * Math.PI * 2,
        b = (s / S) * Math.PI * 2,
        q = full[k % K] - 0.0012,
        r = mid + Math.sin(a) * q,
        side = smooth(0.35, 0.8, Math.abs(Math.cos(a))),
        up = Math.sin(a),
        c = (0.044 - 0.014 * side + 0.02 * smooth(0.93, 1, up)) * (up > 0.35 && k % 3 === 0 ? 0.62 : 1);
      P.push(Math.cos(a) * q, Math.sin(b) * r, Math.cos(b) * r);
      C.push(c, c * 0.99, c * 0.97);
      if (s < S && k < K) {
        const o = s * (K + 1) + k;
        I.push(o, o + 1, o + K + 1, o + 1, o + K + 2, o + K + 1);
      }
    }
  const g = new BufferGeometry()
    .setAttribute("position", new BufferAttribute(new Float32Array(P), 3))
    .setAttribute("color", new BufferAttribute(new Float32Array(C), 3));
  g.setIndex(I);
  g.computeVertexNormals();
  return g;
}
/** The brake disc without its holes: turning, they are one grey a little darker than the steel, and the edge of the disc is a circle. Drawn one by one they tore it to pieces. */
function plate(p: BufferAttribute, tris: number[]) {
  let a = 9,
    b = 0,
    l = 9,
    r = -9;
  for (const i of tris) {
    const d = Math.hypot(p.getY(i), p.getZ(i)),
      x = p.getX(i);
    a = Math.min(a, d);
    b = Math.max(b, d);
    l = Math.min(l, x);
    r = Math.max(r, x);
  }
  // across the ring: the inner edge, the part no pad ever touches, the polished band, the outer edge. The pads have turned it like a record, a hair hollow: the light draws a bow on it and leaves the rest grey
  const S = 72,
    P: number[] = [],
    N: number[] = [],
    C: number[] = [],
    I: number[] = [],
    worn = a + (b - a) * 0.3,
    mid = (worn + b) / 2,
    bands: [number, number, number, number, number, number][] = [
      [a, 0.38, a, 0.38, 0, 0],
      [a, 0.5, worn, 0.5, 0, 0],
      [worn, 0.83, mid, 1, -0.2, 0],
      [mid, 1, b, 0.92, 0, 0.24],
      [b, 0.67, b, 0.67, 0, 0],
    ];
  const strip = (
    x0: number,
    r0: number,
    c0: number,
    t0: number,
    x1: number,
    r1: number,
    c1: number,
    t1: number,
    nx: number,
    nr: number,
  ) => {
    const o = P.length / 3;
    for (let s = 0; s <= S; s++) {
      const t = (s / S) * Math.PI * 2,
        y = Math.sin(t),
        z = Math.cos(t);
      for (const [x, q, c, tip] of [
        [x0, r0, c0, t0],
        [x1, r1, c1, t1],
      ]) {
        P.push(x, y * q, z * q);
        const n = nr + tip,
          l = Math.hypot(nx, n);
        N.push(nx / l, (y * n) / l, (z * n) / l);
        C.push(c, c, c);
      }
      if (s < S) {
        const k = o + s * 2;
        I.push(k, k + 1, k + 2, k + 1, k + 3, k + 2);
      }
    }
  };
  for (const [r0, c0, r1, c1, t0, t1] of bands)
    if (r0 === r1) strip(l, r0, c0, 0, r, r1, c1, 0, 0, r0 === a ? -1 : 1);
    else
      for (const [x, n] of [
        [l, -1],
        [r, 1],
      ])
        strip(x, r0, c0, t0, x, r1, c1, t1, n, 0);
  const g = new BufferGeometry()
    .setAttribute("position", new BufferAttribute(new Float32Array(P), 3))
    .setAttribute("normal", new BufferAttribute(new Float32Array(N), 3))
    .setAttribute("color", new BufferAttribute(new Float32Array(C), 3));
  g.setIndex(I);
  return g;
}
/** Above walking pace nobody can count the spokes of a wheel. A camera that takes sixty pictures a second counts them wrong, and the wheel
 *  seems to stand still or to go backwards: so they leave, and the fans they draw in the air take their place, turning as slowly as in a film. */
function whirl(wheel: Mesh) {
  // the model is one skin: a spoke is a piece that touches nothing else, flat, as long as from the hub to the rim
  const g = wheel.geometry,
    p = g.attributes.position as BufferAttribute,
    I = g.index!,
    up = Int32Array.from({ length: p.count }, (_, i) => i),
    at = new Map<string, number>(),
    top = (i: number) => {
      while (up[i] !== i) i = up[i] = up[up[i]];
      return i;
    },
    ray = (i: number) => Math.hypot(p.getY(i), p.getZ(i));
  for (let i = 0; i < p.count; i++) {
    const k = `${Math.round(p.getX(i) * 5e3)},${Math.round(p.getY(i) * 5e3)},${Math.round(p.getZ(i) * 5e3)}`,
      o = at.get(k);
    if (o === undefined) at.set(k, i);
    else up[top(i)] = top(o);
  }
  for (let t = 0; t < I.count; t += 3) {
    const a = top(I.getX(t));
    up[top(I.getX(t + 1))] = a;
    up[top(I.getX(t + 2))] = a;
  }
  const long = new Map<number, number>(),
    near = new Map<number, number>(),
    wide = new Map<number, number>();
  for (let i = 0; i < p.count; i++) {
    const k = top(i);
    long.set(k, Math.max(long.get(k) ?? 0, ray(i)));
    near.set(k, Math.min(near.get(k) ?? 9, ray(i)));
    wide.set(k, Math.max(wide.get(k) ?? 0, Math.abs(p.getX(i))));
  }
  const rest: number[] = [],
    spokes: number[] = [],
    tyre: number[] = [],
    disc: number[] = [];
  for (let t = 0; t < I.count; t += 3) {
    const q = [I.getX(t), I.getX(t + 1), I.getX(t + 2)],
      k = top(q[0]),
      l = long.get(k)!;
    (near.get(k)! > 0.055 && l < 0.13
      ? disc
      : l > 0.15 && l < RIM + 0.006 && wide.get(k)! < 0.026
        ? spokes
        : Math.max(ray(q[0]), ray(q[1]), ray(q[2])) > TYRE + 0.0035 && Math.min(ray(q[0]), ray(q[1]), ray(q[2])) > RIM + 0.004
          ? tyre
          : rest
    ).push(...q);
  }
  const part = (ix: number[]) => {
    const o = new BufferGeometry();
    for (const [k, a] of Object.entries(g.attributes)) o.setAttribute(k, a);
    o.setIndex(ix);
    o.userData = g.userData;
    o.boundingSphere = g.boundingSphere;
    return o;
  };
  const still = new Mesh(part([...spokes, ...tyre, ...disc]), wheel.material);
  still.name = `${wheel.name}_still`;
  still.receiveShadow = still.castShadow = true;
  still.layers.mask = wheel.layers.mask;
  wheel.geometry = part(rest);
  // round bars and folded edges, gone round so fast that each circle has one slope: where that slope looks at the lamp or at the sky there is an arc of light, and it stays there while the wheel turns
  const P: number[] = [],
    N: number[] = [],
    T: number[] = [],
    J: number[] = [],
    n = 60,
    SLOPES = [0.5, -0.1, 0.45, 0.95, 0.2, -0.45, 0.1, 0.55, 0.05, -0.6, 0.25, 1.05],
    m = SLOPES.length;
  for (let i = 0; i <= n; i++)
    SLOPES.forEach((tip, j) => {
      const a = (i / n) * Math.PI * 2,
        r = HUB + ((RIM - HUB) * j) / (m - 1),
        y = Math.sin(a),
        z = Math.cos(a),
        c = Math.cos(tip),
        s = Math.sin(tip);
      P.push(0.012, y * r, z * r);
      N.push(c, y * s, z * s);
      T.push(i / n, j / (m - 1));
      if (i < n && j) {
        const o = i * m + j - 1;
        J.push(o, o + 1, o + m + 1, o, o + m + 1, o + m);
      }
    });
  const d = new BufferGeometry()
    .setAttribute("position", new BufferAttribute(new Float32Array(P), 3))
    .setAttribute("normal", new BufferAttribute(new Float32Array(N), 3))
    .setAttribute("uv", new BufferAttribute(new Float32Array(T), 2));
  d.setIndex(J);
  const blur = new Mesh(arrange(d), clear({ map: fans(p, spokes), rough: 0.5, specular: 0.42 }, "wheel_fans")),
    look = blur.material.userData.look;
  blur.name = `${wheel.name}_fans`;
  blur.receiveShadow = true;
  // what is the same all the way round does not turn: the eye cannot tell, and the picture put together over time keeps a clean edge on it
  const round = new Mesh(arrange(bald(p, tyre)), rubber()),
    spun = [round];
  round.name = `${wheel.name}_round`;
  if (disc.length) {
    const d = new Mesh(arrange(plate(p, disc)), steel());
    d.name = `${wheel.name}_disc`;
    spun.push(d);
  }
  for (const o of spun) {
    o.receiveShadow = o.castShadow = true;
    o.layers.mask = wheel.layers.mask;
    o.visible = false;
  }
  blur.visible = false;
  wheel.add(still, blur, ...spun);
  let seen = 0;
  return (k: number, angle: number, dt: number) => {
    seen += SEEMS * dt;
    still.visible = k < 0.5;
    for (const o of spun) {
      o.visible = !still.visible;
      o.rotation.x = -angle;
    }
    blur.visible = k > 0.02;
    look.opacity = k;
    blur.rotation.x = seen - angle;
    wheel.userData.fast = still.userData.fast = 2.6 * k;
  };
}
let made: ReturnType<typeof solid> | null = null;
const rubber = () => (made ??= solid({ rough: 0.94, specular: 0.4 }, "rubber"));
/** Cool, and nearly as dark as the plastic around it: that one is lit for black, and a tenth of white in the middle of it was a white ring, pink at sunset. */
const STEEL = new Color(0.022, 0.026, 0.031);
let cast: ReturnType<typeof solid> | null = null;
const steel = () => (cast ??= solid({ rough: 0.38, specular: 0.6, color: STEEL }, "brake_disc"));

/** Black on black in the shade of a street is a hole in the picture: whoever photographs a scooter holds a white card next to it. Soft light only. */
const CARD = 1.9;
/** The red reflector leans back as much as the mudguard it is screwed to: just the mirror that throws a noon sun into the lens, and red comes out pink. Its face is turned to look at the road. */
function shy(root: Object3D) {
  root.updateMatrixWorld(true);
  const home = root.matrixWorld.clone().invert(),
    p = new Vector3();
  root.traverse((o) => {
    const m = o as Mesh;
    if (!m.isMesh || (m.material as Material).name !== "atlas") return;
    const P = m.geometry.attributes.position,
      N = m.geometry.attributes.normal;
    let any = false;
    for (let i = 0; i < P.count; i++) {
      p.fromBufferAttribute(P, i).applyMatrix4(m.matrixWorld).applyMatrix4(home);
      if (Math.abs(p.x) < 0.0375 && Math.abs(p.y - 0.612) < 0.014 && 0.41 * (p.y - 0.612) - 0.91 * (p.z + 0.888) > 0.001) {
        N.setXYZ(i, 0, -0.26, -0.966);
        any = true;
      }
    }
    if (any) N.needsUpdate = true;
  });
}

/** How strong the lights of the far lamp are. */
const LAMP = 5.5;
/** `plain`: the far model, whose tail lamp is one flat lens. It wears its row of lights outside. */
export function realScooter(gltf: GLTF, plain: Row | null = null, plate = "LU|LÙ"): ScooterBody {
  const root = gltf.scene.clone(true),
    get = (n: string) => root.getObjectByName(n)!,
    steer = get("steer"),
    front = get("wheel_front"),
    rear = get("wheel_rear"),
    swing = get("swing"),
    side = get("stand_side"),
    q = new Quaternion(),
    qs = steer.quaternion.clone(),
    qf = front.quaternion.clone(),
    pf = front.position.clone(),
    qw = swing.quaternion.clone(),
    qk = side?.quaternion.clone();
  // every lamp has its own switch
  const LAMPS: Record<string, [number[], "tail" | "brake" | "head" | "dash"]> = {
    light_tail: [plain ? [0.004, 0.0001, 0] : [5.5, 0.12, 0.04], "tail"],
    light_brake: [[26, 0.7, 0.25], "brake"],
    light_plate: [[0.42, 0.36, 0.27], "tail"] /* five watts: at night it is a lamp, at noon the plate it lights is brighter */,
    light_head: [[30, 28, 22], "head"],
    light_high: [[1.6, 1.5, 1.2], "head"],
    light_position: [[5, 5, 5], "head"],
    emissive_dash: [[0.35, 0.5, 0.42], "dash"],
  };
  const level = { tail: 1, brake: 0, head: 1, dash: 1 },
    wired: [Vector3, Vector3, keyof typeof level][] = [];
  // black plastic between two floodlit walls gives back a haze of their colour from every grain, and the whole scooter turns to bronze: the shine stays in the lacquer
  outfit(root, (l, n) => {
    l.card = CARD;
    l.specular = n === "paint" ? 0.3 : n === "atlas" ? 0.6 : 1;
    if (n === "atlas") l.least = 0.034;
    if (n === "paint") {
      l.coat = 1;
      l.coatRough = 0.035;
    }
    if (/^glass_(clear|red)/.test(n)) {
      l.rough = 0.17;
      l.specular = 0.55;
    }
    /* a lens is moulded and scratched: polished, its rim is a neon tube under every lamp */ const w = LAMPS[n];
    if (w) {
      l.glow = new Vector3();
      wired.push([l.glow, new Vector3(...w[0]), w[1]]);
    }
  });
  // the far lamp shines with its own colours, brightest where its lights are: the brake adds the same red all over
  const far = plain && row(root, plain),
    stop = new Vector3(1.3, 0.016, 0.006);
  const wheels = [front, rear].filter((w) => (w as Mesh).isMesh).map((w) => whirl(w as Mesh));
  if (!plain) shy(root);
  const holder = root.getObjectByName("socket_plate");
  if (holder) plateOn(root, holder, "scooters", plate);
  return {
    root,
    lamp: root.getObjectByName("socket_headlight"),
    straight() {
      steer.quaternion.copy(qs);
      front.position.copy(pf);
      root.updateMatrixWorld(true);
    },
    pose(b, dt) {
      steer.quaternion.copy(qs).multiply(q.setFromAxisAngle(Y, b.steerAngle));
      front.position.copy(pf);
      front.position.y += b.fork / RAKE;
      front.quaternion.copy(qf).multiply(q.setFromAxisAngle(X, b.wheelF));
      swing.quaternion.copy(qw).multiply(q.setFromAxisAngle(X, b.shock / SWING));
      rear.rotation.x = b.wheelR;
      const quick = smooth(1.7, 4.1, Math.abs(b.speed));
      wheels.forEach((w, i) => w(quick, i ? b.wheelR : b.wheelF, dt));
      if (side) side.quaternion.copy(qk).multiply(q.setFromAxisAngle(X, STAND * legOut(b.stand)));
      const on = b.engineOn ? 1 : 0;
      level.brake = damp(level.brake, b.braking > 0.05 && on ? 1 : 0, 26, dt);
      for (const k of ["tail", "head", "dash"] as const) level[k] = damp(level[k], on, 12, dt);
      for (const [g, c, k] of wired) g.copy(c).multiplyScalar(level[k]);
      if (far) {
        far.shine = LAMP * level.tail;
        far.glow!.copy(stop).multiplyScalar(level.brake);
      }
    },
  };
}
