import { AdditiveBlending, type Texture } from "three";
import { MeshPhysicalNodeMaterial, MeshStandardNodeMaterial } from "three/webgpu";
import { Fn, cameraPosition, dot, float, length, mix, modelWorldMatrix, normalize, positionWorld, pow, smoothstep, specularColor, specularColorBlended, specularF90, texture, uniform, uv, vec2, vec3, vec4 } from "three/tsl";

/** The iris reaches this fraction of the polar map (see tools/blender/lulu/iris.py). */
const IRIS = 0.531;

/** Iris with a live pupil. `pupil` 0 is the slit of full sun, 1 the round black well of the night. */
export function eyeMaterial(map: Texture) {
  const pupil = uniform(0.35), glow = uniform(0);
  // matt on purpose: every reflection belongs to the cornea, or the pupil turns grey
  const m = new MeshStandardNodeMaterial({ roughness: 1, metalness: 0 });
  m.setupSpecular = () => { specularColor.assign(vec3(0)); specularColorBlended.assign(vec3(0)); specularF90.assign(0); };
  m.name = "eye";
  const p = uv().sub(0.5).mul(2).div(IRIS).toVar() as any; // 1 at the edge of the iris
  // a cat's pupil closes sideways and keeps most of its height
  const half = vec2(mix(0.055, 0.8, pupil), mix(0.7, 0.84, pupil));
  // two arcs meeting in points when it is a slit, a circle when it is open
  const q = p.abs().div(half);
  const shape = mix(q.x.add(q.y.mul(q.y)), length(q), smoothstep(0.35, 0.8, pupil));
  const hole = smoothstep(0.92, 1.06, shape);
  // the cornea is a lens: it gathers light on the iris, so an eye is always brighter than the fur around it
  const map3 = (texture(map, uv()) as any).rgb;
  // the upper lid and its fur keep the top of the iris in the shade
  const rim = smoothstep(1.0, 0.82, length(p)).mul(0.6).add(0.4).mul(smoothstep(0.95, 0.1, p.y).mul(0.55).add(0.45));
  m.colorNode = Fn(() => {
    const inIris = smoothstep(1.02, 0.98, length(p));
    return vec4((mix as any)(map3, (pow as any)(map3, vec3(1.3)).mul(2).min(0.8).mul(hole.mul(0.985).add(0.015)).mul(rim), inIris), 1);
  })() as any;
  // the mirror behind a cat's retina answers a light that comes from the camera
  const facing = dot(normalize(cameraPosition.sub(positionWorld)), normalize(modelWorldMatrix.mul(vec4(0, 0, 1, 0)).xyz)).max(0).pow(6);
  m.emissiveNode = vec3(0.32, 0.75, 0.38).mul(float(1).sub(hole)).mul(glow).mul(facing) as any;
  return { material: m, pupil, glow };
}

/** Only the reflections of the cornea: added on top of the iris, so it never greys it. */
export function corneaMaterial() {
  const m = new MeshPhysicalNodeMaterial({ color: 0x000000, roughness: 0.03, metalness: 0, ior: 1.376, transparent: true, depthWrite: false });
  m.blending = AdditiveBlending;
  m.name = "cornea";
  return m;
}
