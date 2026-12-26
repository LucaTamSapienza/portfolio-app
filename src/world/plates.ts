// Number plates that nobody can have. Italy never gives out the letters I, O, Q and U, so a plate with one of them does not
// belong to anybody; the numbers are for whoever has ever read the answers of a server. One picture and one call per place.
import {
  BufferGeometry,
  CanvasTexture,
  Euler,
  Float32BufferAttribute,
  Matrix4,
  Mesh,
  Quaternion,
  SRGBColorSpace,
  Vector3,
  type Object3D,
} from "three/webgpu";
import { arrange, solid } from "../core/matter.ts";

/** Height of its middle, distance from the middle of the vehicle, how much it looks up, how wide (metres) it is written. */
type Face = [y: number, z: number, up: number, wide: number];
const CAR = 0.516,
  SMALL = 0.172,
  FACES: Record<string, { front?: Face; back: Face }> = {
    panda: { front: [0.375, 1.7024, 0.02, 0.366], back: [0.545, -1.7154, 0.04, CAR] },
    five: { front: [0.43, 1.838, 0.02, 0.366], back: [0.695, -1.645, 0.48, CAR] },
    box: { front: [0.42, 1.886, 0, 0.366], back: [0.69, -1.682, -0.22, CAR] },
    round: { front: [0.42, 1.85, 0, 0.366], back: [0.7, -1.664, 0, CAR] },
    van: { front: [0.5, 2.0485, 0.03, CAR], back: [0.56, -2.117, 0.03, CAR] },
    ape: { back: [0.455, -1.4294, 0, SMALL] },
    scooters: { back: [0.508, -0.9428, 0.4905, SMALL] },
    old: { back: [0.48, -0.905, 0.16, SMALL] },
    maxi: { back: [0.56, -1.14, 0.26, SMALL] },
  };
/** Long ones: found, not found, moved for good, too large, the usual suspects. */
const LONG = [
    "QO 404 OU",
    "OK 200 IU",
    "IO 403 UQ",
    "OQ 500 UI",
    "UO 408 QI",
    "OI 204 UQ",
    "IO 202 QU",
    "QU 410 IO",
    "UI 301 QO",
    "QO 413 OU",
    "IQ 302 OU",
    "OU 307 QI",
    "UQ 429 IO",
    "OU 301 IQ",
    "QI 503 OU",
    "IU 451 QO",
    "QO 206 UI",
    "UI 502 OQ",
    "OQ 304 IU",
    "IO 408 QU",
    "UO 226 IQ",
    "QU 511 OI",
    "OI 417 QU",
    "IQ 208 UO",
    "UO 504 QI",
    "IU 428 OQ",
    "QO 100 IU",
    "OI 207 QO",
    "UQ 505 OI",
    "IO 423 UI",
  ],
  SQUARE = [
    "LU|LÙ",
    "IO|418",
    "OQ|423",
    "LU|CA",
    "IU|425",
    "QO|409",
    "UI|406",
    "OO|405",
    "IQ|408",
    "QI|411",
    "UO|412",
    "IO|414",
    "OU|417",
    "QU|421",
    "II|422",
    "UU|424",
    "QQ|426",
    "OI|428",
    "UQ|431",
    "OU|402",
    "IO|500",
    "QO|501",
    "UI|502",
    "OQ|504",
    "II|505",
    "UO|507",
    "QI|508",
    "OO|511",
  ];
/** One for each car of a street, and one for each scooter. */
const STREET = [...LONG.slice(0, 8), ...LONG.slice(12)],
  LEANING = [SQUARE[2], ...SQUARE.slice(4)];
/** Drawn with one line of the same width, like the real ones, on a grid of 10 by 16. */
const PEN: Record<string, string> = {
  A: "M.9 15.4L4.2 1h1.6l3.3 14.4M2 10.8h6",
  C: "M9 5V4.5A4 3.5 0 0 0 1 4.5v7a4 3.5 0 0 0 8 0V11",
  I: "M5 .6v14.8",
  K: "M1 .6v14.8M9 .6L1.4 9.4M4 6.8l5 8.6",
  L: "M1 .6v13.8h8",
  O: "M1 4.5a4 3.5 0 0 1 8 0v7a4 3.5 0 0 1-8 0z",
  Q: "M1 4.5a4 3.5 0 0 1 8 0v7a4 3.5 0 0 1-8 0zM5.4 10.6l4 5",
  U: "M1 .6v10.9a4 3.5 0 0 0 8 0V.6",
  Ù: "M1 .6v10.9a4 3.5 0 0 0 8 0V.6M3.4-3.4L6-1.4",
  0: "M1.4 4.4a3.6 3.4 0 0 1 7.2 0v7.2a3.6 3.4 0 0 1-7.2 0z",
  1: "M2.2 4.6L5.8 1.2v14.2",
  2: "M1.4 5V4.4a3.6 3.4 0 0 1 7.2 0c0 3.8-7 6.2-7.2 10H9",
  3: "M1.6 4.6a3.4 3.3 0 0 1 6.8-.2c0 2-1.4 3-3.6 3c2.4 0 3.8 1.2 3.8 3.7a3.6 3.5 0 0 1-7.2.3",
  4: "M6.4.8L1 11.2h8.2M6.9 7.4v8",
  5: "M8.4 1.2H2.2L1.7 7.8c2.2-1.7 6.9-1.1 6.9 3.3a3.6 3.5 0 0 1-7.2.4",
  7: "M1.2 1.2h7.4L3.8 15.4",
  8: "M5 7.4a3.1 3.1 0 1 1 .01 0a3.6 3.6 0 1 1-.01 0",
};
const W = 1024,
  H = 2368,
  ROW = 112,
  BOX = 256,
  cell = (i: number) => [(i % 2) * 512, Math.floor(i / 2) * ROW, 512, 110] as const,
  LOW = Math.ceil(LONG.length / 2) * ROW + 32,
  box = (i: number) =>
    i < 4 ? ([i * BOX, LOW, BOX, BOX] as const) : ([((i - 4) % 8) * 128, LOW + BOX + Math.floor((i - 4) / 8) * 128, 128, 128] as const);
const ink = (() => {
  let m: ReturnType<typeof solid> | null = null;
  return () => {
    if (m) return m;
    const c = document.createElement("canvas"),
      x = c.getContext("2d")!,
      k = matchMedia("(pointer: coarse)").matches ? 0.5 : 1;
    c.width = W * k;
    c.height = H * k;
    x.scale(k, k);
    x.fillStyle = "#cfcfca";
    x.fillRect(0, 0, W, H);
    x.fillStyle = "#264b9e";
    for (const [n, of, share] of [
      [LONG.length, cell, 0.066],
      [SQUARE.length, box, 0.122],
    ] as const)
      for (let i = 0; i < n; i++) {
        const [a, b, w, h] = of(i);
        x.fillRect(a, b, w * share, h);
        x.fillRect(a + w * (1 - share), b, w * share, h);
      }
    x.strokeStyle = "#0c0d11";
    x.lineJoin = "round";
    /** `tall`: height of a letter in pixels, `wide`: how much of its natural width it keeps. */
    const write = (text: string, cx: number, cy: number, tall: number, wide: number) => {
      const u = tall / 16,
        step = 12.6 * u * wide,
        gap = 7.4 * u * wide,
        w = [...text].reduce((n, l) => n + (l === " " ? gap : step), -2.6 * u * wide);
      let at = cx - w / 2;
      for (const l of text) {
        if (l === " ") {
          at += gap;
          continue;
        }
        x.setTransform(k * u * wide, 0, 0, k * u, k * at, k * (cy - tall / 2));
        x.lineWidth = 2.3;
        x.stroke(new Path2D(PEN[l]));
        at += step;
      }
    };
    LONG.forEach((t, i) => {
      const [a, b, w, h] = cell(i);
      write(t, a + w / 2, b + h / 2, 74, 0.86);
    });
    SQUARE.forEach((t, i) => {
      const [a, b, w, h] = box(i),
        [up, down] = t.split("|"),
        k = w / BOX;
      write(up, a + w / 2, b + h * 0.325, 70 * k, 1.3);
      write(down, a + w / 2, b + h * 0.76, 70 * k, down.length > 2 ? 1 : 1.3);
      /* two screws in the corners: right above two letters they are accents */ x.setTransform(1, 0, 0, 1, 0, 0);
      for (const e of [0.175, 0.825]) {
        x.fillStyle = "#8f908c";
        x.beginPath();
        x.arc((a + w * e) * (c.width / W), (b + h * 0.085) * (c.width / W), 0.024 * w * (c.width / W), 0, 7);
        x.fill();
      }
    });
    const t = new CanvasTexture(c);
    t.colorSpace = SRGBColorSpace;
    t.anisotropy = 8;
    return (m = solid({ map: t, rough: 0.72, specular: 0.45 }, "plate"));
  };
})();

export interface Plate {
  kind: string;
  m: Matrix4;
  text: string;
}
/** Many plates, front and back. Solid, and not ink on the plate of the model: only what is solid leaves a trace of how it moves. */
export function plates(list: Plate[]): Mesh {
  const P: number[] = [],
    N: number[] = [],
    T: number[] = [],
    I: number[] = [],
    whose: number[] = [],
    v = new Vector3(),
    n = new Vector3(),
    q = new Quaternion(),
    one = new Vector3(1, 1, 1),
    at = new Matrix4();
  for (const [who, { kind, m, text }] of list.entries())
    for (const [end, face] of Object.entries(FACES[kind] ?? {}) as [string, Face][]) {
      const [y, z, up, wide] = face,
        long = LONG.indexOf(text),
        [a, b, w, h] = long >= 0 ? cell(long) : box(Math.max(0, SQUARE.indexOf(text))),
        high = (wide * h) / w,
        o = P.length / 3;
      if ((wide === SMALL) !== long < 0) continue;
      at.compose(v.set(0, y, z), q.setFromEuler(new Euler(-up, end === "front" ? 0 : Math.PI, 0, "YXZ")), one).premultiply(m);
      n.set(0, 0, 1).transformDirection(at);
      for (const [i, j] of [
        [0, 0],
        [1, 0],
        [1, 1],
        [0, 1],
      ]) {
        v.set((i - 0.5) * wide, (j - 0.5) * high, wide === SMALL ? 0.0044 : 0.002).applyMatrix4(at);
        P.push(v.x, v.y, v.z);
        N.push(n.x, n.y, n.z);
        T.push((a + i * w) / W, 1 - (b + (1 - j) * h) / H);
      }
      I.push(o, o + 1, o + 2, o, o + 2, o + 3);
      whose.push(who);
    }
  const g = new BufferGeometry();
  g.setAttribute("position", new Float32BufferAttribute(P, 3));
  g.setAttribute("normal", new Float32BufferAttribute(N, 3));
  g.setAttribute("uv", new Float32BufferAttribute(T, 2));
  g.setIndex(I);
  const o = new Mesh(arrange(g), ink());
  o.name = "plates";
  o.receiveShadow = true;
  o.castShadow = false;
  o.userData.unseen = true;
  /* which of the list each one belongs to */ o.userData.whose = whose;
  return o;
}
/** One plate on something that moves, fixed to `part` of it, whose place in the vehicle is where `root` says it is now. */
export function plateOn(root: Object3D, part: Object3D, kind: string, text: string) {
  root.updateWorldMatrix(true, true);
  const m = new Matrix4().copy(part.matrixWorld).invert().multiply(root.matrixWorld),
    o = plates([{ kind, m, text }]);
  part.add(o);
  return o;
}
/** What is written on whatever is parked, the n-th of its place. */
export const plateOf = (kind: string, n: number, sale = false) =>
  sale
    ? "UI 301 QO"
    : kind === "van"
      ? "QO 413 OU"
      : kind === "ape"
        ? "IO|418"
        : /^(scooters|old|maxi)$/.test(kind)
          ? LEANING[n % LEANING.length]
          : STREET[n % STREET.length];
