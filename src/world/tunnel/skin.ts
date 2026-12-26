// What a Roman road tunnel looks like from a scooter: glazed tiles that nobody washes, a band of green, soot above,
// polished tracks in the asphalt. Every lamp is mirrored by formula in tiles and road, so nothing has to be rendered twice.
// Walls, road and iron share one shader: the fourth number of `tone` says which one a point belongs to.
import { Color, DoubleSide, MeshStandardNodeMaterial, type Light } from "three/webgpu";
import * as TSL from "three/tsl";
import { HALF, MODULE, RADIUS } from "../bore.ts";
import type { StreetKit } from "../materials.ts";
import { LAMP_POWER, glowMap, row } from "./glow.ts";
import { LAMP_LONG, LAMP_S, LAMP_WIDE, LAMP_Y, LINING, ROUND, SPRING, STEP } from "./shape.ts";

const {
  Fn,
  attribute,
  cameraPosition,
  clamp,
  cos,
  cross,
  dot,
  exp,
  float,
  floor,
  fract,
  fwidth,
  length,
  lights,
  max,
  min,
  mix,
  mod,
  normalLocal,
  normalView,
  normalWorld,
  normalize,
  positionLocal,
  positionPrevious,
  positionWorld,
  pow,
  reflect,
  select,
  sign,
  sin,
  smoothstep,
  sqrt,
  step,
  tanh,
  texture,
  uniform,
  uv,
  varying,
  vec2,
  vec3,
  vec4,
  cameraViewMatrix,
} = TSL as any;
type N = any;
/** Light of a lamp seen directly, and how bright it is drawn: nobody needs the real thing to burn the picture. */
const FACE = LAMP_POWER / (LAMP_LONG * LAMP_WIDE),
  DRAWN = 26;

/** Lit by its own lamps, by the mouth and by the sun when it gets in. Nothing from the sky, and its own air. */
class TunnelMaterial extends MeshStandardNodeMaterial {
  air: ((out: N) => N) | null = null;
  setupEnvironment(): any {
    return null;
  }
  setupFog(_: any, out: any): any {
    return this.air ? this.air(out) : out;
  }
}

/** The air of the street: seen from out there a mouth stands in the same haze as the wall around it, gold against the sun and grey away from it. */
export interface Haze {
  colour: (ray: N) => N;
  thick: (metres: N) => N;
}

export class Skin {
  readonly material: TunnelMaterial;
  /** Colour of the open air seen from the mouth, and 1 when the eye is out there. */
  readonly outside = uniform(new Color(0.4, 0.45, 0.5));
  /** The same for the road, which looks up. */ readonly floor = uniform(new Color(0.4, 0.45, 0.5));
  readonly out = uniform(1);
  readonly veil = uniform(new Color(0.5, 0.55, 0.6));
  readonly thick = uniform(0.0014);
  private glow = texture(glowMap()) as N;
  /** Metres from the start of the ride in this tunnel and its sense, metres from the daylight, heading: one of each per piece. */
  private run: N = varying(attribute("run", "vec4"));
  private lamp: N = varying(attribute("lamp", "vec3"));
  private at: N = attribute("sect", "vec3");
  private st: N = uv();
  private along: N;
  private side: N;
  private depth: N;
  private ahead: N;
  private left: N;
  private view: N;
  private dist: N;

  constructor(
    readonly kit: StreetKit,
    suns: Light[],
    private haze?: Haze,
  ) {
    const { run, at, st } = this,
      yaw = varying(attribute("run", "vec4").w.add(attribute("sect", "vec3").z.mul(uv().x).div(RADIUS)));
    this.along = run.x.add(run.y.mul(st.x));
    this.side = run.y.mul(at.x);
    this.depth = run.z.add(st.x);
    this.ahead = vec3(sin(yaw), 0, cos(yaw));
    this.left = vec3(cos(yaw), 0, sin(yaw).negate());
    const ray = cameraPosition.sub(positionWorld);
    this.dist = length(ray);
    this.view = ray.div(this.dist);
    const m = (this.material = this.make(suns)),
      tone = varying(attribute("tone", "vec4")),
      iron = step(-0.5, tone.w).toVar(),
      low = step(tone.w, -1.5).toVar(),
      W = this.tiles(),
      R = this.asphalt(),
      I = this.metal(tone),
      pick = (w: N, r: N, i: N) => mix(mix(w, r, low), i, iron);
    m.colorNode = vec4(clamp(pick(W.col, R.col, I.col), 0.02, 0.85), 1);
    m.roughnessNode = pick(max(W.rough, 0.35), R.rough.add(0.1), float(0.7));
    m.normalNode = normalize(pick(W.normal, R.normal, normalView));
    m.aoNode = mix(1, kit.contact ?? 1, low);
    m.emissiveNode = mix(
      this.shine(normalize(mix(W.face, R.face, low)).toVar(), mix(W.gloss, R.rough, low).toVar()).mul(mix(W.shows, R.shows.mul(0.62), low)),
      I.light,
      iron,
    );
    // each piece stands where its instance says: no matrix, so the shader does not depend on how many there are
    const pose = attribute("pose", "vec3"),
      turn = attribute("run", "vec4").w,
      sn = sin(turn),
      cs = cos(turn),
      spin = (v: N) => vec3(v.x.mul(cs).add(v.z.mul(sn)), v.y, v.z.mul(cs).sub(v.x.mul(sn)));
    // for the first metre the tiles lie over the stones of the portal, which end flush with them
    const kind = attribute("tone", "vec4").w,
      lip = smoothstep(1.7, 1.2, attribute("run", "vec4").z.add(uv().x))
        .mul(step(-1.5, kind))
        .mul(step(kind, -0.5))
        .mul(step(STEP + 0.06, attribute("sect", "vec3").y))
        .mul(-0.06);
    // the walkways do not begin like the end of a beam: over the first metre and a half they come up from the road
    const low0 = step(-1.5, kind)
        .mul(step(kind, -0.5))
        .mul(step(attribute("sect", "vec3").y, STEP + 0.01)),
      ramp = mix(1, clamp(attribute("run", "vec4").z.add(uv().x).div(1.5), 0, 1), low0),
      climb = vec3(positionLocal.x, positionLocal.y.mul(ramp), positionLocal.z);
    const stand = (behind: number) =>
      Fn((_: any, b: any) => {
        const n = spin(normalLocal).toVar(),
          at = spin(climb)
            .mul(pose.z)
            .add(vec3(pose.x, 0, pose.y))
            .sub(n.mul(lip.add(behind)))
            .toVar();
        normalLocal.assign(n);
        if (b.needsPreviousData()) positionPrevious.assign(at);
        return at;
      })();
    m.positionNode = stand(0);
    // only seen from inside, but the sun must not get in: the shell that stops it stands well behind the tiles
    m.shadowSide = DoubleSide;
    (m as any).castShadowPositionNode = stand(0.6);
  }
  private make(suns: Light[]) {
    const m = new TunnelMaterial();
    m.name = "tunnel";
    m.metalness = 0;
    m.lightsNode = lights(suns);
    m.userData.shared = true;
    m.lightMapNode = this.glow
      .sample(vec2(this.st.x.div(MODULE), this.st.y.div(ROUND)))
      .r.mul(this.lamp)
      .mul(row(this.depth))
      .mul(
        /* by day the road takes ten metres to become a road under lamps: where one stopped and the other began there was a line across it, as between two carpets */ mix(
          1,
          smoothstep(-1, 11, this.depth).mul(0.86).add(0.14),
          step(varying(attribute("tone", "vec4").w), -1.5).mul(smoothstep(0.02, 0.1, dot(this.floor, vec3(0.2126, 0.7152, 0.0722)))),
        ),
      )
      .add(
        mix(
          this.day(this.depth),
          /* the road looks out of the arch for longer than the walls do: eight or ten metres */ this.day(this.depth.mul(0.6)),
          step(varying(attribute("tone", "vec4").w), -1.5),
        )
          .mul(
            mix(
              this.outside,
              this.floor.mul(/* under the arch the road still sees most of its sky */ mix(2.3, 1, smoothstep(0, 9, this.depth))),
              step(varying(attribute("tone", "vec4").w), -1.5),
            ),
          )
          .mul(Math.PI),
      );
    m.air = (o) => {
      // outside air only counts for the stretch before the mouth, inside there is smoke lit by the lamps
      const inside = min(this.dist, this.depth.max(0)),
        away = this.dist.sub(inside).mul(this.out),
        a = exp((this.haze ? mix(away.mul(this.thick), this.haze.thick(away), this.out) : away.mul(this.thick)).negate()),
        s = exp(mix(this.dist, inside, this.out).div(-170));
      return vec4(
        mix(
          this.haze ? mix(this.veil, this.haze.colour(positionWorld.sub(cameraPosition)), this.out) : this.veil,
          mix(this.lamp.mul(0.085), o.rgb, s),
          a,
        ),
        o.a,
      );
    };
    return m;
  }
  /** How much of the open air reaches a point `d` metres inside: a disc seen from the wall of a pipe, and what bounces after it. */
  private day(d: N): N {
    const h = d.max(0).div(7.2),
      q = h.mul(h);
    return q
      .add(0.5)
      .div(sqrt(q.add(1)))
      .sub(h)
      .max(0)
      .mul(1.15)
      .add(exp(d.max(0).div(-9)).mul(0.035))
      .mul(step(d, 500));
  }

  /** What a shiny surface sees: lamps, the lit walls in front of it, and the bright hole at the end. */
  private shine(n: N, rough: N, f0 = 0.04): N {
    const V = this.view,
      R = reflect(V.negate(), n).toVar(),
      a = dot(R, this.ahead).toVar(),
      l = dot(R, this.left).toVar(),
      u = R.y.toVar(),
      nv = max(dot(n, V), 0.02).toVar(),
      x = this.at.x,
      y = this.at.y,
      s = this.st.x,
      bend = this.at.z;
    const slope = rough.mul(rough).mul(0.7).add(0.004).toVar();
    // the lamps: where the mirrored ray crosses their height, and how wide the roughness spreads it there
    const up = max(u, 0.015),
      t = LAMP_Y - 0.01,
      d = float(t).sub(y).max(0.05).div(up).toVar(),
      run = a.mul(d).toVar(),
      X = x.add(l.mul(d)).sub(
        bend
          .mul(run)
          .mul(run)
          .div(2 * RADIUS),
      ),
      S = mod(
        s
          .add(run)
          .sub(LAMP_S)
          .add(MODULE / 2),
        MODULE,
      ).sub(MODULE / 2);
    const e1 = normalize(n.sub(R.mul(dot(n, R))).add(1e-5)).toVar(),
      e2 = cross(R, e1).toVar(),
      g1 = e1.sub(R.mul(e1.y.div(up))).toVar(),
      g2 = e2.sub(R.mul(e2.y.div(up))).toVar(),
      w1 = d.mul(slope).mul(2).toVar(),
      w2 = w1.mul(nv).toVar();
    const wide = (k: N) => length(vec2(dot(g1, k).mul(w1), dot(g2, k).mul(w2))),
      sx = wide(this.left).add(0.02).toVar(),
      ss = wide(this.ahead).add(0.02).toVar();
    const box = (v: N, half: number, w: N) => {
      const k = w.mul(1.1);
      return tanh(clamp(v.add(half).div(k), -8, 8))
        .sub(tanh(clamp(v.sub(half).div(k), -8, 8)))
        .mul(0.5);
    };
    const spot = (k: number) =>
      box(X, LAMP_WIDE / 2, sx.mul(k)).mul(mix(box(S, LAMP_LONG / 2, ss.mul(k)), LAMP_LONG / MODULE, smoothstep(2, 5, ss.mul(k))));
    const lamps = spot(1)
      .mul(0.72)
      .add(spot(3.2).mul(0.28))
      .mul(smoothstep(0.015, 0.06, u))
      .mul(smoothstep(58, 34, run.abs()))
      .mul(FACE)
      .min(DRAWN * 1.5);
    // the rest of the room: the first of floor, vault and wall that the ray meets
    const tw = min(
        sign(l)
          .mul(HALF)
          .sub(x)
          .div(select(l.abs().lessThan(1e-3), float(1e-3), l)),
        sqrt(float(HALF * 2 * RADIUS)).div(max(a.abs(), 0.05)),
      ).max(0),
      tv = select(u.greaterThan(0), float(4.7).sub(y).max(0.1).div(up), y.max(0.02).div(max(u.negate(), 0.015))),
      tt = min(tw, tv).toVar();
    const hy = y.add(u.mul(tt)),
      hs = s.add(a.mul(tt)),
      hx = x.add(l.mul(tt)),
      wall = step(tw, tv),
      floorE = this.glow
        .sample(
          vec2(
            hs.div(MODULE),
            float(LINING + HALF)
              .sub(hx)
              .div(ROUND),
          ),
        )
        .r.mul(0.1),
      wallE = this.glow.sample(vec2(hs.div(MODULE), hy.clamp(0.1, SPRING + 0.6).div(ROUND))).r.mul(0.42),
      vaultE = float(0.09);
    const room = mix(select(u.greaterThan(0), vaultE, floorE), wallE, wall).div(Math.PI),
      out = smoothstep(0, max(slope.mul(tt).mul(2), 0.6), this.depth.add(a.mul(tt)).negate().add(0.3));
    const f = float(f0).add(max(float(1).sub(rough), f0).sub(f0).mul(pow(nv.oneMinus(), 5)));
    return mix(room.add(lamps).mul(this.lamp), this.outside.mul(1.25), out).mul(f);
  }
  private toView(n: N): N {
    return cameraViewMatrix.transformDirection(n);
  }

  private tiles() {
    const { kit, along, side } = this,
      p = this.st.y,
      h = min(p, float(LINING).sub(p)).toVar(),
      q = vec2(along, h.add(side.sign().mul(7.3))).toVar();
    const slow = kit.macro(q.mul(vec2(0.031, 0.09))).toVar(),
      mid = kit.macro(q.mul(vec2(0.17, 0.23))).toVar(),
      run = kit.macro(q.mul(vec2(0.61, 0.043))).toVar();
    // tiles, twenty by ten, laid like bricks
    const row = floor(h.div(0.1)),
      c = vec2(along.div(0.2).add(mod(row, 2).mul(0.5)), h.div(0.1)).toVar(),
      id = floor(c)
        .add(vec2(0, side.sign().mul(61)))
        .toVar(),
      f = fract(c),
      w = fwidth(c).toVar(),
      hash = (k: number) => fract(sin(dot(id, vec2(12.9898 + k, 78.233 + k * 3.1))).mul(43758.5453)),
      r1 = hash(0).toVar(),
      r2 = hash(1.7),
      r3 = hash(4.1);
    const line = (v: N, half: number, w: N) =>
        clamp(float(half).add(w.mul(0.5)).sub(min(v, v.oneMinus())).div(w.max(1e-4)), 0, 1).mul(
          min(float(half * 2).div(w.max(1e-4)), 1).pow(0.72),
        ),
      joint = max(line(f.x, 0.019, w.x), line(f.y, 0.026, w.y)).toVar(),
      clear = smoothstep(1.1, 0.35, w.y).toVar();
    const tiled = step(STEP, h).mul(step(h, 3.0)),
      band = step(2.7, h).mul(step(h, 2.9)),
      newer = step(0.985, r2);
    // where they have come off. A wall loses them in patches, and at the edge of a patch they are broken in two, never picked out one by one like squares on a screen
    const weak = (t: N) => min(kit.macro(t.mul(vec2(0.037, 0.019))).b, kit.macro(t.mul(vec2(0.0031, 0.0067)).add(0.4)).r.add(0.12)),
      core = weak(id).mul(0.34).add(r3.mul(0.085)).toVar(),
      torn = mid.b
        .sub(0.5)
        .mul(0.07)
        .add(
          kit
            .macro(q.mul(vec2(1.9, 2.3)))
            .g.sub(0.5)
            .mul(0.045),
        )
        .toVar(),
      lost = (t: N) => {
        const v = weak(t).mul(0.66).add(core).add(torn).toVar(),
          e = fwidth(v).mul(0.8).max(0.0015);
        return smoothstep(float(0.868).sub(e), float(0.868).add(e), v);
      };
    const gone = lost(c).mul(tiled).mul(band.oneMinus()).toVar(),
      lip = gone
        .mul(lost(c.add(vec2(0.02, 0.13))).oneMinus())
        .mul(clear)
        .toVar();
    const cream = mix(vec3(0.62, 0.585, 0.49), vec3(0.7, 0.68, 0.61), newer),
      glaze = mix(cream, vec3(0.045, 0.13, 0.085), band)
        .mul(r1.sub(0.5).mul(0.11).mul(clear).add(1))
        .mul(slow.r.sub(0.5).mul(0.25).add(1));
    // dirt: splashes from the road, soot that climbs, water that comes through the joints of the vault
    const foot = smoothstep(1.6, 0.15, h.add(mid.r.sub(0.5).mul(0.9)).add(run.r.sub(0.5).mul(0.35))),
      soot = smoothstep(1.6, 3.4, h.add(slow.g.sub(0.5).mul(1.6))),
      ring = along.sub(floor(along.div(3).add(0.5)).mul(3)).abs(),
      leak = smoothstep(0.55, 0.8, kit.macro(vec2(floor(along.div(3).add(0.5)).mul(0.137), side.sign().mul(0.31).add(0.5))).g)
        .mul(smoothstep(0.5, 0, ring.add(run.b.sub(0.5).mul(0.7)).add(h.sub(3).max(0).mul(0.02))))
        .toVar(),
      streak = smoothstep(0.5, 0.78, run.g.mul(0.75).add(mid.g.mul(0.3))).mul(smoothstep(0.3, 2.6, h));
    const film = clamp(foot.mul(0.85).add(soot.mul(0.38)).add(streak.mul(0.4)).add(leak.mul(0.55)).add(0.08), 0, 1).toVar();
    const stone = kit.surface("concrete", vec2(along, h));
    // where a tile has come off there is its bed: grey cement that still remembers the comb and the joints
    const mortar = vec3(0.13, 0.12, 0.1),
      comb = sin(h.mul(520).add(r1.mul(6.3)))
        .mul(0.5)
        .add(0.5)
        .mul(clear)
        .mul(0.16),
      bed = vec3(0.45, 0.42, 0.37)
        .mul(stone.col.div(vec3(0.42)))
        .mul(r2.mul(0.22).add(0.82))
        .mul(joint.mul(0.3).add(comb).oneMinus())
        .mul(lip.mul(-0.62).add(1)),
      tile = mix(mix(glaze, mortar, joint.mul(0.85)), bed, gone).mul(mix(vec3(1), vec3(0.27, 0.235, 0.19), film));
    // the vault: old render under eighty years of exhaust
    const old = kit.surface("plaster_old", vec2(along, h)),
      seam = smoothstep(0.035, 0.0, ring).mul(0.7),
      salt = leak.mul(smoothstep(0.45, 0.75, mid.b)),
      vault = vec3(0.3, 0.275, 0.235)
        .mul(old.col.div(0.42))
        .mul(mix(0.95, 0.36, smoothstep(3.0, 7.2, h.add(slow.r.sub(0.5).mul(3.5)))))
        .mul(mid.r.sub(0.5).mul(0.5).add(1))
        .mul(streak.mul(-0.4).add(1))
        .mul(seam.mul(-0.6).add(1))
        .add(vec3(0.16, 0.15, 0.13).mul(salt));
    const curb = vec3(0.3, 0.285, 0.25)
      .mul(stone.col.div(vec3(0.42)))
      .mul(mix(1, 0.4, mid.r))
      .mul(line(fract(along), 0.006, fwidth(along)).mul(-0.45).add(1));
    const low = step(h, STEP),
      high = step(3.0, h);
    const rough = mix(mix(mix(float(0.16), 0.55, film), 0.85, max(joint, gone)), 1, max(high, low)).toVar();
    // no two tiles lie in the same plane, and that is why the reflections shiver as you pass
    const n = normalWorld as N,
      T = this.ahead,
      B = cross(n, T),
      wave = mid.rg.sub(0.5).mul(0.035),
      tilt = vec2(r1, r2).sub(0.5).mul(0.011).mul(clear).add(wave.mul(0.8)).mul(tiled).toVar(),
      N1 = normalize(n.add(T.mul(tilt.x)).add(B.mul(tilt.y))).toVar();
    return {
      col: mix(mix(tile, vault, high), curb, low),
      rough,
      normal: mix(this.toView(N1), kit.bump(mix(stone.n, old.n, high), vec2(along, h), 1), max(high, low)),
      face: N1,
      gloss: rough.add(clear.oneMinus().mul(0.08)),
      shows: tiled.mul(joint.oneMinus()).mul(gone.oneMinus()).mul(film.mul(-0.55).add(1)),
    };
  }

  private asphalt() {
    const { kit, along, side } = this,
      g = vec2(side, along).toVar(),
      d = kit.surface("asphalt", g),
      slow = kit.macro(g.mul(vec2(0.11, 0.023))).toVar(),
      mid = kit.macro(g.mul(vec2(0.31, 0.13))).toVar();
    const lane = side.abs().sub(1.97).abs().toVar(),
      track = smoothstep(0.42, 0.12, lane.sub(0.74).abs().add(slow.r.sub(0.5).mul(0.2))).toVar(),
      oil = exp(lane.div(0.32).pow(2).negate()).mul(smoothstep(0.3, 0.75, mid.r.mul(0.6).add(slow.g.mul(0.5)))),
      dust = smoothstep(3.3, 3.95, side.abs().add(mid.g.sub(0.5).mul(0.5)));
    const w = fwidth(side).max(0.002),
      stripe = (c: number, half: number) => smoothstep(float(half).add(w), float(half).sub(w), side.abs().sub(c).abs()),
      dash = step(mod(along, 7.5), 3),
      worn = smoothstep(0.32, 0.62, mid.b.mul(0.7).add(d.h.mul(0.5))),
      paint = max(stripe(0, 0.06).mul(dash), stripe(3.66, 0.055))
        .mul(worn)
        .mul(smoothstep(1.5, 8, this.depth.add(mid.r.mul(2))))
        .toVar(); // nobody paints a line right up to a grating
    // a seam where the two lanes were laid, a patch now and then, iron grates by the kerb
    const patch = smoothstep(0.62, 0.64, kit.macro(vec2(floor(along.div(6)).mul(0.173), sign(side).mul(0.21))).b).mul(
        step(0.7, lane.mul(-1).add(1.6)),
      ),
      seam = smoothstep(0.025, 0.0, side.abs().sub(0.13).abs()).mul(0.6),
      grate = step(3.62, side.abs())
        .mul(step(mod(along, 12).sub(1).abs(), 0.32))
        .mul(step(side.abs(), 3.92)),
      slot = grate.mul(step(0.45, fract(along.mul(16))));
    let col: N = d.col
      .mul(slow.r.sub(0.5).mul(0.5).add(1))
      .mul(track.mul(-0.16).add(1))
      .mul(oil.mul(-0.5).add(1))
      .mul(patch.mul(-0.3).add(1))
      .mul(seam.mul(-0.5).add(1));
    col = mix(col, vec3(0.16, 0.14, 0.11), dust.mul(0.55));
    col = mix(col, vec3(0.5, 0.49, 0.45), paint.mul(0.85));
    col = mix(col, vec3(0.03), slot);
    // the road does not change at the arch: the asphalt of the street goes in for a few metres, and ends torn where the one of the tunnel was laid against it
    const same = smoothstep(7.5, 3, this.depth.add(mid.g.sub(0.5).mul(3)).add(slow.g.sub(0.5).mul(2))).toVar();
    col = mix(
      col,
      mix(vec3(0.112, 0.113, 0.114), d.col, 0.5)
        .mul(slow.r.sub(0.5).mul(0.45).add(0.8))
        .mul(track.mul(-0.16).add(1)),
      same,
    );
    // water finds its way in: long damp tongues, almost a mirror where they are deepest
    const own = smoothstep(0.56, 0.86, slow.b.mul(0.8).add(mid.r.mul(0.3)).add(track.mul(0.05)).add(d.h.sub(0.5).mul(-0.25)))
      .mul(dust.mul(-0.5).add(1))
      .toVar();
    // rain stops under the arch, with a torn edge; wheels carry it further, two dark tracks that dry as they go
    const line = smoothstep(1.7, 0.1, this.depth.add(mid.r.sub(0.5).mul(2.4)).add(slow.r.sub(0.5).mul(1.6))),
      tracks = track
        .mul(0.75)
        .add(0.12)
        .mul(smoothstep(26, 1, this.depth.add(slow.g.sub(0.5).mul(16)))),
      brought = max(line, tracks)
        .mul(smoothstep(0.05, 0.4, kit.wet))
        .mul(d.h.sub(0.5).mul(-0.3).add(1))
        .clamp(0, 1)
        .toVar();
    // where the street ends and the tunnel begins the water of the hill is caught by an iron grating as wide as the road, set in a strip of concrete that lorries have chipped
    const into = this.depth.toVar(),
      px = fwidth(into).max(0.001).toVar(),
      here = step(0, into).mul(step(into, 1)).toVar(),
      bar = (v: N, every: number, half: number) => {
        const f = fract(v.div(every)).sub(0.5).abs().mul(every),
          e = fwidth(v).max(0.001);
        return mix(
          smoothstep(float(half).sub(e), float(half).add(e), f),
          float(1 - (half * 2) / every),
          smoothstep(every * 0.35, every * 0.9, e),
        );
      };
    const lid = smoothstep(px, px.negate(), into.sub(0.2).abs().sub(0.2)).mul(here).toVar(),
      rim = smoothstep(px, px.negate(), into.sub(0.2).abs().sub(0.2).abs().sub(0.022)).mul(here),
      mesh = bar(into.sub(0.2), 0.052, 0.008)
        .mul(bar(side, 0.034, 0.005))
        .mul(lid)
        .mul(rim.oneMinus())
        .toVar(),
      bed = smoothstep(0.02, -0.02, into.sub(0.6).add(mid.b.sub(0.5).mul(0.22)).add(d.h.sub(0.5).mul(0.05)))
        .mul(here)
        .mul(lid.oneMinus())
        .toVar();
    // nobody has cleaned it since the summer: silt and leaves have closed it in places, so that from afar it is a tired line and not one drawn with a ruler
    const silt = smoothstep(
      0.42,
      0.6,
      kit
        .macro(vec2(side.mul(0.16), 0.37))
        .r.mul(0.6)
        .add(kit.macro(vec2(side.mul(0.71), into.mul(0.9))).g.mul(0.4)),
    ).toVar();
    const iron = lid.mul(silt.mul(-0.88).add(1)),
      mud = max(
        bed,
        silt
          .mul(smoothstep(0.42, 0.36, into))
          .mul(here)
          .mul(0.8),
      );
    col = mix(col, vec3(0.2, 0.19, 0.17).mul(d.col.div(0.13).clamp(0.6, 1.3)).mul(mid.r.mul(0.5).add(0.7)), mud);
    col = mix(col, mix(vec3(0.075, 0.066, 0.058).mul(mid.g.mul(0.8).add(0.6)), vec3(0.02), mesh), iron);
    const damp = max(own, brought.mul(0.8)).toVar();
    col = col.mul(own.mul(-0.45).add(1)).mul(brought.mul(-0.56).add(1));
    const rough = clamp(
      d.rough.mul(0.62).sub(track.mul(0.13)).sub(oil.mul(0.1)).add(dust.mul(0.25)).add(mid.r.sub(0.5).mul(0.16)).add(paint.mul(0.08)),
      0.3,
      0.95,
    )
      .mul(damp.mul(-0.72).add(1))
      .toVar();
    const near = smoothstep(26, 5, this.dist),
      bump = kit.bump(d.n, vec2(g.x, g.y.negate()), 0.75);
    const wave = d.n.mul(near).mul(damp.mul(-0.13).add(0.16)).add(mid.rg.sub(0.5).mul(0.02)),
      N1 = normalize(vec3(0, 1, 0).add(this.left.mul(wave.x)).add(this.ahead.mul(wave.y)));
    return {
      col,
      rough: mix(rough, float(0.42), lid),
      normal: bump,
      face: N1,
      shows: slot
        .oneMinus()
        .mul(mesh.oneMinus())
        .mul(dust.mul(-0.6).add(1))
        .mul(kit.contact ?? 1),
    };
  }
  private metal(tone: N) {
    // the glass is brighter in the middle, where the tube is
    const dirt = this.kit.macro(vec2(this.along.mul(0.4), this.st.y));
    return {
      col: tone.rgb.mul(dirt.r.mul(0.6).add(0.5)),
      light: this.lamp
        .mul(tone.w.max(0))
        .mul(mix(1, 0.55, smoothstep(0.0, LAMP_WIDE / 2, this.at.x.abs())))
        .mul(DRAWN),
    };
  }
}
