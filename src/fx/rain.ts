// Rain as streaks around the eye. All of it lives on the GPU: the processor only says how hard it falls.
import { InstancedMesh, Matrix4, MeshBasicNodeMaterial, PlaneGeometry, type Object3D } from "three/webgpu";
import { attribute, cameraPosition, float, fract, hash, instanceIndex, positionGeometry, time, uniform, vec3, varying, smoothstep } from "three/tsl";

export class Rain {
  readonly power = uniform(0); readonly mesh: InstancedMesh;
  constructor(count = 5000, box = 16, height = 9) {
    const m = new MeshBasicNodeMaterial({ transparent: true, depthWrite: false }), i: any = instanceIndex, h1 = hash(i), h2 = hash(i.add(7919)), h3 = hash(i.add(104729)), speed = h3.mul(3).add(8.5);
    const y = fract(h2.sub(time.mul(speed).div(height))).mul(height), x = fract(h1.mul(97.3).add(cameraPosition.x.div(-box)).add(time.mul(0.03))).sub(0.5).mul(box), z = fract(h3.mul(61.7).add(cameraPosition.z.div(-box))).sub(0.5).mul(box);
    const away = vec3(x, 0, z).normalize(), side = vec3(away.z, 0, away.x.negate()), p = positionGeometry;
    m.positionNode = vec3(cameraPosition.x.add(x), y.sub(0.4), cameraPosition.z.add(z)).add(side.mul(p.x.mul(0.0065))).add(vec3(0.05, 1, 0.02).mul(p.y.mul(0.34)));
    const on = h1.lessThan(this.power), fade = varying(smoothstep(float(0.8), float(2.4), vec3(x, y.sub(cameraPosition.y), z).length()));
    m.colorNode = vec3(0.72, 0.78, 0.86); m.opacityNode = float(on.select(0.16, 0)).mul(fade).mul(float(0.5).sub(p.y.abs()).mul(2));
    this.mesh = new InstancedMesh(new PlaneGeometry(1, 1), m, count); const I = new Matrix4(); for (let k = 0; k < count; k++) this.mesh.setMatrixAt(k, I); this.mesh.frustumCulled = false; this.mesh.visible = false; this.mesh.renderOrder = 5; void attribute;
  }
  join(p: Object3D) { p.add(this.mesh); }
  set(v: number) { this.power.value = v; this.mesh.visible = v > 0.004; }
}
