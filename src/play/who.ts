// Who is in each place, and what he has to do there. Only words and numbers: a test reads them too (tools/tests/folk.mjs) and
// says no when somebody would end up under the nose of whoever rides past.
import type { Look, Wear } from "../actors/folk.ts";
import { lerp } from "../core/math.ts";
import type { P2 } from "../world/layout.ts";
import type { Place, PlaceName } from "../world/place.ts";

type RGB = readonly [number, number, number];
const NAVY: RGB = [0.028, 0.038, 0.075],
  GREY: RGB = [0.12, 0.12, 0.125],
  CAMEL: RGB = [0.3, 0.19, 0.1],
  OLIVE: RGB = [0.085, 0.09, 0.05],
  WINE: RGB = [0.16, 0.025, 0.035],
  CREAM: RGB = [0.46, 0.42, 0.34],
  BLACK: RGB = [0.022, 0.022, 0.025],
  DENIM: RGB = [0.07, 0.087, 0.122],
  SAND: RGB = [0.27, 0.22, 0.15],
  SKY: RGB = [0.18, 0.27, 0.38],
  RUST: RGB = [0.27, 0.085, 0.035],
  WHITE: RGB = [0.56, 0.55, 0.52],
  TEAL: RGB = [0.03, 0.12, 0.13];
const SKIN2: RGB = [0.3, 0.17, 0.11],
  PALE: RGB = [0.44, 0.258, 0.184],
  OLD: RGB = [0.39, 0.212, 0.142],
  BROWN: RGB = [0.172, 0.099, 0.066],
  TAWNY: RGB = [0.225, 0.13, 0.087],
  DARKER: RGB = [0.178, 0.104, 0.072],
  SILVER: RGB = [0.3, 0.29, 0.275],
  FAIR: RGB = [0.19, 0.128, 0.072],
  CHESTNUT: RGB = [0.058, 0.035, 0.024];

/** Somebody who stays: where, which way, and what he does, one thing after the other. */
export interface Stay extends Look {
  at: P2;
  yaw: number;
  move: string | string[];
  /** Seconds of each. */ each?: number;
  /** Metres above the sea, when it is not the ground. */ y?: number;
  /** 0 has seen a scooter before, 1 cannot help it. */ nosy?: number;
  still?: boolean;
  carpet?: boolean;
}
/** Somebody who goes, and what he does once there. */
export interface Go extends Look {
  path: P2[];
  move: string;
  pace: number;
  then?: string;
  /** What he does when he has to stop and his hands are full. */ stand?: string;
  /** He leaves when the rider is this close to where he starts. */ from?: number;
  side?: number;
  dog?: Wear;
  /** Further along the same path already. */ ahead?: number;
  nosy?: number;
}
/** From the middle of a road, a point on its left; the roads of these places never turn back on themselves. */
const beside = (p: Place, road: string) => {
  const pts = p.plan.roads.find((r) => r.id === road)!.pts;
  return (z: number, off: number): P2 => {
    let i = 1;
    while (i < pts.length - 1 && pts[i][2] < z) i++;
    const a = pts[i - 1],
      b = pts[i],
      k = (z - a[2]) / (b[2] - a[2]),
      l = Math.hypot(b[0] - a[0], b[2] - a[2]);
    return [lerp(a[0], b[0], k) + ((b[2] - a[2]) / l) * off, z - ((b[0] - a[0]) / l) * off];
  };
};
const run = (f: (z: number, off: number) => P2, a: number, b: number, off: number): P2[] =>
  Array.from({ length: 13 }, (_, i) => f(lerp(a, b, i / 12), off));

/** Somebody on the n-th step in front of the university: 0.4 m deep and 0.157 high each, the first one at z = 137.6. His feet are two steps below. */
const step = (s: Stay): Stay => {
  const n = s.at[1];
  return { ...s, at: [s.at[0], 137.6 + n * 0.4 + 0.17], y: 0.18 + 0.157 * (n - 2), still: true };
};
/** On the pavement of the last street (tools/layout/places/colosseo.mjs keeps the scooter off them). */
const BIKES: [number, number, number][] = [
  [24.5, 195.1, 0.2],
  [24.22, 192.7, 0.06],
];
/** A place on the square of the Colosseum: degrees round it, metres from its wall, and which way he looks, counted from who looks straight at the arches. The stone of the bench is 36.9 metres out, and who sits has his feet half a metre before it. */
const BENCH = 36.41,
  round = (deg: number, off: number, turn = 0): { at: P2; yaw: number } => {
    const t = (deg * Math.PI) / 180,
      x = Math.cos(t) / 94,
      z = Math.sin(t) / 78,
      l = Math.hypot(x, z);
    return { at: [94 * Math.cos(t) + (off * x) / l, 78 * Math.sin(t) + (off * z) / l], yaw: Math.atan2(-x, -z) + turn };
  };
/** People who stand together and talk: a point, how many, and a number that makes them others. They stand in a ring and look at each other, but for one who is looking at the arches. */
const knot = (x: number, z: number, n: number, seed: number): Stay[] => {
  const luck = (k: number) => {
      const v = Math.sin(seed * 12.9 + k * 78.2) * 43758.5453;
      return v - Math.floor(v);
    },
    pick = <T>(l: readonly T[], k: number) => l[Math.floor(luck(k) * l.length)],
    r = 0.36 + 0.13 * n,
    turn = luck(1) * 6.28;
  return Array.from({ length: n }, (_, i) => {
    const a = turn + ((i + 0.3 * luck(i + 2)) / n) * Math.PI * 2,
      out = i === n - 1 && n > 2;
    return {
      cast: pick(["man", "woman", "youth", "girl", "jacket", "tourist", "big", "suit", "lady"] as const, i * 7 + 3),
      wear: {
        skin: pick([PALE, OLD, TAWNY, DARKER, SKIN2], i * 7 + 4),
        hair: pick([BLACK, CHESTNUT, FAIR, SILVER, GREY], i * 7 + 5),
        top: pick([NAVY, CAMEL, OLIVE, WINE, CREAM, RUST, TEAL, SKY, WHITE, BLACK], i * 7 + 6),
        legs: pick([DENIM, BLACK, SAND, GREY], i * 7 + 7),
        second: pick([WHITE, GREY, SAND], i * 7 + 8),
        shoe: pick([WHITE, BLACK, BROWN], i * 7 + 9),
      },
      move: out ? "lookup" : i % 2 ? ["listen", "chat"] : ["chat", "listen"],
      each: 7 + 3 * luck(i + 40),
      at: [x + Math.sin(a) * r, z + Math.cos(a) * r] as P2,
      yaw: out ? Math.atan2(-x, -z) : a + Math.PI,
    };
  });
};
export const WHO: Partial<
  Record<
    PlaceName,
    (p: Place) => {
      stay: Stay[];
      go: Go[];
      /** Too far for a nose: they are drawn all together, and only where there is room for them (not on a phone). */ crowd?: Stay[];
      /** Bicycles left on their stand: where, and which way. */ bikes?: [number, number, number][];
      stop?: P2;
      bar?: [number, number, number];
      /** They are the people of the rain: nobody has seen them before the first drop, and nobody sees them arrive. */ rain?: boolean;
    }
  >
> = {
  sanlorenzo: (p) => {
    const R = p.plan.roads.find((r) => r.id === "volsci")!.pts,
      at = (x: number, off: number): P2 => {
        let i = 1;
        while (i < R.length - 1 && R[i][0] < x) i++;
        const a = R[i - 1],
          b = R[i];
        return [x, lerp(a[2], b[2], (x - a[0]) / (b[0] - a[0])) + off];
      },
      along = (a: number, b: number, off: number) => run(at, a, b, off),
      under = { move: "walk+umbrella", stand: "wait+umbrella" } as const;
    return {
      rain: true,
      go: [
        // three who had looked out of the window, one who had not
        {
          cast: "woman",
          wear: { hair: CHESTNUT, top: CAMEL, shoe: BLACK },
          kit: "umbrella_red",
          ...under,
          pace: 1.2,
          path: along(84, 22, -4.2),
          nosy: 0.3,
        },
        {
          cast: "girl",
          wear: { skin: TAWNY, hair: BLACK, top: OLIVE, legs: DENIM, shoe: BROWN, second: NAVY },
          kit: "shelter",
          move: "run+shelter",
          stand: "wait+shelter",
          pace: 2.7,
          path: along(62, 35.4, 5.15),
          then: "wait+shelter",
          from: 46,
          nosy: 0,
        },
        {
          cast: "suit",
          wear: { skin: OLD, hair: SILVER, top: GREY, legs: GREY, second: WHITE, shoe: BLACK },
          kit: "umbrella",
          ...under,
          pace: 1.1,
          path: along(40, 140, -4.85),
          nosy: 0.2,
        },
        {
          cast: "jacket",
          wear: { hair: BLACK, top: NAVY, legs: BLACK, second: GREY, shoe: BROWN },
          kit: "umbrella",
          ...under,
          pace: 1.25,
          path: along(140, 92, -4.25),
          from: 80,
          nosy: 0.4,
        },
        {
          cast: "lady",
          wear: { skin: PALE, hair: SILVER, top: [0.075, 0.085, 0.1], shoe: BLACK, second: BROWN },
          kit: "umbrella",
          ...under,
          pace: 0.9,
          path: [
            [59.6, 176.5],
            [58.9, 164],
            [58.6, 150],
            [57.8, 130],
          ],
          from: 34,
          nosy: 0.6,
        },
      ],
      // the umbrellas on the side of the parked cars, where the ride leaves seven metres. The last one waits in a doorway: it will stop, sooner or later
      stay: [
        {
          cast: "youth",
          wear: { skin: PALE, hair: CHESTNUT, top: RUST, legs: DENIM, shoe: WHITE },
          kit: "umbrella",
          move: "wait+umbrella",
          at: [33.45, 188.38],
          yaw: Math.PI + 0.3,
          still: true,
          nosy: 0.5,
        },
      ],
    };
  },
  borgata: (p) => {
    const at = beside(p, "main");
    return {
      go: [
        {
          cast: "jacket",
          wear: { skin: OLD, hair: SILVER, top: OLIVE, legs: DENIM, second: GREY, shoe: BROWN },
          move: "lead",
          pace: 1.12,
          path: run(at, 37, 6.5, 4.2),
          dog: { top: [0.34, 0.2, 0.09], second: [0.55, 0.5, 0.42] },
          nosy: 0.9,
        },
        {
          cast: "lady",
          wear: { skin: PALE, hair: SILVER, top: [0.27, 0.055, 0.045], shoe: BROWN, second: [0.16, 0.07, 0.04] },
          kit: "bags",
          move: "bags",
          pace: 0.98,
          tall: 0.98,
          path: run(at, 300, 256, 2.85),
          from: 60,
          nosy: 0.7,
        },
      ],
      stay: [
        {
          cast: "lady",
          wear: { skin: OLD, hair: [0.12, 0.05, 0.03], top: [0.38, 0.27, 0.33], shoe: WINE },
          kit: "beater",
          move: "beat",
          at: [-8.44, 28.35],
          yaw: 1.57,
          y: 11.67,
          carpet: true,
          nosy: 0.25,
        },
        {
          cast: "big",
          wear: { skin: OLD, hair: SILVER, top: NAVY, legs: NAVY, second: CREAM, shoe: BLACK },
          kit: "cup",
          move: "cup",
          at: [8.75, 105.55],
          yaw: -2.35,
          nosy: 0.8,
        },
        {
          cast: "man",
          wear: { hair: BLACK, top: GREY, legs: DENIM, shoe: BROWN },
          move: ["listen+hip", "chat"],
          each: 9,
          at: [7.55, 104.55],
          yaw: 0.95,
          nosy: 0.6,
        },
        {
          cast: "girl",
          wear: { hair: CHESTNUT, top: [0.3, 0.09, 0.07], legs: DENIM, shoe: WHITE, second: NAVY },
          kit: "phone",
          move: "phone",
          at: at(167.6, 3.5),
          yaw: -1.9,
          nosy: 0.4,
        },
        {
          cast: "suit",
          wear: { skin: SKIN2, hair: BLACK, top: SAND, legs: GREY, second: WHITE, shoe: BROWN },
          move: "wait+clasp",
          at: at(169.6, 3.7),
          yaw: -2.5,
          nosy: 0.7,
        },
      ],
      stop: at(168.6, 3.75) as P2,
      bar: [9.52, 106.75, -1.53],
    };
  },
  martes: (p) => {
    const at = beside(p, "viale");
    return {
      go: [
        {
          cast: "elder",
          wear: { skin: OLD, hair: SILVER, top: CAMEL, legs: GREY, second: [0.1, 0.09, 0.07], shoe: BROWN },
          move: "stroll",
          pace: 0.92,
          path: run(at, 78, 150, 4.85),
          side: 0.42,
          nosy: 0.3,
        },
        {
          cast: "woman",
          wear: { skin: PALE, hair: SILVER, top: WINE, shoe: BLACK },
          move: "walk",
          pace: 0.92,
          path: run(at, 78, 150, 4.85),
          side: -0.38,
          tall: 1.0,
          nosy: 0.4,
        },
        {
          cast: "runner",
          wear: { skin: SKIN2, hair: BLACK, top: [0.42, 0.14, 0.02], legs: BLACK, shoe: WHITE },
          move: "run",
          pace: 2.75,
          path: run(at, 236, 20, 4.4),
          from: 175,
          nosy: 0,
        },
        {
          cast: "woman",
          wear: { hair: CHESTNUT, top: CAMEL, shoe: BROWN, second: [0.09, 0.16, 0.1] },
          kit: "bags",
          move: "bags",
          pace: 1.12,
          path: run(at, 22, 66, 4.9),
          from: 44,
          nosy: 0.8,
        },
      ],
      stay: [
        {
          cast: "big",
          wear: { skin: OLD, hair: GREY, top: [0.045, 0.07, 0.11], legs: [0.045, 0.07, 0.11], second: GREY, shoe: BROWN },
          move: "arms",
          at: [-8.75, 215.2],
          yaw: 2.3,
          nosy: 1,
        },
        {
          cast: "youth",
          wear: { hair: CHESTNUT, top: TEAL, legs: BLACK, shoe: WHITE },
          kit: "phone",
          move: "phone",
          at: at(121.4, -5.3),
          yaw: 1.4,
          nosy: 0.5,
        },
      ],
    };
  },
  minerva: () => ({
    go: [
      // lessons are over: two of them talk about something else, a professor still has a train to catch. The two are past the no entry sign already: from the road its pole went through them
      {
        cast: "youth",
        wear: { hair: CHESTNUT, top: OLIVE, legs: DENIM, shoe: WHITE },
        move: "walk",
        pace: 1.12,
        path: [
          [-6.1, 27],
          [-6.2, 46],
          [-6.8, 66],
          [-10.6, 80],
          [-13.6, 96],
          [-14.6, 126],
          [-19, 138],
        ],
        ahead: 15,
        side: 0.4,
        nosy: 0.6,
      },
      {
        cast: "girl",
        wear: { skin: TAWNY, hair: BLACK, top: RUST, legs: BLACK, shoe: WHITE, second: SAND },
        move: "walk",
        pace: 1.12,
        path: [
          [-6.1, 27],
          [-6.2, 46],
          [-6.8, 66],
          [-10.6, 80],
          [-13.6, 96],
          [-14.6, 126],
          [-19, 138],
        ],
        ahead: 15,
        side: -0.38,
        nosy: 0.5,
      },
      {
        cast: "suit",
        wear: { skin: OLD, hair: SILVER, top: GREY, legs: GREY, second: WHITE, shoe: BROWN },
        move: "walk",
        pace: 1.3,
        path: [
          [-16.5, 139],
          [-15.6, 120],
          [-14.4, 104],
          [-11.4, 90],
          [-8.6, 79],
          [-6.3, 64],
          [-6.1, 40],
        ],
        from: 66,
        nosy: 0.3,
      },
      {
        cast: "woman",
        wear: { skin: PALE, hair: BLACK, top: WINE, shoe: BLACK },
        move: "walk",
        pace: 1.05,
        path: [
          [24.5, 128],
          [16, 130.5],
          [2, 131],
          [-16, 130],
        ],
        from: 40,
        nosy: 0.7,
      },
    ],
    stay: [
      // she is five metres of marble and books fly out of her: he takes a picture, his friend counts the books
      {
        cast: "man",
        wear: { hair: BLACK, top: SAND, legs: BLACK, shoe: WHITE },
        kit: "camera",
        move: "photo",
        at: [-10.9, 90.2],
        yaw: 0.82,
        nosy: 0.3,
      },
      {
        cast: "girl",
        wear: { skin: PALE, hair: FAIR, top: TEAL, legs: DENIM, shoe: WHITE, second: CREAM },
        move: ["lookup+shade", "point"],
        each: 9,
        at: [-12.0, 91.6],
        yaw: 0.95,
        nosy: 0.6,
      },
      // on the rim, one looks at the ground and the other at the sky
      {
        cast: "youth",
        wear: { skin: PALE, hair: FAIR, top: NAVY, legs: SAND, shoe: WHITE },
        move: "perch_b",
        at: [8.42, 101.6],
        y: 0,
        yaw: Math.PI / 2 - 0.12,
        nosy: 0.8,
        still: true,
      },
      {
        cast: "tourist",
        wear: { hair: CHESTNUT, top: CREAM, legs: DENIM, shoe: WHITE },
        move: "perch_a",
        at: [8.42, 102.7],
        y: 0,
        yaw: Math.PI / 2 + 0.15,
        nosy: 0.6,
        still: true,
      },
      // the same three who said good night twenty minutes ago
      {
        cast: "jacket",
        wear: { hair: BLACK, top: BLACK, legs: DENIM, second: GREY, shoe: BROWN },
        move: ["chat", "listen+pocket"],
        each: 8,
        at: [15.7, 84.4],
        yaw: 1.0,
        nosy: 0.5,
      },
      {
        cast: "girl",
        wear: { hair: CHESTNUT, top: CAMEL, legs: BLACK, shoe: BLACK, second: WINE },
        move: ["listen+clasp", "chat"],
        each: 8,
        at: [17.0, 84.9],
        yaw: -2.0,
        nosy: 0.6,
      },
      {
        cast: "youth",
        wear: { skin: DARKER, hair: BLACK, top: WHITE, legs: DENIM, shoe: WHITE },
        kit: "phone",
        move: "phone",
        at: [15.9, 85.8],
        yaw: 2.4,
        nosy: 0.3,
      },
      {
        cast: "girl",
        wear: { hair: BLACK, top: SKY, legs: GREY, shoe: WHITE, second: BLACK },
        kit: "phone",
        move: "phone",
        at: [-9.4, 79.6],
        yaw: 1.3,
        nosy: 0.5,
      },
      {
        cast: "man",
        wear: { skin: TAWNY, hair: BLACK, top: RUST, legs: BLACK, shoe: BROWN },
        move: ["lookup", "wait"],
        each: 7,
        at: [23.95, 114.05],
        yaw: -2.2,
        nosy: 0.8,
      },
    ],
    bikes: [
      [-13.7, 136.75, 1.35],
      [-13.45, 135.45, 1.52],
      [10.9, 136.5, -1.25],
    ],
    // the steps of the university belong to whoever sits on them: two who tell, one who listens, one who has given up on the exam
    crowd: [
      // on the rim, their backs to the goddess: one tells how it went, two have not been asked yet
      {
        close: true,
        cast: "girl",
        wear: { skin: PALE, hair: CHESTNUT, top: WINE, legs: DENIM, shoe: WHITE, second: OLIVE },
        move: "perch_a",
        at: [-4.7, 91.08],
        y: 0,
        yaw: Math.PI - 0.2,
        still: true,
      },
      {
        close: true,
        cast: "youth",
        wear: { skin: TAWNY, hair: BLACK, top: OLIVE, legs: BLACK, shoe: WHITE },
        move: "perch_b",
        at: [-5.7, 91.08],
        y: 0,
        yaw: Math.PI + 0.12,
        still: true,
      },
      {
        close: true,
        cast: "jacket",
        wear: { hair: CHESTNUT, top: SAND, legs: DENIM, second: NAVY, shoe: BLACK },
        move: ["chat", "listen+hip"],
        each: 8,
        at: [-5.5, 89.7],
        yaw: 0.25,
      },
      // the bench by the barriers: two and a half pages to go, and somebody who has already finished
      {
        close: true,
        cast: "tourist",
        wear: { hair: CHESTNUT, top: TEAL, legs: DENIM, shoe: WHITE },
        move: "seat_a",
        at: [-22.27, 85.5],
        yaw: Math.PI / 2 + 0.2,
        still: true,
      },
      {
        close: true,
        cast: "girl",
        wear: { skin: TAWNY, hair: BLACK, top: CREAM, legs: BLACK, shoe: BROWN, second: RUST },
        move: "seat_a",
        at: [-22.27, 86.5],
        yaw: Math.PI / 2 - 0.25,
        still: true,
      },
      {
        close: true,
        cast: "man",
        wear: { skin: PALE, hair: FAIR, top: GREY, legs: SAND, shoe: WHITE },
        move: ["listen+pocket", "chat"],
        each: 9,
        at: [-20.9, 86.5],
        yaw: -Math.PI / 2 - 0.2,
      },
      {
        close: true,
        cast: "youth",
        wear: { skin: DARKER, hair: BLACK, top: RUST, legs: DENIM, shoe: WHITE },
        move: "seat_b",
        at: [-22.27, 100.1],
        yaw: Math.PI / 2,
        still: true,
      },
      {
        close: true,
        cast: "tourist",
        wear: { hair: BLACK, top: NAVY, legs: SAND, shoe: BLACK },
        move: "seat_a",
        at: [-22.27, 101.1],
        yaw: Math.PI / 2 + 0.1,
        still: true,
      },
      // and the one on the other side, where the scooters are
      {
        cast: "girl",
        wear: { skin: PALE, hair: FAIR, top: SKY, legs: GREY, shoe: WHITE, second: WINE },
        move: "seat_a",
        at: [22.27, 84.1],
        yaw: -Math.PI / 2 - 0.15,
        still: true,
      },
      {
        cast: "tourist",
        wear: { hair: BLACK, top: CAMEL, legs: BLACK, shoe: BROWN },
        move: "seat_b",
        at: [22.27, 85.1],
        yaw: -Math.PI / 2 + 0.2,
        still: true,
      },
      {
        cast: "youth",
        wear: { hair: CHESTNUT, top: WHITE, legs: DENIM, shoe: BLACK },
        move: ["chat", "listen"],
        each: 9,
        at: [20.9, 83.6],
        yaw: Math.PI / 2 - 0.35,
      },
      step({
        cast: "girl",
        wear: { skin: PALE, hair: CHESTNUT, top: CAMEL, legs: DENIM, second: BROWN, shoe: BROWN },
        move: "step_a",
        at: [-6.9, 4],
        yaw: 2.95,
      }),
      step({ cast: "youth", wear: { hair: BLACK, top: RUST, legs: DENIM, shoe: WHITE }, move: "step_b", at: [-6.0, 4], yaw: 3.3 }),
      step({
        cast: "tourist",
        wear: { skin: TAWNY, hair: BLACK, top: CREAM, legs: BLACK, shoe: WHITE },
        move: "step_a",
        at: [-5.2, 3],
        yaw: 3.45,
      }),
      step({ cast: "man", wear: { skin: PALE, hair: FAIR, top: NAVY, legs: SAND, shoe: BROWN }, move: "step_b", at: [1.6, 6], yaw: 3.05 }),
      step({
        cast: "girl",
        wear: { hair: FAIR, top: TEAL, legs: DENIM, shoe: WHITE, second: BLACK },
        move: "step_a",
        at: [2.5, 6],
        yaw: 3.35,
      }),
      step({
        cast: "jacket",
        wear: { skin: TAWNY, hair: BLACK, top: OLIVE, legs: GREY, second: CREAM, shoe: BLACK },
        move: "step_a",
        at: [6.4, 3],
        yaw: 3.0,
      }),
      step({
        cast: "youth",
        wear: { skin: PALE, hair: CHESTNUT, top: GREY, legs: BLACK, shoe: WHITE },
        move: "step_b",
        at: [-10.6, 7],
        yaw: 3.1,
      }),
      // standing: one with a foot on the first step, and those who have been saying goodbye since seven
      {
        cast: "jacket",
        wear: { hair: CHESTNUT, top: NAVY, legs: DENIM, second: WHITE, shoe: BROWN },
        move: ["chat", "listen+clasp"],
        each: 8,
        at: [-5.9, 136.6],
        yaw: 0.1,
      },
      {
        cast: "girl",
        wear: { skin: PALE, hair: CHESTNUT, top: WINE, legs: BLACK, shoe: BLACK, second: CAMEL },
        move: ["listen+hip", "chat"],
        each: 8,
        at: [-1.6, 134.2],
        yaw: 1.2,
      },
      {
        cast: "man",
        wear: { skin: TAWNY, hair: BLACK, top: SAND, legs: DENIM, shoe: WHITE },
        move: ["chat", "listen+pocket"],
        each: 9,
        at: [-0.3, 134.6],
        yaw: -1.9,
      },
      { cast: "woman", wear: { hair: BLACK, top: BLACK, shoe: BLACK }, move: "arms", at: [-0.8, 135.6], yaw: 2.9 },
      {
        cast: "tourist",
        wear: { skin: PALE, hair: FAIR, top: SKY, legs: DENIM, shoe: WHITE },
        move: "phone",
        kit: "phone",
        at: [8.7, 134.6],
        yaw: 2.6,
      },
      {
        cast: "suit",
        wear: { skin: OLD, hair: GREY, top: NAVY, legs: NAVY, second: WHITE, shoe: BROWN },
        move: "listen",
        at: [-12.9, 133.1],
        yaw: 0.9,
      },
      { cast: "lady", wear: { skin: PALE, hair: SILVER, top: WINE, shoe: BLACK }, move: "chat", at: [-11.7, 133.9], yaw: -2.2 },
    ],
  }),
  colosseo: () => ({
    go: [
      {
        cast: "suit",
        wear: { hair: GREY, top: BLACK, legs: BLACK, second: WHITE, shoe: BLACK },
        move: "walk",
        pace: 1.05,
        path: [
          [-44, 85],
          [-26, 90],
          [-6, 91.6],
          [16, 90.6],
          [36, 86.5],
          [58, 77.5],
        ],
        side: 0.4,
        nosy: 0.4,
        ahead: 14,
      },
      {
        cast: "woman",
        wear: { skin: PALE, hair: BLACK, top: [0.13, 0.022, 0.028], shoe: BLACK },
        move: "walk",
        pace: 1.05,
        path: [
          [-44, 85],
          [-26, 90],
          [-6, 91.6],
          [16, 90.6],
          [36, 86.5],
          [58, 77.5],
        ],
        side: -0.4,
        nosy: 0.6,
        ahead: 14,
      },
      {
        close: true,
        cast: "jacket",
        wear: { hair: CHESTNUT, top: SAND, legs: DENIM, second: WHITE, shoe: BROWN },
        move: "walk",
        pace: 1.25,
        path: [
          [112, 40],
          [100, 44],
          [90, 52],
          [78, 60],
          [62, 71],
          [40, 80],
        ],
        from: 85,
        nosy: 0.5,
      },
      {
        cast: "youth",
        wear: { skin: DARKER, hair: BLACK, top: [0.27, 0.265, 0.25], legs: BLACK, shoe: WHITE },
        move: "walk",
        pace: 1.2,
        path: [
          [-9, 160.6],
          [0, 160.9],
          [9, 160.5],
        ],
        from: 90,
        nosy: 0.6,
      },
    ],
    stay: [
      // under the wall: he takes the picture, she has seen better ones
      {
        cast: "man",
        wear: { hair: BLACK, top: SKY, legs: BLACK, shoe: WHITE },
        kit: "camera",
        move: "photo",
        at: [-41.6, 84.2],
        yaw: 2.75,
        nosy: 0.3,
      },
      {
        cast: "girl",
        wear: { hair: FAIR, top: CREAM, legs: DENIM, shoe: WHITE, second: WINE },
        move: "lookup+hip",
        at: [-40.1, 85.4],
        yaw: 2.9,
        nosy: 0.7,
      },
      {
        cast: "elder",
        wear: { skin: PALE, hair: SILVER, top: GREY, legs: SAND, second: CAMEL, shoe: BROWN },
        move: ["point", "lookup+pocket"],
        each: 9,
        at: [-38.6, 84.3],
        yaw: 2.6,
        nosy: 0.3,
      },
      // the low wall across the road, two who have finished talking and two who have not
      {
        cast: "youth",
        wear: { hair: CHESTNUT, top: WINE, legs: DENIM, shoe: WHITE },
        move: "seat_a",
        ...round(88.6, BENCH),
        nosy: 0.8,
        still: true,
      },
      {
        cast: "tourist",
        wear: { skin: PALE, hair: FAIR, top: TEAL, legs: SAND, shoe: WHITE },
        move: "seat_b",
        ...round(88.0, BENCH, -0.1),
        nosy: 0.6,
        still: true,
      },
      {
        cast: "jacket",
        wear: { hair: BLACK, top: BLACK, legs: GREY, second: WHITE, shoe: BLACK },
        move: ["chat", "listen+hip"],
        each: 8,
        at: [10.6, 89.4],
        yaw: 1.2,
        nosy: 0.4,
      },
      {
        cast: "woman",
        wear: { hair: CHESTNUT, top: CAMEL, shoe: BROWN },
        move: ["listen+clasp", "chat"],
        each: 8,
        at: [11.8, 89.85],
        yaw: -1.9,
        nosy: 0.5,
      },
      {
        cast: "jacket",
        wear: { skin: TAWNY, hair: BLACK, top: [0.03, 0.03, 0.036], legs: BLACK, second: GREY, shoe: BLACK },
        kit: "roses",
        move: "sell+bunch",
        at: [16.4, 92.4],
        yaw: -1.2,
        nosy: 1,
      },
      {
        cast: "girl",
        wear: { skin: PALE, hair: FAIR, top: SKY, legs: BLACK, shoe: WHITE, second: RUST },
        kit: "camera",
        move: "photo",
        at: [4.2, 89.6],
        yaw: 2.9,
        nosy: 0.3,
      },
      {
        cast: "tourist",
        wear: { hair: CHESTNUT, top: RUST, legs: SAND, shoe: WHITE },
        move: ["lookup+pocket", "point"],
        each: 9,
        at: [5.5, 88.9],
        yaw: 3.1,
        nosy: 0.5,
      },
      // round the corner, where the wall is broken: a family that has stopped being a row. Two of them shoulder to shoulder, one with the camera, and she has turned her back on the arches to tell them it is late
      {
        cast: "tourist",
        wear: { hair: BLACK, top: WHITE, legs: DENIM, shoe: BROWN },
        kit: "camera",
        move: "photo",
        at: [92.3, 51.1],
        yaw: -2.2,
        nosy: 0.4,
      },
      {
        cast: "youth",
        wear: { skin: PALE, hair: FAIR, top: NAVY, legs: SAND, shoe: WHITE },
        move: "point",
        at: [94.5, 51.5],
        yaw: -2.35,
        nosy: 0.5,
      },
      {
        cast: "big",
        wear: { skin: PALE, hair: FAIR, top: DENIM, legs: DENIM, second: WHITE, shoe: BROWN },
        move: "lookup+pocket",
        at: [94.85, 50.85],
        yaw: -1.75,
        nosy: 0.5,
      },
      {
        cast: "lady",
        wear: { skin: PALE, hair: SILVER, top: [0.09, 0.14, 0.12], shoe: BLACK },
        move: "wait+pocket",
        at: [96.7, 49.9],
        yaw: -0.95,
        nosy: 0.9,
      },
      {
        cast: "suit",
        wear: { hair: BLACK, top: NAVY, legs: NAVY, second: WHITE, shoe: BLACK },
        kit: "phone",
        move: "phone",
        at: [101.8, 59.4],
        yaw: -2.6,
        nosy: 0.3,
      },
      {
        cast: "girl",
        wear: { skin: TAWNY, hair: BLACK, top: [0.34, 0.24, 0.04], legs: BLACK, shoe: WHITE, second: BLACK },
        move: ["chat", "listen"],
        each: 8,
        at: [103.0, 60.4],
        yaw: -2.3,
        nosy: 0.5,
      },
      // the terrace: elbows, a last picture
      {
        cast: "man",
        wear: { hair: CHESTNUT, top: OLIVE, legs: DENIM, shoe: BROWN },
        move: "lookup+shade",
        at: [15.2, 160.5],
        yaw: 3.05,
        nosy: 0.5,
      },
      {
        cast: "woman",
        wear: { skin: PALE, hair: FAIR, top: GREY, shoe: BLACK },
        kit: "camera",
        move: "photo",
        at: [14.1, 160.55],
        yaw: 3.25,
        nosy: 0.4,
      },
      {
        cast: "jacket",
        wear: { hair: SILVER, top: BROWN, legs: GREY, second: CREAM, shoe: BLACK },
        move: ["point", "listen"],
        each: 9,
        at: [-15, 160.4],
        yaw: 3.0,
        nosy: 0.3,
      },
      {
        cast: "girl",
        wear: { hair: BLACK, top: TEAL, legs: GREY, shoe: WHITE, second: SAND },
        move: ["listen", "lookup"],
        each: 9,
        at: [-14.0, 160.9],
        yaw: 3.3,
        nosy: 0.6,
      },
      // close to the road, on the paving: one more picture, and two who argue about which arch it was
      {
        cast: "tourist",
        wear: { hair: BLACK, top: OLIVE, legs: DENIM, shoe: WHITE },
        kit: "camera",
        move: "photo",
        ...round(99, 23.4, 0.1),
        nosy: 0.3,
      },
      {
        cast: "man",
        wear: { skin: PALE, hair: SILVER, top: NAVY, legs: SAND, shoe: BROWN },
        move: ["point", "lookup"],
        each: 9,
        ...round(77.4, 23.9, 0.2),
        nosy: 0.4,
      },
      {
        cast: "woman",
        wear: { hair: CHESTNUT, top: WINE, shoe: BLACK },
        move: ["lookup", "listen"],
        each: 9,
        ...round(76.7, 24.0, -0.3),
        nosy: 0.6,
      },
      // and on the bench, sitting close
      {
        cast: "girl",
        wear: { skin: PALE, hair: BLACK, top: CREAM, legs: BLACK, shoe: WHITE, second: BROWN },
        move: "seat_a",
        ...round(80.6, BENCH, 0.25),
        nosy: 0.5,
        still: true,
      },
      {
        cast: "youth",
        wear: { skin: TAWNY, hair: BLACK, top: GREY, legs: DENIM, shoe: BLACK },
        move: "seat_b",
        ...round(80.1, BENCH, -0.25),
        nosy: 0.5,
        still: true,
      },
    ],
    crowd: [
      // a night tour: she has her back to the arches because she has seen them, they do not look at her for the same reason
      {
        cast: "woman",
        wear: { hair: CHESTNUT, top: RUST, shoe: BLACK },
        move: ["point", "chat"],
        each: 7,
        ...round(104, 7.2, Math.PI - 0.2),
      },
      {
        cast: "elder",
        wear: { skin: PALE, hair: SILVER, top: SAND, legs: GREY, second: CAMEL, shoe: BROWN },
        move: ["listen", "lookup"],
        each: 9,
        ...round(105.3, 9.5, -0.35),
      },
      { cast: "lady", wear: { skin: PALE, hair: FAIR, top: TEAL, shoe: BLACK }, move: "lookup+hip", ...round(104.7, 9.9, -0.1) },
      {
        cast: "tourist",
        wear: { hair: BLACK, top: WHITE, legs: SAND, shoe: WHITE },
        move: ["lookup", "listen"],
        each: 8,
        ...round(104.0, 9.3, 0.1),
      },
      {
        cast: "big",
        wear: { skin: PALE, hair: FAIR, top: SKY, legs: DENIM, second: WHITE, shoe: BROWN },
        move: "arms",
        ...round(103.3, 9.9, 0.2),
      },
      {
        cast: "girl",
        wear: { skin: TAWNY, hair: BLACK, top: CAMEL, legs: BLACK, shoe: WHITE, second: BLACK },
        kit: "camera",
        move: "photo",
        ...round(102.6, 9.2, 0.45),
      },
      // further along, friends who cannot decide where to eat
      {
        cast: "jacket",
        wear: { hair: CHESTNUT, top: OLIVE, legs: DENIM, second: WHITE, shoe: BROWN },
        move: ["chat", "listen+clasp"],
        each: 8,
        ...round(70.2, 9.4, 1.4),
      },
      {
        cast: "youth",
        wear: { skin: DARKER, hair: BLACK, top: WHITE, legs: BLACK, shoe: WHITE },
        move: ["listen+pocket", "chat"],
        each: 8,
        ...round(69.5, 9.7, -1.5),
      },
      {
        cast: "girl",
        wear: { skin: PALE, hair: FAIR, top: BLACK, legs: DENIM, shoe: WHITE, second: SAND },
        kit: "phone",
        move: "phone",
        ...round(69.8, 10.5, 0.2),
      },
      {
        cast: "suit",
        wear: { hair: GREY, top: GREY, legs: GREY, second: WHITE, shoe: BLACK },
        move: "lookup+pocket",
        ...round(57.2, 9.2, 0.1),
      },
      { cast: "woman", wear: { skin: PALE, hair: BLACK, top: NAVY, shoe: BLACK }, move: "arms", ...round(56.6, 9.5, -0.2) },
      {
        cast: "man",
        wear: { skin: OLD, hair: SILVER, top: BROWN, legs: BLACK, shoe: BROWN },
        move: ["wait", "lookup"],
        each: 10,
        ...round(122.5, 9.0, 0.2),
      },
      { cast: "tourist", wear: { hair: CHESTNUT, top: TEAL, legs: DENIM, shoe: WHITE }, move: "point", ...round(121.8, 9.4, 0.0) },
      // on the other pavement, where the ramps come down: people who have had dinner and are in no hurry to go home
      {
        cast: "man",
        wear: { hair: BLACK, top: NAVY, legs: SAND, shoe: BROWN },
        move: ["chat", "listen+pocket"],
        each: 9,
        ...round(151.2, 35.0, 1.1),
      },
      {
        cast: "woman",
        wear: { skin: PALE, hair: CHESTNUT, top: RUST, shoe: BLACK },
        move: ["listen+hip", "chat"],
        each: 9,
        ...round(150.7, 35.3, -1.6),
      },
      {
        cast: "youth",
        wear: { skin: TAWNY, hair: BLACK, top: GREY, legs: BLACK, shoe: WHITE },
        move: ["lookup", "wait"],
        each: 8,
        ...round(150.3, 34.6, 0.1),
      },
      { cast: "lady", wear: { skin: PALE, hair: SILVER, top: CAMEL, shoe: BLACK }, move: "lookup+shade", ...round(163.0, 34.2, -0.1) },
      {
        cast: "elder",
        wear: { skin: PALE, hair: SILVER, top: OLIVE, legs: GREY, second: SAND, shoe: BROWN },
        move: ["point", "lookup+hip"],
        each: 10,
        ...round(162.5, 34.5, 0.3),
      },
      {
        cast: "girl",
        wear: { skin: PALE, hair: FAIR, top: WHITE, legs: DENIM, shoe: WHITE, second: BLACK },
        kit: "phone",
        move: "phone",
        ...round(31.4, 34.8, 2.2),
      },
      {
        cast: "jacket",
        wear: { hair: CHESTNUT, top: BLACK, legs: DENIM, second: GREY, shoe: BROWN },
        move: ["arms", "wait"],
        each: 9,
        ...round(30.9, 35.1, -0.4),
      },
      {
        cast: "tourist",
        wear: { hair: FAIR, top: SKY, legs: SAND, shoe: WHITE },
        move: ["lookup+hip", "point"],
        each: 8,
        ...round(30.3, 34.5, 0.0),
      },
      // the rest of the square, where nobody passes with a scooter: an evening is made of people who are only shapes
      ...knot(111.5, 30, 3, 1),
      ...knot(121, 15, 4, 2),
      ...knot(106, 12, 2, 3),
      ...knot(128, -8, 3, 4),
      ...knot(114, -14, 2, 5),
      ...knot(137, 12, 2, 6),
      ...knot(118.5, 33.5, 2, 7),
      ...[
        [72, 33.4, 3],
        [65.5, 34.2, 2],
        [92.5, 33.8, 4],
        [113, 26.8, 2],
      ].flatMap(([d, off, n], i) => knot(...round(d, off).at, n, 8 + i)),
    ],
    // two bicycles where the day arrives
    bikes: BIKES,
  }),
};
