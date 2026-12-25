// Summer rain around the eye: big drops, far apart, that you see only where a light is behind them, and small crowns where
// they burst on the stones. All of it lives on the GPU: the processor only says how hard it falls and where the lamps are.
import { Color, DoubleSide, InstancedMesh, Matrix4, MeshBasicNodeMaterial, PlaneGeometry, Vector3, Vector4, type Object3D } from "three/webgpu";
import * as TSL from "three/tsl";

const { cameraPosition, exp, float, fract, hash, instanceIndex, mix, mrt, positionGeometry, select, smoothstep, time, uniform, varying, vec2, vec3 } = TSL as any;
type N = any;
/** One in so many falls on the ground in front of the eye instead of through the air. */
const CROWNS = 5;

export class Rain {
  readonly power = uniform(0); /** Light of the air, the ground under the rider, the nearest lamp with its strength, its colour, and the headlight: where it is and where it looks. */
  readonly air = uniform(new Color(0.5, 0.56, 0.64)) as N; readonly floor = uniform(0); readonly lamp = uniform(new Vector4(0, 5, 0, 0)) as N; readonly warm = uniform(new Color(1, 0.63, 0.31)) as N; readonly head = uniform(new Vector3()) as N; readonly ahead = uniform(new Vector4(0, 0, 1, 0)) as N; /** Where a roof begins: it rains only on the side where xyz · p < w. */ readonly roof = uniform(new Vector4(0, 0, 0, 1)) as N; readonly mesh: InstancedMesh;
  /** `rebuilt`: frames are put together over time, and whatever has no past there would be averaged away. */
  constructor(rebuilt = false, count = 9000, box = 22, height = 9) {
    const m = new MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: DoubleSide }), i: N = instanceIndex, h1 = hash(i), h2 = hash(i.add(7919)), h3 = hash(i.add(104729)), h4 = hash(i.add(15485863)), p = positionGeometry as N, eye = cameraPosition as N, crown = i.mod(CROWNS).equal(0);
    // falling: the box moves with the eye and wraps around it, so there are always the same drops everywhere
    const speed = h3.mul(2.6).add(7.6), wrap = (h: N, c: N, size: N) => fract(h.sub(c.div(size)).add(0.5)).sub(0.5).mul(size), x = wrap(h1.mul(97.3).fract(), eye.x, box), z = wrap(h3.mul(61.7).fract(), eye.z, box), y = fract(h2.sub(time.mul(speed).div(height))).mul(height), away = vec3(x, 0, z).normalize(), side = vec3(away.z, 0, away.x.negate()), far = vec2(x, z).length();
    const wide = far.mul(0.00062).max(0.0021).mul(h4.mul(0.8).add(0.7)), long = h4.mul(0.2).add(0.17), drop = vec3(eye.x.add(x), this.floor.add(y), eye.z.add(z)).add(side.mul(p.x.mul(2).mul(wide))).add(vec3(0.07, 1, 0.03).mul(p.y.mul(long)));
    // bursting: each crown lives a seventh of a second, then it is somewhere else
    const life = time.mul(3.1).add(h2.mul(31)), age = fract(life).mul(2.2), n = life.floor(), cx = wrap(hash(i.add(n.mul(37))), eye.x, 13), cz = wrap(hash(i.add(n.mul(71)).add(911)), eye.z, 13), to = vec3(cx, 0, cz).normalize(), tall = age.mul(age.oneMinus()).mul(4).max(0).mul(h4.mul(0.03).add(0.014)), burst = vec3(eye.x.add(cx), this.floor.add(0.012), eye.z.add(cz)).add(vec3(to.z, 0, to.x.negate()).mul(p.x.mul(age.mul(0.07).add(0.025)))).add(vec3(0, 1, 0).mul(p.y.add(0.5).mul(tall)));
    const where = select(crown, burst, drop); m.positionNode = where;
    // a drop has no colour: it is a lens, and shows the lamp behind it far more than the wall
    const see = where.sub(eye).normalize(), L = this.lamp, d = L.xyz.sub(where), r2 = d.dot(d).add(0.5), toward = see.dot(d.normalize()).max(0).pow(5).mul(4).add(0.3), glow = this.warm.mul(L.w.div(r2).mul(toward).mul(0.45)), b = where.sub(this.head), len = b.length().max(0.2), cone = b.div(len).dot(this.ahead.xyz), beam = vec3(1, 0.88, 0.7).mul(smoothstep(0.8, 0.98, cone).mul(this.ahead.w).mul(exp(len.mul(-0.16))).div(len.mul(0.35).add(0.6)));
    const on = h4.mul(0.999).lessThan(this.power).and(where.dot(this.roof.xyz).lessThan(this.roof.w)), near = smoothstep(float(0.7), float(2), far), fade = select(crown, smoothstep(6.5, 3, vec2(cx, cz).length()).mul(smoothstep(1.02, 0.6, age)).mul(smoothstep(0.45, 0.8, this.power)), near.mul(smoothstep(box / 2, box / 2 - 4, far)));
    const colour = varying(this.air.mul(select(crown, 0.9, 1)).add(glow).add(beam)) as N, alpha = varying(select(on, fade, 0)) as N, ring = varying(select(crown, 1, 0)) as N, q = p as N, v = varying(vec2(q.x, q.y)) as N;
    const streak = float(0.5).sub(v.y.abs()).mul(2).pow(0.7).mul(float(1).sub(v.x.abs().mul(2)).pow(0.6)).mul(0.5), fan = v.x.div(v.y.mul(0.5).add(0.75)).mul(9), spray = fan.fract().sub(0.5).abs().mul(-2).add(1).pow(2).mul(smoothstep(0.5, -0.1, v.y.add(fan.floor().mul(2.4).sin().mul(0.22)))).mul(smoothstep(0.5, 0.3, v.x.abs())).mul(0.42);
    m.colorNode = colour; m.opacityNode = alpha.mul(mix(streak, spray, ring)); m.name = "rain"; if (rebuilt) m.mrtNode = mrt({ velocity: vec2(4, 4) }); // it comes from outside the picture, says every drop: look at me now or never
    this.mesh = new InstancedMesh(new PlaneGeometry(1, 1), m, count); const I = new Matrix4(); for (let k = 0; k < count; k++) this.mesh.setMatrixAt(k, I); this.mesh.frustumCulled = false; this.mesh.visible = false; this.mesh.renderOrder = 5;
  }
  join(p: Object3D) { p.add(this.mesh); }
  set(v: number) { this.power.value = v; this.mesh.visible = v > 0.004; }
}
