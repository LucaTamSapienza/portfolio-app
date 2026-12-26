// Night. You come out on the terrace above, see it whole, then ride down and along the arches.
import { Place, along } from "../lib.mjs";
const p = new Place("colosseo");
p.sky({ hdri: "st_peters_square_night", sunToward: [0.4, 0.6], sunElevation: -20, time: "night" });
const A = 94,
  B = 78;
const E = (deg, off = 0) => {
  const t = (deg * Math.PI) / 180;
  const c = Math.cos(t),
    s = Math.sin(t);
  const n = Math.hypot(c / A, s / B);
  return [A * c + (off * c) / A / n, B * s + (off * s) / B / n];
};
const ring = (from, to, off, y, step = 10) => {
  const out = [];
  for (let d = from; from < to ? d <= to : d >= to; d += from < to ? step : -step) out.push([...E(d, off), y]);
  return out;
};
/** Angle of a bay: they stand at equal steps along the wall, not at equal angles. The same rule as src/world/colosseum.ts. */
const angle = (() => {
  const n = 7200,
    s = [0];
  for (let i = 1; i <= n; i++) {
    const [a, b] = [i - 1, i].map((k) => E((k / n) * 360));
    s.push(s[i - 1] + Math.hypot(a[0] - b[0], a[1] - b[1]));
  }
  return (bay) => {
    const v = (bay / 80) * s[n];
    let i = 0;
    while (s[i + 1] < v) i++;
    return ((i + (v - s[i]) / (s[i + 1] - s[i])) / n) * 360;
  };
})();
/** What is left of the outer wall, first and last bay. The cut has to fall inside the picture you sit in front of, with the lower ring behind it. */
const TALL = [12, 41];

/** How far from the ring the parapets begin. */
const END = 45;
// a ramp that climbs while it is still open on the square folds the cobbles like a wet blanket. It stays level with the square until
// its parapet begins, and only from there it goes up: `d` metres from the ring, `was` the height of the long slope it joins further on
const climb = (d, was) => {
  const k = Math.max(0, d - END),
    line = 0.084 * (k < 10 ? (k * k) / 20 : k - 5),
    a = Math.max(0, Math.min(1, 0.5 + (was - line) / 1.2));
  return k === 0 ? 0 : Math.max(0, was + (line - was) * a - 0.6 * a * (1 - a) * Math.min(1, k / 30));
};
p.road("anello", { width: 9, surface: "sampietrini", walkL: 0, walkR: 0, pts: ring(168, 12, 15, 0) });
p.road("salita_o", {
  profile: (s, y, L) => climb(L - s, y),
  width: 6.4,
  surface: "sampietrini",
  walkL: 1.6,
  pts: [
    [-44, 163, 8.2],
    [-72, 156, 7.6],
    [-101, 137, 5.6],
    [-119, 106, 3],
    [-120, 70, 0.9],
    [-113, 40, 0.1],
    [...E(162, 15), 0],
  ],
});
p.road("salita_e", {
  profile: climb,
  width: 6.4,
  surface: "sampietrini",
  walkL: 1.6,
  pts: [
    [...E(18, 15), 0],
    [116, 42, 0.1],
    [124, 72, 0.9],
    [121, 108, 3],
    [103, 138, 5.6],
    [76, 156, 7.6],
    [46, 163, 8.2],
  ],
});
p.road("terrazza", {
  width: 7.5,
  surface: "sampietrini",
  walkL: 1.6,
  walkR: 0,
  pts: [
    [46, 163, 8.2],
    [0, 166, 8.4],
    [-44, 163, 8.2],
  ],
});
p.road("arrivo", {
  width: 7,
  surface: "asphalt",
  walkL: 1.5,
  walkR: 1.5,
  pts: [
    [30, 240, 9],
    [30, 206, 9],
    [27, 186, 8.7],
    [18, 172, 8.45],
    [2, 166, 8.4],
  ],
});
p.road("uscita", {
  width: 7,
  surface: "asphalt",
  walkL: 1.5,
  walkR: 1.5,
  pts: [
    [-2, 166, 8.4],
    [-20, 172, 8.45],
    [-29, 186, 8.7],
    [-32, 206, 9],
    [-32, 240, 9],
  ],
});
// a floor of cobbles right up to the step of the monument, and three beds of grass in it: from the terrace they are what tells how far away the arches are
const arc = (a, b, off) => {
    const n = Math.max(1, Math.round((b - a) / 3));
    return Array.from({ length: n + 1 }, (_, i) => E(a + ((b - a) * i) / n, off));
  },
  band = (from, to, near, far) => [...arc(from, to, near), ...arc(from, to, far).reverse()].map(([x, z]) => [x, z]),
  BEDS = [
    [54, 81],
    [87, 114],
    [120, 144],
  ],
  LAWN = [24, 33.5];
p.square("plaza", "sampietrini", band(8, 173, 5.6, LAWN[0])).square("rim", "sampietrini", band(8, 173, LAWN[1], 36.5));
[8, ...BEDS.flat(), 173].forEach(
  (d, i, l) => i % 2 === 0 && p.square(`gap${i}`, "sampietrini", band(d, l[i + 1], LAWN[0] - 0.1, LAWN[1] + 0.1)),
);
/** In the meadow, what is left of the school where gladiators trained: half of a small ring of brick, with the cells round it, dug out and left there. */
const RUIN = { x: 4, z: 142.5, inner: 10.5, outer: 15.5, from: 196, to: 344, floor: -0.5 },
  round = (r, a, b) =>
    Array.from({ length: 25 }, (_, i) => {
      const t = ((a + ((b - a) * i) / 24) * Math.PI) / 180;
      return [RUIN.x + r * Math.cos(t), RUIN.z + r * Math.sin(t)];
    });
// people have walked there before any gardener decided where: along the bench, down to the ruins and in circles inside them, across the corner. Trodden grass, not a road: [half a width, points]
p.zone("ruin", RUIN);
p.zone("trod", {
  lines: [
    [0.8, arc(48, 131, 41.4)],
    [
      0.75,
      [
        [4.4, 117],
        [3.6, 121],
        [4.6, 125],
        [4, 130],
        [3.4, 136],
      ],
    ],
    [2.4, round(6.2, 205, 335)],
    [
      0.55,
      [
        [-32.5, 114],
        [-28, 119],
        [-24, 124.5],
        [-20.5, 128],
        [-14, 128.5],
        [-6, 125],
        [3.8, 122.5],
      ],
    ],
    [
      0.6,
      [
        [56, 104],
        [50, 112],
        [41, 119],
        [30, 126],
        [24, 134],
      ],
    ],
  ],
});
BEDS.forEach(([a, b], i) => p.square(`bed${i}`, "grass", band(a, b, LAWN[0], LAWN[1])));
// past the barriers the paving goes on round the monument, out of sight. Stopped there it ended in two ruled lines in the middle of a field
const ROUND = [-30, 211],
  RIM = 36.5;
p.square("round_e", "sampietrini", band(ROUND[0], 8.1, 5.6, RIM)).square("round_w", "sampietrini", band(172.9, ROUND[1], 5.6, RIM));
p.walk(band(ROUND[0], 30, RIM, RIM + 1.6)).walk(band(151, ROUND[1], RIM, RIM + 1.6));
// where two edges meet a mason turns the kerb round a wheel three and a half metres wide, and the pavement goes round with it. Lines run with the pavement on their left
const TURN = 3.5,
  KERBS = [],
  line = (id, off, a = 0, b = p.curves[id].length) => {
    const n = Math.ceil((b - a) / 0.5);
    return Array.from({ length: n + 1 }, (_, i) => {
      const q = along(p.curves[id], a + ((b - a) * i) / n, off);
      return [q.x, q.z];
    });
  };
const cross = (A, B) => {
  for (let i = 1; i < A.length; i++)
    for (let j = 1; j < B.length; j++) {
      const [a, b, c, d] = [A[i - 1], A[i], B[j - 1], B[j]],
        ux = b[0] - a[0],
        uz = b[1] - a[1],
        vx = d[0] - c[0],
        vz = d[1] - c[1],
        k = ux * vz - uz * vx;
      if (Math.abs(k) < 1e-9) continue;
      const s = ((c[0] - a[0]) * vz - (c[1] - a[1]) * vx) / k,
        t = ((c[0] - a[0]) * uz - (c[1] - a[1]) * ux) / k;
      if (s >= 0 && s <= 1 && t >= 0 && t <= 1) return { at: [a[0] + ux * s, a[1] + uz * s], i: i - 1 + s, j: j - 1 + t };
    }
  throw new Error("two kerbs that never meet");
};
/** `edge(off)` and `next(off)`: the two edges, moved `off` metres into the pavement. Returns the kerb, from the first to the second. */
const corner = (id, edge, next) => {
  const P = cross(edge(0), next(0)).at,
    M = cross(edge(TURN), next(TURN)).at,
    foot = (l) => l.reduce((a, q) => (Math.hypot(q[0] - M[0], q[1] - M[1]) < Math.hypot(a[0] - M[0], a[1] - M[1]) ? q : a)),
    [a0, a1] = [edge(0), next(0)].map((l) => {
      const f = foot(l);
      return Math.atan2(f[1] - M[1], f[0] - M[0]);
    }),
    turn = Math.atan2(Math.sin(a1 - a0), Math.cos(a1 - a0)),
    n = Math.max(6, Math.ceil(Math.abs(turn) * 9));
  const arc_ = (r) =>
      Array.from({ length: n + 1 }, (_, i) => {
        const a = a0 + (turn * i) / n;
        return [M[0] + r * Math.cos(a), M[1] + r * Math.sin(a)];
      }),
    kerb = arc_(TURN),
    core = P.map((v, k) => v + (v - kerb[n >> 1][k]) * 0.02);
  p.square(`turn_${id}`, "sampietrini", [core, ...kerb]).walk([...kerb, ...arc_(TURN - 1.6).reverse()]);
  return kerb;
};
const tEdge = (off) => line("terrazza", 3.75 + off),
  dense = (l) =>
    l.flatMap((q, i) => {
      if (!i) return [q];
      const a = l[i - 1],
        n = Math.max(1, Math.ceil(Math.hypot(q[0] - a[0], q[1] - a[1]) / 0.5));
      return Array.from({ length: n }, (_, k) => [a[0] + ((q[0] - a[0]) * (k + 1)) / n, a[1] + ((q[1] - a[1]) * (k + 1)) / n]);
    }),
  rimE = (off) => dense(arc(-30, 60, RIM + off)),
  rimW = (off) => dense(arc(120, 211, RIM + off));
{
  const e = corner("arrivo", tEdge, (off) => line("arrivo", -3.5 - off)),
    w = corner("uscita", (off) => line("uscita", -3.5 - off), tEdge),
    re = corner("ring_e", rimE, (off) => line("salita_e", 3.2 + off, 0, 60)),
    rw = corner("ring_w", (off) => line("salita_o", 3.2 + off, 100), rimW),
    from = (l, q) =>
      l.slice(l.reduce((b, v, i) => (Math.hypot(v[0] - q[0], v[1] - q[1]) < Math.hypot(l[b][0] - q[0], l[b][1] - q[1]) ? i : b), 0) + 1);
  KERBS.push(e, w, [...rimE(0).slice(0, rimE(0).length - from(rimE(0), re[0]).length - 1), ...re], [...rw, ...from(rimW(0), rw.at(-1))]);
  // the ramps come up to the terrace a little askew: the wedge between the two is stone and pavement too
  for (const [k, a, sa, b, sb, wa, wb] of [
    ["e", "salita_e", p.curves.salita_e.length, "terrazza", 0, 3.2, 3.75],
    ["o", "terrazza", p.curves.terrazza.length, "salita_o", 0, 3.75, 3.2],
  ]) {
    const q = (id, s, off) => {
        const v = along(p.curves[id], s, off);
        return [v.x, v.z];
      },
      A = q(a, sa, wa),
      B = q(b, sb, wb);
    p.square(`elbow_${k}`, "sampietrini", [q(a, sa, 0), A, B, q(b, sb, 0)]).walk([A, q(a, sa, wa + 1.6), q(b, sb, wb + 1.6), B]);
    KERBS.push([A, B]);
  }
}
p.zone("kerbs", { lines: KERBS.map((l) => l.map((q) => q.map((v) => Math.round(v * 1000) / 1000))) });
/** Metres along the two asphalt streets where the cobbles take over: square to the street, behind a row of slabs. */
p.zone("sills", { arrivo: [p.curves.arrivo.length - 23, 1], uscita: [25, -1] });
p.zone("beds", { spans: BEDS, near: LAWN[0], far: LAWN[1] });
p.height(ring(0, 350, 4, 0));
p.height(ring(0, 350, -14, 0));

// the building itself is a mesh of its own: here it is only something you cannot ride through. The step of its pavement keeps the wheels off
const oval = ring(0, 354, 6.3, 0, 6);
oval.forEach((a, i) => p.segment(a, oval[(i + 1) % oval.length]));
p.out.colosseum = {
  a: A,
  b: B,
  arches: 80,
  height: 48.5,
  outerFrom: Math.round(angle(TALL[0]) * 10) / 10,
  outerTo: Math.round(angle(TALL[1]) * 10) / 10,
};

// towards the monument a low parapet all the way, so that going down is a tracking shot; towards the hill the high wall that holds it
const L0 = p.curves.salita_o.length,
  L1 = p.curves.salita_e.length,
  west = p.offsetLine("salita_o", "R", 13, L0 - END, 0.5),
  east = p.offsetLine("salita_e", "R", END, L1 - 13, 0.5),
  brow = [
    [46, 156.7],
    [26, 158.6],
    [0, 159.6],
    [-26, 158.6],
    [-46, 156.7],
  ];
p.wall({ id: "muretto", pts: brow, h: 0.75, thick: 0.5, style: "travertine" });
p.wall({ pts: [brow.at(-1), ...west], h: 0.8, thick: 0.42, style: "travertine" }).wall({
  pts: [...east, brow[0]],
  h: 0.8,
  thick: 0.42,
  style: "travertine",
});
// cobbles go on under the parapets, or a line of nothing shows between the road and the wall
const strip = (id, a, b, near, far) => {
  const n = Math.ceil((b - a) / 14);
  for (let i = 0; i < n; i++) {
    const u = a + ((b - a) * i) / n,
      v = a + ((b - a) * (i + 1)) / n + 0.2;
    p.square(`foot_${id}${i}`, "sampietrini", [...p.offsetLine(id, "R", u, v, near), ...p.offsetLine(id, "R", u, v, far).reverse()]);
  }
};
strip("salita_o", 9, L0 - END - 0.2, -0.3, 0.75);
strip("salita_e", END, L1 - 9, -0.3, 0.75);
[
  [brow[0], [46, 162], [58, 160.5], p.offsetLine("salita_e", "R", L1 - 14, L1 - 13, 0.4)[0]],
  [brow.at(-1), p.offsetLine("salita_o", "R", 13, 14, 0.4)[0], [-56, 160.5], [-44, 162]],
  ...brow.slice(1).map((b, i) => [brow[i], b, [b[0], 162], [brow[i][0], 162]]),
].forEach((q, i) => p.square(`brow${i}`, "sampietrini", q));
p.wall({ pts: [[-39, 172], [-43.5, 169], [-49, 167.1], ...p.offsetLine("salita_o", "L", 12, L0 - 26, 0.1)], h: 3, style: "tuff" });
p.wall({ pts: [...p.offsetLine("salita_e", "L", 26, L1 - 12, 0.1), [49, 167.1], [43.5, 169], [38, 172]], h: 3, style: "tuff" });
const away = (line, x, z) => {
  let best = [1e9, 0];
  for (let i = 1; i < line.length; i++) {
    const [a, b] = [line[i - 1], line[i]],
      dx = b[0] - a[0],
      dz = b[1] - a[1],
      f = Math.max(0, Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz || 1))),
      d = Math.hypot(a[0] + dx * f - x, a[1] + dz * f - z);
    if (d < best[0]) best = [d, line === rim ? Y[i - 1] + (Y[i] - Y[i - 1]) * f : 0];
  }
  return best;
};
const rim = [...east, ...brow, ...west],
  crest = (id, s) => {
    const c = p.curves[id].pts;
    return c[Math.max(0, Math.min(c.length - 1, Math.round(s / p.curves[id].step)))][2];
  };
/** Metres from the wall of the monument. */
const off = (x, z) => {
  const t = Math.atan2(z / B, x / A),
    e = E((t * 180) / Math.PI);
  return Math.hypot(x, z) - Math.hypot(...e);
};
const Y = [
  ...east.map((_, i) => crest("salita_e", END + ((L1 - 13 - END) * i) / (east.length - 1))),
  8.2,
  8.3,
  8.4,
  8.3,
  8.2,
  ...west.map((_, i) => crest("salita_o", 13 + ((L0 - 13 - END) * i) / (west.length - 1))),
];
const holds = [p.offsetLine("salita_o", "L", 14, L0 - 26, 0.1), p.offsetLine("salita_e", "L", 26, L1 - 16, 0.1)],
  inside = (x, z) => {
    const poly = [...rim, [-104, 40], [0, 0], [104, 40]];
    let c = false;
    for (let i = 0, j = poly.length - 1; i < poly.length; j = i++)
      if (poly[i][1] > z !== poly[j][1] > z && x < ((poly[j][0] - poly[i][0]) * (z - poly[i][1])) / (poly[j][1] - poly[i][1]) + poly[i][0])
        c = !c;
    return c;
  };
/** Below the parapet a bank of grass comes down to a wall at its foot, 1.6 metres high. */
const TOE = 1.5,
  foot = (y) => 2.2 + Math.max(0, y - TOE) * 1.45,
  ease = (k) => k * k * (3 - 2 * k),
  mix = (a, b, k) => a + (b - a) * Math.max(0, Math.min(1, k));
/** The meadow at the foot of the bank: soft lumps, a rise towards the hill, and the ring that the archaeologists dug. Along the bench and the wall it is level. */
const ground = (x, z, toe) => {
  const r = Math.hypot(x - RUIN.x, z - RUIN.z),
    k = ease(mix(0, 1, (off(x, z) - 43) / 5)) * ease(mix(0, 1, (toe - 3) / 3));
  const lump =
    (0.5 + 0.5 * Math.sin(x * 0.19 + 1.3 * Math.sin(z * 0.11))) * (0.5 + 0.5 * Math.sin(z * 0.23 + 1.1 * Math.sin(x * 0.13))) * 0.75;
  return r < RUIN.outer + 5 ? mix(RUIN.floor, lump * k, ease(mix(0, 1, (r - RUIN.inner + 0.8) / 2.5))) : lump * k;
};
p.mould((x, z, y) => {
  if (off(x, z) < 38) return off(x, z) < -6 ? 0 : y * mix(0, 1, (z - 8) / 24); // the square stays flat, and level as a table under the monument and behind the barriers: hollows of a centimetre where nobody looks cost ten thousand triangles
  if (inside(x, z)) {
    const [d, h] = away(rim, x, z),
      f = foot(h),
      low = Math.min(TOE, h * 0.6);
    return d < 1.9
      ? Math.min(h, y)
      : d < f
        ? mix(h, low, ease(Math.min(1, (d - 1.9) / Math.max(0.1, f - 1.9))) * 0.5 + ((d - 1.9) / Math.max(0.1, f - 1.9)) * 0.5)
        : d < f + 1.4
          ? low
          : ground(x, z, d - f);
  }
  // behind the high wall the hill goes on up, with its pines
  const d = Math.min(...holds.map((l) => away(l, x, z)[0])),
    side = Math.min(
      ...["salita_o", "salita_e"].map((id) => {
        const c = p.curves[id].pts;
        return Math.min(...c.map((q) => Math.hypot(q[0] - x, q[1] - z)));
      }),
    );
  return side > 7.2 && d < 40 && z > 40 && z < 172 && !(Math.abs(x) < 60 && z > 158)
    ? y + mix(0, 1, (Math.abs(x) - 60) / 20) * mix(2.6, 0, (d - 6) / 34)
    : y;
});
{
  const toe = [],
    n = rim.length;
  for (let i = 0; i < n; i++) {
    const a = rim[Math.max(0, i - 1)],
      b = rim[Math.min(n - 1, i + 1)],
      l = Math.hypot(b[0] - a[0], b[1] - a[1]),
      nx = -(b[1] - a[1]) / l,
      nz = (b[0] - a[0]) / l;
    if (Y[i] > 1.9) {
      const f = foot(Y[i]) + 2.6;
      toe.push([rim[i][0] + nx * f, rim[i][1] + nz * f]);
    }
  }
  p.toe = toe;
  for (let k = 0; k < 3; k++)
    for (let i = 1; i < toe.length - 1; i++) toe[i] = [0, 1].map((c) => (toe[i - 1][c] + toe[i][c] * 2 + toe[i + 1][c]) / 4);
  p.wall({ id: "toe", pts: toe, h: 1.75, thick: 0.5, style: "tuff" });
}

// a low bench of stone closes the square on the side of the meadow, from one parapet to the other, and the meadow climbs from there
{
  const near = (q) => {
      let b = [1e9, 0];
      for (let d = 10; d < 170; d += 0.5) {
        const e = E(d, 36.9),
          l = Math.hypot(e[0] - q[0], e[1] - q[1]);
        if (l < b[0]) b = [l, d];
      }
      return b[1];
    },
    a = near(east[0]),
    b = near(west.at(-1));
  /* where a ramp opens into the square the cobbles go right up to the end of the wall: no wedge of earth in the bend */ p.square(
    "mouth_e",
    "sampietrini",
    [east[0], E(a + 2, 36.9), E(a + 1, 26), E(20, 17), [116, 42], [123, 66]],
  ).square("mouth_w", "sampietrini", [west.at(-1), [-119, 66], [-113, 40], E(160, 17), E(b - 1, 26), E(b - 2, 36.9)]);
  p.square("meadow", "grass", [...rim, ...arc(a, b, 36.3).reverse()]);
  p.wall({ pts: [east[0], ...arc(a + 2, b - 2, 36.9), west.at(-1)], h: 0.42, thick: 0.46, style: "travertine" });
}

// beyond the two ramps the square is closed by crowd barriers, laid in a bend that turns whoever comes down too fast
const bend = (hold, mid, end) =>
  Array.from({ length: 13 }, (_, i) => {
    const t = i / 12,
      a = (1 - t) ** 2,
      b = 2 * t * (1 - t),
      c = t * t;
    return [0, 1].map((k) => hold[k] * a + mid[k] * b + end[k] * c);
  });
const fences = [
  bend(p.offsetLine("salita_e", "L", 26, 30, 0.1)[0], E(10, 21), E(23, 6.6)),
  bend(p.offsetLine("salita_o", "L", L0 - 26, L0 - 22, 0.1)[0], E(171, 21), E(157, 6.6)),
];
fences.forEach((l) => l.forEach((q, i) => i && p.segment(l[i - 1], q)));
p.zone("barriers", {
  lines: fences,
  step: [
    [74, 83],
    [110, 121],
  ],
});

// who works here at night has to leave the car somewhere: two short rows at the ends of the arches, where the ride has not begun to look up or has stopped,
// and nobody by the kerb where the day arrives. Iron posts keep them off the step of the monument, and the stall that sells water is shut
const by = (type, deg, out, box = [0.9, 2.05], turn = 0) => {
  const [x, z] = E(deg, out),
    [a, b] = [E(deg - 0.5, out), E(deg + 0.5, out)];
  p.prop(type, x, z, Math.atan2(b[0] - a[0], b[1] - a[1]) + turn, { box, /* a phone does without them */ extra: 1 });
};
by("car_hatch_grey", 13.5, 10.4);
by("car_panda_white", 17.4, 10.3, [0.82, 1.75]);
by("car_hatch_blue", 21.3, 10.5, undefined, Math.PI);
by("car_hatch_white", 156.5, 10.3);
by("scooters", 160.2, 10.2, [1, 1.3], Math.PI / 2);
by("car_panda_red", 164, 10.4, [0.82, 1.75], Math.PI);
// two bicycles on the pavement where the day arrives, drawn by src/play/folk.ts. A car stood here, and it was the first thing one saw of the Colosseum
for (const d of [45.6, 48.1]) {
  const q = along(p.curves.arrivo, d, 4.45);
  p.out.colliders.circles.push([Math.round(q.x * 100) / 100, Math.round(q.z * 100) / 100, 0.4]);
}
{
  const posts = [
    [128, 143],
    [38, 50],
    [62, 74],
  ].flatMap(([a, b]) => Array.from({ length: 8 }, (_, i) => E(a + ((b - a) * i) / 7, 7.4)));
  p.zone(
    "posts",
    posts.map((q) => q.map((v) => Math.round(v * 100) / 100)),
  );
  posts.forEach(([x, z]) => p.out.colliders.circles.push([Math.round(x * 100) / 100, Math.round(z * 100) / 100, 0.14]));
}
{
  const [x, z] = E(117, 30.2),
    a = Math.atan2(-x, -z);
  p.zone(
    "kiosk",
    [x, z, a].map((v) => Math.round(v * 1000) / 1000),
  );
  p.out.colliders.boxes.push([Math.round(x * 100) / 100, Math.round(z * 100) / 100, 1.5, 1.2, Math.round(a * 1000) / 1000]);
}

// the people of src/play/crowd.ts: nobody rides through them
for (const [x, z, r] of [
  [7.47, 86.3, 0.7],
  [-46.4, 78.3, 0.9],
  [43.45, 79.15, 0.8],
  [-14.6, 160, 0.7],
])
  p.segment([x - r, z], [x + r, z]).segment([x, z - 0.4], [x, z + 0.4]);

p.row("arrivo", "R", 34, [{ w: 14, set: 0.4, floors: 4, color: "ochre" }], { style: "umbertino", d: 12 });
p.building({
  poly: [
    [21, 236],
    [21, 196],
    [13, 184.5],
    [-15, 184.5],
    [-23, 196],
    [-23, 236],
  ],
  style: "umbertino",
  floors: 4,
  color: "salmon",
  fronts: [0, 1, 2, 3, 4],
  seed: 9,
});
p.wall({
  pts: [
    [36, 240],
    [36, 200],
    [38, 172],
  ],
  h: 4,
  style: "tuff",
}).wall({
  pts: [
    [-38, 240],
    [-38, 200],
    [-39, 172],
  ],
  h: 4,
  style: "tuff",
});

/** Where you sit down: in front of the cut, halfway between two lamps. */
const SEAT = 40;
// in the grass, three metres behind the kerb: any closer and the eye that follows the ride goes through every one of them
p.line("lamp_roman", "anello", "R", 10, 240, 24, 6.2, { r: 0.18 });
p.line("lamp_roman", "terrazza", "R", 46 - SEAT + 10.5, 90, 21, 2.4, { r: 0.18 });
// and on the kerb under the high walls of the two ramps: with nothing but the lanterns behind them, going down was a third of a picture gone black
p.line("lamp_roman", "salita_o", "L", 20, L0 - 38, 25, 0.42, { r: 0.18 }).line("lamp_roman", "salita_e", "L", 40, L1 - 16, 25, 0.42, {
  r: 0.18,
});
// this one is for the last picture: out of the frame on the right, it is what one sees his hand and the cats by
p.prop("lamp_roman", 45.1, 158.1, -1.48, { r: 0.18 });
// and two behind the first house: without it the side that looks at the hill was a black hole cut in the evening
p.prop("lamp_roman", 49.9, 194.2, -1.6, { r: 0.18 }).prop("lamp_roman", 50.7, 201.6, -1.6, { r: 0.18 });
p.line("pine", "salita_o", "L", 24, 130, 15, 8, { jitter: 3 }).line("pine", "salita_e", "L", 40, L1 - 34, 15, 8, { jitter: 3 });
// a few cypresses stand on the side of the hill, where the ramps end: between the road and the monument they were black walls that cut it in two
for (const [x, z] of [
  [-133, 78],
  [-133.5, 84.5],
  [-132, 91.5],
])
  p.prop("cypress", x, z);
for (const [x, z] of [
  [134.5, 78],
  [135, 85],
])
  p.prop("cypress", x, z);

/** The street behind the square: past the monument, before the houses, Rome goes on with its evening. Nobody rides there, and without it the houses stood in a field.
 *  Two bends, one on each side, that go out of sight behind the arches: the middle nobody ever sees. Read by gen/corso.py (road, houses) and by src/play/crowd.ts (cars, shops, a bus). */
{
  const smoothLine = (q) => {
    const out = [];
    for (let i = 0; i < q.length - 1; i++) {
      const [a, b, c, d] = [q[Math.max(0, i - 1)], q[i], q[i + 1], q[Math.min(q.length - 1, i + 2)]],
        n = Math.ceil(Math.hypot(c[0] - b[0], c[1] - b[1]) / 4);
      for (let k = 0; k < n; k++) {
        const t = k / n;
        out.push(
          [0, 1].map(
            (e) =>
              0.5 *
              (2 * b[e] +
                (c[e] - a[e]) * t +
                (2 * a[e] - 5 * b[e] + 4 * c[e] - d[e]) * t * t +
                (3 * b[e] - a[e] - 3 * c[e] + d[e]) * t * t * t),
          ),
        );
      }
    }
    return [...out, q.at(-1)];
  };
  const luck = (n) => {
      const v = Math.sin(n * 91.7 + 4.1) * 43758.5453;
      return v - Math.floor(v);
    },
    r3 = (v) => Math.round(v * 1000) / 1000,
    HALF = 4.2,
    WALK = 3.2,
    lines = [],
    houses = [],
    TINT = ["#b8957a", "#c4a284", "#a9826b", "#bfae98", "#b07f63", "#c9b08f"];
  const W = [
      [-202, 30],
      [-172, 22],
      [-151, 2],
      [-146, -34],
      [-130, -74],
      [-98, -106],
      [-60, -122],
    ],
    E_ = [
      [206, 34],
      [175, 24],
      [153, 2],
      [148, -34],
      [132, -74],
      [100, -106],
      [60, -122],
    ];
  [W, E_].forEach((raw, w) => {
    const l = smoothLine(raw),
      s = [0];
    for (let i = 1; i < l.length; i++) s.push(s[i - 1] + Math.hypot(l[i][0] - l[i - 1][0], l[i][1] - l[i - 1][1]));
    /** `o`: metres from the middle, towards the houses. */ const at = (d, o) => {
        let i = 0;
        while (i < l.length - 2 && s[i + 1] < d) i++;
        const k = (d - s[i]) / (s[i + 1] - s[i]),
          dx = (l[i + 1][0] - l[i][0]) / (s[i + 1] - s[i]),
          dz = (l[i + 1][1] - l[i][1]) / (s[i + 1] - s[i]),
          sg = w ? 1 : -1;
        return { x: l[i][0] + (l[i + 1][0] - l[i][0]) * k + dz * -sg * o, z: l[i][1] + (l[i + 1][1] - l[i][1]) * k + dx * sg * o, dx, dz };
      },
      L = s.at(-1);
    lines.push(l.map((q) => q.map(r3)));
    for (let d = 12, k = 0; d < L - 6; d += 26 + 3 * luck(k + w * 9), k++) {
      const q = at(d, -HALF - 0.7);
      p.prop("lamp_roman", q.x, q.z, 0, { extra: 1 });
    }
    // houses shoulder to shoulder, whole windows wide, and now and then the mouth of a side street
    for (let d = 3, k = w * 40; d < L - 12; k++) {
      const wide = 3 * Math.floor(4 + 4 * luck(k + 0.3)),
        a = at(d, HALF + WALK),
        b = at(Math.min(L, d + wide), HALF + WALK),
        l_ = Math.hypot(b.x - a.x, b.z - a.z),
        ux = (b.x - a.x) / l_,
        uz = (b.z - a.z) / l_,
        m = at(d + wide / 2, HALF + WALK),
        n = at(d + wide / 2, HALF + WALK + 1),
        nx = n.x - m.x,
        nz = n.z - m.z,
        deep = 12;
      houses.push(
        [
          (a.x + b.x) / 2 + (nx * deep) / 2,
          (a.z + b.z) / 2 + (nz * deep) / 2,
          ux,
          uz,
          nx,
          nz,
          wide,
          deep,
          4 + Math.floor(2.2 * luck(k + 0.7)),
          TINT[Math.floor(luck(k + 1.9) * TINT.length)],
        ].map((v) => (typeof v === "number" ? r3(v) : v)),
      );
      d += wide + (luck(k + 5.1) < 0.22 ? 7 : 0.05);
    }
    // who lives here has found a place and will not move the car until Monday. A bus waits at its stop on the side of the houses
    const BUS = w ? 92 : 104,
      TYPES = [
        "car_hatch_grey",
        "car_panda_white",
        "car_city_wine",
        "car_hatch_blue",
        "car_city_any",
        "car_panda_red",
        "car_hatch_white",
        "van_white",
      ];
    for (let d = 22, k = w * 31; d < L - 46; k++) {
      const q = at(d, HALF - 1.05);
      if (Math.abs(d - BUS) > 13 && luck(k + 2.2) < 0.62)
        p.prop(
          TYPES[Math.floor(luck(k + 3.3) * TYPES.length)],
          q.x,
          q.z,
          Math.atan2(q.dx, q.dz) + (w ? 0 : Math.PI) + 0.03 * (luck(k) - 0.5),
          { extra: 1 },
        );
      d += 5.6 + 2 * luck(k + 4.4);
    }
    const q = at(BUS, HALF - 1.5);
    (lines.bus ??= []).push([q.x, q.z, Math.atan2(q.dx, q.dz) + (w ? 0 : Math.PI)].map(r3));
  });
  p.zone("corso", { lines: [...lines], half: HALF, walk: WALK, houses, bus: lines.bus });
}

// what keeps cars off a square at night, and what a square is left with when the last bus of visitors is gone: two rows of iron posts, bins, four oleanders in their tubs
{
  const arcs = [
      [7, 33, 17, 2.7],
      [57, 93, 31, 2.7],
      [131, 152, 31, 2.7],
    ],
    w = 94,
    h = 78,
    posts = p.out.zones.posts;
  let n = 0;
  for (const [a, b, off, every] of arcs)
    for (let d = a, last = null; d <= b; d += 0.1) {
      const q = E(d, off);
      if (last && Math.hypot(q[0] - last[0], q[1] - last[1]) < every) continue;
      last = q;
      if (++n % 9 === 0) continue;
      /* one that a van has taken away */ posts.push(q.map((v) => Math.round(v * 100) / 100));
      p.out.colliders.circles.push([Math.round(q[0] * 100) / 100, Math.round(q[1] * 100) / 100, 0.14]);
    }
  for (const [d, off] of [
    [24, 14.6],
    [47, 32.4],
    [69, 32.6],
    [84, 32.4],
    [108, 32.2],
    [139, 32.4],
  ]) {
    const [x, z] = E(d, off);
    p.prop("bin", x, z, Math.atan2(-x / (w * w), -z / (h * h)), { r: 0.3 });
  }
  // built with the square (gen/arena.py) and not with the trees: no two as tall
  p.zone(
    "tubs",
    [
      [114.2, 33.6, 1.12],
      [119.6, 33.6, 0.74],
      [60.5, 34, 0.8],
      [63, 34.3, 1.2],
    ].map(([d, off, tall]) => {
      const [x, z] = E(d, off).map((v) => Math.round(v * 100) / 100);
      p.out.colliders.circles.push([x, z, 0.6]);
      return [x, z, d, tall];
    }),
  );
}
// where the day arrives and where it leaves the road at his wheels was black, and so was the parapet at the top of the way down: a lamp behind the eye at each of these places
p.line("lamp_roman", "arrivo", "R", 31, 32, 9, 0.42, { r: 0.18 })
  .line("lamp_roman", "arrivo", "L", 50.6, 51, 9, 1.3, { r: 0.18 })
  .line("lamp_roman", "uscita", "L", 14, 41, 24, 0.42, { r: 0.18 })
  .line("lamp_roman", "salita_o", "L", 3, 4, 25, 0.42, { r: 0.18 });

const bays = Array.from({ length: 8 }, (_, k) => 30.5 - k * 2.41);
p.zone("arches", { projects: bays.map((b) => Math.round(angle(b) * 100) / 100) });
p.marker("muretto", SEAT, 160.4, Math.PI, { look: [0, 40] });
p.portal("entry", "arrivo", 30, -1, { to: "minerva", at: "exit" });
p.portal("exit", "uscita", 58, 1, { to: "borgata", at: "spawn" });
p.markerOn("spawn", "arrivo", 36, -1.6);
// along the arches the way keeps its distance: whoever rides has to be able to read what is written up there
p.route(
  ["arrivo", 30, 62],
  ["terrazza", 44, 88],
  ["salita_o", 6, 128],
  ["salita_o", 136, 168, 0.7],
  ["anello", 18, 236, -5],
  ["salita_e", 14, 168],
  ["terrazza", 4, 40],
  ["uscita", 10, 56],
);
export default p;
