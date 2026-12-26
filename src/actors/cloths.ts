// Black cloth in the dark. A street throws back more light than one thinks, and the loose fibres on the edge of a shoulder catch
// it: without them whoever wears navy and carries a black bag is a hole in the picture. Rain makes cloth darker and
// smooth, so the edges that look at the sky begin to shine.
import { Color, type Material, type Mesh, type Object3D, type Vector3 } from "three/webgpu";
import { clamp, lerp, smooth } from "../core/math.ts";
import { here, moonlight, type Look } from "../core/matter.ts";

/** fibres: light caught at the edge, dry and soaked. dark: how much colour is left when it is wet. rough, specular: what the water does to
 *  its skin. day: from the colour of the model to the one of the cloth. night: how much more of the light around, and how much more of the
 *  edge, dark cloth needs when there is no sun. low: the same two with a sun on the horizon, which leaves everybody seen from behind in his own
 *  shade. eye: how far the colour is held against that of the lamps: a camera turns navy brown under an orange one and electric under a white one,
 *  an eye remembers what it is looking at. grey: how much colour the night takes away, where its light is not already orange. sun: colour, shine and edge of what must stay black at noon. */
interface Kind {
  test: RegExp;
  fibres: [number, number];
  dark: number;
  rough: number;
  specular: number;
  day: RGB;
  night: [number, number];
  low: [number, number];
  eye: number;
  grey: number;
  sun?: [number, number, number];
  /** How much more of the light around it takes at noon: a sunlit street behind him is so bright that in the shade of a house he was a hole in it. */ noon?: number;
  /** Colour left in a room. */ room?: number;
  /** What a cloth needs to keep its colour under the ceiling lamps of a room, in place of the general rule: black turns brown there, and blue jeans turn khaki. */ indoors?: RGB;
  /** What it gets from a floodlit monument across the street: a thread along the outline, in parts of the light that comes from behind him, and how much more of the soft light, or black on black is one black. */ hem: [
    number,
    number,
  ];
}
type RGB = [number, number, number];
const KINDS: Kind[] = [
  {
    test: /^knit/,
    hem: [0.16, 0.6],
    fibres: [0.032, 0.07],
    dark: 0.66,
    rough: 0.88,
    specular: 0.34,
    day: [0.6, 0.57, 0.56],
    night: [1.55, 0.8],
    low: [1.4, 1.35],
    eye: 0.38,
    grey: 0.6,
    noon: 1.5,
    room: 0.7,
  },
  {
    test: /^denim/,
    hem: [0.08, 0.5],
    fibres: [0.03, 0.06],
    /* soaked denim goes dark, it does not go shiny: with a skin on it, it was vinyl */ dark: 0.62,
    rough: 0.92,
    specular: 0.14,
    day: [1.04, 1.0, 0.92],
    night: [0.95, 0.7],
    low: [1.25, 1],
    eye: 0.34,
    grey: 0.68,
    noon: 1.25,
    room: 0.6,
    indoors: [0.76, 0.91, 1.38],
  },
  {
    test: /^(backpack_fabric|strap)/,
    hem: [0.15, 0.8],
    fibres: [0.016, 0.04],
    dark: 0.85,
    rough: 0.74,
    specular: 0.8,
    day: [1.55, 1.52, 1.55],
    night: [1.32, 1.3],
    low: [1.6, 2],
    eye: 0.52,
    grey: 0,
    sun: [0.24, 0.4, 0.4],
    indoors: [0.6, 0.85, 1.36],
  },
  {
    test: /^(plastic|lining|zip|reflective)/,
    hem: [0.12, 0.6],
    fibres: [0.02, 0.05],
    dark: 1,
    rough: 0.6,
    specular: 1.2,
    day: [1.3, 1.3, 1.3],
    night: [1.5, 2],
    low: [1.4, 1.4],
    eye: 0.4,
    grey: 0,
  },
  // the scooter under him: black plastic between floodlit walls takes their colour, and the eye still calls it black
  {
    /* graphite, not mud: past the floodlit wall its flat light used to be three times what it is, and shield, saddle and tyres came out of the same brown clay. What tells them apart at night is what they mirror */ test: /^(atlas|paint)$/,
    hem: [0.025, 0.35],
    fibres: [0, 0],
    dark: 0.92,
    rough: 0.85,
    specular: 0.6,
    day: [0.7, 0.7, 0.72],
    night: [0.72, 1],
    low: [1, 1],
    eye: 0.5,
    grey: 0,
    noon: 1.35,
  },
];

/** Colour of the wool and of the denim in their picture, on average: the loose fibres on an edge are made of the same stuff. */
const YARN: [RegExp, Color][] = [
    [/^knit/, new Color(0.014, 0.02, 0.038)],
    [/^denim/, new Color(0.062, 0.085, 0.134)],
  ],
  EDGE = 0.17;
const TONE = new Color(),
  AIR = new Color();
/** What a room is lit by, where nobody measures it. */
const BULB = new Color(1.25, 0.97, 0.62);
/** The colour of the soft light on the side of him that is looked at, brightness taken out: `x y z` points at the eye. The moon counts: his back can be
 *  hers while everything he faces is orange. */
function cast(out: Color, x: number, y: number, z: number) {
  const l = Math.hypot(x, y, z) || 1,
    d = [x / l, y / l, z / l],
    c = [1e-6, 1e-6, 1e-6],
    m = moonlight.from.value as Vector3,
    k = 0.35 * Math.max(0, m.x * d[0] + m.y * d[1] + m.z * d[2]) + 0.15 * Math.max(0, m.y);
  for (let a = 0; a < 3; a++)
    for (const [s, w] of [
      [d[a] > 0 ? 0 : 1, 0.7 * d[a] ** 2 + 0.1],
      [d[a] > 0 ? 1 : 0, 0.05],
    ])
      for (const h of [0, 6]) {
        const i = a * 2 + s + h,
          e = here.at[Math.floor(i / 3)].elements,
          o = (i % 3) * 3;
        for (let q = 0; q < 3; q++) c[q] += e[o + q] * w * 0.5;
      }
  const n = moonlight.colour.value as Color;
  c[0] += n.r * k;
  c[1] += n.g * k;
  c[2] += n.b * k;
  const v = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  return out.setRGB(c[0] / v, c[1] / v, c[2] / v);
}

export class Cloths {
  private all: {
    look: Look;
    kind: Kind;
    rough: number;
    specular: number;
    bump: number;
    own: Color;
    dry: Color;
    near: number;
    yarn: Color | null;
    m: Material & { color: Color };
  }[] = [];
  private was = -1;
  private at = -1;
  private up = -1;
  private lit = 0;
  private hem = 0;
  private air = new Color(0, 0, 0);
  private seen = new Set<Material>();
  constructor(roots: Object3D[]) {
    this.add(roots);
  }
  /** Clothes that arrive later come `toned`: they took their colour from the ones already here. They are looked at from two metres
   *  and under lamps, where so much light on every fold would be satin. */
  add(roots: Object3D[], toned = false) {
    const seen = this.seen;
    this.was = this.at = -1;
    for (const r of roots)
      r.traverse((o) => {
        for (const m of [(o as Mesh).material].flat() as (Material & { color: Color })[]) {
          const look = m?.userData?.look as Look | undefined,
            kind = look && KINDS.find((k) => k.test.test(m.name));
          if (!look || !kind || seen.has(m)) continue;
          seen.add(m);
          if (!toned) m.color.multiply(new Color(...kind.day));
          this.all.push({
            look,
            kind,
            m,
            rough: look.rough ?? 1,
            specular: look.specular ?? 1,
            bump: look.bump ?? 1,
            own: look.fuzz?.clone() ?? new Color(0, 0, 0),
            dry: (m.userData.dry = m.color.clone()),
            near: toned ? 0.4 : 1,
            yarn: YARN.find(([t]) => t.test(m.name))?.[1] ?? null,
          });
          look.fuzz = new Color();
        }
      });
  }
  /** `wet`: 0 dry, 1 soaked. `dark`: 0 in the sun, 1 at night or under the storm: that is when an edge of light tells a shoulder from the road.
   *  `high`: 0 with the sun on the horizon, 1 when it stands over him. `x y z`: from him to the eye. `room`: under a roof.
   *  `halo`: something big and bright stands in front of him, and his outline is drawn with it: wool against the light has a hem of fire.
   *  `hem`: he rides past something floodlit that is higher than the houses, and what is black on him would be one black. */
  set(wet: number, dark: number, high: number, x: number, y: number, z: number, room = false, halo = 0, hem = 0) {
    if (room) {
      AIR.copy(BULB);
      high = 0.55;
    } else cast(AIR, x, y, z);
    const moved = Math.abs(AIR.r - this.air.r) + Math.abs(AIR.b - this.air.b);
    if (
      Math.abs(wet - this.was) < 0.004 &&
      Math.abs(dark - this.at) < 0.004 &&
      Math.abs(high - this.up) < 0.01 &&
      Math.abs(halo - this.lit) < 0.02 &&
      Math.abs(hem - this.hem) < 0.02 &&
      moved < 0.012
    )
      return;
    this.was = wet;
    this.at = dark;
    this.up = high;
    this.lit = halo;
    this.hem = hem;
    this.air.copy(AIR);
    const low = (1 - high) * (1 - dark);
    for (const c of this.all) {
      const k = c.kind,
        [ink, skin, rim] = k.sun?.map((v) => lerp(1, v, high * (1 - dark))) ?? [1, 1, 1],
        held = k.eye * lerp(0.4, 1, dark),
        back = (v: number) => clamp(v ** -held, 0.5, 2.4);
      const f = lerp(k.fibres[0], k.fibres[1], wet) * lerp(0.35, 1, dark) * c.near * rim,
        glow = c.near < 1 || !/^(knit|denim)/.test(c.m.name) ? 0 : halo;
      c.look
        .fuzz!.setRGB(c.own.r + f * (1 + 1.7 * glow), c.own.g + f * (1 + 0.7 * glow), c.own.b + f * (1 - 0.2 * glow))
        .multiplyScalar(lerp(1, k.night[1], dark) + low * (k.low[1] / 0.35 - 1) * c.near);
      c.look.rough = Math.min(1.25, c.rough * lerp(1, k.rough, wet) * lerp(1, 1.2, dark * (1 - wet)));
      c.look.specular = lerp(c.specular, k.specular, wet) * skin * lerp(1, 0.6, dark * (1 - wet));
      // a stitch is thinner than a pixel from the saddle, and at night each one that finds a lamp is a white dot
      const sat = c.near < 1 && !room;
      c.look.bump = c.bump * lerp(1, sat ? 1.5 : 0.6, dark);
      if (room && k.indoors) TONE.setRGB(...k.indoors);
      else TONE.setRGB(back(AIR.r), back(AIR.g), back(AIR.b));
      c.m.color
        .copy(c.dry)
        .multiplyScalar(lerp(1, k.dark, wet) * ink * (room ? (k.room ?? 1) : 1))
        .multiply(TONE);
      if (sat) {
        /* what comes round to his back left a hill of travertine under yellow lamps: on navy wool it is grey, not sky */ c.m.color.r *=
          lerp(1, 1.36, dark);
        c.m.color.b *= lerp(1, 0.8, dark);
      }
      /* the edge is lit from behind him, not from the side one looks at: TONE may calm it, never tint it */ c.look.fuzz!.multiplyScalar(
        Math.min(1, TONE.r, TONE.g, TONE.b),
      );
      c.look.hem =
        c.near < 1
          ? room
            ? 0
            : (k.hem[0] > 0.1 ? 0.85 : 0.3) *
              k.hem[0] *
              dark /* the arches in front of whoever sits there. Wool has fibres that catch them, jeans hardly any: with more, the seat of his trousers was torn paper */
          : k.hem[0] * hem;
      const q = c.m.color,
        l = 0.2126 * q.r + 0.7152 * q.g + 0.0722 * q.b,
        g = k.grey * dark * smooth(0.45, 1, AIR.b);
      q.setRGB(lerp(q.r, l, g), lerp(q.g, l, g), lerp(q.b, l, g));
      // Fibres seen edge on are more of the same wool, not a lamp: whatever stands in front of him, the hem of light around him is never more than half as bright again as the cloth it belongs to, and it has its colour
      if (c.yarn) {
        const z = c.look.fuzz!,
          much = EDGE * lerp(1, 0.75, dark),
          y = c.yarn;
        z.setRGB(Math.min(z.r, y.r * q.r * much), Math.min(z.g, y.g * q.g * much), Math.min(z.b, y.b * q.b * much));
      }
      c.look.card =
        (lerp(1, k.night[0], dark) + low * (k.low[0] - 1) + high * (1 - dark) * ((k.noon ?? 1) - 1)) *
        (ink < 1 ? lerp(1, 0.9 / ink, high * (1 - dark)) : 1) *
        (1 + k.hem[1] * hem) *
        (c.near < 1 && !room
          ? lerp(1, /^knit/.test(c.m.name) ? 1.5 : 1.25, dark)
          : 1) /* on the wall his back is a third of the picture and faces the one side with no lamp: at its due it was a hole with an outline */; // the ink is for the sun alone: in the shade of a house at noon a black bag still has a shape
    }
  }
}
