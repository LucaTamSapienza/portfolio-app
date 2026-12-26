// The hour of each place: sun, sky, air and how open the eye is. Until a place has its baked light, this lights the grey boxes too.
import {
  Color,
  DirectionalLight,
  Group,
  HemisphereLight,
  Matrix4,
  PointLight,
  Vector2,
  Vector3,
  type Scene,
  type Texture,
} from "three/webgpu";
import {
  Fn,
  If,
  asin,
  atan,
  cameraPosition,
  exp,
  float,
  fog,
  mix,
  mx_fractal_noise_float,
  normalize,
  positionWorld,
  positionWorldDirection,
  pow,
  smoothstep,
  texture,
  time,
  uniform,
  vec2,
  vec3,
} from "three/tsl";
import { pixel } from "../core/family.ts";
import { clamp, damp, lerp } from "../core/math.ts";
import type { Stage } from "../core/stage.ts";
import { Beam } from "./beam.ts";
import { DISC } from "./penumbra.ts";
import { letIn } from "./slats.ts";
import { SunShadow } from "./sun.ts";
import type { Layout } from "./layout.ts";
import { stars, type Level } from "./level.ts";
import type { PlaceName } from "./place.ts";

export type Film = [contrast: number, colour: number, paper?: number];
export interface Hour {
  sun: number[];
  power: number;
  zenith: number[];
  horizon: number[];
  glow: number[];
  ground: number[];
  ambient: number;
  /** Metres after which a third of the view is air. */
  air: number;
  exposure: number;
  bloom: number;
  /** The same when lamps are what one looks at: in a tunnel, under a storm. A white wall at noon is brighter than any of them, and the film must not take it for one. */ lamplit?: number;
  /** How bright the middle of a picture is, once exposed. Nights stay nights. */
  key: number;
  /** As far as a wall in the sun may go before the eye closes a little, however dark the rest of the picture is. */
  most?: number;
  /** How orange its lamps are, 0 to 1: under them whoever wears navy asks for his colour back. */
  amber?: number;
  /** How damp the ground is before anybody asks for rain. */
  damp?: number;
  /** The photographed sky, turned down: a photographer leaves the shutter open longer than an eye would. */
  dome?: number;
  /** And its colour, where the eye meets it. The picture was taken with a camera that had its own idea of white. */
  dye?: [number, number, number];
  /** Its colour in all that mirrors it: paint, puddles, haze. They look up at the whole of it, and at the lamps too, so what comes back is darker and has lost most of the blue. */
  wet?: [number, number, number];
  /** Contrast and colour of the film, 1 and 1 for a flat one, and how white its paper is: at 1 nothing in a street ever gets there. */
  film?: Film;
  /** How much more of a lit tunnel one sees on the road in front of it than the lamps alone would leave there: in the shade of a hill, at sunset, that is where the eye goes. */
  tongue?: number;
  /** What this film calls white: with a sun this low, the film of midday paints everything orange. Gold stays where the sun is, shadows go blue. */
  white?: [number, number, number];
  /** How much of the grey glass is in front of the lens, 1 as usual: at noon the sky is allowed to be bright. */
  glass?: number;
  /** The shoulder the eye looks over, -1 right (as usual) or 1 left: the other one hides less of what this place is about. */
  side?: number;
  /** Cold enough to see what you breathe, 0 to 1. */
  cold?: number;
  /** How much of the haze that hangs in the photograph of the sky hangs in the street. */
  veil?: number;
  /** Metres of air that are still clean: a street is in haze at its end, not under the nose of who looks at it. */
  near?: number;
  /** How tightly the gold of the haze keeps around the sun: the higher, the less of it on everything else. */
  tight?: number;
  /** A city lower than the road drowns in its own haze: how much thicker the air is down there. */
  basin?: number;
  /** What the dust does to the colour of the haze in front of the sun. */
  dust?: [number, number, number];
  /** The disc of the sun in the picture of the sky, which was taken with it hidden or cut. */
  disc?: [number, number, number];
  /** The air that burns around it: colour, and how wide in radians. The photograph of the sky was taken with the sun cut out, and its glare with it. */
  aura?: [number, number, number, number];
  /** How much of the photographed sky is left far from the sun, and how far that is in radians. */
  dusk?: [number, number];
  /** How much of the glare of a low sun the road throws back at who rides towards it. */
  skim?: number;
  /** Haze makes the sun wider: metres of soft edge for every metre between who casts a shadow and who receives it. */
  mist?: number;
  /** How much light pours between the things that stand in front of the sun. */
  shafts?: number;
  /** And its colour. */
  pour?: [number, number, number];
  /** The colour of the sun on things. The one measured on the photograph of the sky is that of its haze: whoever takes a picture balances half of it away. */
  light?: [number, number, number];
  /** The same for the light of the sky, which is what shadows are made of: a deep blue on paper, a cool grey in every picture of a street. */
  shade?: [number, number, number];
  /** The dust on its cobbles. The light that was baked has no colour: what warm walls throw on the stones of a narrow street, or takes the orange out of a lamp, goes here. */
  stone?: [number, number, number];
}
export const HOURS: Record<PlaceName, Hour> = {
  borgata: {
    sun: [1, 0.66, 0.4],
    power: 7.5,
    zenith: [0.2, 0.33, 0.58],
    horizon: [0.86, 0.66, 0.5],
    glow: [2.4, 1.35, 0.65],
    ground: [0.2, 0.17, 0.14],
    ambient: 1.5,
    air: 230,
    exposure: 0.8,
    bloom: 0.055,
    key: 0.13,
    film: [1.6, 1.05, 1.3],
    white: [0.92, 1, 1.15],
    cold: 0.66,
    veil: 0.44,
    near: 45,
    tight: 16,
    disc: [30, 14, 3.2],
    aura: [40, 22, 8, 0.014],
    dusk: [0.6, 0.5],
    skim: 0.45,
    mist: 0.03,
    shafts: 0.17,
    pour: [1.75, 0.9, 0.44],
    light: [1, 0.58, 0.3],
    shade: [0.43, 0.39, 0.31],
  },
  sanlorenzo: {
    sun: [1, 0.9, 0.76],
    power: 8.5,
    zenith: [0.17, 0.33, 0.68],
    horizon: [0.66, 0.74, 0.84],
    glow: [1.2, 1, 0.75],
    ground: [0.24, 0.21, 0.18],
    ambient: 1.7,
    air: 700,
    exposure: 0.62,
    bloom: 0.018,
    lamplit: 0.058,
    key: 0.13,
    most: 0.95,
    film: [1.47, 1.06, 1.21],
    white: [0.93, 1, 1.11],
    glass: 0.15,
    veil: 0.05,
    light: [1, 0.86, 0.68],
    shade: [3.45, 3.15, 2.5],
    stone: [1.1, 1, 0.92],
    wet: [1.04, 0.95, 0.76],
  },
  martes: {
    sun: [1, 0.46, 0.2],
    power: 5.2,
    zenith: [0.2, 0.24, 0.45],
    horizon: [1, 0.5, 0.3],
    glow: [3, 1.1, 0.35],
    ground: [0.17, 0.13, 0.13],
    ambient: 1.3,
    air: 320,
    exposure: 0.95,
    bloom: 0.03,
    key: 0.146,
    film: [1.58, 0.92, 1.33],
    white: [0.94, 1.03, 1.08],
    side: 1,
    veil: 0.14,
    near: 30,
    tight: 14,
    basin: 0.9,
    dust: [0.86, 0.98, 0.6],
    disc: [24, 14, 6],
    aura: [16, 10.5, 5.5, 0.02],
    dusk: [0.43, 0.17],
    skim: 0.8,
    mist: 0.022,
    shafts: 0.08,
    pour: [1.7, 0.95, 0.5],
    light: [1, 0.54, 0.27],
    shade: [0.52, 0.66, 0.5],
    tongue: 5,
  },
  minerva: {
    sun: [0.4, 0.55, 1],
    power: 0,
    zenith: [0.025, 0.06, 0.17],
    horizon: [0.13, 0.2, 0.36],
    glow: [0.42, 0.26, 0.24],
    ground: [0.03, 0.035, 0.05],
    ambient: 1.4,
    air: 420,
    exposure: 2.4,
    bloom: 0.045,
    key: 0.127,
    damp: 0.7,
    film: [1.5, 1.16, 1.3],
    white: [1.02, 1, 0.95],
    dye: [0.8, 1.5, 2.7],
    wet: [0.36, 0.48, 0.52],
    cold: 0.75,
    veil: 0.55,
  },
  colosseo: {
    sun: [0.5, 0.6, 1],
    power: 0,
    zenith: [0.006, 0.009, 0.02],
    horizon: [0.05, 0.036, 0.032],
    glow: [0.07, 0.045, 0.03],
    ground: [0.05, 0.033, 0.02],
    ambient: 1.6,
    air: 520,
    exposure: 5.2,
    bloom: 0.058,
    key: 0.031,
    amber: 1,
    damp: 0.72,
    cold: 0.6,
    dome: 0.37,
    dye: [1.2, 1.02, 0.9],
    wet: [1, 1, 1],
    stone: [0.86, 1, 1.22],
    veil: 0.55,
    film: [1.22, 0.97, 1.27],
  },
};
export const TUNNEL_EXPOSURE = 2.1,
  TUNNEL_KEY = 0.14;
/** The air under a storm, far away. */
const MURK = [0.15, 0.165, 0.185] as const;
/** A lid of cloud: two layers that slide over each other, dark in the belly, torn and paler towards the roofs. */
const lid = (d: any): any => {
  const up = d.y.max(0.02),
    q = d.xz.div(up.add(0.2)),
    t = (time as any).mul(0.014),
    a = (mx_fractal_noise_float as any)(vec3(q.x.mul(0.5).add(t), q.y.mul(0.8), t), 4),
    b = (mx_fractal_noise_float as any)(vec3(q.x.mul(1.5).add(a).add(t.mul(2.4)), q.y.mul(2.1), 3.1), 3),
    k = a.mul(0.62).add(b.mul(0.38)).add(0.5).clamp(0, 1);
  return mix(
    mix(vec3(0.026, 0.031, 0.041), vec3(0.125, 0.14, 0.166), pow(k, float(1.7) as any)),
    vec3(0.235, 0.25, 0.265),
    exp(up.mul(-6.5)).mul(0.8),
  );
};

/** Where the lid has already arrived: it slides over the street from in front, torn, and paler where the sun still finds its edge. x: how much cloud, y: the lit edge. */
const arriving = (d: any, front: any, ahead: any): any => {
  const q = d.xz.div(d.y.max(0.02).add(0.2)),
    t = (time as any).mul(0.02),
    n = (mx_fractal_noise_float as any)(vec3(q.x.mul(0.9).add(t), q.y.mul(0.9).sub(t), 7.7), 4),
    k = smoothstep(
      float(-0.5),
      float(0.5),
      q
        .dot(ahead)
        .add(n.mul(1.7))
        .sub(mix(float(6.6), float(-6.6), front) as any) as any,
    ) as any;
  return vec2(k, k.mul(k.oneMinus()).mul(4));
};

export class Air {
  readonly sun = new DirectionalLight(0xffffff, 1);
  readonly fill = new HemisphereLight(0xffffff, 0x888888, 1);
  readonly shadow: SunShadow;
  /** The lamps of a tunnel, for whoever moves under them. They are not in the scene: walls and road have their light already. */
  readonly lamps = [0, 1, 2].map(() => new PointLight(0xffa04d, 0, 24, 2));
  /** The headlight of whatever is being ridden. */
  readonly beam = new Beam();
  /** How much more light than the hour asks for the eye lets in: a storm at noon is dark, but the road has to be seen. */
  lift = 1;
  readonly toSun = new Vector3(0, 1, 0);
  /** Where the eye finds it. */
  private readonly seen = new Vector3(0, 1, 0);
  readonly u = {
    zenith: uniform(new Color()),
    horizon: uniform(new Color()),
    glow: uniform(new Color()),
    ground: uniform(new Color()),
    dir: uniform(new Vector3(0, 1, 0)),
    air: uniform(300),
    basin: uniform(0),
    inside: uniform(0),
    cloud: uniform(0),
    front: uniform(0),
    ahead: uniform(new Vector2(0, 1)),
    flash: uniform(0),
    photo: uniform(0),
    haze: uniform(new Color(0.5, 0.59, 0.74)),
    gold: uniform(new Color(2.08, 1.52, 0.92)),
    thick: uniform(0.0014),
    stars: uniform(0),
    dome: uniform(new Color(1, 1, 1)),
    disc: uniform(new Color(0, 0, 0)),
    aura: uniform(new Color(0, 0, 0)),
    wide: uniform(0.03),
    dusk: uniform(new Vector2(1, 1)),
    near: uniform(1),
    tight: uniform(6),
  };
  /** The photographed sky of the place, when it has one. */
  private photo = texture(pixel(0, 0, 0)) as any; // smooth from the start: three writes the shader for the filter it finds
  /** The tint of the sky in what shines. */
  readonly gloss = new Color(1, 1, 1);
  private clear = new Color(1, 1, 1);
  /** Around whoever draws what paint and puddles see: they get their own sky. */
  shine(on: boolean) {
    const d = this.u.dome.value;
    if (on) {
      this.clear.copy(d);
      d.copy(this.gloss);
    } else d.copy(this.clear);
  }
  /** 0 clear, 1 a lid of cloud over everything. */
  cloud = 0;
  /** How much of the sky the cloud has already covered. It comes from in front, with a torn edge, and the street goes dark only when it reaches the sun. Null: as much as `cloud`. */
  front: number | null = null;
  /** How much quicker than usual the eye opens: somebody who sees a storm coming does not need a second to get used to it. */
  haste = 1;
  /** A bolt somewhere behind the roofs, 0 to 1. */
  flash = 0;
  /** A room has its own film and its own light meter. Null outside. */
  mood: { film?: Film; key?: number } | null = null;
  private film = [1, 1, 1];
  /** A room with a sun of its own, as its place in the world, how strong that sun is and its colour. Null: the street has its own back. */
  let(room: { at: Matrix4; power: number; colour: readonly [number, number, number] } | null) {
    this.guest = room;
    const t = letIn(room?.at ?? null, this.ahead);
    this.shadow.room(room ? t : null);
    this.sun.position.copy(room ? t : this.toSun);
    this.sun.updateMatrixWorld(true);
  }
  private guest: { power: number; colour: readonly [number, number, number] } | null = null;
  private readonly ahead = new Vector3();
  hour: Hour = HOURS.borgata;
  private open = 1;
  private fine = false;
  private place: Level | null = null;
  private exposure = 1;
  private power = 1;
  private rig = new Group();
  constructor(readonly stage: Stage) {
    const t = stage.tier,
      s = this.sun;
    s.castShadow = true;
    s.shadow.radius = 2;
    this.shadow = new SunShadow(s, {
      far: t.shadow,
      near: t.shadow,
      moving: t.dynShadow,
      nearSpan: 110,
      movingSpan: 9,
      soft: t.name !== "low",
    });
    (s.shadow as any).shadowNode = this.shadow;
    this.rig.add(s, s.target, this.fill, this.beam, this.beam.target);
    this.rig.traverse((o) => o.layers.enableAll());
    this.shadow.attach(this.rig);
    const u: any = this.u,
      dir = positionWorldDirection;
    const sky = (d: any) => {
      const up = d.y.max(0),
        toward = d.dot(u.dir).max(0),
        base = mix(u.horizon, u.zenith, pow(up, float(0.52)));
      const veil = u.glow
        .mul(
          pow(toward, float(7))
            .mul(0.32)
            .add(pow(toward, float(90)).mul(0.9)),
        )
        .mul(exp(up.mul(-3.2)));
      const lid = mix(vec3(0.42, 0.45, 0.5), vec3(0.26, 0.29, 0.34), pow(up, float(0.6)));
      return mix(mix(base.add(veil), lid, u.cloud), u.ground, smoothstep(float(0), float(-0.12), d.y));
    };
    this.sky = sky;
    const across = (d: any) =>
      vec2(
        (atan as any)(d.z, d.x)
          .div(Math.PI * 2)
          .add(0.5),
        float(0.5).sub(asin(d.y.clamp(0.004, 0.9999)).div(Math.PI)),
      );
    const pd = normalize(dir) as any,
      shot = this.photo.sample(across(pd)).level(0).rgb.mul(u.dome);
    const above = Fn(() => {
      const off = pd.dot(u.dir).oneMinus().max(0).mul(2).sqrt().toVar(),
        c = vec3(shot)
          .mul(mix(u.dusk.x, float(1), exp(off.div(u.dusk.y).pow(2).negate())))
          .add(u.aura.mul(pow(off.div(u.wide).pow(2).add(1), float(-1.35))))
          .add(u.disc.mul(smoothstep(float(0.999975), float(0.999982), pd.dot(u.dir))))
          .toVar();
      If(u.front.greaterThan(0.002), () => {
        const l = lid(pd).toVar(),
          k = arriving(pd, u.front, u.ahead).toVar();
        l.assign(l.mul(u.cloud.oneMinus().mul(2.2).add(1)).add(vec3(0.62, 0.62, 0.6).mul(k.y).mul(u.cloud.oneMinus())));
        /* as long as the sun is out it lights the cloud too */ c.assign(
          mix(
            c,
            l.add(
              l
                .mul(vec3(5, 5.4, 6.4))
                .add(vec3(0.1, 0.12, 0.17))
                .mul(u.flash),
            ),
            k.x,
          ),
        );
      });
      return c.mul(
        mix(1, 0.45, smoothstep(float(0), float(-0.09), pd.y)),
      ); /* where the world ends there is ground in the haze, not more sky */
    });
    (stage.scene as any).backgroundNode = mix(sky(pd), above(), u.photo).add(stars(pd).mul(u.stars)).mul(u.inside.oneMinus());
    const ray = positionWorld.sub(cameraPosition),
      far = ray.length(),
      d = normalize(vec3(ray.x, ray.y.max(0).mul(0.4), ray.z));
    // haze over a finished place: cool away from the sun, gold towards it
    const toward = normalize(ray).dot(u.dir).clamp(0, 1).pow(u.tight),
      haze = mix(mix(u.haze, u.gold, toward), vec3(...MURK).mul(u.flash.mul(3).add(1)), u.cloud),
      low = smoothstep(4, -20, positionWorld.y),
      deep = far.sub(u.near.mul(exp(far.div(u.near).negate()).oneMinus())),
      density = mix(far.div(u.air), deep.mul(u.thick).mul(low.mul(u.basin).add(1)), u.photo);
    this.haze = {
      colour: (r: any) =>
        mix(mix(u.haze, u.gold, normalize(r).dot(u.dir).clamp(0, 1).pow(u.tight)), vec3(...MURK).mul(u.flash.mul(3).add(1)), u.cloud),
      thick: (m: any) => m.sub(u.near.mul(exp(m.div(u.near).negate()).oneMinus())).mul(u.thick),
    };
    (stage.scene as any).fogNode = fog(
      mix(sky(d), haze, u.photo).mul(u.inside.oneMinus()),
      exp(density.negate()).oneMinus().mul(u.inside.oneMinus()),
    );
  }
  readonly sky: (d: any) => any;
  /** The haze of the street, for what is not in the street: its colour along a ray, how much of it there is in so many metres. */
  readonly haze: { colour: (ray: any) => any; thick: (metres: any) => any };
  join(scene: Scene) {
    scene.add(this.rig);
  }
  /** A new place: sun where its plan says, and shadows drawn again. */
  enter(name: PlaceName, plan: Layout, level: Level | null = null) {
    const h = (this.hour = HOURS[name]),
      u = this.u,
      [x, z] = plan.sky.sunToward,
      e = (Math.max(plan.sky.sunElevation, 2.2) * Math.PI) / 180,
      l = Math.hypot(x, z) || 1;
    this.toSun.set((x / l) * Math.cos(e), Math.sin(e), (z / l) * Math.cos(e));
    u.dir.value.copy(this.toSun);
    u.zenith.value.setRGB(h.zenith[0], h.zenith[1], h.zenith[2]);
    u.horizon.value.setRGB(h.horizon[0], h.horizon[1], h.horizon[2]);
    u.glow.value.setRGB(h.glow[0], h.glow[1], h.glow[2]);
    u.ground.value.setRGB(h.ground[0], h.ground[1], h.ground[2]);
    u.air.value = h.air * 2.2;
    this.sun.color.setRGB(h.sun[0], h.sun[1], h.sun[2]);
    this.sun.intensity = h.power;
    this.fill.color.setRGB(h.zenith[0] + h.horizon[0], h.zenith[1] + h.horizon[1], h.zenith[2] + h.horizon[2]);
    this.fill.groundColor.setRGB(h.ground[0] * 2, h.ground[1] * 2, h.ground[2] * 2);
    this.fine = !!level;
    u.photo.value = level ? 1 : 0;
    this.exposure = level?.info.exposure ?? h.exposure;
    this.place = level;
    u.stars.value = level && level.info.skyE < 0.1 ? 1 : 0;
    this.power = h.power;
    // the air was measured on the sky it hangs in front of: by night it is blue and nearly black
    if (level) {
      const a = level.info.haze,
        g = level.info.sun ? a.toward : a.away,
        k = 0.9 * (h.dome ?? 1),
        dye = h.dye ?? [1, 1, 1],
        y = h.wet ?? dye;
      u.dome.value.setRGB(...dye).multiplyScalar(h.dome ?? 1);
      (level.light.dim ??= new Color()).copy(this.gloss.setRGB(...y).multiplyScalar(h.dome ?? 1));
      u.haze.value.setRGB(a.away[0] * k * y[0], a.away[1] * k * y[1], a.away[2] * k * y[2]);
      const [dr, dg, db] = h.dust ?? [1, 1, 1];
      u.gold.value.setRGB(g[0] * k * dr, g[1] * k * dg, g[2] * k * db);
      this.stage.blaze = 2.6 * (g[0] * 0.2126 + g[1] * 0.7152 + g[2] * 0.0722);
      u.thick.value = a.density * (h.veil ?? 1);
    }
    u.basin.value = h.basin ?? 0;
    u.near.value = Math.max(0.01, h.near ?? 0);
    u.tight.value = h.tight ?? 6;
    if (level) {
      this.photo.value = level.sky as Texture;
      const s = level.info.sun;
      this.power = s?.intensity ?? 0;
      if (s) {
        this.toSun.set(...s.toward).normalize();
        u.dir.value.copy(this.toSun);
        this.sun.color.setRGB(...(h.light ?? s.color));
      }
      const d = h.disc ?? [0, 0, 0],
        a = h.aura ?? [0, 0, 0, 0.03];
      u.disc.value.setRGB(d[0], d[1], d[2]);
      u.aura.value.setRGB(a[0], a[1], a[2]);
      u.wide.value = a[3];
      u.dusk.value.set(...(h.dusk ?? [1, 1]));
    }
    const w = plan.sky.seen;
    this.seen.copy(this.toSun);
    if (w && level) {
      const a = (w.elevation * Math.PI) / 180,
        m = Math.hypot(...w.toward);
      this.seen.set((w.toward[0] / m) * Math.cos(a), Math.sin(a), (w.toward[1] / m) * Math.cos(a));
    }
    u.dir.value.copy(this.seen);
    this.sun.position.copy(this.toSun);
    this.sun.updateMatrixWorld(true); // the shadows know where it is, the light itself has to be told: left alone it falls from straight above
    this.shadow.disc = this.hour.mist ?? DISC;
    this.shadow.aim(this.toSun, plan.bounds, plan.name === "colosseo" ? 52 : 34, 420);
    (this.stage.look.white.value as any).set(...(h.white ?? [1, 1, 1]));
    (this.stage.look.pour.value as any).set(...(h.pour ?? [1, 1, 1]));
    this.cloud = this.flash = this.murk = 0;
    this.front = null;
    this.haste = 1;
    this.thin = u.thick.value;
  }
  /** `open` is 1 under the sky and 0 deep in a tunnel. The eye takes its time to adapt, as real ones do. */
  update(dt: number, open: number, p: Vector3, indoors = false) {
    this.lamp = damp(this.lamp, indoors ? 1.36 : 1, 2, dt);
    this.open = damp(this.open, open, open > this.open ? 1.5 : 2.6, dt);
    if (this.place) {
      const want = this.place.exposure(p.x, p.z);
      this.exposure = damp(this.exposure, want, want < this.exposure ? 2.2 : 1.1, dt);
      this.place.look(p.x, p.z);
    }
    const h = this.hour,
      e = Math.exp(lerp(Math.log(TUNNEL_EXPOSURE), Math.log(this.exposure), this.open));
    this.stage.look.exposure.value =
      e *
      this.stage.meter.adapt(
        dt * this.haste,
        e,
        Math.exp(lerp(Math.log(TUNNEL_KEY), Math.log((this.mood?.key ?? h.key) * this.lift * this.lamp), this.open)),
        h.most,
      );
    const f = this.film,
      want = this.mood?.film ?? h.film ?? [1, 1];
    for (const i of [0, 1, 2]) f[i] = damp(f[i], lerp(1, want[i] ?? 1, this.open), 3, dt);
    this.stage.look.paper.value = f[2];
    this.stage.look.contrast.value = f[0];
    this.stage.look.colour.value = f[1];
    this.stage.look.graded.value = h.power > 0 ? this.open * lerp(h.glass ?? 1, 1, this.cloud) : 0;
    this.stage.look.bloom.value = lerp(h.bloom, h.lamplit ?? h.bloom, Math.max(1 - open, this.cloud));
    this.fill.intensity = this.fine ? 0 : h.ambient * lerp(0.05, 1, open) * lerp(1, 0.72, this.cloud);
    this.sun.intensity = (this.power * (1 - this.cloud) ** 2 + this.flash * 5) * (1 - this.u.inside.value);
    this.u.cloud.value = this.cloud;
    this.u.front.value = this.front ?? this.cloud;
    this.u.flash.value = this.flash;
    this.u.thick.value = this.thin * (1 + this.cloud) + this.murk * 0.002;
    this.stage.sunward.copy(this.seen);
    this.stage.shafts = this.place?.info.sun && !this.u.inside.value ? (h.shafts ?? 0) * this.open * (1 - this.cloud) : 0;
    if (this.place) {
      const s = h.light ?? this.place.info.sun?.color,
        f = Math.min(1, this.flash * 3);
      if (s) this.sun.color.setRGB(lerp(s[0], 0.72, f), lerp(s[1], 0.84, f), lerp(s[2], 1, f));
      this.place.light.dim?.copy(this.gloss).multiplyScalar(lerp(1, 0.16, this.cloud));
    }
    if (this.guest) {
      this.sun.intensity = this.guest.power;
      this.sun.color.setRGB(...this.guest.colour);
      this.shadow.moving = 5;
    }
    if (!this.u.inside.value) this.shadow.follow(p);
    this.shadow.power = this.sun.intensity;
  }
  /** How much light there is around, 0 to 1: pupils care. */
  get brightness() {
    return lerp(
      this.open * (this.hour.power > 0 ? Math.min(1, 0.25 + this.hour.power * 0.09) * (1 - this.cloud * 0.45) : 0.08) +
        (1 - this.open) * 0.22,
      0.2,
      clamp((this.lamp - 1) / 0.36, 0, 1),
    );
  }
  /** Under a lit bulb the eye opens wider than in the blue street outside. */
  private lamp = 1;
  /** Rain hides what is far, 0 to 1. */
  murk = 0;
  private thin = 0;
  /** Instantly, after a cut. */
  settle(open: number) {
    this.open = open;
    if (open) this.stage.meter.reset();
  }
}
