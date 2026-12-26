// The trees of Rome. One file of models, two pairs of pictures and one material for bark and leaves: a place pays for its
// trees with a handful of draw calls. Three versions of each, and while one takes over from another they share the pixels.
import {
  BufferAttribute,
  BufferGeometry,
  Color,
  DoubleSide,
  Group,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  Mesh,
  MeshSSSNodeMaterial,
  RepeatWrapping,
  SRGBColorSpace,
  Sphere,
  Vector3,
  type Material,
  type Matrix4,
  type Texture,
} from "three/webgpu";
import * as TSL from "three/tsl";
import type { Assets } from "../core/assets.ts";
import { edged, fate, luck } from "../core/grain.ts";
import { pack } from "../core/pack.ts";
import type { Prop } from "./layout.ts";
import type { FarPine, Probes } from "./level.ts";
import { STATIC } from "./sun.ts";
import { KINDS, modelOf, share } from "./woods.ts";

const {
  Fn,
  floor: steps,
  fract,
  mod,
  attribute,
  cameraViewMatrix,
  cos,
  dFdx,
  dFdy,
  float,
  frontFacing,
  interleavedGradientNoise,
  max,
  mix,
  normalLocal,
  normalWorld,
  positionLocal,
  positionPrevious,
  positionView,
  positionViewDirection,
  positionWorld,
  screenCoordinate,
  sign,
  sin,
  smoothstep,
  step,
  texture,
  uniform,
  uv,
  varying,
  vec2,
  vec3,
  vec4,
} = TSL as any;
type N = any;

/** Bark repeats upwards: v is stored divided by this. */
const BARK_V = 32;
const rnd = (n: number) => {
  const v = Math.sin(n * 127.1 + 11.7) * 43758.5453;
  return v - Math.floor(v);
};

type Model = (BufferGeometry | null)[];
interface Spot {
  x: number;
  y: number;
  z: number;
  yaw: number;
  scale: number;
  tone: number;
  /** Out of reach: no shadow, no reflection, never in full detail. */ far?: boolean;
  /** What the wind of a hundred winters did to it, both in steps from 0 to 7: how far it leans, how wide its crown is (3 as it was modelled). */ lean?: number;
  wide?: number;
}
/** Trunk and leaves of one version in one geometry. The trunk is told apart by its u, two units further on. */
function fuse(parts: { geo: BufferGeometry; bark: boolean; at: Matrix4 }[]): BufferGeometry {
  const n = parts.reduce((t, p) => t + p.geo.attributes.position.count, 0),
    pos = new Float32Array(n * 3),
    nor = new Int8Array(n * 4),
    uvs = new Float32Array(n * 2),
    col = new Uint8Array(n * 4),
    idx = new Uint32Array(parts.reduce((t, p) => t + p.geo.index!.count, 0)),
    v = new Vector3();
  let o = 0,
    k = 0;
  for (const { geo, bark, at } of parts) {
    const { position: P, normal: N, uv: U, color: C } = geo.attributes,
      I = geo.index!.array;
    for (let i = 0; i < P.count; i++) {
      const j = o + i;
      v.fromBufferAttribute(P, i)
        .applyMatrix4(at)
        .toArray(pos, j * 3);
      nor[j * 4] = N.getX(i) * 127;
      nor[j * 4 + 1] = N.getY(i) * 127;
      nor[j * 4 + 2] = N.getZ(i) * 127;
      uvs[j * 2] = U.getX(i) + (bark ? 2 : 0);
      uvs[j * 2 + 1] = U.getY(i);
      col[j * 4] = C.getX(i) * 255 + 0.5;
      col[j * 4 + 1] = C.getY(i) * 255 + 0.5;
      col[j * 4 + 2] = C.getZ(i) * 255 + 0.5;
      col[j * 4 + 3] = (C.itemSize > 3 ? C.getW(i) : 1) * 255 + 0.5;
    }
    for (let i = 0; i < I.length; i++) idx[k + i] = I[i] + o;
    k += I.length;
    o += P.count;
  }
  const g = new BufferGeometry();
  g.setAttribute("position", new BufferAttribute(pos, 3));
  g.setAttribute("normal", new BufferAttribute(nor, 4, true));
  g.setAttribute("uv", new BufferAttribute(uvs, 2));
  g.setAttribute("color", new BufferAttribute(col, 4, true));
  g.setIndex(new BufferAttribute(idx, 1));
  g.computeBoundingSphere();
  return g;
}

/** A tuft is mostly holes and shade. With the sun behind you it is bright; against the sun you see the dark side of the needles and a little light coming through. */
class Needles extends MeshSSSNodeMaterial {
  /** How much of a lamp comes back: needles point everywhere and swallow most of a beam that hits them from the side. */ readonly catches =
    uniform(1) as N;
  /** How much of the sun gets as far as this tuft, 0 to 1. The map of the shadows is made with the cards of the middle version: where a low sun slipped between two of them it drew
   *  their outline on the underside of the next one, a flat patch of sand as large as a fig leaf. Only what sees the sky is lit, and what is behind it less and less. */ reached: N =
    null;
  setupLightingModel() {
    const m = super.setupLightingModel() as N,
      direct = m.direct.bind(m);
    m.direct = (o: N, b: N) =>
      direct(
        {
          ...o,
          lightColor: o.lightColor
            .mul(this.catches)
            .mul(this.reached ?? 1)
            .mul(mix(float(1), float(0.16), smoothstep(-0.35, 0.75, positionViewDirection.dot(o.lightDirection).negate()))),
        },
        b,
      );
    return m;
  }
}

/** All the copies of one model. Each carries where it stands and which way it looks, then its size, how much of it is
 *  drawn (see `keep`), how much wind it feels, its own shade of green. */
class Stand {
  readonly root = new Group();
  private lods: (Mesh | null)[] = [];
  private was = "";
  private x = 1e9;
  private z = 1e9;
  private born = 0;
  constructor(
    readonly model: Model,
    readonly spots: Spot[],
    readonly scale: number,
    private mat: Material,
    readonly light: boolean,
  ) {
    this.lods = model.map((g) => {
      const m = g && this.batch(g, mat);
      if (m) {
        m.userData.unseen = true;
        this.root.add(m);
      }
      return m;
    });
    // what shadows, puddles and paint see is the middle version, standing still: leaves that swim would make the static shadows swim
    const own = spots.flatMap((s, i) => (s.far ? [] : [[i, 1] as [number, number]]));
    if (!own.length) return;
    const shade = this.batch(model[1] ?? model[2]!, mat, own.length);
    shade.layers.set(STATIC);
    shade.castShadow = !!model[1];
    this.root.add(shade);
    this.fill(shade, own, 0);
  }
  private batch(geo: BufferGeometry, mat: Material, n = this.spots.length) {
    const g = new InstancedBufferGeometry();
    for (const k in geo.attributes) g.setAttribute(k, geo.attributes[k]);
    g.setIndex(geo.index);
    for (const k of ["place", "info"]) g.setAttribute(k, new InstancedBufferAttribute(new Float32Array(n * 4), 4));
    g.instanceCount = 0;
    g.boundingSphere = new Sphere();
    g.userData.reach = geo.boundingSphere!.center.length() + geo.boundingSphere!.radius;
    const m = new Mesh(g, mat);
    m.name = "trees";
    m.receiveShadow = true;
    m.visible = false;
    return m;
  }
  private fill(m: Mesh, who: [number, number][], wind = 1) {
    const g = m.geometry as InstancedBufferGeometry,
      place = g.attributes.place as InstancedBufferAttribute,
      info = g.attributes.info as InstancedBufferAttribute,
      pts: Vector3[] = [];
    g.instanceCount = who.length;
    m.visible = who.length > 0;
    if (!who.length) return;
    let big = 0;
    who.forEach(([i, keep], q) => {
      const s = this.spots[i];
      place.setXYZW(q, s.x, s.y, s.z, s.yaw);
      info.setXYZW(q, s.scale, keep, wind, s.tone * 0.98 + (s.lean ?? 0) + 8 * (s.wide ?? 3) + (s.far ? 64 : 0));
      pts.push(new Vector3(s.x, s.y, s.z));
      big = Math.max(big, s.scale);
    });
    place.needsUpdate = info.needsUpdate = true;
    g.boundingSphere!.setFromPoints(pts);
    g.boundingSphere!.radius += g.userData.reach * big + 0.5;
  }
  update(x: number, z: number) {
    // the finest version comes when somebody is already riding, and dissolves into the one that was there
    if (!this.lods[0] && this.model[0]) {
      const m = (this.lods[0] = this.batch(this.model[0], this.mat));
      m.userData.unseen = true;
      this.root.add(m);
      this.born = performance.now();
    }
    const fresh = !this.lods[0] ? 0 : this.born ? Math.min(1, (performance.now() - this.born) / 2600) : 1;
    if (fresh === 1) this.born = 0;
    if (Math.hypot(x - this.x, z - this.z) < 0.2 && !this.born) return;
    this.x = x;
    this.z = z;
    const sets: [number, number][][] = [[], [], []],
      only = !this.model[1];
    this.spots.forEach((s, i) => {
      if (only) sets[2].push([i, 1]);
      else
        share(Math.hypot(s.x - x, s.z - z) / this.scale, this.light, s.far, fresh).forEach((k, l) => {
          if (k !== null) sets[l].push([i, k]);
        });
    });
    const key = sets.map((s) => s.map(([i, k]) => `${i}:${k.toFixed(2)}`).join()).join("|");
    if (key === this.was) return;
    this.was = key;
    sets.forEach((s, l) => {
      const m = this.lods[l];
      if (m) this.fill(m, s);
    });
  }
}

/** Light above the roofs, where no probe reaches: what the open parts of the place see in each of the six directions. */
function openSky(p: Probes | null, night: boolean) {
  const out = Array.from({ length: 6 }, () => new Color(0.5, 0.55, 0.62));
  if (!p) return out;
  const { nx, nz } = p.info,
    layer = nx * nz,
    d = p.map.image.data as unknown as Uint32Array;
  for (let f = 0; f < 6; f++) {
    const all: [number, number][] = [];
    for (let i = 0; i < layer; i++) {
      const v = d[(f + 6) * layer + i],
        e = 2 ** ((v >>> 27) - 24),
        l = ((v & 511) * 0.21 + ((v >>> 9) & 511) * 0.72 + ((v >>> 18) & 511) * 0.07) * e;
      if (l > 1e-5) all.push([l, v]);
    }
    all.sort((a, b) => a[0] - b[0]);
    const from = Math.floor(all.length * 0.6),
      to = Math.max(from + 1, Math.floor(all.length * 0.9)),
      c = out[f].setRGB(0, 0, 0);
    for (const [, v] of all.slice(from, to)) {
      const e = 2 ** ((v >>> 27) - 24) / (to - from);
      c.r += (v & 511) * e;
      c.g += ((v >>> 9) & 511) * e;
      c.b += ((v >>> 18) & 511) * e;
    }
  }
  // after dark the lamps are below: they reach the underside of a crown and little else
  if (night) {
    const under = out[3].clone().lerp(out[0], 0.5),
      blue = Math.min(1, Math.max(0, (out[2].b / Math.max(out[2].r, 1e-4) - 1) / 0.8));
    /* an hour after sunset the sky still lights a crown from above, later only the lamps are left */ out.forEach((c, f) =>
      c.multiplyScalar(f === 3 ? 1 : f === 2 ? 0.16 + 0.74 * blue : 0.42 + 0.48 * blue),
    );
    out[3].copy(under).multiplyScalar(1.15);
    // and the sky over a city is never black
    const glow = new Color(0.55, 0.75, 1.25).multiplyScalar((under.r * 0.21 + under.g * 0.72 + under.b * 0.07) * 0.22);
    out.forEach((c, f) => c.add(glow.clone().multiplyScalar(f === 2 ? 1 : f === 3 ? 0 : 0.6)));
  }
  return out;
}

export interface Trees {
  /** Plants the trees of a plan. The group knows what it has planted: `userData.kinds`. */
  place(
    props: Prop[],
    ground: { height(x: number, z: number): number },
    probes: Probes | null,
    o?: { /** Pines on the horizon. */ beyond?: FarPine[]; /** Lamps are on. */ night?: boolean },
  ): Group;
  /** Chooses the version of every tree for whoever stands here. */
  update(x: number, z: number, grove?: Group): void;
  /** Its place is gone: without this every wood of the day would stay in memory, with the light of its street. */
  leave(grove: Group): void;
  /** 0 still air, 1 a breeze, 3 before the storm. */
  readonly wind: { value: number };
}

const loaded = new WeakMap<Assets, Promise<Trees | null>>();
/** Downloaded once, planted in every place. Null while the models are not there. */
export function loadTrees(
  assets: Assets,
  o: {
    /** Phones never see the finest version. */ light?: boolean;
    /** Frames are rebuilt over time: cut-outs may be grainy, the eye sees them soft. */ soft?: boolean;
  } = {},
) {
  let t = loaded.get(assets);
  if (!t) loaded.set(assets, (t = load(assets, !!o.light, !!o.soft)));
  return t;
}
async function load(assets: Assets, light: boolean, grain: boolean): Promise<Trees | null> {
  const base = `${assets.base}props/`,
    [gltf, leafC, leafN, barkC, barkN] = (await Promise.all([
      assets.model("props/trees.glb"),
      ...["leaf_c", "leaf_n", "bark_c", "bark_n"].map((n) => assets.ktx2.loadAsync(`${base}${n}.ktx2`).catch(() => null)),
    ])) as [any, ...(Texture | null)[]];
  if (!gltf || !leafC || !leafN || !barkC || !barkN) return null;
  for (const t of [leafC, barkC]) t.colorSpace = SRGBColorSpace;
  for (const t of [barkC, barkN]) {
    t.wrapT = RepeatWrapping;
    t.anisotropy = 4;
  }
  for (const t of [leafC, leafN, barkC, barkN]) (t as any).userData = { shared: true };
  const models = new Map<string, Model>(),
    take = (scene: Group, some: (lod: number) => boolean) => {
      scene.updateMatrixWorld(true);
      for (const node of scene.children as Group[]) {
        const [, name, lod] = /^(.*)_lod(\d)$/.exec(node.name) ?? [];
        if (!name || !some(+lod)) continue;
        let l = models.get(name);
        if (!l) models.set(name, (l = [null, null, null]));
        const parts: Parameters<typeof fuse>[0] = [];
        node.traverse((c) => {
          const m = c as Mesh;
          if (m.isMesh) parts.push({ geo: m.geometry, bark: (m.material as Material).name === "bark", at: m.matrixWorld });
        });
        l[+lod] = fuse(parts);
      }
    };
  take(gltf.scene, (l) => l > 0);
  if (!light)
    pack.later(async () => {
      const n = await assets.near("props/trees");
      if (n) take(n.scene, (l) => l === 0);
    });

  const wind = uniform(1),
    now = uniform(0),
    before = uniform(0);
  now.onFrameUpdate((f: any) => {
    before.value = now.value;
    return f.time;
  });
  const place = attribute("place", "vec4") as N,
    info = attribute("info", "vec4") as N,
    bent = Fn(() => {
      const k = steps(info.w);
      return vec4(fract(info.w), mod(k, 8), mod(steps(k.div(8)), 8).sub(3), step(63.5, k));
    })() as N,
    own = varying(info) as N,
    self = varying(bent) as N,
    floor = varying(place.y) as N,
    tint = varying(attribute("color", "vec4")) as N,
    q0 = uv() as N,
    wood = step(1.5, q0.x) as N,
    p = vec2(q0.x.sub(wood.mul(2)), q0.y) as N;
  // a slow lean of the whole crown, a small shiver of each tuft
  const push = (q: N, t: N) => {
    const g = attribute("color", "vec4") as N,
      a = q.x.mul(0.13).add(q.z.mul(0.11)),
      slow = sin(t.mul(0.83).add(a))
        .mul(0.6)
        .add(sin(t.mul(0.37).add(a.mul(1.7))).mul(0.4))
        .add(0.35),
      fast = sin(t.mul(3.7).add(g.z.mul(6.283)).add(q.x.mul(1.9)));
    return vec3(slow.mul(0.085), fast.mul(0.016), slow.mul(0.05).add(fast.mul(0.02)))
      .mul(g.y)
      .mul(info.z)
      .mul(wind);
  };
  const swing = Fn((_: any, b: any) => {
    const sn = sin(place.w),
      cs = cos(place.w),
      spin = (v: N) => vec3(v.x.mul(cs).add(v.z.mul(sn)), v.y, v.z.mul(cs).sub(v.x.mul(sn))),
      n = spin(normalLocal).toVar(),
      was = positionLocal,
      shape = bent.toVar(),
      up = smoothstep(2, 9, was.y),
      girth = shape.z.mul(0.085).mul(up).add(1),
      /* it leans from the foot and straightens under the crown, as they do */ lean = shape.y
        .mul(0.034)
        .mul(was.y.sub(was.y.mul(was.y).mul(0.022))),
      q = spin(vec3(was.x.mul(girth).add(lean), was.y, was.z.mul(girth)))
        .mul(info.x)
        .add(place.xyz)
        .toVar();
    normalLocal.assign(n);
    if (b.needsPreviousData()) positionPrevious.assign(q.add(push(q, before)));
    return q.add(push(q, now));
  });
  const noise = interleavedGradientNoise(screenCoordinate.xy).add(luck).fract() as N;
  const keep = () => {
    const n = noise,
      k = own.y;
    return k.greaterThanEqual(0).select(n.lessThan(k), n.greaterThanEqual(k.negate()));
  };

  /** Soft light: the probes near the ground, the open sky above the roofs. */
  const soft = (n: N, probes: Probes | null, night: boolean) => {
    const c = openSky(probes, night).map((v) => uniform(v)),
      w = n.mul(n),
      /* no lamp stands under a tree that grows on a hill */ below = mix(float(1), float(0.3), self.w),
      pick = (v: N, a: number) => mix(a === 2 ? c[3].mul(below) : c[a + 1], c[a], step(0, v)),
      open = pick(n.x, 0).mul(w.x).add(pick(n.y, 2).mul(w.y)).add(pick(n.z, 4).mul(w.z));
    if (!probes) return open;
    return mix(probes.node(positionWorld, n, floor), open, smoothstep(2.5, 8, positionWorld.y.sub(floor)).max(self.w)); // under a hill nobody has measured any light: a trunk up there was black to the knee and its limbs were pink
  };
  /** Where u and v run on the surface, seen from the eye. */
  const frame = () => {
    const px = dFdx(positionView),
      py = dFdy(positionView),
      ux = dFdx(p),
      uy = dFdy(p),
      s = sign(ux.x.mul(uy.y).sub(ux.y.mul(uy.x)));
    const dir = (v: N) => v.div(max(v.length(), 1e-7));
    return [dir(px.mul(uy.y).sub(py.mul(ux.y)).mul(s)), dir(px.mul(uy.x).sub(py.mul(ux.x)).mul(s))];
  };
  const still = varying(cameraViewMatrix.transformDirection(normalLocal)) as N;

  const dress = (probes: Probes | null, night: boolean): Material => {
    const m = new Needles() as N;
    m.catches.value = night ? 0.17 : 1;
    const [t, b] = frame(),
      face = still.normalize();
    m.name = "tree";
    m.metalness = 0;
    /* from below one sees, through the near edge of a crown, the tufts of its far side: they turn their lit face to the sun and their back to the eye. Painted with the light of the face they were those patches */ m.reached =
      mix(smoothstep(0.1, 0.62, tint.x).mul(mix(float(0.08), float(1), smoothstep(-0.3, 0.35, face.dot(positionViewDirection)))), 1, wood);
    // the edge of the shade of a wall is lost among the tufts, which stand a metre behind one another: drawn straight across a crown it cut the tree in two, half blue and half green
    {
      const q = positionWorld.mul(1.9).toVar(),
        h = sin(q.x.add(sin(q.y.mul(1.7)).mul(1.9)))
          .add(sin(q.z.mul(1.3).add(q.y.mul(2.3))))
          .mul(0.6)
          .add(tint.z.sub(0.5).mul(2.2));
      m.receivedShadowPositionNode = positionWorld
        .add(vec3(h, h.mul(0.5), h.mul(-0.7)).mul(smoothstep(2.5, 5, positionWorld.y.sub(floor)).mul(0.95)))
        .add(
          /* and inside a crown there is no edge at all: a tuft is a cloud half a metre deep */ grain
            ? vec3(noise, noise.add(0.37).fract(), noise.add(0.71).fract()).sub(0.5).mul(wood.oneMinus()).mul(1.5)
            : vec3(0),
        );
    }
    m.positionNode = swing();
    m.maskNode = keep();
    m.setupEnvironment = () => null;
    m.vertexColors = false;
    m.lightMapNode = soft(normalWorld, probes, night).mul(tint.x.mul(0.62).add(0.38)); // the heart of a crown is dark, never black: light goes round among the leaves
    // old wood is grey, the limbs up in the light are pink
    const q = p.mul(vec2(1, BARK_V)),
      Bc = texture(barkC, q).rgb,
      Bn = texture(barkN, q),
      Bxy = Bn.xy.mul(2).sub(1),
      barkCol = Bc.mul(mix(vec3(0.92, 0.96, 1), vec3(1.04, 0.93, 0.86), tint.z))
        .mul(tint.x.mul(0.35).add(0.65))
        .mul(mix(vec3(1), vec3(0.5, 0.58, 0.64), self.w)) /* on a hill, against the sky, a trunk is as dark as its crown */,
      barkN1 = face.add(t.mul(Bxy.x)).add(b.mul(Bxy.y.negate()));
    // sprays take the shape of the crown and only ruffle it; the flat pictures of whole trees carry their own shape
    const c = grain ? texture(leafC, p).bias(float(-1)) : texture(leafC, p),
      n = texture(leafN, p),
      whole = step(0.5, p.y).mul(wood.oneMinus()).toVar(),
      xy = n.xy.mul(2).sub(1),
      out = frontFacing.select(float(1), float(-1));
    const ruffle = face.add(t.mul(xy.x).add(b.mul(xy.y.negate())).mul(0.55)),
      flat = t
        .mul(xy.x)
        .add(b.mul(xy.y.negate()))
        .add(face.mul(out).mul(max(float(1).sub(xy.dot(xy)), 0.02).sqrt()));
    m.normalNode = mix(mix(ruffle, flat, whole), barkN1, wood).normalize();
    // no two trees are the same green, no two tufts either; what is deep inside is older and darker
    const shade = mix(vec3(0.86, 0.94, 0.92), vec3(1.16, 1.07, 0.92), self.x)
        .mul(mix(vec3(1), vec3(0.68, 0.76, 0.86), self.w))
        .mul(tint.z.sub(0.5).mul(0.34).add(1))
        .mul(tint.x.mul(0.45).add(0.55)),
      col = c.rgb.mul(shade).mul(uniform(night ? new Vector3(0.94, 0.78, 0.84) : new Vector3(1, 1, 1))), // under sodium lamps green is the first colour to go
      // needles are thinner than a pixel: let through as much light as they really do, every tuft with its own grain
      dust = interleavedGradientNoise(screenCoordinate.yx.add(17)).add(tint.z.mul(7.31)).add(fate).fract(),
      a = c.a
        .sub(0.5)
        .mul(grain ? 1.4 : 1)
        .add(0.5)
        .add(
          dust
            .sub(0.5)
            .mul(own.z.min(1))
            .mul(grain ? 0.95 : 0)
            .mul(whole.mul(-0.72).add(1)),
        );
    // far away a tree is four pictures round a pole: only the one that faces the eye is there, two of them for a moment while they change. A picture on its own only hides when it is a line
    const eye = positionView.normalize(),
      tilt = eye.dot(cameraViewMatrix.transformDirection(vec3(0, 1, 0))),
      facing = face.dot(eye).abs(),
      edge = mix(
        float(1),
        mix(
          smoothstep(0.22, 0.5, facing),
          smoothstep(0.866, 0.913, facing.div(max(tilt.mul(tilt).oneMinus(), 0.05).sqrt())),
          step(0.5, tint.w),
        ),
        whole,
      );
    // A picture on its way out goes to pieces like a crown does, in gaps a hand or two metres wide with the sky in them. Pixel by pixel it was a printer's screen hung under every pine
    const g = p.mul(260),
      gaps = sin(g.x.add(sin(g.y.mul(1.31)).mul(1.7)))
        .mul(sin(g.y.mul(1.17).add(sin(g.x.mul(0.83)).mul(1.9))))
        .mul(0.62)
        .add(
          sin(g.x.mul(2.9).add(g.y.mul(1.3)))
            .mul(sin(g.y.mul(3.3).sub(g.x.mul(0.7))))
            .mul(0.38),
        )
        .mul(0.5)
        .add(0.5),
      gone = mix(noise.add(0.618).fract(), gaps.mul(0.86).add(noise.mul(0.14)), whole);
    m.colorNode = vec4(mix(col, barkCol, wood), mix(edged(a).mul(step(gone, edge.mul(1.02))), 1, wood));
    m.alphaTest = 0.5;
    m.alphaToCoverage = !grain;
    m.side = DoubleSide;
    m.shadowSide = DoubleSide;
    m.roughnessNode = mix(float(0.62), Bn.z, wood);
    m.specularIntensityNode = mix(float(0.4), 1, wood);
    m.thicknessColorNode = col
      .mul(mix(vec3(0.72, 0.88, 0.72), vec3(0.62, 0.96, 0.58), step(c.r, c.g)))
      .mul(tint.x.mul(tint.x).mul(0.7).add(0.3))
      .mul(tint.z.mul(0.7).add(0.65))
      .mul(n.z.mul(1.2).add(0.1))
      .mul(wood.oneMinus());
    m.thicknessDistortionNode = float(0.25);
    m.thicknessAmbientNode = float(0.05);
    m.thicknessAttenuationNode = float(1);
    m.thicknessPowerNode = float(3);
    m.thicknessScaleNode = uniform(night ? 0.3 : 0.42); // the sun goes through a tuft, and what comes out is still olive: twice as much, and every pine against the light wore the yellow leaves of a maple; a headlight four metres away only turned it into a green lamp
    return m;
  };

  const all = new Set<Group>(),
    stands = new WeakMap<Group, Stand[]>();
  return {
    wind,
    place(props, ground, probes, { beyond = [], night = false } = {}) {
      const root = new Group(),
        mat = dress(probes, night),
        by = new Map<string, Spot[]>(),
        kinds = new Set<string>();
      root.name = "trees";
      for (const t of props) {
        const kind = KINDS[t.type];
        if (!kind || !kind.models.every((m) => models.has(m))) continue;
        kinds.add(t.type);
        const name = modelOf(t.type, t.seed),
          y = ground.height(t.x, t.z) - 0.03,
          s = (t.scale ?? 1) * (0.93 + 0.14 * rnd(t.seed * 3.1));
        const l = by.get(name) ?? [];
        by.set(name, l);
        l.push({
          x: t.x,
          y,
          z: t.z,
          yaw: t.yaw + (t.type === "pine_far" ? 0 : rnd(t.seed) * Math.PI * 2),
          scale: s,
          tone: rnd(t.seed * 5.7),
        });
      }
      beyond.forEach((t, i) => {
        const own = KINDS[t.kind ?? "pine"].models,
          of = own.every((m) => models.has(m)) ? own : KINDS.pine.models,
          name = of[Math.floor(rnd(i * 1.7) * of.length)],
          l = by.get(name) ?? [];
        by.set(name, l);
        l.push({
          x: t.x,
          y:
            t.y -
            (t.kind === "holm"
              ? 1.6 * t.scale
              : 0.05) /* on a hill nobody prunes them: a holm oak comes out of the scrub without a trunk, and on its stem it was a ball on a stick */,
          z: t.z,
          yaw: t.yaw,
          scale: t.scale,
          tone: rnd(i * 5.7),
          far: true,
          lean: rnd(i * 2.3 + 0.4) < 0.4 ? 2 + Math.floor(rnd(i * 4.1) * 4) : Math.floor(rnd(i * 4.1) * 2),
          wide: Math.floor(rnd(i * 3.7 + 1) * 7),
        });
      });
      const mine: Stand[] = [];
      for (const [name, spots] of by) {
        const kind = Object.values(KINDS).find((k) => k.models.includes(name))!,
          s = new Stand(models.get(name)!, spots, kind.tall / 14, mat, light);
        mine.push(s);
        root.add(s.root);
      }
      root.userData.kinds = kinds;
      stands.set(root, mine);
      all.add(root);
      mine.forEach((s) => s.update(1e6, 1e6));
      return root;
    },
    update(x, z, grove) {
      for (const g of grove ? [grove] : all) stands.get(g)?.forEach((s) => s.update(x, z));
    },
    leave(grove) {
      all.delete(grove);
    },
  };
}
