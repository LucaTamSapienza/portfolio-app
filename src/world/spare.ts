// What a street can do without, told once to who draws it and to who packs it (tools/assets). No imports: both can read it.

/** Greenery and small things that a phone does not draw: names of pieces. */
export const BARE = /^(yard_|weed|grass|dry|tall|straw|washing|buzzer|letterbox|meter|pot|bottle|bag|crate|antenna|dish|modillion|cellar|aircon|netpost|chimney|sheet|porch|skin_|litter)|^hedge\d.?(x|end)$/;
/** Walls come twice, aged brick by brick (`rich_…`) and plain (`lite_…`). Far mountains with trees on them (`farb…`), like the aged walls, never reach a phone. */
export const RICH = /^rich_/, LITE = /^lite_/, STAY = /^(farb|rich)/;
/** An aged wall with this many triangles is worth them only to whoever rides past it: its plain twin stands in for it from `PAST` metres,
 *  and it travels by itself (`still_near.glb`), after the first picture. */
export const HEAVY = 40_000, PAST = 120;
export const called = (name: string) => name.split("|")[0].replace(/^(rich|lite)_/, "");
/** The walls that weigh that much, given the triangles of each piece of the street. */
export function heavy(pieces: Iterable<readonly [name: string, triangles: number]>): Set<string> {
  const w = new Map<string, number>(); for (const [n, t] of pieces) if (RICH.test(n)) w.set(called(n), (w.get(called(n)) ?? 0) + t);
  return new Set([...w].filter(([, t]) => t > HEAVY).map(([n]) => n));
}
