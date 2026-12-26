// Luca's hair: a short cut that thins out down the nape. It grows on his own scalp while the game starts, so there is nothing to
// download: a cap is lifted off the head and drawn a dozen times, each copy a little further along the hair, and only the
// texels where a hair is still there survive. The cards of the model only say where hair grows.
import {
  BufferAttribute,
  BufferGeometry,
  DoubleSide,
  Mesh,
  MeshStandardNodeMaterial,
  Vector3,
  type Matrix4,
  type SkinnedMesh,
} from "three/webgpu";
import * as TSL from "three/tsl";
import { smooth } from "../../core/math.ts";
import { underSky } from "../../core/matter.ts";
import { throwOf } from "../../core/grain.ts";
import { FurLighting, furUniforms } from "../lulu/fur.ts";
import { strandTexture } from "../lulu/strands.ts";

const {
  Fn,
  attribute,
  cameraViewMatrix,
  clamp,
  dot,
  float,
  floor,
  fract,
  fwidth,
  instanceIndex,
  log2,
  max,
  mix,
  modelWorldMatrix,
  negateOnBackSide,
  normalLocal,
  normalViewGeometry,
  normalWorld,
  normalize,
  positionLocal,
  positionPrevious,
  positionWorld,
  pow,
  smoothstep,
  tangentLocal,
  texture,
  uniform,
  uv,
  varying,
  vec2,
  vec3,
  vec4,
} = TSL as any;
type N = any;

/** The longest hair on his head, and metres covered by one tile of strands. */
const LONGEST = 0.041,
  TILE = 0.105;
/** Where the hair turns round itself, and the middle of the skull: metres, in the pose the body was modelled in. */
const CROWN = new Vector3(0.012, 1.8, -0.02),
  SKULL = new Vector3(0, 1.705, 0.045);
/** Which way it lies: away from the crown, forwards and a little to one side on top, down on the sides and the nape. */
function comb(p: Vector3, out: Vector3) {
  const x = p.x - CROWN.x,
    z = p.z - CROWN.z,
    top = smooth(1.742, 1.775, p.y),
    ahead = smooth(-0.03, 0.03, p.z);
  // a whorl: at its middle hair goes round before it goes down. Straight out of the crown it stood on end there, and from behind, under lamps, a man of twenty was going bald
  const r = Math.hypot(x, z) || 1e-4,
    round = 1.15 * smooth(0.075, 0.012, r),
    cr = Math.cos(round),
    sr = Math.sin(round),
    ux = x / r,
    uz = z / r,
    away = 0.9;
  out.set((ux * cr - uz * sr) * away, -0.5 * smooth(0.01, 0.08, r), (uz * cr + ux * sr) * away);
  const down = new Vector3(x * 1.2, -0.12, z * 0.4 - 0.03);
  down.normalize();
  out.normalize().lerp(down, 1 - top);
  if (ahead * top > 0) out.lerp(new Vector3(0.35 + x * 2, 0.12, 1).normalize(), ahead * top);
  return out.normalize();
}
/** What the clippers did to the nape and behind the ears: 0 bare skin, 1 where the scissors begin. The line is lower in the middle of the neck than at its
 *  sides, and nobody has ever had it straight: a cap ends with an edge, hair ends one by one. */
function clipped(p: Vector3) {
  if (p.z > 0.03) return 1;
  const w = 0.0035 * Math.sin(p.x * 210 + 0.6) + 0.0025 * Math.sin(p.x * 470 + 2),
    low = 1.597 + 0.018 * smooth(0.028, 0.062, Math.abs(p.x)) + w;
  return smooth(low, low + 0.084, p.y) * (1 - smooth(0.012, 0.03, p.z)) + smooth(0.012, 0.03, p.z);
}
/** How much light comes through the ends of his hair from behind: a floodlit wall in front of him wants more of it. */
export const against = (k: number) => {
  if (lamp) lamp.value = k;
};
let lamp: { value: number } | null = null;
/** The same hair in every light: striped by a low sun, in the frame of a film that opens for a room, brown went ginger. `k`: how much of its colour it keeps. */
export const dye = (k: number) => {
  ink.value = k;
};
const ink = uniform(1);
/** Skin under short hair is not bare: the clippers leave a shadow on it, dark where the scissors begin and gone two fingers below the last hair. Written on the
 *  points of the body, which were white until now. Without it the hair was a lid put down on a neck. */
export function shaved(body: SkinnedMesh, cards: Mesh) {
  const g = body.geometry,
    P = g.attributes.position,
    C = cards.geometry.attributes.position,
    col = new Float32Array(P.count * 3).fill(1),
    v = new Vector3(),
    near = new Vector3(),
    roots: Vector3[] = [];
  for (let i = 0; i < C.count; i += 3) {
    near.fromBufferAttribute(C, i);
    if (near.z < 0.1 || near.y > 1.757) roots.push(near.clone());
  }
  for (let i = 0; i < P.count; i++) {
    v.fromBufferAttribute(P, i);
    if (v.y < 1.56) continue;
    let d = 1;
    for (const q of roots) d = Math.min(d, q.distanceTo(v));
    const low = 1.583 + 0.032 * smooth(0.028, 0.062, Math.abs(v.x)),
      behind = smooth(0.03, 0.005, v.z),
      k =
        0.62 *
        Math.max(
          behind * smooth(low - 0.03, low + 0.014, v.y) * smooth(0.055, 0.03, d),
          smooth(0.016, 0.003, d) * smooth(low - 0.012, low + 0.02, v.y),
        );
    // blood is near the skin on the nose, the cheeks and the ears: a face of one colour is wax
    const spot = (x: number, y: number, z: number, r: number) => smooth(r, r * 0.25, Math.hypot(Math.abs(v.x) - x, v.y - y, v.z - z)),
      red = Math.max(
        0.75 * spot(0, 1.66, 0.174, 0.03),
        0.6 * spot(0.046, 1.656, 0.122, 0.042),
        0.8 * smooth(0.074, 0.084, Math.abs(v.x)) * smooth(0.09, 0.07, v.z),
      );
    /* brown on skin, not lead: a shadow that keeps more blue than red was a plaster on his neck as soon as the sky was all the light there was */ col[
      i * 3
    ] = 1 - k * 0.62;
    col[i * 3 + 1] = (1 - k * 0.66) * (1 - 0.36 * red);
    col[i * 3 + 2] = (1 - k * 0.68) * (1 - 0.38 * red);
  }
  g.setAttribute("color", new BufferAttribute(col, 3));
  settled(body);
}
/** Hair hangs from the head alone, while the skin of the nape also follows the neck: whenever he looked down the skin, painted dark for what grows on it, came
 *  out through the short hair as a black patch. Where hair grows the skin goes with the head, and the neck bends below it. */
function settled(body: SkinnedMesh) {
  const g = body.geometry,
    P = g.attributes.position,
    J = g.attributes.skinIndex,
    W = g.attributes.skinWeight,
    head = body.skeleton.bones.findIndex((b) => /head$/i.test(b.name));
  if (head < 0 || !J || !W) return;
  const w = new Float32Array(P.count * 4),
    id = new Uint16Array(P.count * 4);
  for (let i = 0; i < P.count; i++) {
    const own: [number, number][] = [0, 1, 2, 3].map((c) => [J.getComponent(i, c), W.getComponent(i, c)]),
      y = P.getY(i),
      low = 1.592 + 0.018 * smooth(0.028, 0.062, Math.abs(P.getX(i))),
      k = smooth(low, low + 0.034, y) * smooth(0.05, 0.02, P.getZ(i));
    if (k > 0) {
      for (const o of own) o[1] *= 1 - k;
      const at = own.find((o) => o[0] === head) ?? own.reduce((a, b) => (b[1] < a[1] ? b : a));
      at[1] = at[0] === head ? at[1] + k : k;
      at[0] = head;
      const sum = own.reduce((a, o) => a + o[1], 0) || 1;
      for (const o of own) o[1] /= sum;
    }
    own.forEach(([j, v], c) => {
      id[i * 4 + c] = j;
      w[i * 4 + c] = v;
    });
  }
  g.setAttribute("skinIndex", new BufferAttribute(id, 4));
  g.setAttribute("skinWeight", new BufferAttribute(w, 4));
}
/** How long it is, metres. */
const long = (p: Vector3) =>
  (0.0055 + 0.0305 * smooth(1.69, 1.785, p.y) + 0.005 * smooth(0.08, 0.14, p.z)) * (0.3 + 0.7 * clipped(p) ** 1.2);

let coat: { m: MeshStandardNodeMaterial; layers: { value: number } } | null = null;
function material(layers: number) {
  if (coat) return coat;
  const m = new MeshStandardNodeMaterial({ roughness: 0.55, metalness: 0 }),
    count = uniform(layers),
    u = furUniforms();
  m.name = "hair";
  lamp = u.backlight as any;
  against(0.35);
  (u.shine as any).value = 0.12;
  const grow = attribute("color", "vec4") as N,
    length = grow.r.mul(LONGEST),
    h = varying(max(float(1).sub(float(instanceIndex).add(throwOf).div(count)), 0), "v_hairHigh") as N,
    dir = varying(vec3(0), "v_hairWay") as N;
  m.positionNode = Fn((_: any, builder: any) => {
    const n = normalize(normalLocal).toVar(),
      t = tangentLocal as N,
      way = normalize(t.sub(n.mul(dot(t, n))).add(vec3(1e-5))).toVar(),
      stands = mix(0.42, 0.62, grow.r),
      tip = normalize(n.mul(stands).add(way.mul(h.mul(0.5).add(0.62)))).toVar(),
      off = tip.mul(length.mul(h)).toVar();
    dir.assign(cameraViewMatrix.mul(modelWorldMatrix.mul(vec4(tip, 0))).xyz);
    if (builder.needsPreviousData()) positionPrevious.addAssign(off);
    return positionLocal.add(off);
  })();
  // hairs hold together in locks a finger wide, and every lock leans its own way. Thinner than a pixel they only flicker: from further away they come in thicker bunches
  const s512 = strandTexture(),
    st = uv().div(TILE).toVar(),
    lock = texture(s512, st.mul(0.085)).toVar(),
    lock2 = texture(s512, st.mul(0.19).add(0.31)).toVar(),
    lean = vec2(fract(lock.g.mul(5.7)).sub(0.5), fract(lock.g.mul(11.3)).sub(0.5))
      .mul(h.mul(h))
      .mul(0.075);
  const at0 = st.add(lean),
    wide = max(fwidth(st.x), fwidth(st.y)).mul(512 / 4),
    step = clamp(log2(max(wide, 1e-4)).add(0.35), 0, 4).toVar(),
    k = floor(step),
    f = smoothstep(0.25, 0.75, fract(step)),
    at = (e: N) => texture(s512, at0.div(pow(2, e)).add(e.mul(0.37))).level(float(0.5)),
    s = mix(at(k), at(k.add(1)), f).toVar();
  const here = varying(grow.g) as N,
    reach = varying(grow.r) as N,
    tall = s.r
      .mul(mix(0.34, 1.36, lock.b))
      .mul(mix(0.6, 1.24, lock2.b)) /* locks end where they like, and the outline of a head is made of them */,
    left = tall.sub(h.mul(0.86)).toVar();
  // near the edge fewer hairs, not shorter ones: the skin shows between them
  m.maskNode = left
    .greaterThan(0.02)
    .and(fract(s.g.mul(3.7).add(0.13)).lessThan(here.mul(1.25).sub(0.12)))
    .and(here.greaterThan(0.03));
  const tone = mix(0.74, 1.3, s.g)
      .mul(mix(0.68, 1.26, fract(lock.g.mul(3.1))))
      .mul(mix(0.8, 1.15, fract(lock2.g.mul(4.3)))),
    root = mix(mix(0.8, 0.46, reach), 1.12, pow(h, 0.7));
  // where the clippers went the skin shines through: without it the nape in the shade was a hole
  m.colorNode = vec4(
    mix(vec3(0.078, 0.054, 0.041), vec3(0.037, 0.0272, 0.021), smoothstep(0.1, 0.42, reach))
      .mul(ink)
      .mul(tone)
      .mul(root),
    1,
  );
  // every lock turns its own way to the light: one lit, the next not. A head that shines all together is a ball
  m.normalNode = normalize(
    negateOnBackSide(normalViewGeometry)
      .add(vec3(fract(lock.g.mul(7.9)).sub(0.5), fract(lock.g.mul(13.3)).sub(0.5), 0).mul(1.1))
      .add(vec3(fract(lock2.g.mul(6.1)).sub(0.5), fract(lock2.g.mul(9.7)).sub(0.5), 0).mul(0.6)),
  );
  const jitter = vec3(s.g.sub(0.5), fract(s.g.mul(7.3)).sub(0.5), fract(s.g.mul(13.7)).sub(0.5)).mul(0.5),
    strand = normalize(normalize(dir).add(jitter)),
    occ = mix(mix(1.15, 0.38, reach), 1.05, pow(h, 0.75)),
    alone = mix(float(0.15), float(1), smoothstep(0.04, 0.35, left));
  m.setupLightingModel = () => new FurLighting(strand, h, float(0), occ, u, mix(0.7, 0.35, smoothstep(0, 2.5, step)), alone) as any;
  m.receivedShadowPositionNode = positionWorld.add(normalWorld.mul(0.014));
  m.side = DoubleSide;
  m.userData.look = {};
  underSky(m);
  return (coat = { m, layers: count });
}

/** The part of the head where hair grows, with four small faces for each of the model's, rounded like the skull is. */
function scalp(body: SkinnedMesh, cards: Mesh, nape: boolean) {
  const g = body.geometry,
    P = g.attributes.position,
    Q = g.attributes.normal,
    I = g.index!,
    C = cards.geometry.attributes.position,
    cell = new Map<string, Vector3[]>(),
    CELL = 0.012,
    key = (x: number, y: number, z: number) => `${Math.floor(x / CELL)},${Math.floor(y / CELL)},${Math.floor(z / CELL)}`,
    v = new Vector3();
  for (let i = 0; i < C.count; i++) {
    v.fromBufferAttribute(C, i);
    if (v.z > 0.1 && v.y < 1.757) continue;
    /* eyebrows */ const k = key(v.x, v.y, v.z);
    (cell.get(k) ?? cell.set(k, []).get(k)!).push(v.clone());
  }
  const grows = (p: Vector3) => {
    let d = 1;
    for (let x = -1; x < 2; x++)
      for (let y = -1; y < 2; y++)
        for (let z = -1; z < 2; z++)
          for (const q of cell.get(key(p.x + x * CELL, p.y + y * CELL, p.z + z * CELL)) ?? []) d = Math.min(d, q.distanceTo(p));
    return smooth(0.0115, 0.0045, d);
  };
  const pos: number[] = [],
    nor: number[] = [],
    tan: number[] = [],
    uvs: number[] = [],
    col: number[] = [],
    idx: number[] = [],
    made = new Map<string, number>(),
    way = new Vector3();
  const put = (p: Vector3, n: Vector3) => {
    const k = `${Math.round(p.x * 2e4)},${Math.round(p.y * 2e4)},${Math.round(p.z * 2e4)}`,
      had = made.get(k);
    if (had !== undefined) {
      for (let c = 0; c < 3; c++) nor[had * 3 + c] += n.getComponent(c);
      return had;
    }
    const o = pos.length / 3;
    made.set(k, o);
    pos.push(p.x, p.y, p.z);
    nor.push(n.x, n.y, n.z);
    comb(p, way);
    tan.push(way.x, way.y, way.z, 1);
    // laid out from the crown like a map from the pole: nothing pinches where anybody looks
    v.subVectors(p, SKULL);
    const r = v.length(),
      a = Math.acos(Math.min(1, Math.max(-1, v.y / r))),
      l = Math.hypot(v.x, v.z) || 1;
    uvs.push((v.x / l) * a * 0.095, (v.z / l) * a * 0.095);
    const hides = nape ? smooth(1.672, 1.655, p.y) * smooth(0.05, 0.035, p.z) : 1,
      on = grows(p) * hides * (0.04 + 0.96 * clipped(p) ** 0.85);
    col.push((long(p) / LONGEST) * (0.45 + 0.55 * on), on, 0, 1);
    return o;
  };
  const corner = (i: number): [Vector3, Vector3] => [
    new Vector3().fromBufferAttribute(P, i),
    new Vector3().fromBufferAttribute(Q, i).normalize(),
  ];
  const middle = ([a, m]: [Vector3, Vector3], [b, n]: [Vector3, Vector3]): [Vector3, Vector3] => {
    const p = a.clone().lerp(b, 0.5),
      q = p
        .clone()
        .addScaledVector(m, -p.clone().sub(a).dot(m) * 0.5)
        .addScaledVector(n, -p.clone().sub(b).dot(n) * 0.5);
    return [q, m.clone().add(n).normalize()];
  };
  for (let t = 0; t < I.count; t += 3) {
    const [a, b, c] = [0, 1, 2].map((k) => corner(I.getX(t + k)));
    if (
      Math.max(a[0].y, b[0].y, c[0].y) < 1.6 ||
      [a, b, c].every(([p]) => grows(p) < 0.02) ||
      (nape && Math.min(a[0].y, b[0].y, c[0].y) > 1.672)
    )
      continue;
    const d = middle(a, b),
      e = middle(b, c),
      f = middle(c, a),
      [A, B, D, E, F, G] = [a, b, c, d, e, f].map(([p, n]) => put(p, n));
    for (const q of [
      [A, E, G],
      [E, B, F],
      [G, F, D],
      [E, F, G],
    ])
      if (q.some((i) => col[i * 4 + 1] > 0.02)) idx.push(...q);
  }
  const out = new BufferGeometry(),
    set = (n: string, a: number[], s: number) => out.setAttribute(n, new BufferAttribute(new Float32Array(a), s));
  set("position", pos, 3);
  set("tangent", tan, 4);
  set("uv", uvs, 2);
  set("color", col, 4);
  for (let i = 0; i < nor.length; i += 3) {
    const l = Math.hypot(nor[i], nor[i + 1], nor[i + 2]) || 1;
    for (let c = 0; c < 3; c++) nor[i + c] /= l;
  }
  set("normal", nor, 3);
  out.setIndex(idx);
  return out;
}

/** Hair on this head, in place of the cards of the same name. `bone`: from the pose of the model to the bone it hangs from. */
export function crop(body: SkinnedMesh, cards: Mesh, all: Mesh, bone: Matrix4, layers: number) {
  const nape = /nape/.test(cards.name),
    { m } = material(layers),
    h = new Mesh(scalp(body, all, nape), m) as Mesh & { count: number };
  h.count = layers;
  h.name = cards.name;
  h.matrixAutoUpdate = false;
  h.matrix.copy(bone);
  h.castShadow = false;
  h.receiveShadow = true;
  return h;
}
