// Summer rain around the eye. A drop is a lens: it shows the lamp behind it far more than the wall, so in the dark you see
// only the ones that have a light at their back. Whoever rides sees them lean towards him. Where they land they burst in
// three or four beads, on the stones and on the shoulders of who has no roof. All of it lives on the GPU: the processor only
// says how hard it falls, how fast the eye goes and where the lamps are.
import { Color, DoubleSide, InstancedMesh, Matrix4, MeshBasicNodeMaterial, PlaneGeometry, Vector3, Vector4 } from "three/webgpu";
import * as TSL from "three/tsl";
import type { Stage } from "../core/stage.ts";

const {
  cameraPosition,
  cameraProjectionMatrix,
  exp,
  float,
  fract,
  hash,
  instanceIndex,
  max,
  mix,
  positionGeometry,
  positionView,
  screenSize,
  select,
  smoothstep,
  time,
  uniform,
  varying,
  vec2,
  vec3,
} = TSL as any;
type N = any;
/** Three drops of every sixteen burst on the ground, seven are the veil at the end of the street, the others fall around the eye; one in so many bursts on the rider. */
const HIM = 88;
/** How long the shutter stays open, in seconds. */
const SHUTTER = 1 / 46;
/** How many lamps the drops look at, the nearest ones. */
export const LAMPS = 4;
/** Metres before a roof where the rain thins out: against a lit vault not one drop is left. */
const EAVES = 4.5;

export class Rain {
  readonly power =
    uniform(
      0,
    ); /** Light of the air, the ground under the rider, the nearest lamp with its strength, its colour, and the headlight: where it is and where it looks. */
  readonly air = uniform(new Color(0.5, 0.56, 0.64)) as N;
  readonly floor = uniform(0);
  readonly lamps = Array.from({ length: LAMPS }, () => uniform(new Vector4(0, 5, 0, 0)) as N);
  readonly lamp = this.lamps[0];
  readonly warm = uniform(new Color(1, 0.63, 0.31)) as N;
  readonly head = uniform(new Vector3()) as N;
  readonly ahead = uniform(new Vector4(0, 0, 1, 0)) as N;
  /** Where a roof begins: it rains only on the side where xyz · p < w. */ readonly roof = uniform(new Vector4(0, 0, 0, 99)) as N;
  /** Middle of the helmet, and between the shoulders, with the heading of who wears them. */
  readonly crown = uniform(new Vector3(0, -99, 0)) as N;
  readonly back = uniform(new Vector4(0, -99, 0, 0)) as N;
  /** Speed of the eye, metres per second. */
  private flow = uniform(new Vector3()) as N;
  private was = new Vector3();
  private v = new Vector3();
  readonly mesh: InstancedMesh;
  /** `wall`: view z of what is behind, when the drops are drawn on a sheet of their own. */
  constructor(
    private stage: Stage,
    count = 14000,
    box = 24,
    height = 9,
  ) {
    const wall = stage.wall,
      m = new MeshBasicNodeMaterial({ transparent: true, depthWrite: false, depthTest: !wall, side: DoubleSide }),
      i: N = instanceIndex,
      h1 = hash(i),
      h2 = hash(i.add(7919)),
      h3 = hash(i.add(104729)),
      h4 = hash(i.add(15485863)),
      p = positionGeometry as N,
      eye = cameraPosition as N,
      onHim = i.mod(HIM).equal(3),
      lands = i.mod(16).lessThan(3).or(onHim);
    // falling: the box moves with the eye and wraps around it, so there are always the same drops everywhere. The veil has a larger box of its own, and nothing in it is near
    const veil = i.mod(16).greaterThan(8).and(onHim.not()),
      wide_ = select(veil, 62, box),
      tall = select(veil, 15, height),
      speed = h3.mul(2.6).add(7.2),
      wrap = (h: N, c: N, size: N) =>
        fract(h.sub(c.div(size)).add(0.5))
          .sub(0.5)
          .mul(size),
      x = wrap(h1.mul(97.3).fract(), eye.x, wide_),
      z = wrap(h3.mul(61.7).fract(), eye.z, wide_),
      y = fract(h2.sub(time.mul(speed).div(tall))).mul(tall),
      far = vec2(x, z).length().toVar(),
      at = vec3(eye.x.add(x), this.floor.add(y), eye.z.add(z)).toVar(),
      look = at.sub(eye).normalize().toVar();
    // what the shutter sees is the way it makes against the eye: straight down for who stands, a fan that opens for who rides. A drop is three millimetres wide: past
    // a couple of metres that is less than a pixel, and what it loses in width it keeps as a fainter line, not as a thicker one
    const way = vec3(0.7, speed.negate(), 0.3).sub(this.flow).mul(SHUTTER).toVar(),
      side = way.cross(look).normalize(),
      pixel = far.mul(2).div(cameraProjectionMatrix.element(1).y.mul(screenSize.y)).toVar(),
      true_ = h4.mul(0.0008).add(0.0012).toVar(),
      wide = max(true_, pixel.mul(0.85)).toVar(),
      thin = true_.div(wide).sqrt().toVar(),
      drop = at.add(side.mul(p.x.mul(2).mul(wide))).add(way.mul(p.y).mul(select(veil, 1.7, h1.mul(0.7).add(0.75))));
    // bursting: a splash lives a tenth of a second, then it is somewhere else
    const life = time.mul(3.4).add(h2.mul(31)),
      n = life.floor(),
      age = fract(life).mul(2.6).toVar(),
      a1 = hash(i.add(n.mul(37))).toVar(),
      a2 = hash(i.add(n.mul(71)).add(911)).toVar(),
      gx = wrap(a1, eye.x, 15),
      gz = wrap(a2, eye.z, 15),
      ground = vec3(eye.x.add(gx), this.floor.add(0.008), eye.z.add(gz));
    const turn = a1.mul(Math.PI * 2),
      up = a2.mul(1.15),
      ball = this.crown.add(vec3(turn.cos().mul(up.sin()), up.cos(), turn.sin().mul(up.sin())).mul(0.152)),
      arm = a1.sub(0.5).mul(0.46),
      sleeve = this.back.xyz
        .add(vec3(this.back.w.cos().mul(arm), arm.abs().mul(-0.16), this.back.w.sin().negate().mul(arm)))
        .add(vec3(0, a2.mul(0.02), 0)),
      him = select(h4.lessThan(0.45), ball, sleeve);
    const foot = select(onHim, him, ground).toVar(),
      to = foot.sub(eye).toVar(),
      away = to.length().toVar(),
      size = max(a1.mul(a1).mul(0.085).add(0.022), away.mul(0.005))
        .mul(select(onHim, 0.6, 1))
        .toVar(),
      flat = vec3(to.z, 0, to.x.negate()).normalize(),
      burst = foot.add(flat.mul(p.x.mul(size))).add(vec3(0, 1, 0).mul(p.y.add(0.5).mul(size.mul(0.75))));
    const where = select(lands, burst, drop).toVar();
    m.positionNode = where;
    // the lamp behind it, the headlight through it, and a little of the grey air
    const see = where.sub(eye).normalize().toVar();
    let lit: N = float(0);
    for (const L of this.lamps) {
      const d = L.xyz.sub(where),
        r2 = d.dot(d).add(0.6);
      lit = lit.add(L.w.div(r2).mul(see.dot(d.normalize()).max(0).pow(8).mul(1.5).add(0.36)));
    }
    const glow = this.warm.mul(lit.min(2.4)).toVar(),
      b = where.sub(this.head),
      len = b.length().max(0.2),
      cone = b.div(len).dot(this.ahead.xyz),
      beam = vec3(1, 0.88, 0.7)
        .mul(
          smoothstep(0.8, 0.98, cone)
            .mul(this.ahead.w)
            .mul(exp(len.mul(-0.16)))
            .div(len.mul(0.35).add(0.6)),
        )
        .toVar(),
      shine = glow
        .add(beam)
        .dot(vec3(0.3, 0.6, 0.1))
        .clamp(0, 1)
        .toVar();
    const dry = float(this.roof.w).sub(where.dot(this.roof.xyz)),
      on = h4.mul(0.999).lessThan(this.power).and(dry.greaterThan(0)),
      open = smoothstep(0, EAVES, dry),
      burst_a = smoothstep(select(onHim, 9, 7.2), 2.4, away)
        .mul(smoothstep(1, 0.7, age))
        .mul(smoothstep(0.02, 0.4, this.power))
        .mul(shine.mul(0.32).add(a2.mul(0.05).add(0.025))),
      near_a = smoothstep(1.3, 3.4, far)
        .mul(smoothstep(box / 2, box / 2 - 4, far))
        .mul(h2.mul(0.1).add(0.075).add(shine.mul(0.46)))
        .mul(thin),
      veil_a = smoothstep(9, 15, far)
        .mul(smoothstep(31, 24, far))
        .mul(h2.mul(0.05).add(0.06).add(shine.mul(0.3)));
    const fade = select(lands, burst_a, select(veil, veil_a, near_a)).mul(open);
    const colour = varying(
        this.air
          .mul(select(lands, 0.95, 0.8))
          .add(glow)
          .add(beam),
      ) as N,
      alpha = varying(select(on, fade, 0)) as N,
      kind = varying(select(lands, 1, 0)) as N,
      t = varying(age) as N,
      dice = varying(vec3(a1, a2, fract(a1.mul(17.3).add(a2.mul(9.1))))) as N,
      q = varying(vec2(p.x, p.y)) as N;
    // a streak has no edges and no ends. In front of the sky it is full of sky
    const across = q.x.mul(2),
      along = q.y.mul(2),
      body = float(1).sub(along.mul(along)).max(0),
      sky = wall ? smoothstep(-180, -300, wall).mul(1.3).add(1).toVar() : float(1),
      streak = exp(across.mul(across).mul(-3.2)).mul(body.mul(body)).mul(sky);
    // beads thrown up and out, each on its own arc, and the low crown they leave behind
    const crown = exp(
        vec2(q.x.div(t.mul(0.62).add(0.12)), q.y.add(0.43).mul(6))
          .length()
          .sub(0.6)
          .pow(2)
          .mul(-34),
      ).mul(t.oneMinus()), // no two alike: how many beads, which way they go, how high. One in three is only a ring that opens, one in three a single jet that falls back on itself
      mood = fract(dice.x.mul(7.1).add(dice.y.mul(3.7))),
      some = (k: number) => smoothstep(0.35, 0.5, fract(dice.z.mul(11.3 + k * 5.9).add(dice.x.mul(k * 3.1 + 1)))),
      aim = (k: number) =>
        fract(dice.y.mul(17.9 + k * 7.7).add(k * 0.31))
          .sub(0.5)
          .mul(2.3),
      high = (k: number) => fract(dice.x.mul(23.3 + k * 9.1).add(dice.z)),
      flung = (k: number) => {
        const a = aim(k),
          h = high(k),
          c = vec2(a.mul(0.44).mul(t.pow(0.85)), t.mul(t.oneMinus()).mul(h.mul(2.6).add(0.3)).sub(0.42)),
          up = float(1).sub(t.mul(2)).mul(h.mul(2.6).add(0.3)),
          way = vec2(a.mul(0.4), up).normalize(),
          e = q.sub(c),
          l = e.dot(way),
          s = e.x.mul(way.y).sub(e.y.mul(way.x));
        return exp(
          l
            .mul(l)
            .mul(-150)
            .sub(s.mul(s).mul(h.mul(500).add(420))),
        ).mul(some(k));
      },
      jet = exp(q.x.mul(q.x).mul(-900))
        .mul(smoothstep(-0.46, -0.4, q.y))
        .mul(smoothstep(t.mul(t.oneMinus()).mul(2.1).sub(0.38), t.mul(t.oneMinus()).mul(2.1).sub(0.46), q.y)),
      burst_ = flung(0).add(flung(1)).add(flung(2)).add(flung(3)).add(flung(4)).mul(0.38),
      spray = burst_
        .mul(smoothstep(0.2, 0.36, mood))
        .add(jet.mul(smoothstep(0.74, 0.8, mood)).mul(0.7))
        .add(crown.mul(mix(0.62, 0.22, smoothstep(0.2, 0.4, mood))))
        .mul(smoothstep(0, 0.16, t))
        .min(1);
    m.colorNode = colour.mul(mix(sky.mul(0.25).add(0.75), 1, kind));
    m.opacityNode = alpha.mul(mix(streak, spray, kind)).mul(wall ? smoothstep(-0.03, 0.03, positionView.z.sub(wall)) : 1);
    m.name = "rain";
    m.toneMapped = false;
    this.mesh = new InstancedMesh(new PlaneGeometry(1, 1), m, count);
    const I = new Matrix4();
    for (let j = 0; j < count; j++) this.mesh.setMatrixAt(j, I);
    this.mesh.frustumCulled = false;
    this.mesh.visible = false;
    this.mesh.renderOrder = 5;
  }
  join() {
    (this.stage.wall ? this.stage.over : this.stage.scene).add(this.mesh);
  }
  /** Before the first cloud, so that the first drop does not stop the ride. */
  ready() {
    return this.stage.prepare(this.mesh).catch(() => {});
  }
  set(v: number) {
    this.power.value = v;
    this.mesh.visible = v > 0.004;
  }
  /** The way the eye goes, metres per second. */
  get pan(): Vector3 {
    return this.flow.value as Vector3;
  }
  /** Call it when the eye has moved. A jump is not a speed. */
  follow(eye: Vector3, dt: number) {
    this.v.copy(eye).sub(this.was).divideScalar(Math.max(dt, 1e-3));
    this.was.copy(eye);
    if (this.v.length() > 25) return;
    (this.flow.value as Vector3).lerp(this.v, 1 - Math.exp(-dt * 14));
  }
}
