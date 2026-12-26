import { BARE } from "../../src/world/spare.ts";

// What becomes of each file on its way to the visitor. The first line that matches wins.
// Versions of a texture: `soft` (baked light at half the side), `full`, `half`, `quarter` and `eighth` (its own smaller mips, nothing is lost), `mini` (64 pixels, for what
// nobody sees yet). `desk` and `phone` say which one comes before the ride and which one stays.
// The rule for what comes at first: from the saddle, in the first seconds, nobody could tell.
export const TEXTURES = [
  // baked light is smooth: six by six blocks instead of four by four, half the bytes and no difference to the eye
  { on: /^levels\/.*\/light\.ktx2$|^sets\/.*\/light.*\.ktx2$/, hdr: 500, desk: ["soft", "full"], phone: ["soft", "full"] },
  { on: /^levels\/.*\/marks\.ktx2$/, desk: ["half", "full"], phone: ["eighth", "half"] },
  { on: /^levels\/.*\/road\.ktx2$/, desk: ["half", "full"], phone: ["half", "half"] },
  { on: /^tex\/sky_/, desk: ["half", "full"], phone: ["half", "half"] },
  // the road is the first thing that gets sharp: see the order in src/core/pack.ts
  { on: /^tex\/(asphalt|sampietrini)_[cn]\.ktx2$/, desk: ["half", "full"], phone: ["quarter", "half"] },
  { on: /^tex\/macro\.ktx2$/, desk: ["half", "full"], phone: ["half", "half"] },
  // the clothes for walking are in the bag until he gets off
  { on: /^actors\/luca\w*\/walk_/, desk: ["mini", "full"], phone: ["mini", "half"] },
  // his face is behind him and inside a helmet
  { on: /^actors\/luca\w*\/(skin|eye|sneaker)/, desk: ["half", "full"], phone: ["quarter", "half"] },
  { on: /^actors\//, desk: ["half", "full"], phone: ["quarter", "half"] },
  { on: /^(colosseum|minerva|mural|sets)\//, desk: ["half", "full"], phone: ["half", "half"] },
  { on: /^(tex\/leaves|props\/leaf_c)\.ktx2$/, desk: ["quarter", "full"], phone: ["eighth", "half"] },
  // bumps are the last thing anybody misses
  { on: /^(tex|props)\/.*(_n|normal|orm)\.ktx2$/, desk: ["quarter", "full"], phone: ["eighth", "half"] },
  // what is written on walls and on the ground is read from close
  { on: /^tex\/decals/, desk: ["half", "full"], phone: ["quarter", "half"] },
  // the first seconds are ridden on a stamp a quarter of the side; before the first bend the good one is there
  { on: /./, desk: ["quarter", "full"], phone: ["quarter", "half"] },
];
/** Models made of a part to leave with and a part for close up, which comes later under another name. */
export const SPLIT = [
  { on: /^props\/trees\.glb$/, near: /_lod0$/, name: "props/trees_near.glb" },
  {
    on: /^props\/street\.glb$/,
    near: (name, all) => all.includes(`${name}_lod1`),
    name: "props/street_near.glb",
    /** All its shapes sit in one block of points. */ shared: true,
  },
];
/** Models that arrive straight from Blender. */
export const RAW = /^vehicles\//;
/** Bodies: vertices stay as they are and where they are, only the last digits go. */
export const BODIES = /^actors\//;
/** The still part of a street: whole, without what a phone does not draw, and the heavy walls that travel by themselves under another name (see src/world/spare.ts). */
export const STREET = { on: /^levels\/.*\/still\.glb$/, near: "still_near.glb" };
/** The pieces that repeat along it: a phone gets those it draws. */
export const PIECES = /^levels\/.*\/parts\.glb$/;
/** Pictures that are not KTX2: phones get them at half the side, computers leave with those too. */
export const PICTURES = /^(vehicles|actors|tex\/fabric)\/.*\.webp$/;
/** Loaded by the page itself: whoever wants the good version asks again once somebody rides. The same list is in src/core/pack.ts. */
export const LONE = /^tex\/fabric\/|\.png$/;
/** The light of the air, a colour every metre: one part in a hundred is enough. */
export const AIR = /^levels\/.*\/probes\.bin$/;
/** Tables of numbers, one row per thing. What a phone does not draw is sent to it as empty rows. Places of windows, pipes and lamps: x y z yaw and three sizes as floats, a colour, six colours of light. */
export const TABLES = [
  { on: /^levels\/.*\/instances\.bin$/, row: 56, floats: [2048, 2048, 2048, 8192, 4096, 4096, 4096], lights: [8, 14], drop: BARE },
];
/** Pictures that a computer too leaves with at a quarter of the side: the back of a cat, seen from a metre and a half. */
export const FUR = /^actors\/lulu\//;
