// What tells one parked car from the next: what is behind its glass, what somebody left under a wiper, wheels that were
// not straightened, a rack, a trade written on the side by a sign painter who has retired.
import {
  BufferAttribute,
  BufferGeometry,
  CanvasTexture,
  Float32BufferAttribute,
  Matrix4,
  Mesh,
  SRGBColorSpace,
  Vector3,
} from "three/webgpu";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { arrange, clear } from "../core/matter.ts";
import { rng } from "../core/math.ts";

const canvas = (w: number, h: number, draw: (x: CanvasRenderingContext2D) => void) => {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  draw(c.getContext("2d")!);
  const t = new CanvasTexture(c);
  t.colorSpace = SRGBColorSpace;
  t.anisotropy = 4;
  return t;
};
let glass: CanvasTexture | null = null;
/** All the glass of a car on one sheet: windscreen above; side windows, coloured lenses and clear ones below. How opaque it is, is how much of it one sees before what is behind. */
export function panes() {
  return (glass ??= canvas(1024, 1024, (x) => {
    const r = rng(8),
      haze = (a: number, b: number, w: number, h: number, n: number, c: string) => {
        x.save();
        x.beginPath();
        x.rect(a, b, w, h);
        x.clip();
        x.fillStyle = c;
        for (let i = 0; i < n; i++) {
          const R = 8 + r() * 60,
            u = a + r() * w,
            v = b + r() * h,
            g = x.createRadialGradient(u, v, 0, u, v, R);
          g.addColorStop(0, c);
          g.addColorStop(1, "rgba(150,144,132,0)");
          x.fillStyle = g;
          x.fillRect(u - R, v - R, R * 2, R * 2);
        }
        x.restore();
      };
    // windscreen: green in its thickness, dust everywhere but where the wipers go, a black band baked on its edge that ends in dots
    x.fillStyle = "rgba(12,19,17,.3)";
    x.fillRect(0, 0, 1024, 512);
    x.fillStyle = "rgba(142,136,124,.2)";
    x.fillRect(0, 0, 1024, 512);
    haze(0, 0, 1024, 512, 160, "rgba(150,144,132,.05)");
    for (const u of [330, 730]) {
      x.save();
      x.beginPath();
      x.moveTo(u, 520);
      x.arc(u, 520, 400, -Math.PI * 0.94, -Math.PI * 0.12);
      x.closePath();
      x.globalCompositeOperation = "destination-out";
      x.fillStyle = "#000";
      x.fill();
      x.globalCompositeOperation = "destination-over";
      x.fillStyle = "rgba(12,19,17,.3)";
      x.fill();
      x.globalCompositeOperation = "source-over";
      x.strokeStyle = "rgba(160,152,138,.3)";
      x.lineWidth = 5;
      x.stroke();
      x.restore();
    }
    const band = x.createLinearGradient(0, 0, 0, 120);
    band.addColorStop(0, "rgba(14,24,30,.6)");
    band.addColorStop(1, "rgba(14,24,30,0)");
    x.fillStyle = band;
    x.fillRect(0, 0, 1024, 120);
    x.fillStyle = "rgba(4,4,5,.96)";
    x.fillRect(0, 0, 1024, 20);
    x.fillRect(0, 0, 18, 512);
    x.fillRect(1006, 0, 18, 512);
    x.fillRect(0, 488, 1024, 24);
    for (let i = 0; i < 4; i++)
      for (let k = 0; k < 86; k++) {
        x.beginPath();
        x.arc(k * 12 + (i % 2) * 6, 25 + i * 9, 4.6 - i, 0, 7);
        x.fill();
      }
    for (let k = 0; k < 5; k++) x.fillRect(470 + k * 18, 20, 12, 34 - Math.abs(k - 2) * 6);
    x.fillStyle = "rgba(196,200,190,.95)";
    x.fillRect(916, 400, 44, 58);
    x.fillStyle = "rgba(60,110,80,.95)";
    x.fillRect(921, 405, 34, 20);
    // side windows: darker, rain has dried on them, somebody never winds them all the way up
    const side = x.createLinearGradient(0, 512, 0, 1024);
    side.addColorStop(0, "rgba(10,14,14,.42)");
    side.addColorStop(0.7, "rgba(20,24,23,.44)");
    side.addColorStop(1, "rgba(92,88,80,.56)");
    x.fillStyle = side;
    x.fillRect(0, 512, 512, 512);
    haze(0, 512, 512, 512, 70, "rgba(150,144,132,.05)");
    for (let k = 0; k < 90; k++) {
      const u = r() * 512,
        v = 520 + r() * 300,
        l = 40 + r() * 180;
      x.fillStyle = `rgba(165,158,145,${0.03 + r() * 0.07})`;
      x.fillRect(u, v, 1.5 + r() * 2, Math.min(l, 1020 - v));
    }
    x.fillStyle = "rgba(255,255,255,.66)";
    x.fillRect(512, 512, 512, 512);
    x.clearRect(768, 768, 256, 256);
    x.fillStyle = "rgba(170,178,180,.14)";
    x.fillRect(768, 768, 256, 256);
  }));
}
/** Where a point of the glass of a car is on that sheet. */
export function paneAt(
  name: string,
  x: number,
  y: number,
  z: number,
  front: { low: number; high: number; wide: number },
): [number, number] {
  if (name === "glass_clear")
    return y > front.low - 0.02 && front.high > front.low
      ? [
          Math.min(0.996, Math.max(0.004, x / front.wide / 2 + 0.5)),
          0.504 + 0.492 * Math.min(1, Math.max(0, (y - front.low) / (front.high - front.low))),
        ]
      : [0.87, 0.13];
  if (name === "glass_side" || name === "glass_smoke")
    return [0.004 + 0.492 * (((Math.abs(x) < 0.45 ? x : z) * 0.42 + 9.5) % 1), 0.006 + 0.488 * Math.min(1, Math.max(0, (y - 0.95) / 0.5))];
  return [0.6, 0.4];
}

/** Which points are a wheel. Asking how far they are from the axle is not enough: the tip of a sill is as near as the tyre, it used to turn with it and ended up in front of it.
 *  So it is asked of whole pieces, joined where their points touch: a piece is a wheel when all of it is inside one. */
function rolling(g: BufferGeometry, at: [number, number, number, number], R: number): Uint8Array {
  const P = g.attributes.position,
    I = g.index!,
    first = new Map<string, number>(),
    up = new Int32Array(P.count),
    top = (i: number) => {
      while (up[i] !== i) i = up[i] = up[up[i]];
      return i;
    };
  for (let i = 0; i < P.count; i++) {
    const k = `${Math.round(P.getX(i) * 4e3)},${Math.round(P.getY(i) * 4e3)},${Math.round(P.getZ(i) * 4e3)}`,
      f = first.get(k);
    if (f === undefined) first.set(k, i);
    up[i] = f ?? i;
  }
  for (let t = 0; t < I.count; t += 3) {
    const a = top(I.getX(t));
    up[top(I.getX(t + 1))] = a;
    up[top(I.getX(t + 2))] = a;
  }
  const out = new Uint8Array(P.count),
    inside = (i: number) =>
      Math.abs(P.getX(i)) >= at[0] - 0.165 && Math.hypot(P.getZ(i) - (P.getZ(i) > 0 ? at[1] : at[2]), P.getY(i) - R) <= R + 0.016;
  for (let i = 0; i < P.count; i++) if (!inside(i)) out[top(i)] = 1;
  const all = out.slice();
  for (let i = 0; i < P.count; i++) out[i] = 1 - all[top(i)];
  return out;
}
/** Turned front wheels, and tyres of the grey that tyres are: `at` is half the track and the two axles, `R` the wheel. `slot`: closer to the middle of the car than this, what lies between the spokes of a hub cap is a hole. */
export function wheels(
  g: BufferGeometry,
  at: [number, number, number, number],
  R: number,
  turn: number,
  slot = 0,
  /** A spot of the sheet that is neither smooth nor metal: with a low sun along the street, clean silver rims burn like lamps. */ matt?: [
    number,
    number,
  ],
  /** From across a square under floodlights a grey tyre is the colour of the stones, and the car floats: seen small it is as dark as one remembers it. */ dark = 1,
) {
  const P = g.attributes.position,
    N = g.attributes.normal,
    C = g.attributes.color,
    c = Math.cos(turn),
    s = Math.sin(turn),
    mine = rolling(g, at, R);
  for (let i = 0; i < P.count; i++) {
    if (!mine[i]) continue;
    const x = P.getX(i),
      y = P.getY(i),
      z = P.getZ(i),
      side = Math.sign(x),
      front = z > 0,
      d = Math.hypot(z - (front ? at[1] : at[2]), y - R);
    if (y < 0.06 && d > R * 0.7)
      P.setX(
        i,
        x + side * Math.sign(Math.abs(x) - at[0]) * 0.009 * (1 - y / 0.06),
      ); /* what the weight takes from the foot of a tyre comes out at its sides */
    if (slot && d > 0.05 && d < 0.178 && Math.abs(x) < slot) {
      P.setX(i, x - side * 0.036);
      C.setXYZ(i, 0.02, 0.02, 0.021);
    } else if (d > R * 0.7 && C.getX(i) < 0.15) C.setXYZ(i, C.getX(i) * dark * 0.8, C.getY(i) * dark * 0.86, C.getZ(i) * dark * 0.94);
    else {
      /* two years of brake dust: brown, thicker where the holes are, and a pale hub on a pale car on pale stones is no wheel either */ if (
        matt
      )
        for (const u of [g.attributes.uv, g.attributes.uv1]) u.setXY(i, ...matt);
      const k =
        0.17 * (dark < 1 ? 0.75 : 1) * (1 - 0.3 * Math.min(1, d / (R * 0.6)) * (0.7 + 0.3 * Math.sin(Math.atan2(y - R, z) * 3 + x * 40)));
      C.setXYZ(i, C.getX(i) * k, C.getY(i) * k * 0.95, C.getZ(i) * k * 0.88);
    }
    if (!front || !turn) continue;
    const X = P.getX(i) - side * at[0],
      Z = z - at[1];
    P.setXYZ(i, side * at[0] + X * c + Z * s, y, at[1] + Z * c - X * s);
    const a = N.getX(i),
      b = N.getZ(i);
    N.setXYZ(i, a * c + b * s, N.getY(i), b * c - a * s);
  }
}

/** Bars of iron, wood or plastic, painted by hand on a spot of the picture that is pale. */
function bars(uv: [number, number]) {
  const list: BufferGeometry[] = [],
    bar = (a: number[], b: number[], w: number, h: number, dye: number[]) => {
      const A = new Vector3(...a),
        B = new Vector3(...b),
        t = B.clone().sub(A).normalize(),
        u = Math.abs(t.y) > 0.9 ? new Vector3(1, 0, 0) : new Vector3(0, 1, 0),
        s = new Vector3().crossVectors(t, u).normalize();
      u.crossVectors(s, t);
      const pos: number[] = [],
        nor: number[] = [],
        idx: number[] = [],
        face = (n: Vector3, q: Vector3[]) => {
          const o = pos.length / 3;
          for (const v of q) {
            pos.push(v.x, v.y, v.z);
            nor.push(n.x, n.y, n.z);
          }
          idx.push(o, o + 1, o + 2, o, o + 2, o + 3);
        },
        at = (e: Vector3, i: number, j: number) =>
          e
            .clone()
            .addScaledVector(s, i * w)
            .addScaledVector(u, j * h);
      for (const [i, j, k, l] of [
        [1, -1, 1, 1],
        [1, 1, -1, 1],
        [-1, 1, -1, -1],
        [-1, -1, 1, -1],
      ])
        face(
          s
            .clone()
            .multiplyScalar((i + k) / 2)
            .addScaledVector(u, (j + l) / 2)
            .normalize(),
          [at(A, i, j), at(B, i, j), at(B, k, l), at(A, k, l)],
        );
      face(t.clone().negate(), [at(A, -1, -1), at(A, 1, -1), at(A, 1, 1), at(A, -1, 1)]);
      face(t, [at(B, 1, -1), at(B, -1, -1), at(B, -1, 1), at(B, 1, 1)]);
      const g = new BufferGeometry(),
        n = pos.length / 3;
      g.setAttribute("position", new Float32BufferAttribute(pos, 3));
      g.setAttribute("normal", new Float32BufferAttribute(nor, 3));
      g.setAttribute(
        "uv",
        new Float32BufferAttribute(
          Array.from({ length: n * 2 }, (_, i) => uv[i % 2]),
          2,
        ),
      );
      g.setAttribute("uv1", g.attributes.uv.clone());
      g.setAttribute(
        "color",
        new Float32BufferAttribute(
          Array.from({ length: n * 3 }, (_, i) => dye[i % 3]),
          3,
        ),
      );
      g.setIndex(idx);
      list.push(arrange(g));
    };
  return {
    bar,
    done: () => {
      const g = mergeGeometries(list)!;
      g.userData.arranged = true;
      return g;
    },
  };
}
/** An aerial that a car wash has bent, and the third brake light behind the glass. `roof`: where it stands, `lamp`: height, distance from the middle, half width. */
export function trinkets(uv: [number, number], roof: [number, number], lamp: [number, number, number]) {
  const { bar, done } = bars(uv),
    [y, z] = roof;
  bar([0.02, y - 0.01, z], [0.02, y + 0.03, z - 0.012], 0.012, 0.016, [0.03, 0.03, 0.03]);
  bar([0.02, y + 0.03, z - 0.012], [0.03, y + 0.36, z - 0.27], 0.0022, 0.0022, [0.04, 0.04, 0.04]);
  bar([-lamp[2], lamp[0], lamp[1]], [lamp[2], lamp[0], lamp[1]], 0.012, 0.011, [0.33, 0.012, 0.014]);
  return done();
}
/** The dark line around every panel. The model has the gaps, but a low sun fills five millimetres of them with light and a pale car turns into a bar of soap:
 *  here each free edge of the paint gets a ribbon laid just inside it, as wide as `gap` on doors and wings and as wide as `seal` around the windows, where there is rubber. */
export function seams(paint: BufferGeometry, uv: [number, number], gap: number, seal: number, sill: number): BufferGeometry | null {
  const P = paint.attributes.position,
    I = paint.index!,
    key = (i: number) => `${Math.round(P.getX(i) * 5e3)},${Math.round(P.getY(i) * 5e3)},${Math.round(P.getZ(i) * 5e3)}`,
    names = Array.from({ length: P.count }, (_, i) => key(i)),
    free = new Map<string, [number, number, number]>();
  for (let t = 0; t < I.count; t += 3)
    for (let k = 0; k < 3; k++) {
      const a = I.getX(t + k),
        b = I.getX(t + ((k + 1) % 3)),
        c = I.getX(t + ((k + 2) % 3)),
        [p, q] = [names[a], names[b]];
      if (p === q) continue;
      const back = `${q}|${p}`;
      if (free.has(back)) free.delete(back);
      else free.set(`${p}|${q}`, [a, b, c]);
    }
  // each edge with the way that goes into its panel; where two meet, the ribbon turns on the line half way between them, or every corner of a window has teeth
  interface Edge {
    A: Vector3;
    B: Vector3;
    n: Vector3;
    d: Vector3;
    into: Vector3;
    from: string;
    to: string;
  }
  const edges: Edge[] = [],
    after = new Map<string, Edge>(),
    before = new Map<string, Edge>(),
    at = (i: number) => new Vector3().fromBufferAttribute(P, i);
  for (const [way, [a, b, c]] of free) {
    const A = at(a),
      B = at(b),
      d = B.clone().sub(A),
      n = d.clone().cross(at(c).sub(A)).normalize();
    if (d.length() < 1e-4 || n.lengthSq() < 0.5) continue;
    d.normalize();
    const [from, to] = way.split("|"),
      e = { A, B, n, d, into: n.clone().cross(d), from, to };
    edges.push(e);
    after.set(from, e);
    before.set(to, e);
  }
  const pos: number[] = [],
    nor: number[] = [],
    ink: number[] = [],
    idx: number[] = [],
    turn = (e: Edge, o: Edge | undefined) => {
      if (!o || o.into.dot(e.into) < -0.6) return e.into;
      const m = o.into.clone().add(e.into).normalize();
      return m.multiplyScalar(1 / Math.max(0.45, m.dot(e.into)));
    };
  for (const e of edges) {
    const { A, B, n } = e,
      /* the side windows only: across a tailgate the panel bends too much for a wide one */ tall =
        (A.y + B.y) / 2 > sill && Math.abs(n.x) > 0.6,
      off = tall ? 0.003 : 0.0011;
    if ((Math.abs(n.x) < 0.35 && Math.abs(n.z) < 0.35) || n.y > 0.6) continue;
    const w = tall ? seal : gap,
      u = turn(e, before.get(e.from)),
      v = turn(e, after.get(e.to));
    /* over the edge as well: the thickness of the steel caught the sun behind it, one bright dot after the other */ const rim = tall
      ? -0.005
      : 0;
    for (const [q, m, k] of [
      [A, u, rim],
      [B, v, rim],
      [B, v, w],
      [A, u, w],
    ] as const) {
      pos.push(q.x + m.x * k + n.x * off, q.y + m.y * k + n.y * off, q.z + m.z * k + n.z * off);
      nor.push(n.x, n.y, n.z);
      ink.push(0.02, 0.02, 0.021);
    }
    const o = pos.length / 3;
    idx.push(o - 4, o - 3, o - 2, o - 4, o - 2, o - 1);
  }
  if (!idx.length) return null;
  const g = new BufferGeometry(),
    m = pos.length / 3;
  g.setAttribute("position", new Float32BufferAttribute(pos, 3));
  g.setAttribute("normal", new Float32BufferAttribute(nor, 3));
  g.setAttribute("color", new Float32BufferAttribute(ink, 3));
  for (const k of ["uv", "uv1"])
    g.setAttribute(
      k,
      new Float32BufferAttribute(
        Array.from({ length: m * 2 }, (_, i) => uv[i % 2]),
        2,
      ),
    );
  g.setIndex(idx);
  return arrange(g);
}
/** From across a square a car is a mass on four dark wheels, and with twenty centimetres of light under it it stands on its toes. Seen small it sits a little lower on wheels a little larger, and between the axles there is what there is under any car: dark. */
export function stance(
  all: BufferGeometry[],
  atlas: BufferGeometry,
  at: [number, number, number, number],
  R: number,
  uv: [number, number] | null,
): BufferGeometry {
  const mine = rolling(atlas, at, R);
  for (const g of all) {
    const P = g.attributes.position;
    for (let i = 0; i < P.count; i++) {
      const x = P.getX(i),
        y = P.getY(i),
        z = P.getZ(i),
        c = z > 0 ? at[1] : at[2];
      if (g === atlas && mine[i]) P.setXYZ(i, x + Math.sign(x) * 0.014, y * 1.17, c + (z - c) * 1.17);
      else P.setY(i, y - 0.04);
    }
    g.computeBoundingSphere();
  }
  if (!uv) return atlas;
  const { bar, done } = bars(uv),
    w = at[0] - 0.1;
  bar([0, 0.34, at[2] - 0.34], [0, 0.34, at[1] + 0.32], w, 0.2, [0.02, 0.02, 0.021]);
  const g = mergeGeometries([atlas, done()])!;
  g.userData.arranged = true;
  g.computeBoundingSphere();
  return g;
}
/** Whoever thins a car to a tenth of its triangles eats the wheels first: they are the roundest thing on it, and what was left stood on four crumbs. They are taken out, and four plain ones put in: a black ring, a dull plate, a tread. */
export function shod(g: BufferGeometry, at: [number, number, number, number], R: number, uv: [number, number]): BufferGeometry {
  const P = g.attributes.position,
    I = g.index!,
    keep: number[] = [],
    r = R * 1.17,
    wheel = (i: number) =>
      Math.abs(P.getX(i)) > at[0] - 0.13 && Math.hypot(P.getZ(i) - (P.getZ(i) > 0 ? at[1] : at[2]), P.getY(i) - r) < r + 0.03;
  for (let t = 0; t < I.count; t += 3) {
    const q = [I.getX(t), I.getX(t + 1), I.getX(t + 2)];
    if (!q.every(wheel)) keep.push(...q);
  }
  const pos: number[] = [],
    nor: number[] = [],
    ink: number[] = [],
    idx: number[] = [],
    N = 14,
    put = (x: number, y: number, z: number, n: [number, number, number], c: number) => {
      pos.push(x, y, z);
      nor.push(...n);
      ink.push(c, c, c * 1.02);
      return pos.length / 3 - 1;
    };
  for (const s of [-1, 1])
    for (const z of [at[1], at[2]]) {
      const x = s * (at[0] + at[3] + 0.012),
        ring = (k: number, dx: number, n: (c: number, d: number) => [number, number, number], c: number) =>
          Array.from({ length: N }, (_, i) => {
            const a = (i / N) * Math.PI * 2,
              C = Math.cos(a),
              S = Math.sin(a);
            return put(x - s * dx, r + S * r * k, z + C * r * k, n(C, S), c);
          }),
        out = (): [number, number, number] => [s, 0, 0],
        join = (a: number[], b: number[]) => {
          for (let i = 0; i < N; i++) {
            const j = (i + 1) % N;
            s > 0 ? idx.push(a[i], b[j], b[i], a[i], a[j], b[j]) : idx.push(a[i], b[i], b[j], a[i], b[j], a[j]);
          }
        };
      join(
        ring(1, 0.19, (c, d) => [0, d, c], 0.02),
        ring(1, 0, (c, d) => [0, d, c], 0.02),
      );
      join(ring(1, 0, out, 0.024), ring(0.64, 0.004, out, 0.024));
      const rim = ring(0.64, 0.012, out, 0.15),
        hub = put(x - s * 0.03, r, z, [s, 0, 0], 0.07);
      for (let i = 0; i < N; i++) {
        const j = (i + 1) % N;
        s > 0 ? idx.push(hub, rim[j], rim[i]) : idx.push(hub, rim[i], rim[j]);
      }
    }
  const w = new BufferGeometry(),
    n = pos.length / 3;
  w.setAttribute("position", new Float32BufferAttribute(pos, 3));
  w.setAttribute("normal", new Float32BufferAttribute(nor, 3));
  w.setAttribute("color", new Float32BufferAttribute(ink, 3));
  for (const k of ["uv", "uv1"])
    w.setAttribute(
      k,
      new Float32BufferAttribute(
        Array.from({ length: n * 2 }, (_, i) => uv[i % 2]),
        2,
      ),
    );
  w.setIndex(idx);
  // which way a disc is wound is found out, not remembered
  const a = new Vector3(),
    b = new Vector3(),
    c = new Vector3(),
    d = new Vector3(),
    W = w.index!;
  for (let t = 0; t < W.count; t += 3) {
    const [i, j, k] = [W.getX(t), W.getX(t + 1), W.getX(t + 2)];
    a.fromBufferAttribute(w.attributes.position, i);
    b.fromBufferAttribute(w.attributes.position, j).sub(a);
    c.fromBufferAttribute(w.attributes.position, k).sub(a);
    d.fromBufferAttribute(w.attributes.normal, i);
    if (b.cross(c).dot(d) < 0) {
      W.setX(t + 1, k);
      W.setX(t + 2, j);
    }
  }
  const body = new BufferGeometry();
  for (const [k, q] of Object.entries(g.attributes)) body.setAttribute(k, q);
  body.setIndex(keep);
  const all = mergeGeometries([body, arrange(w)])!;
  all.userData.arranged = true;
  all.computeBoundingSphere();
  return all;
}
/** The strip of rubber along the doors that takes the blows of other people's doors, and under them the sill that nobody has ever washed. It follows the steel: at every hand the widest point of the body is asked for. */
export function strips(paint: BufferGeometry, uv: [number, number]): BufferGeometry {
  const P = paint.attributes.position,
    I = paint.index!,
    pos: number[] = [],
    nor: number[] = [],
    ink: number[] = [],
    idx: number[] = [],
    A = new Vector3(),
    B = new Vector3(),
    C = new Vector3();
  /** How far out the side is at this height and this far along: the triangle that is there. */
  const out = (y: number, z: number) => {
    let best = 0;
    for (let t = 0; t < I.count; t += 3) {
      A.fromBufferAttribute(P, I.getX(t));
      if (A.x < 0.3) continue;
      B.fromBufferAttribute(P, I.getX(t + 1));
      C.fromBufferAttribute(P, I.getX(t + 2));
      const d = (B.y - C.y) * (A.z - C.z) + (C.z - B.z) * (A.y - C.y);
      if (Math.abs(d) < 1e-9) continue;
      const a = ((B.y - C.y) * (z - C.z) + (C.z - B.z) * (y - C.y)) / d,
        b = ((C.y - A.y) * (z - C.z) + (A.z - C.z) * (y - C.y)) / d;
      if (a < -1e-3 || b < -1e-3 || a + b > 1.001) continue;
      best = Math.max(best, a * A.x + b * B.x + (1 - a - b) * C.x);
    }
    return best;
  };
  for (const [y, h, thick, rgb] of [
    [0.5, 0.021, 0.009, [0.024, 0.024, 0.025]],
    [0.315, 0.03, 0.003, [0.07, 0.062, 0.052]],
  ] as const)
    for (const side of [-1, 1]) {
      let last: [number, number] | null = null;
      for (let z = -0.72; z <= 0.74; z += 0.073) {
        const lo = out(y - h, z),
          hi = out(y + h, z);
        if (!lo || !hi) {
          last = null;
          continue;
        }
        const n = pos.length / 3;
        for (const [x, q, nx, ny] of [
          [lo, y - h, 0.3, -1],
          [lo + thick, y - h * 0.8, 0.9, -0.4],
          [hi + thick, y + h * 0.8, 0.9, 0.4],
          [hi, y + h, 0.3, 1],
        ] as const) {
          pos.push(x * side, q, z);
          const l = Math.hypot(nx, ny);
          nor.push((nx / l) * side, ny / l, 0);
          ink.push(...rgb);
        }
        if (last)
          for (let j = 0; j < 3; j++) {
            const a = last[0] + j,
              b = n + j;
            side > 0 ? idx.push(a, a + 1, b + 1, a, b + 1, b) : idx.push(a, b + 1, a + 1, a, b, b + 1);
          }
        last = [n, z];
      }
    }
  const g = new BufferGeometry(),
    m = pos.length / 3;
  g.setAttribute("position", new Float32BufferAttribute(pos, 3));
  g.setAttribute("normal", new Float32BufferAttribute(nor, 3));
  g.setAttribute("color", new Float32BufferAttribute(ink, 3));
  for (const k of ["uv", "uv1"])
    g.setAttribute(
      k,
      new Float32BufferAttribute(
        Array.from({ length: m * 2 }, (_, i) => uv[i % 2]),
        2,
      ),
    );
  g.setIndex(idx);
  return arrange(g);
}
/** The big scooter left the factory with a brick for a silencer and its footboards hung in the air. The brick goes, a can takes its place: oval, tapered, a dark guard on it and a bracket up to the frame; and one fairing runs from the shield to the tail, with the board inside it. */
export function maxi(body: { geo: BufferGeometry }, atlas: { geo: BufferGeometry }) {
  const P = atlas.geo.attributes.position,
    U = atlas.geo.attributes.uv;
  let uv: [number, number] = [0.5, 0.5];
  for (let i = 0; i < P.count; i++) {
    const x = P.getX(i),
      y = P.getY(i),
      z = P.getZ(i);
    if (x < -0.095 && x > -0.262 && y > 0.285 && y < 0.495 && z > -1.09 && z < -0.63) {
      uv = [U.getX(i), U.getY(i)];
      P.setXYZ(i, -0.16, 0.39, -0.8);
    }
  }
  const sheet = (rows: Vector3[][], rgb: number[] | null, at: [number, number], round: boolean, heart?: Vector3[]) => {
    const w = rows[0].length,
      g = new BufferGeometry(),
      idx: number[] = [];
    g.setAttribute(
      "position",
      new Float32BufferAttribute(
        rows.flat().flatMap((v) => [v.x, v.y, v.z]),
        3,
      ),
    );
    for (let j = 0; j < rows.length - 1; j++)
      for (let i = 0; i < (round ? w : w - 1); i++) {
        const a = j * w + i,
          b = j * w + ((i + 1) % w);
        idx.push(a, b, a + w, b, b + w, a + w);
      }
    // turned outwards, whichever way it was drawn
    const v = rows.flat(),
      n = v[idx[1]].clone().sub(v[idx[0]]).cross(v[idx[2]].clone().sub(v[idx[0]])),
      c = heart ? heart[0] : new Vector3(0, 0.3, 0);
    if (n.dot(v[idx[0]].clone().sub(c)) < 0) for (let t = 0; t < idx.length; t += 3) [idx[t + 1], idx[t + 2]] = [idx[t + 2], idx[t + 1]];
    g.setIndex(idx);
    g.computeVertexNormals();
    const m = v.length;
    g.setAttribute(
      "color",
      new Float32BufferAttribute(
        Array.from({ length: m * 3 }, (_, i) => (rgb ? rgb[i % 3] : 1)),
        3,
      ),
    );
    for (const k of ["uv", "uv1"])
      g.setAttribute(
        k,
        new Float32BufferAttribute(
          Array.from({ length: m * 2 }, (_, i) => at[i % 2]),
          2,
        ),
      );
    return arrange(g);
  };
  const oval = (z: number, a: number, b: number, x = -0.165, y = 0.385) =>
      Array.from({ length: 18 }, (_, i) => {
        const t = (i / 18) * Math.PI * 2,
          c = Math.cos(t),
          s = Math.sin(t);
        return new Vector3(x + a * Math.sign(c) * Math.abs(c) ** 0.86, y + b * Math.sign(s) * Math.abs(s) ** 0.86 - (z + 0.62) * 0.09, z);
      }),
    can = [new Vector3(-0.165, 0.4, -0.84)],
    STEEL = [0.3, 0.295, 0.29],
    BLACK = [0.035, 0.035, 0.037];
  const made = [
      sheet(
        [
          oval(-0.6, 0.012, 0.016, -0.14, 0.345),
          oval(-0.63, 0.044, 0.056, -0.155, 0.36),
          oval(-0.68, 0.06, 0.084),
          oval(-0.74, 0.064, 0.09),
          oval(-0.98, 0.061, 0.086),
          oval(-1.0, 0.055, 0.08),
        ],
        STEEL,
        uv,
        true,
        can,
      ),
      sheet(
        [
          oval(-1.0, 0.057, 0.082),
          oval(-1.055, 0.05, 0.07),
          oval(-1.068, 0.03, 0.044),
          oval(-1.05, 0.018, 0.024),
          oval(-1.05, 0.001, 0.001),
        ],
        BLACK,
        uv,
        true,
        can,
      ),
      sheet(
        [-0.72, -0.8, -0.88, -0.95].map((z) => oval(z, 0.07, 0.096).slice(5, 13)),
        BLACK,
        uv,
        false,
        can,
      ),
    ],
    { bar, done } = bars(uv);
  bar([-0.105, 0.44, -0.78], [-0.09, 0.6, -0.7], 0.004, 0.016, BLACK);
  bar([-0.1, 0.35, -0.61], [-0.07, 0.27, -0.42], 0.016, 0.016, [0.16, 0.13, 0.11]);
  made.push(done());
  atlas.geo = mergeGeometries([atlas.geo, ...made])!;
  atlas.geo.userData.arranged = true;
  atlas.geo.computeBoundingSphere();
  const V = body.geo.attributes.uv,
    spot: [number, number] = [V.getX(0), V.getY(0)],
    low = [
      [0.6, 0.36],
      [0.5, 0.21],
      [0.4, 0.145],
      [0.15, 0.135],
      [-0.1, 0.14],
      [-0.24, 0.19],
      [-0.42, 0.29],
    ],
    high = [
      [0.56, 0.48],
      [0.47, 0.35],
      [0.38, 0.272],
      [0.15, 0.262],
      [-0.08, 0.27],
      [-0.22, 0.33],
      [-0.4, 0.42],
    ],
    wide = [0.19, 0.208, 0.215, 0.217, 0.215, 0.205, 0.186];
  const sides = [-1, 1].map((s) =>
    sheet(
      low.map(([z, y], i) => {
        const [z1, y1] = high[i],
          w = wide[i];
        return [
          new Vector3(s * (w - 0.05), y, z),
          new Vector3(s * (w - 0.012), y + 0.012, z),
          new Vector3(s * w, y + (y1 - y) * 0.45, z + (z1 - z) * 0.45),
          new Vector3(s * (w - 0.004), y1 - 0.01, z1),
          new Vector3(s * (w - 0.035), y1, z1),
        ];
      }),
      null,
      spot,
      false,
      [new Vector3(0, 0.25, 0.1)],
    ),
  );
  body.geo = mergeGeometries([body.geo, ...sides])!;
  body.geo.userData.arranged = true;
  body.geo.computeBoundingSphere();
}
/** A cardboard fir tree that stopped smelling in the spring, on its string under the mirror. */
export function freshener(uv: [number, number], at: [number, number, number]): BufferGeometry {
  const { bar, done } = bars(uv),
    [x, y, z] = at,
    green = [0.03, 0.17, 0.07];
  bar([x, y, z], [x, y - 0.05, z], 0.0012, 0.0012, [0.5, 0.48, 0.4]);
  [
    [0.05, 0.062, 0.011],
    [0.062, 0.078, 0.02],
    [0.078, 0.094, 0.028],
    [0.094, 0.108, 0.036],
    [0.108, 0.124, 0.006],
  ].forEach(([a, b, w]) => bar([x, y - a, z], [x, y - b, z], 0.0016, w, green));
  return done();
}
/** Steel tube bent into a rack, tied planks and a folded tarpaulin on it: a van that goes to the market never goes empty. */
export function rack(uv: [number, number]): BufferGeometry {
  const { bar, done } = bars(uv),
    iron = [0.13, 0.125, 0.12],
    y = 1.9;
  for (const s of [-1, 1]) {
    bar([s * 0.6, y, 0.3], [s * 0.6, y, -1.92], 0.012, 0.012, iron);
    for (const z of [0.15, -0.6, -1.3, -1.85]) bar([s * 0.6, y, z], [s * 0.645, 1.755, z], 0.009, 0.013, iron);
  }
  for (let k = 0; k < 7; k++) bar([-0.6, y - 0.012, 0.25 - k * 0.35], [0.6, y - 0.012, 0.25 - k * 0.35], 0.01, 0.01, iron);
  bar([-0.6, y + 0.1, 0.3], [0.6, y + 0.1, 0.3], 0.01, 0.01, iron);
  for (const s of [-1, 1]) bar([s * 0.6, y, 0.3], [s * 0.6, y + 0.1, 0.3], 0.01, 0.01, iron);
  for (const [x, w, z0, z1, c] of [
    [-0.42, 0.075, 0.2, -1.95, 0.3],
    [-0.25, 0.07, 0.28, -1.8, 0.24],
    [-0.33, 0.08, 0.1, -1.7, 0.27],
  ] as const)
    bar([x, y + (c === 0.27 ? 0.044 : 0.014), z0], [x + 0.03, y + (c === 0.27 ? 0.044 : 0.014), z1], w, 0.014, [c, c * 0.74, c * 0.5]);
  bar([0.12, y + 0.07, -1.0], [0.4, y + 0.075, -1.03], 0.24, 0.07, [0.05, 0.11, 0.085]);
  return done();
}

let paper: ReturnType<typeof clear> | null = null;
/** Lettering (above), a silver sunshade, papers that nobody asked for. */
const sheet = () =>
  (paper ??= clear(
    {
      map: canvas(1024, 1024, (x) => {
        const r = rng(5);
        x.textAlign = "center";
        x.textBaseline = "middle";
        x.fillStyle = "rgba(36,84,56,.8)";
        x.font = "800 124px 'Arial Narrow', 'Helvetica Neue', Arial, sans-serif";
        x.setTransform(1, 0, 0, 1.1, 0, 0);
        x.fillText("ORTOFRUTTA", 512, 84, 960);
        x.setTransform(1, 0, 0, 1, 0, 0);
        x.fillStyle = "rgba(122,44,30,.72)";
        x.font = "italic 600 54px 'Helvetica Neue', Arial, sans-serif";
        x.fillText("dal campo al mercato", 512, 208, 800);
        x.globalCompositeOperation = "destination-out";
        for (let i = 0; i < 1500; i++) {
          x.fillStyle = `rgba(0,0,0,${0.2 + r() * 0.6})`;
          const u = r() * 1024,
            v = r() * 256;
          x.fillRect(u, v, 1 + r() ** 4 * 26, 1 + r() ** 3 * 5);
        }
        const g = x.createLinearGradient(0, 0, 1024, 0);
        g.addColorStop(0, "rgba(0,0,0,.12)");
        g.addColorStop(0.45, "rgba(0,0,0,.3)");
        g.addColorStop(0.75, "rgba(0,0,0,.55)");
        g.addColorStop(1, "rgba(0,0,0,.35)");
        x.fillStyle = g;
        x.fillRect(0, 0, 1024, 256);
        x.globalCompositeOperation = "source-over";
        for (let k = 0; k < 10; k++) {
          const s = x.createLinearGradient(k * 51.2, 0, (k + 1) * 51.2, 0);
          s.addColorStop(0, "#6d7174");
          s.addColorStop(0.12, "#a9aeb1");
          s.addColorStop(0.85, "#8f9497");
          s.addColorStop(1, "#5c6063");
          x.fillStyle = s;
          x.fillRect(k * 51.2, 256, 52, 256);
        }
        x.fillStyle = "rgba(40,42,44,.9)";
        x.beginPath();
        x.ellipse(256, 262, 34, 22, 0, 0, 7);
        x.fill();
        [
          ["#d9c84a", "SGOMBERO", "CANTINE"],
          ["#d8d4c8", "CERCO", "CASA"],
          ["#c98b9c", "PIZZA", "AL TAGLIO"],
          ["#d8d4c8", "MULTA", ""],
        ].forEach(([c, a, b], i) => {
          const u = 512 + i * 128;
          x.fillStyle = c;
          x.fillRect(u, 256, 128, 256);
          x.fillStyle = "#26272a";
          x.font = "800 25px Arial, sans-serif";
          if (b) {
            x.fillText(a, u + 64, 300, 116);
            x.fillText(b, u + 64, 332, 116);
          }
          for (let k = 0; k < 7; k++) x.fillRect(u + 14, (b ? 372 : 290) + k * 18, 40 + r() * 60, 4);
        });
        // below: what a pine and a plane tree leave on a car nobody has moved since October. It slides down the glass and stops where the wipers are
        const low = () => 1016 - 440 * r() ** 2.6;
        for (let i = 0; i < 520; i++) {
          const u = r() * 1024,
            v = low(),
            a = (r() - 0.5) * 1.5 + (v > 960 ? 0 : 0.5),
            l = 13 + r() * 16;
          x.strokeStyle = ["rgba(112,76,42,.95)", "rgba(142,100,58,.95)", "rgba(82,58,36,.95)"][Math.floor(r() * 3)];
          x.lineWidth = 1.5 + r();
          x.beginPath();
          x.moveTo(u - Math.cos(a) * l, v - Math.sin(a) * l);
          x.lineTo(u, v);
          x.lineTo(u + Math.cos(a + 0.12) * l, v + Math.sin(a + 0.12) * l);
          x.stroke();
        }
        for (let i = 0; i < 44; i++) {
          const u = 20 + r() * 984,
            v = Math.min(990, low()),
            R = 13 + r() * 21,
            a = r() * 6.28,
            c = [
              [150, 104, 48],
              [122, 74, 36],
              [166, 132, 62],
              [96, 84, 44],
            ][Math.floor(r() * 4)];
          x.save();
          x.translate(u, v);
          x.rotate(a);
          x.scale(1, 0.62 + r() * 0.3);
          x.shadowColor = "rgba(0,0,0,.55)";
          x.shadowBlur = 5;
          x.shadowOffsetY = 3;
          x.fillStyle = `rgb(${c})`;
          x.beginPath();
          for (let k = 0; k <= 30; k++) {
            const t = (k / 30) * 6.283,
              q = R * (0.62 + 0.3 * Math.abs(Math.cos(t * 2.5)) + 0.08 * r());
            x[k ? "lineTo" : "moveTo"](Math.cos(t) * q, Math.sin(t) * q);
          }
          x.fill();
          x.shadowColor = "transparent";
          x.strokeStyle = `rgba(${c.map((q) => q * 0.5)},.7)`;
          x.lineWidth = 1.4;
          for (let k = -2; k <= 2; k++) {
            x.beginPath();
            x.moveTo(-R * 0.7, 0);
            x.lineTo(Math.cos(k * 0.5) * R * 0.8, Math.sin(k * 0.5) * R * 0.8);
            x.stroke();
          }
          x.restore();
        }
      }),
      rough: 0.7,
      specular: 0.4,
    },
    "notes",
  ));

/** Height of a surface above a plane, read off its triangles: `from` 2 looks along z, 0 along x. */
function relief(g: BufferGeometry, from: 0 | 2, sign: 1 | -1, keep: (p: Vector3) => boolean) {
  const P = g.attributes.position,
    I = g.index,
    n = I ? I.count : P.count,
    T: Vector3[][] = [],
    v = (i: number) => new Vector3().fromBufferAttribute(P, I ? I.getX(i) : i);
  for (let i = 0; i < n; i += 3) {
    const t = [v(i), v(i + 1), v(i + 2)];
    if (t.every(keep)) T.push(t);
  }
  const a = from === 2 ? "x" : "z",
    d = from === 2 ? "z" : "x";
  return (p: number, y: number): number | null => {
    let best: number | null = null;
    for (const [A, B, C] of T) {
      const e = (B[a] - A[a]) * (C.y - A.y) - (C[a] - A[a]) * (B.y - A.y);
      if (Math.abs(e) < 1e-9) continue;
      const u = ((p - A[a]) * (C.y - A.y) - (C[a] - A[a]) * (y - A.y)) / e,
        w = ((B[a] - A[a]) * (y - A.y) - (p - A[a]) * (B.y - A.y)) / e;
      if (u < -0.02 || w < -0.02 || u + w > 1.02) continue;
      const h = A[d] + (B[d] - A[d]) * u + (C[d] - A[d]) * w;
      if (best === null || h * sign > best * sign) best = h;
    }
    return best;
  };
}
export interface Parked {
  kind: string;
  m: Matrix4;
  seed: number;
  glass?: BufferGeometry;
  paint?: BufferGeometry;
}
/** All of it for a whole street, in one thing to draw. */
export function odds(list: Parked[]): Mesh | null {
  const pos: number[] = [],
    uv: number[] = [],
    idx: number[] = [],
    v = new Vector3(),
    seen = new Map<BufferGeometry, { at: (x: number, y: number) => number | null; low: number; high: number }>();
  const stick = (
    m: Matrix4,
    nu: number,
    nv: number,
    point: (a: number, b: number) => [number, number, number] | null,
    cell: [number, number, number, number],
  ) => {
    const o = pos.length / 3,
      P: number[] = [],
      U: number[] = [];
    for (let j = 0; j <= nv; j++)
      for (let i = 0; i <= nu; i++) {
        const q = point(i / nu, j / nv);
        if (!q) return;
        v.set(...q).applyMatrix4(m);
        P.push(v.x, v.y, v.z);
        U.push(cell[0] + (cell[2] * i) / nu, 0.5 + (cell[1] + (cell[3] * j) / nv) / 2);
      }
    pos.push(...P);
    uv.push(...U);
    for (let j = 0; j < nv; j++)
      for (let i = 0; i < nu; i++) {
        const k = o + j * (nu + 1) + i;
        idx.push(k, k + 1, k + nu + 2, k, k + nu + 2, k + nu + 1);
      }
  };
  /** One car in the street has not moved for a month: the one whose number comes first. */
  const still = list.filter((c) => c.glass && !/van|ape/.test(c.kind)).sort((a, b) => a.seed - b.seed)[0];
  for (const { kind, m, seed, glass, paint } of list) {
    const r = rng(Math.floor(seed * 1e5) + 3),
      dice = r();
    if (kind === "van" && paint)
      for (const side of [1, -1] as const) {
        const at = relief(paint, 0, side, (p) => p.x * side > 0.5 && p.y > 0.98 && p.z < 0.2);
        stick(
          m,
          14,
          4,
          (a, b) => {
            const z = side > 0 ? -0.22 - a * 1.66 : -1.88 + a * 1.66,
              y = 1.13 + b * 0.4,
              x = at(z, y);
            return x === null ? null : [x + side * 0.007, y, z];
          },
          [0, 0.5, 1, 0.5],
        );
      }
    if (!glass || kind === "ape") continue;
    let s = seen.get(glass);
    if (!s) {
      const P = glass.attributes.position;
      let low = 9,
        high = 0;
      for (let i = 0; i < P.count; i++)
        if (P.getZ(i) > 0.1 && Math.abs(P.getX(i)) < 0.3) {
          low = Math.min(low, P.getY(i));
          high = Math.max(high, P.getY(i));
        }
      seen.set(glass, (s = { at: relief(glass, 2, 1, (p) => p.z > 0.05 && p.y > 0.9), low, high }));
    }
    if (s.high < s.low) continue;
    const { at, low, high } = s,
      on = (x: number, y: number, out: number): [number, number, number] | null => {
        const z = at(x, y);
        return z === null ? null : [x, y + out * 0.7, z + out * 0.7];
      };
    if (still?.m === m) {
      stick(m, 10, 5, (a, b) => on((a - 0.5) * 1.06, low + 0.012 + (high - low - 0.04) * b, 0.005), [0, -1, 1, 0.98]);
      continue;
    }
    if (dice < 0.3) stick(m, 8, 3, (a, b) => on((a - 0.5) * 0.98, low + 0.05 + (high - low - 0.1) * b, 0.004), [0, 0, 0.5, 0.5]);
    if (dice > 0.62) {
      const x = -0.3 + r() * 0.5,
        lean = (r() - 0.5) * 0.12,
        k = Math.floor(r() * 4);
      stick(m, 1, 2, (a, b) => on(x + (a - 0.5) * 0.105 + lean * b, low + 0.03 + b * 0.17, 0.008 + 0.006 * b), [
        0.5 + k * 0.125,
        0,
        0.125,
        0.5,
      ]);
    }
  }
  if (!pos.length) return null;
  const g = new BufferGeometry();
  g.setAttribute("position", new Float32BufferAttribute(pos, 3));
  g.setAttribute("uv", new BufferAttribute(new Float32Array(uv), 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  const o = new Mesh(arrange(g), sheet());
  o.name = "odds";
  o.renderOrder = -1;
  o.receiveShadow = true;
  o.userData.unseen = true;
  return o;
}
