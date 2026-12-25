// Summer rain around the eye. A drop is a lens: it shows the lamp behind it far more than the wall, so in the dark you see
// only the ones that have a light at their back. Whoever rides sees them lean towards him. Where they land they burst in
// three or four beads, on the stones and on the shoulders of who has no roof. All of it lives on the GPU: the processor only
// says how hard it falls, how fast the eye goes and where the lamps are.
import { Color, DoubleSide, InstancedMesh, Matrix4, MeshBasicNodeMaterial, PlaneGeometry, Vector3, Vector4 } from "three/webgpu";
import * as TSL from "three/tsl";
import type { Stage } from "../core/stage.ts";

const { cameraPosition, exp, float, fract, hash, instanceIndex, max, mix, positionGeometry, positionView, select, smoothstep, time, uniform, varying, vec2, vec3 } = TSL as any;
type N = any;
/** Three drops of every sixteen burst on the ground, the others are in the air; one in so many bursts on the rider. */
const HIM = 88;
/** How long the shutter stays open, in seconds. */
const SHUTTER = 1 / 78;

export class Rain {
  readonly power = uniform(0); /** Light of the air, the ground under the rider, the nearest lamp with its strength, its colour, and the headlight: where it is and where it looks. */
  readonly air = uniform(new Color(0.5, 0.56, 0.64)) as N; readonly floor = uniform(0); readonly lamp = uniform(new Vector4(0, 5, 0, 0)) as N; readonly warm = uniform(new Color(1, 0.63, 0.31)) as N; readonly head = uniform(new Vector3()) as N; readonly ahead = uniform(new Vector4(0, 0, 1, 0)) as N; /** Where a roof begins: it rains only on the side where xyz · p < w. */ readonly roof = uniform(new Vector4(0, 0, 0, 1)) as N;
  /** Middle of the helmet, and between the shoulders, with the heading of who wears them. */
  readonly crown = uniform(new Vector3(0, -99, 0)) as N; readonly back = uniform(new Vector4(0, -99, 0, 0)) as N;
  /** Speed of the eye, metres per second. */
  private flow = uniform(new Vector3()) as N; private was = new Vector3(); private v = new Vector3(); readonly mesh: InstancedMesh;
  /** `wall`: view z of what is behind, when the drops are drawn on a sheet of their own. */
  constructor(private stage: Stage, count = 14000, box = 24, height = 9) {
    const wall = stage.wall, m = new MeshBasicNodeMaterial({ transparent: true, depthWrite: false, depthTest: !wall, side: DoubleSide }), i: N = instanceIndex, h1 = hash(i), h2 = hash(i.add(7919)), h3 = hash(i.add(104729)), h4 = hash(i.add(15485863)), p = positionGeometry as N, eye = cameraPosition as N, onHim = i.mod(HIM).equal(3), lands = i.mod(16).lessThan(3).or(onHim);
    // falling: the box moves with the eye and wraps around it, so there are always the same drops everywhere
    const speed = h3.mul(2.6).add(7.2), wrap = (h: N, c: N, size: N) => fract(h.sub(c.div(size)).add(0.5)).sub(0.5).mul(size), x = wrap(h1.mul(97.3).fract(), eye.x, box), z = wrap(h3.mul(61.7).fract(), eye.z, box), y = fract(h2.sub(time.mul(speed).div(height))).mul(height), far = vec2(x, z).length().toVar(), at = vec3(eye.x.add(x), this.floor.add(y), eye.z.add(z)).toVar(), look = at.sub(eye).normalize().toVar();
    // what the shutter sees is the way it makes against the eye: straight down for who stands, a fan that opens for who rides
    const way = vec3(0.7, speed.negate(), 0.3).sub(this.flow).mul(SHUTTER).toVar(), side = way.cross(look).normalize(), close = smoothstep(3.4, 0.9, far).toVar(), wide = max(far.mul(0.00115), 0.0017).mul(h4.mul(0.7).add(0.7)).mul(close.mul(3).add(1)), drop = at.add(side.mul(p.x.mul(2).mul(wide))).add(way.mul(p.y));
    // bursting: a splash lives a tenth of a second, then it is somewhere else
    const life = time.mul(3.4).add(h2.mul(31)), n = life.floor(), age = fract(life).mul(2.6).toVar(), a1 = hash(i.add(n.mul(37))).toVar(), a2 = hash(i.add(n.mul(71)).add(911)).toVar(), gx = wrap(a1, eye.x, 15), gz = wrap(a2, eye.z, 15), ground = vec3(eye.x.add(gx), this.floor.add(0.008), eye.z.add(gz));
    const turn = a1.mul(Math.PI * 2), up = a2.mul(1.15), ball = this.crown.add(vec3(turn.cos().mul(up.sin()), up.cos(), turn.sin().mul(up.sin())).mul(0.152)), arm = a1.sub(0.5).mul(0.46), sleeve = this.back.xyz.add(vec3(this.back.w.cos().mul(arm), arm.abs().mul(-0.16), this.back.w.sin().negate().mul(arm))).add(vec3(0, a2.mul(0.02), 0)), him = select(h4.lessThan(0.45), ball, sleeve);
    const foot = select(onHim, him, ground).toVar(), to = foot.sub(eye).toVar(), away = to.length().toVar(), size = max(a1.mul(a1).mul(0.085).add(0.022), away.mul(0.005)).mul(select(onHim, 0.6, 1)).toVar(), flat = vec3(to.z, 0, to.x.negate()).normalize(), burst = foot.add(flat.mul(p.x.mul(size))).add(vec3(0, 1, 0).mul(p.y.add(0.5).mul(size.mul(0.75))));
    const where = select(lands, burst, drop).toVar(); m.positionNode = where;
    // the lamp behind it, the headlight through it, and a little of the grey air
    const see = where.sub(eye).normalize(), L = this.lamp, d = L.xyz.sub(where), r2 = d.dot(d).add(0.5), toward = see.dot(d.normalize()).max(0).pow(6).mul(5).add(0.25), glow = this.warm.mul(L.w.div(r2).mul(toward).mul(0.5)).toVar(), b = where.sub(this.head), len = b.length().max(0.2), cone = b.div(len).dot(this.ahead.xyz), beam = vec3(1, 0.88, 0.7).mul(smoothstep(0.8, 0.98, cone).mul(this.ahead.w).mul(exp(len.mul(-0.16))).div(len.mul(0.35).add(0.6))).toVar(), shine = glow.add(beam).dot(vec3(0.3, 0.6, 0.1)).clamp(0, 1).toVar();
    const on = h4.mul(0.999).lessThan(this.power).and(where.dot(this.roof.xyz).lessThan(this.roof.w)), fade = select(lands, smoothstep(select(onHim, 9, 7.2), 2.4, away).mul(smoothstep(1, 0.7, age)).mul(smoothstep(0.35, 0.75, this.power)).mul(shine.mul(0.5).add(a2.mul(0.09).add(0.05))), smoothstep(0.55, 1.4, far).mul(smoothstep(box / 2, box / 2 - 5, far)).mul(shine.mul(0.42).add(0.13)).mul(close.mul(-0.72).add(1)));
    const colour = varying(this.air.mul(select(lands, 0.95, 0.8)).add(glow).add(beam)) as N, alpha = varying(select(on, fade, 0)) as N, kind = varying(select(lands, 1, 0)) as N, t = varying(age) as N, dice = varying(vec3(a1, a2, fract(a1.mul(17.3).add(a2.mul(9.1))))) as N, q = varying(vec2(p.x, p.y)) as N;
    // a streak has no edges and no ends
    const across = q.x.mul(2), along = q.y.mul(2), streak = exp(across.mul(across).mul(-3.2)).mul(float(1).sub(along.mul(along))).max(0);
    // beads thrown up and out, each on its own arc, and the low crown they leave behind
    const crown = exp(vec2(q.x.div(t.mul(0.62).add(0.12)), q.y.add(0.43).mul(6)).length().sub(0.6).pow(2).mul(-34)).mul(t.oneMinus()), // no two alike: how many beads, which way they go, how high. One in three is only a ring that opens, one in three a single jet that falls back on itself
      mood = fract(dice.x.mul(7.1).add(dice.y.mul(3.7))), some = (k: number) => smoothstep(0.35, 0.5, fract(dice.z.mul(11.3 + k * 5.9).add(dice.x.mul(k * 3.1 + 1)))), aim = (k: number) => fract(dice.y.mul(17.9 + k * 7.7).add(k * 0.31)).sub(0.5).mul(2.3), high = (k: number) => fract(dice.x.mul(23.3 + k * 9.1).add(dice.z)),
      flung = (k: number) => { const a = aim(k), h = high(k), c = vec2(a.mul(0.44).mul(t.pow(0.85)), t.mul(t.oneMinus()).mul(h.mul(2.6).add(0.3)).sub(0.42)), up = float(1).sub(t.mul(2)).mul(h.mul(2.6).add(0.3)), way = vec2(a.mul(0.4), up).normalize(), e = q.sub(c), l = e.dot(way), s = e.x.mul(way.y).sub(e.y.mul(way.x)); return exp(l.mul(l).mul(-150).sub(s.mul(s).mul(h.mul(500).add(420)))).mul(some(k)); },
      jet = exp(q.x.mul(q.x).mul(-900)).mul(smoothstep(-0.46, -0.4, q.y)).mul(smoothstep(t.mul(t.oneMinus()).mul(2.1).sub(0.38), t.mul(t.oneMinus()).mul(2.1).sub(0.46), q.y)), burst_ = flung(0).add(flung(1)).add(flung(2)).add(flung(3)).add(flung(4)).mul(0.62), spray = burst_.mul(smoothstep(0.2, 0.36, mood)).add(jet.mul(smoothstep(0.74, 0.8, mood)).mul(0.7)).add(crown.mul(mix(0.62, 0.22, smoothstep(0.2, 0.4, mood)))).mul(smoothstep(0, 0.16, t)).min(1);
    m.colorNode = colour; m.opacityNode = alpha.mul(mix(streak, spray, kind)).mul(wall ? smoothstep(-0.03, 0.03, positionView.z.sub(wall)) : 1); m.name = "rain"; m.toneMapped = false;
    this.mesh = new InstancedMesh(new PlaneGeometry(1, 1), m, count); const I = new Matrix4(); for (let j = 0; j < count; j++) this.mesh.setMatrixAt(j, I); this.mesh.frustumCulled = false; this.mesh.visible = false; this.mesh.renderOrder = 5;
  }
  join() { (this.stage.wall ? this.stage.over : this.stage.scene).add(this.mesh); }
  /** Before the first cloud, so that the first drop does not stop the ride. */
  ready() { return this.stage.prepare(this.mesh).catch(() => {}); }
  set(v: number) { this.power.value = v; this.mesh.visible = v > 0.004; }
  /** Call it when the eye has moved. A jump is not a speed. */
  follow(eye: Vector3, dt: number) { this.v.copy(eye).sub(this.was).divideScalar(Math.max(dt, 1e-3)); this.was.copy(eye); if (this.v.length() > 25) return; (this.flow.value as Vector3).lerp(this.v, 1 - Math.exp(-dt * 14)); }
}
