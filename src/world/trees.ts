// The trees of Rome. One file of models, two sheets of pictures and two materials for all of them: a place pays for its
// trees with a handful of draw calls. Three versions of each, and while one takes over from another they share the pixels.
import { BufferGeometry, Color, DoubleSide, Group, InstancedBufferAttribute, InstancedMesh, Matrix4, MeshSSSNodeMaterial, MeshStandardNodeMaterial, Quaternion, RepeatWrapping, SRGBColorSpace, Vector3, type Material, type Mesh, type Texture } from "three/webgpu";
import * as TSL from "three/tsl";
import type { Assets } from "../core/assets.ts";
import type { Prop } from "./layout.ts";
import type { FarPine, Probes } from "./level.ts";
import { STATIC } from "./sun.ts";
import { KINDS, modelOf, share } from "./woods.ts";

const { Fn, attribute, cameraViewMatrix, dFdx, dFdy, float, frontFacing, interleavedGradientNoise, max, mix, normalLocal, normalWorld, positionLocal, positionPrevious, positionView, positionViewDirection, positionWorld, screenCoordinate, sign, sin, smoothstep, step, texture, uniform, uv, varying, vec2, vec3, vec4 } = TSL as any;
type N = any;

/** Bark repeats upwards: v is stored divided by this. */
const BARK_V = 32;
const rnd = (n: number) => { const v = Math.sin(n * 127.1 + 11.7) * 43758.5453; return v - Math.floor(v); };

interface Part { geo: BufferGeometry; mat: "bark" | "leaf"; at: Matrix4; tris: number }
type Model = (Part[] | null)[];
interface Spot { m: Matrix4; x: number; y: number; z: number; tone: number; /** Out of reach: no shadow, no reflection, never in full detail. */ far?: boolean }
/** What each copy carries: height of its ground, how much of it is drawn (see `keep`), how much wind, its own shade of green. */
const INFO = 4;

/** A tuft is mostly holes and shade. With the sun behind you it is bright; against the sun you see the dark side of the needles and a little light coming through. */
class Needles extends MeshSSSNodeMaterial {
  setupLightingModel() {
    const m = super.setupLightingModel() as N, direct = m.direct.bind(m);
    m.direct = (o: N, b: N) => direct({ ...o, lightColor: o.lightColor.mul(mix(float(1), float(0.3), smoothstep(-0.2, 0.9, positionViewDirection.dot(o.lightDirection).negate()))) }, b); return m;
  }
}

/** All the copies of one model. */
class Stand {
  readonly root = new Group(); private lods: InstancedMesh[][] = []; private was = ""; private x = 1e9; private z = 1e9;
  constructor(readonly model: Model, readonly spots: Spot[], readonly scale: number, mats: Record<string, Material>, readonly light: boolean) {
    this.lods = model.map((p) => (p ? this.batch(p, mats) : [])); for (const m of this.lods.flat()) { m.userData.unseen = true; this.root.add(m); }
    // what shadows, puddles and paint see is the middle version, standing still: leaves that swim would make the static shadows swim
    const middle = model[1] ?? model[2]!, own = spots.flatMap((s, i) => (s.far ? [] : [[i, 1] as [number, number]])); if (!own.length) return;
    const shade = this.batch(middle, mats, own.length); for (const m of shade) { m.layers.set(STATIC); m.castShadow = !!model[1]; this.root.add(m); } this.fill(shade, middle, own, 0);
  }
  private batch(parts: Part[], mats: Record<string, Material>, n = this.spots.length) {
    return parts.map((p) => { const g = new BufferGeometry(); for (const k in p.geo.attributes) g.setAttribute(k, p.geo.attributes[k]); g.setIndex(p.geo.index); g.setAttribute("info", new InstancedBufferAttribute(new Float32Array(n * INFO), INFO)); const m = new InstancedMesh(g, mats[p.mat], n); m.name = `trees_${p.mat}`; m.receiveShadow = true; m.count = 0; m.visible = false; return m; });
  }
  private fill(meshes: InstancedMesh[], parts: Part[], who: [number, number][], wind = 1) {
    const k = new Matrix4(); meshes.forEach((m, j) => {
      m.count = who.length; m.visible = who.length > 0; if (!who.length) return; const info = m.geometry.attributes.info as InstancedBufferAttribute;
      who.forEach(([i, keep], q) => { const s = this.spots[i]; m.setMatrixAt(q, k.multiplyMatrices(s.m, parts[j].at)); info.setXYZW(q, s.y, keep, wind, s.tone); }); info.needsUpdate = m.instanceMatrix.needsUpdate = true; m.computeBoundingSphere(); m.boundingSphere!.radius += 0.5;
    });
  }
  update(x: number, z: number) {
    if (Math.hypot(x - this.x, z - this.z) < 0.2) return; this.x = x; this.z = z;
    const sets: [number, number][][] = [[], [], []], only = !this.model[0];
    this.spots.forEach((s, i) => { if (only) sets[2].push([i, 1]); else share(Math.hypot(s.x - x, s.z - z) / this.scale, this.light, s.far).forEach((k, l) => { if (k !== null) sets[l].push([i, k]); }); });
    const key = sets.map((s) => s.map(([i, k]) => `${i}:${k.toFixed(2)}`).join()).join("|"); if (key === this.was) return; this.was = key; sets.forEach((s, l) => this.model[l] && this.fill(this.lods[l], this.model[l]!, s));
  }
}

/** Light above the roofs, where no probe reaches: what the open parts of the place see in each of the six directions. */
function openSky(p: Probes | null, night: boolean) {
  const out = Array.from({ length: 6 }, () => new Color(0.5, 0.55, 0.62)); if (!p) return out; const { nx, nz } = p.info, layer = nx * nz, d = p.map.image.data as unknown as Uint32Array;
  for (let f = 0; f < 6; f++) {
    const all: [number, number][] = []; for (let i = 0; i < layer; i++) { const v = d[(f + 6) * layer + i], e = 2 ** ((v >>> 27) - 24), l = ((v & 511) * 0.21 + ((v >>> 9) & 511) * 0.72 + ((v >>> 18) & 511) * 0.07) * e; if (l > 1e-5) all.push([l, v]); }
    all.sort((a, b) => a[0] - b[0]); const from = Math.floor(all.length * 0.6), to = Math.max(from + 1, Math.floor(all.length * 0.9)), c = out[f].setRGB(0, 0, 0); for (const [, v] of all.slice(from, to)) { const e = 2 ** ((v >>> 27) - 24) / (to - from); c.r += (v & 511) * e; c.g += ((v >>> 9) & 511) * e; c.b += ((v >>> 18) & 511) * e; }
  }
  // after dark the lamps are below: they reach the underside of a crown and little else
  if (night) { const under = out[3].clone().lerp(out[0], 0.5); out.forEach((c, f) => c.multiplyScalar([0.42, 0.42, 0.16, 1, 0.42, 0.42][f])); out[3].copy(under).multiplyScalar(1.15);
    // and the sky over a city is never black
    const glow = new Color(0.55, 0.75, 1.25).multiplyScalar((under.r * 0.21 + under.g * 0.72 + under.b * 0.07) * 0.22); out.forEach((c, f) => c.add(glow.clone().multiplyScalar(f === 2 ? 1 : f === 3 ? 0 : 0.6))); }
  return out;
}

export interface Trees {
  /** Plants the trees of a plan. The group knows what it has planted: `userData.kinds`. */
  place(props: Prop[], ground: { height(x: number, z: number): number }, probes: Probes | null, o?: { /** Pines on the horizon. */ beyond?: FarPine[]; /** Lamps are on. */ night?: boolean }): Group;
  /** Chooses the version of every tree for whoever stands here. */
  update(x: number, z: number, grove?: Group): void;
  /** 0 still air, 1 a breeze, 3 before the storm. */
  readonly wind: { value: number };
}

const loaded = new WeakMap<Assets, Promise<Trees | null>>();
/** Downloaded once, planted in every place. Null while the models are not there. */
export function loadTrees(assets: Assets, o: { /** Phones never see the finest version. */ light?: boolean; /** Frames are rebuilt over time: cut-outs may be grainy, the eye sees them soft. */ soft?: boolean } = {}) { let t = loaded.get(assets); if (!t) loaded.set(assets, (t = load(assets, !!o.light, !!o.soft))); return t; }
async function load(assets: Assets, light: boolean, grain: boolean): Promise<Trees | null> {
  const base = `${assets.base}props/`, [gltf, leafC, leafN, barkC, barkN] = await Promise.all([assets.model("props/trees.glb"), ...["leaf_c", "leaf_n", "bark_c", "bark_n"].map((n) => assets.ktx2.loadAsync(`${base}${n}.ktx2`).catch(() => null))]) as [any, ...(Texture | null)[]];
  if (!gltf || !leafC || !leafN || !barkC || !barkN) return null;
  for (const t of [leafC, barkC]) t.colorSpace = SRGBColorSpace; for (const t of [barkC, barkN]) { t.wrapT = RepeatWrapping; t.anisotropy = 4; } for (const t of [leafC, leafN, barkC, barkN]) (t as any).userData = { shared: true };
  const models = new Map<string, Model>(); gltf.scene.updateMatrixWorld(true);
  for (const node of gltf.scene.children as Group[]) { const [, name, lod] = /^(.*)_lod(\d)$/.exec(node.name) ?? []; if (!name) continue; let l = models.get(name); if (!l) models.set(name, (l = [null, null, null])); const parts: Part[] = []; node.traverse((c) => { const m = c as Mesh; if (m.isMesh) parts.push({ geo: m.geometry, mat: (m.material as Material).name as "bark", at: m.matrixWorld.clone(), tris: m.geometry.index!.count / 3 }); }); l[+lod] = parts; }

  const wind = uniform(1), now = uniform(0), before = uniform(0); now.onFrameUpdate((f: any) => { before.value = now.value; return f.time; });
  const info = attribute("info", "vec4") as N, own = varying(info) as N, tint = varying(attribute("color", "vec4")) as N, p = uv() as N;
  // a slow lean of the whole crown, a small shiver of each tuft
  const push = (q: N, t: N) => { const g = attribute("color", "vec4") as N, a = q.x.mul(0.13).add(q.z.mul(0.11)), slow = sin(t.mul(0.83).add(a)).mul(0.6).add(sin(t.mul(0.37).add(a.mul(1.7))).mul(0.4)).add(0.35), fast = sin(t.mul(3.7).add(g.z.mul(6.283)).add(q.x.mul(1.9))); return vec3(slow.mul(0.085), fast.mul(0.016), slow.mul(0.05).add(fast.mul(0.02))).mul(g.y).mul(info.z).mul(wind); };
  const swing = Fn((_: any, b: any) => { const q = positionLocal.toVar(); if (b.needsPreviousData()) positionPrevious.addAssign(push(q, before)); return q.add(push(q, now)); });
  const frameNo = uniform(0); frameNo.onFrameUpdate((f: any) => (grain ? f.frameId % 64 : 0)); const noise = interleavedGradientNoise(screenCoordinate.xy.add(frameNo.mul(5.588238))) as N;
  const keep = () => { const n = noise, k = own.y; return k.greaterThanEqual(0).select(n.lessThan(k), n.greaterThanEqual(k.negate())); };

  /** Soft light: the probes near the ground, the open sky above the roofs. */
  const soft = (n: N, probes: Probes | null, night: boolean) => {
    const c = openSky(probes, night).map((v) => uniform(v)), w = n.mul(n), pick = (v: N, a: number) => mix(c[a + 1], c[a], step(0, v)), open = pick(n.x, 0).mul(w.x).add(pick(n.y, 2).mul(w.y)).add(pick(n.z, 4).mul(w.z)); if (!probes) return open;
    return mix(probes.node(positionWorld, n, own.x), open, smoothstep(2.5, 8, positionWorld.y.sub(own.x)));
  };
  /** Where u and v run on the surface, seen from the eye. */
  const frame = () => { const px = dFdx(positionView), py = dFdy(positionView), ux = dFdx(p), uy = dFdy(p), s = sign(ux.x.mul(uy.y).sub(ux.y.mul(uy.x))); const dir = (v: N) => v.div(max(v.length(), 1e-7)); return [dir(px.mul(uy.y).sub(py.mul(ux.y)).mul(s)), dir(px.mul(uy.x).sub(py.mul(ux.x)).mul(s))]; };
  const still = varying(cameraViewMatrix.transformDirection(normalLocal)) as N;

  const materials = (probes: Probes | null, night: boolean) => {
    const bark = new MeshStandardNodeMaterial() as N, leaf = new Needles() as N, made = { bark, leaf };
    for (const m of [bark, leaf]) { m.metalness = 0; m.positionNode = swing(); m.maskNode = keep(); m.setupEnvironment = () => null; m.vertexColors = false; m.lightMapNode = soft(normalWorld, probes, night).mul(tint.x); }
    bark.name = "bark"; leaf.name = "leaf";
    { // old wood is grey, the limbs up in the light are pink
      const q = p.mul(vec2(1, BARK_V)), c = texture(barkC, q).rgb, n = texture(barkN, q), [t, b] = frame(), xy = n.xy.mul(2).sub(1);
      bark.colorNode = vec4(c.mul(mix(vec3(0.94, 0.98, 1.02), vec3(1.16, 0.96, 0.82), tint.z)).mul(tint.x.mul(0.35).add(0.65)), 1); bark.roughnessNode = n.z; bark.normalNode = still.normalize().add(t.mul(xy.x)).add(b.mul(xy.y.negate())).normalize();
    }
    { const c = grain ? texture(leafC, p).bias(float(-1)) : texture(leafC, p), n = texture(leafN, p), whole = step(0.5, p.y).toVar(), [t, b] = frame(), xy = n.xy.mul(2).sub(1), face = still.normalize(), out = frontFacing.select(float(1), float(-1));
      // sprays take the shape of the crown and only ruffle it; the flat pictures of whole trees carry their own shape
      const ruffle = face.add(t.mul(xy.x).add(b.mul(xy.y.negate())).mul(0.55)), flat = t.mul(xy.x).add(b.mul(xy.y.negate())).add(face.mul(out).mul(max(float(1).sub(xy.dot(xy)), 0.02).sqrt()));
      leaf.normalNode = mix(ruffle, flat, whole).normalize();
      // no two trees are the same green, no two tufts either; what is deep inside is older and darker
      const shade = mix(vec3(0.86, 0.94, 0.92), vec3(1.16, 1.07, 0.92), own.w).mul(tint.z.sub(0.5).mul(0.34).add(1)).mul(tint.x.mul(0.45).add(0.55)), col = c.rgb.mul(shade), 
        // needles are thinner than a pixel: let through as much light as they really do, every tuft with its own grain
        dust = interleavedGradientNoise(screenCoordinate.yx.add(frameNo.mul(3.137)).add(17)).add(tint.z.mul(7.31)).fract(), a = c.a.sub(0.5).mul(grain ? 1.4 : 1).add(0.5).add(dust.sub(0.5).mul(own.z.min(1)).mul(grain ? 0.95 : 0));
      // far away a tree is four pictures round a pole: only the one that faces the eye is there, two of them for a moment while they change. A picture on its own only hides when it is a line
      const eye = positionView.normalize(), tilt = eye.dot(cameraViewMatrix.transformDirection(vec3(0, 1, 0))), facing = face.dot(eye).abs();
      const edge = mix(float(1), mix(smoothstep(0.12, 0.4, facing), smoothstep(0.866, 0.913, facing.div(max(tilt.mul(tilt).oneMinus(), 0.05).sqrt())), step(0.5, tint.w)), whole); leaf.colorNode = vec4(col, a.mul(step(noise.add(0.618).fract(), edge))); leaf.alphaTest = 0.5; leaf.side = DoubleSide; leaf.shadowSide = DoubleSide; leaf.roughnessNode = float(0.62); leaf.specularIntensity = 0.4;
      leaf.thicknessColorNode = col.mul(mix(vec3(1, 0.9, 0.9), vec3(1.25, 1.3, 0.62), step(c.r, c.g))).mul(n.z.mul(1.2).add(0.1)); leaf.thicknessDistortionNode = float(0.25); leaf.thicknessAmbientNode = float(0.05); leaf.thicknessAttenuationNode = float(1); leaf.thicknessPowerNode = float(3); leaf.thicknessScaleNode = float(1.8);
    }
    return made as Record<string, Material>;
  };

  const all = new Set<Group>(), stands = new WeakMap<Group, Stand[]>();
  return {
    wind,
    place(props, ground, probes, { beyond = [], night = false } = {}) {
      const root = new Group(), mats = materials(probes, night), by = new Map<string, Spot[]>(), kinds = new Set<string>(), one = new Vector3(), q = new Quaternion(), up = new Vector3(0, 1, 0); root.name = "trees";
      for (const t of props) {
        const kind = KINDS[t.type]; if (!kind || !kind.models.every((m) => models.has(m))) continue; kinds.add(t.type); const name = modelOf(t.type, t.seed), y = ground.height(t.x, t.z) - 0.03, s = (t.scale ?? 1) * (0.93 + 0.14 * rnd(t.seed * 3.1));
        const l = by.get(name) ?? []; by.set(name, l); l.push({ m: new Matrix4().compose(new Vector3(t.x, y, t.z), q.setFromAxisAngle(up, t.yaw + (t.type === "pine_far" ? 0 : rnd(t.seed) * Math.PI * 2)), one.setScalar(s)), x: t.x, y, z: t.z, tone: rnd(t.seed * 5.7) });
      }
      beyond.forEach((t, i) => { const name = KINDS.pine.models[Math.floor(rnd(i * 1.7) * 3)], l = by.get(name) ?? []; by.set(name, l); l.push({ m: new Matrix4().compose(new Vector3(t.x, t.y - 0.05, t.z), q.setFromAxisAngle(up, t.yaw), one.setScalar(t.scale)), x: t.x, y: t.y, z: t.z, tone: rnd(i * 5.7), far: true }); });
      const mine: Stand[] = []; for (const [name, spots] of by) { const kind = Object.values(KINDS).find((k) => k.models.includes(name))!, s = new Stand(models.get(name)!, spots, kind.tall / 14, mats, light); mine.push(s); root.add(s.root); }
      root.userData.kinds = kinds; stands.set(root, mine); all.add(root); mine.forEach((s) => s.update(1e6, 1e6)); return root;
    },
    update(x, z, grove) { for (const g of grove ? [grove] : all) stands.get(g)?.forEach((s) => s.update(x, z)); },
  };
}
