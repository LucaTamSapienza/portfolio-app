// The other side of the road: where somebody coming the other way drives, from the tunnel at the end to where he leaves the picture.
// Nothing here needs a screen, so a test can drive it and look for walls.
import { Route, type P2 } from "./layout.ts";
import type { PlaceMap } from "./map.ts";

export interface Lane {
  /** Road it follows, and metres from its middle to the middle of the lane. */ road: string;
  side: number;
  /** Out of the tunnel at the far end, or from this point of the road (metres along z). */ from: "exit" | number;
  to: "entry" | number;
  /** He turns off here: another road, driven backwards or not. */ then?: { road: string; back: boolean; side: number; upTo: number };
}
const LANES: Record<string, Lane> = {
  borgata: { road: "main", side: 1.68, from: 236, to: 0.4, then: { road: "loop", back: true, side: -0.2, upTo: 95 } },
  martes: { road: "viale", side: 1.85, from: "exit", to: "entry" },
};
/** A line `side` metres to the left of a road, driven towards smaller distances. */
export function otherLane(map: PlaceMap): Route | null {
  const L = LANES[map.plan.name];
  if (!L) return null;
  const road = map.plan.roads.find((r) => r.id === L.road)!,
    out: P2[] = [],
    beside = (pts: [number, number, number][], i: number, side: number): P2 => {
      const a = pts[Math.max(0, i - 1)],
        b = pts[Math.min(pts.length - 1, i + 1)],
        l = Math.hypot(b[0] - a[0], b[2] - a[2]) || 1;
      return [pts[i][0] + ((b[2] - a[2]) / l) * side, pts[i][2] - ((b[0] - a[0]) / l) * side];
    };
  const hole = (id: "entry" | "exit") => {
    const m = map.mouths[id],
      line = m.bore.line(0, m.bore.length, id === "entry" ? -L.side : L.side);
    return line;
  };
  const { exit, entry } = map.mouths,
    zs = road.pts.map((p) => p[2]),
    top = L.from === "exit" ? exit.portal.z - 4 : L.from,
    end = L.to === "entry" ? entry.portal.z + 4 : L.to;
  if (L.from === "exit") out.push(...[...hole("exit")].reverse());
  for (let i = road.pts.length - 1; i >= 0; i--) if (zs[i] < top && zs[i] > end) out.push(beside(road.pts, i, L.side));
  if (L.to === "entry") out.push(...hole("entry"));
  if (L.then) {
    const t = map.plan.roads.find((r) => r.id === L.then!.road)!,
      pts = L.then.back ? [...t.pts].reverse() : t.pts;
    let far = 0;
    for (let i = 3; i < pts.length && far < L.then.upTo; i++) {
      far += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][2] - pts[i - 1][2]);
      if (far > 8) out.push(beside(pts, i, -L.then.side));
    }
  }
  // round the corners: nobody turns a wheel on the spot
  const even: P2[] = [],
    r = new Route(out);
  for (let s = 0; s <= r.length; s += 1) {
    const p = r.at(s);
    even.push([p.x, p.z]);
  }
  for (let k = 0; k < 16; k++)
    for (let i = 1; i < even.length - 1; i++)
      for (const c of [0, 1]) even[i][c] = even[i][c] * 0.5 + (even[i - 1][c] + even[i + 1][c]) * 0.25;
  return new Route(even);
}
