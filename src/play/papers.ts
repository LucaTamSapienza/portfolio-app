// The end of the street. A cloud comes over, it rains, and ninety CVs are in the air. A sheet of paper resists the air with
// its face and slips through it with its edge: from that alone come the glide, the stall and the tumble. Then it gets wet.
import {
  BufferAttribute,
  BufferGeometry,
  DataTexture,
  Euler,
  LinearFilter,
  Mesh,
  Quaternion,
  RGBAFormat,
  SRGBColorSpace,
  Vector3,
  Vector4,
} from "three/webgpu";
import type { Game, Play, PlayMaker } from "../game.ts";
import type { Place } from "../world/place.ts";
import { clamp, damp, noise1, rng, smooth } from "../core/math.ts";
import { arrange, clear, type Look } from "../core/matter.ts";
import { softAt } from "../actors/lit.ts";
import { asMoving } from "../world/sun.ts";
import { giantOf } from "./giant.ts";
import { Bolt, Gloom, Spouts } from "./gloom.ts";

/** Half an A4 sheet, in metres, the squares it bends along, and the points of its border, going round. */
const W = 0.105,
  H = 0.1485,
  NX = 5,
  NY = 7,
  VX = NX + 1,
  IN = VX * (NY + 1),
  COUNT = 58;
const RIM = [
    ...Array.from({ length: NX }, (_, x) => x),
    ...Array.from({ length: NY }, (_, y) => y * VX + NX),
    ...Array.from({ length: NX }, (_, x) => NY * VX + NX - x),
    ...Array.from({ length: NY }, (_, y) => (NY - y) * VX),
  ],
  V = IN + RIM.length;
/** Width of the border where a sheet fades into what is behind it, in radians: a pixel and a half. A tumbling sheet has no past to be smoothed with, and its edge was a staircase. */
const SOFT = 0.0019;
/** How long the shutter is open on a sheet that flies, in seconds, and the longest trail it may leave, in radians: its border stretches along the way it goes. */
const SMEAR = 1 / 95,
  TRAIL = 0.011;
/** How far from the line between the eye and the rider a sheet has to pass, in metres. */
const ROOM = 1.25;
/** Grams matter: how much the face and the edge are held by the air, per metre per second. */
const FACE = 18,
  EDGE = 0.3,
  TURN = 15;

/** Where each picture is on the sheet of pictures (tools/mural/papers.py): two pages, dry and soaked. The same one is on both faces: from behind, a CV in the air was only a white shape. */
const cell = (page: number, soaked: boolean): [number, number, number, number] => [
  (page * 1024 + 5) / 2560,
  ((soaked ? 1448 : 0) + 5) / 2896,
  1014 / 2560,
  1438 / 2896,
];

interface Sheet {
  at: Vector3;
  v: Vector3;
  q: Quaternion;
  w: Vector3;
  k: number;
  page: number;
  /** Still on the ground, seconds since. */ down: number;
  /** 0 dry, 1 soaked. */ soak: number;
  /** Seconds since it came into the picture. */ age: number;
  /** Paper rolls, it never domes: how tightly (one over the radius, in metres), which way across the sheet, and how much tighter at one end. */ bend: [
    number,
    number,
    number,
  ];
  /** Height of the wave that runs along it in the wind. */ flap: number;
  /** Creases that stay. */ worn: number;
  /** Which corner the wind finds, and how high it is now. */ corner: number;
  lift: number;
  face: number;
  /** Folded in two by whoever threw it away, and how badly: 0 is open. */ fold: number;
}

/** The dark a sheet leaves on the stones it almost touches: without it a CV looks printed on the street. */
function shade(n: number) {
  const N = 32,
    px = new Uint8Array(N * N * 4);
  for (let j = 0; j < N; j++)
    for (let i = 0; i < N; i++) {
      const a = Math.abs(((i + 0.5) / N) * 2 - 1),
        b = Math.abs(((j + 0.5) / N) * 2 - 1);
      px[(j * N + i) * 4 + 3] = 178 * smooth(1, 0.66, a) * smooth(1, 0.72, b);
    }
  const map = new DataTexture(px, N, N, RGBAFormat);
  map.minFilter = map.magFilter = LinearFilter;
  map.needsUpdate = true;
  const g = new BufferGeometry(),
    uvs = new Float32Array(n * 8),
    nor = new Float32Array(n * 12),
    idx: number[] = [];
  for (let i = 0; i < n; i++) {
    uvs.set([0, 0, 1, 0, 0, 1, 1, 1], i * 8);
    const o = i * 4;
    idx.push(o, o + 2, o + 1, o + 1, o + 2, o + 3);
    for (let k = 0; k < 4; k++) nor[(o + k) * 3 + 1] = 1;
  }
  g.setAttribute("position", new BufferAttribute(new Float32Array(n * 12), 3));
  g.setAttribute("normal", new BufferAttribute(nor, 3));
  g.setAttribute("uv", new BufferAttribute(uvs, 2));
  g.setIndex(idx);
  const m = clear({ map, lit: 0, specular: 0 }, "stain"),
    o = new Mesh(arrange(g), m);
  o.name = "under_papers";
  o.receiveShadow = true;
  o.renderOrder = 1;
  o.frustumCulled = false;
  o.userData.unseen = true;
  return o;
}

class Sheets {
  readonly under: Mesh;
  private dark: Float32Array;
  readonly mesh: Mesh;
  readonly look: Look = { rough: 1, ao: 1 };
  private pos: Float32Array;
  private nor: Int16Array;
  private uvs: Float32Array;
  private px = new Float32Array(V * 3);
  constructor(n: number) {
    const g = new BufferGeometry(),
      idx: number[] = [];
    for (let i = 0; i < n; i++)
      for (let y = 0; y < NY; y++)
        for (let x = 0; x < NX; x++) {
          const a = i * V + y * VX + x;
          if ((x + y) % 2) idx.push(a, a + VX, a + 1, a + 1, a + VX, a + VX + 1);
          else idx.push(a, a + VX, a + VX + 1, a, a + VX + 1, a + 1);
        }
    for (let i = 0; i < n; i++)
      RIM.forEach((q, k) => {
        const l = (k + 1) % RIM.length,
          a = i * V + q,
          b = i * V + RIM[l],
          c = i * V + IN + k,
          d = i * V + IN + l;
        idx.push(a, b, c, c, b, d);
      });
    g.setAttribute("position", new BufferAttribute(new Float32Array(n * V * 3), 3));
    g.setAttribute("uv", new BufferAttribute(new Float32Array(n * V * 2), 2));
    g.setIndex(idx);
    arrange(g);
    const ink = g.attributes.color.array as Uint8Array;
    for (let i = 0; i < n; i++) for (let k = IN; k < V; k++) ink[(i * V + k) * 4 + 3] = 0;
    this.under = shade(n);
    this.dark = this.under.geometry.attributes.position.array as Float32Array;
    this.pos = g.attributes.position.array as Float32Array;
    this.nor = g.attributes.normal.array as Int16Array;
    this.uvs = g.attributes.uv.array as Float32Array;
    const m = clear({}, "paper");
    m.depthWrite = true;
    m.polygonOffset = false;
    m.userData.look = this.look;
    this.mesh = new Mesh(g, m);
    this.mesh.renderOrder = 2;
    /* after the dark that lies under it: drawn before, it was darkened itself, all but the border, and a CV on the ground was an empty frame */ this.mesh.frustumCulled = false;
    this.mesh.castShadow = this.mesh.receiveShadow = true;
    this.mesh.userData.past = false;
  }
  /** How bright a sheet is, and how much of it is there. Paper is a lampshade: with the sky behind it, it glows; on the ground it only gives back what falls on it. */
  ink(i: number, tone: number, there: number) {
    const a = this.mesh.geometry.attributes.color.array as Uint8Array,
      r = 255 * Math.min(1, tone * 0.95),
      g = 255 * Math.min(1, tone * 0.98),
      b = 255 * Math.min(1, tone);
    for (let k = 0; k < V; k++) {
      const o = (i * V + k) * 4;
      a[o] = r;
      a[o + 1] = g;
      a[o + 2] = b;
      a[o + 3] = k < IN ? 255 * there : 0;
    }
  }
  /** Shows one side of the CV or the other. */
  turn(i: number, s: Sheet, back: boolean) {
    const soaked = s.soak > 0.5,
      key = (back ? 1 : 0) + (soaked ? 2 : 0);
    if (s.face === key) return;
    s.face = key;
    const [u0, v0, w, h] = cell(s.page, soaked);
    for (let y = 0; y <= NY; y++)
      for (let x = 0; x <= NX; x++) {
        const o = (i * V + y * VX + x) * 2,
          u = x / NX;
        this.uvs[o] = u0 + (back ? 1 - u : u) * w;
        this.uvs[o + 1] = v0 + (y / NY) * h;
      }
    RIM.forEach((q, k) => {
      const a = (i * V + q) * 2,
        b = (i * V + IN + k) * 2;
      this.uvs[b] = this.uvs[a];
      this.uvs[b + 1] = this.uvs[a + 1];
    });
    this.mesh.geometry.attributes.uv.needsUpdate = true;
  }
  /** Bends a sheet and writes it where it is. Nothing goes under `floor`, which falls towards the gutter by `gx` and `gz` per metre: a wet sheet lies on the road, not over it. */
  write(i: number, s: Sheet, floor: number, eye: Vector3, t = 0, gx = 0, gz = 0, pan = still) {
    const { x: qx, y: qy, z: qz, w: qw } = s.q,
      P = this.px,
      [roll, way, cone] = s.bend,
      cw = Math.cos(way),
      sw = Math.sin(way),
      mid = (roll * (W * W * cw * cw + H * H * sw * sw)) / 6,
      top = s.face & 1 ? -1 : 1,
      cx = s.corner & 1 ? 1 : -1,
      cy = s.corner & 2 ? 1 : -1;
    for (let y = 0; y <= NY; y++)
      for (let x = 0; x <= NX; x++) {
        const Y0 = 1 - (y / NY) * 2,
          half = s.fold !== 0 && Y0 < 0,
          X = (x / NX) * 2 - 1 + (half ? s.fold * Y0 : 0),
          Y = s.fold ? Math.abs(Y0) - 0.5 : Y0,
          near = Math.max(0, 1 - Math.hypot((X - cx) * 0.75, (Y - cy) * 1.0) / 1.15),
          j = y * VX + x,
          crease = Math.sin(j * 12.9 + s.k * 91) * s.worn;
        const u = X * W * cw + Y * H * sw,
          v = Y * H * cw - X * W * sw,
          r = roll * (1 + (cone * v) / H),
          arc = r * u,
          flat = Math.abs(arc) < 1e-3,
          along = flat ? u : Math.sin(arc) / r;
        const lx = along * cw - v * sw,
          ly = along * sw + v * cw,
          lz =
            (flat ? 0.5 * arc * u : (1 - Math.cos(arc)) / r) -
            mid +
            s.flap * Math.sin(u * 27 - t * 25 + s.k * 40) +
            crease +
            (half ? top * (0.003 - 0.012 * Y0) : 0),
          up = near * near * s.lift;
        const tx = 2 * (qy * lz - qz * ly),
          ty = 2 * (qz * lx - qx * lz),
          tz = 2 * (qx * ly - qy * lx),
          o = j * 3;
        const ox = lx + qw * tx + qy * tz - qz * ty,
          oz = lz + qw * tz + qx * ty - qy * tx,
          fall = gx * ox + gz * oz;
        P[o] = s.at.x + ox;
        P[o + 1] = Math.max(floor + fall, s.at.y + (s.down > 0 ? fall : 0) + ly + qw * ty + qz * tx - qx * tz) + up;
        P[o + 2] = s.at.z + oz;
      }
    // the patch under it follows its four corners, and is gone when the sheet is a hand above the ground
    const high = s.at.y - floor,
      out = 1.34 * smooth(0.22, 0.04, high);
    for (let k = 0; k < 4; k++) {
      const p = ((k & 2 ? NY * VX : 0) + (k & 1 ? NX : 0)) * 3,
        o = (i * 4 + k) * 3;
      this.dark[o] = s.at.x + (P[p] - s.at.x) * out;
      this.dark[o + 1] = floor - 0.004 + (P[p] - s.at.x) * out * gx + (P[p + 2] - s.at.z) * out * gz;
      this.dark[o + 2] = s.at.z + (P[p + 2] - s.at.z) * out;
    }
    // the border goes outwards as the eye sees it, by the same bit of picture near and far
    const wx = s.at.x - eye.x,
      wy = s.at.y - eye.y,
      wz = s.at.z - eye.z,
      w2 = wx * wx + wy * wy + wz * wz || 1;
    let mx = 0,
      my = 0,
      mz = 0;
    if (!s.down) {
      mx = (s.v.x - pan.x) * SMEAR;
      my = (s.v.y - pan.y) * SMEAR;
      mz = (s.v.z - pan.z) * SMEAR;
      const e = (mx * wx + my * wy + mz * wz) / w2;
      mx -= wx * e;
      my -= wy * e;
      mz -= wz * e;
      const l = Math.hypot(mx, my, mz),
        most = Math.sqrt(w2) * TRAIL;
      if (l > most) {
        mx *= most / l;
        my *= most / l;
        mz *= most / l;
      }
    }
    RIM.forEach((q, k) => {
      const o = q * 3,
        x = q % VX,
        y = Math.floor(q / VX),
        c = ((y === 0 ? 1 : y === NY ? NY - 1 : y) * VX + (x === 0 ? 1 : x === NX ? NX - 1 : x)) * 3,
        vx = P[o] - eye.x,
        vy = P[o + 1] - eye.y,
        vz = P[o + 2] - eye.z,
        far = Math.hypot(vx, vy, vz) || 1,
        a = RIM[(k + 1) % RIM.length] * 3,
        z = RIM[(k + RIM.length - 1) % RIM.length] * 3,
        ax = P[a] - P[z],
        ay = P[a + 1] - P[z + 1],
        az = P[a + 2] - P[z + 2];
      // square to the edge as it is seen, not as it is on the sheet: on a sheet that tilts away the two are almost the same line, and the border had no width
      let dx = ay * vz - az * vy,
        dy = az * vx - ax * vz,
        dz = ax * vy - ay * vx;
      if (dx * (P[o] - P[c]) + dy * (P[o + 1] - P[c + 1]) + dz * (P[o + 2] - P[c + 2]) < 0) {
        dx = -dx;
        dy = -dy;
        dz = -dz;
      }
      const d = Math.hypot(dx, dy, dz) || 1,
        l = (far * SOFT) / d,
        p = (IN + k) * 3,
        m = Math.max(-1, Math.min(1, ((dx * mx + dy * my + dz * mz) / (d * (Math.hypot(mx, my, mz) || 1))) * 2));
      P[p] = P[o] + dx * l + mx * m;
      P[p + 1] = P[o + 1] + dy * l + my * m;
      P[p + 2] = P[o + 2] + dz * l + mz * m;
    });
    this.pos.set(P, i * V * 3);
    const sky = s.face & 1 ? -1.15 : 1.15; // paper lets the light through: whichever side is seen, most of what lights it is the sky
    for (let y = 0; y <= NY; y++)
      for (let x = 0; x <= NX; x++) {
        const l = (y * VX + Math.max(0, x - 1)) * 3,
          r = (y * VX + Math.min(NX, x + 1)) * 3,
          u = (Math.max(0, y - 1) * VX + x) * 3,
          d = (Math.min(NY, y + 1) * VX + x) * 3,
          ax = P[r] - P[l],
          ay = P[r + 1] - P[l + 1],
          az = P[r + 2] - P[l + 2],
          bx = P[u] - P[d],
          by = P[u + 1] - P[d + 1],
          bz = P[u + 2] - P[d + 2];
        const nx = ay * bz - az * by,
          ny = az * bx - ax * bz,
          nz = ax * by - ay * bx,
          l1 = Math.hypot(nx, ny, nz) || 1,
          flip = s.fold && y > NY / 2 ? -1 : 1,
          up = ny * flip + sky * l1,
          k = 32767 / (Math.hypot(nx, up, nz) || 1),
          o = (i * V + y * VX + x) * 4;
        this.nor[o] = nx * flip * k;
        this.nor[o + 1] = up * k;
        this.nor[o + 2] = nz * flip * k;
      }
    RIM.forEach((q, k) => {
      const a = (i * V + q) * 4,
        b = (i * V + IN + k) * 4;
      for (let j = 0; j < 3; j++) this.nor[b + j] = this.nor[a + j];
    });
  }
  flush() {
    this.under.geometry.attributes.position.needsUpdate = true;
    const a = this.mesh.geometry.attributes;
    a.position.needsUpdate = a.normal.needsUpdate = a.color.needsUpdate = true;
  }
}

/** What the light meter aims at under the storm, and its film: soft, because a sky that is all cloud has no hard shadows, and in the dark parts of a picture there is always something to see. */
const DARK = 0.3,
  FILM = [1.56, 1.04, 1.34] as const;
const still = new Vector3(),
  n = new Vector3(),
  air = new Vector3(),
  turn = new Vector3(),
  spin = new Quaternion(),
  wind = new Vector3();
/** Where the first two bolts fall, in radians from the way the scooter points: beside the cat's ear, and over the arch at the end. */
const FIRST = -0.245,
  SECOND = -0.03;
export const storm: PlayMaker = (g: Game, place: Place): Play => {
  const r = rng(11),
    many = g.stage.tier.lod === 1 ? 36 : COUNT,
    paper = new Sheets(many),
    mesh = paper.mesh,
    rain = place.plan.zones.rain as { from: number; to: number },
    R0 = place.plan.roads.find((q) => q.id === "volsci")!.pts,
    middle = (x: number) => R0[clamp(Math.round(x - R0[0][0]), 0, R0.length - 1)][2],
    ASIDE = 4.7;
  let awed = false,
    said = false,
    wet = 0,
    was = 1e9,
    t = 0,
    ready = false,
    rustle = 0,
    gone = false;
  // when the sky closes somebody gets up and turns the light on: window after window, warm, each with its own bulb
  // `at` is how far along the darkness each of them is
  const L = place.level,
    d = rng(5),
    rooms = L
      ? [
          [-24, 84, 24, 215, 0.3],
          [24, 160, 152, 205, 0.42],
        ]
          .flatMap(([x0, z0, x1, z1, share]) => L.rooms(/^(w_|wF_|win_g|win_stair)/, x0, z0, x1, z1).filter(() => d() < share))
          .map((id) => {
            const k = 0.35 + d() * 0.7,
              w = d();
            return { id, at: 0.4 + d() * 0.6, on: false, c: [1.1 * k, (0.68 - w * 0.14) * k, (0.36 - w * 0.15) * k] as const };
          })
      : [];
  // the office block beside the cat came with eight panes lit as white as paper: a bulb behind a curtain is warm, and no two are as strong
  L?.info.lit?.forEach(([id]) => {
    const k = 0.2 + ((id * 0.618) % 1) * 0.22;
    L.glow(id, k, 0.6 * k, 0.29 * k);
  });
  L?.rooms(/^shop_(open|half)/, -999, -999, 999, 999).forEach((id) => {
    const k = 0.55 + d() * 0.4;
    L.glow(id, 1.05 * k, 0.8 * k, 0.52 * k);
  });
  // their light is that of the middle of the street, not that of the lamp the rider happens to pass under
  if (g.soft) mesh.userData.soft = paper.under.userData.soft = softAt(g.soft, 75, 2, middle(75));
  mesh.visible = paper.under.visible = false;
  place.root.add(mesh, paper.under);
  asMoving(mesh);
  const dusk = new Gloom(g, place),
    fire = new Bolt(),
    spouts = new Spouts(g, place),
    cat = giantOf(place);
  let gloom = 0,
    bolt = 1e3,
    next = 0,
    struck = 0,
    far = 1;
  place.root.add(fire.mesh);
  void g.stage.prepare(fire.mesh).catch(() => {});
  void g.rainfall.ready();
  void Promise.all(["papers", "papers_orm"].map((f) => g.assets.ktx2.loadAsync(`${g.assets.base}mural/${f}.ktx2`)))
    .then(([map, orm]) => {
      if (gone) return;
      map.colorSpace = SRGBColorSpace;
      map.anisotropy = g.stage.tier.aniso;
      Object.assign(paper.look, { map, orm });
      ready = true;
    })
    .catch((e) => console.warn("papers:", e));
  const S: Sheet[] = Array.from({ length: many }, () => ({
      at: new Vector3(rain.from + 4 + r() * 54, r() < 0.32 ? 0 : 0.6 + r() * 4.4, 182 + (r() - 0.5) * 7.2),
      v: new Vector3(),
      q: new Quaternion().setFromEuler(new Euler(-Math.PI / 2 + (r() - 0.5), r() - 0.5, r() * 6.28)),
      w: new Vector3(r() - 0.5, r() - 0.5, r() - 0.5),
      k: r(),
      page: r() < 0.85 ? 1 : 0,
      down: 0,
      soak: 0,
      age: 9,
      bend: [0, r() * 3.1, 0],
      flap: 0,
      worn: 0.0005,
      corner: Math.floor(r() * 4),
      lift: 0,
      face: -1,
      fold: 0,
    })),
    /* what the wind lets go of ends against a kerb */ gutter = (i: number) => (i % 5 < 2 ? (i % 2 ? 1 : -1) * (3.05 + r() * 0.4) : 0);
  S.forEach((s, i) => {
    if (i > 2 && i % 3 === 0) s.fold = (0.06 + r() * 0.3) * (r() < 0.5 ? -1 : 1);
  });

  const fly = (s: Sheet, h: number, gust: number, floor: number) => {
    const b = g.rider.bike,
      speed = Math.abs(b.speed),
      sx = Math.sin(b.yaw),
      sz = Math.cos(b.yaw),
      dx = s.at.x - b.x,
      dz = s.at.z - b.z,
      along = dx * sx + dz * sz,
      side = dx * sz - dz * sx,
      up = s.at.y - floor;
    // the wind comes down the street in gusts, slower near the ground; behind the scooter the air follows it
    const place_ = noise1(s.at.x * 0.21 - t * 0.9) - 0.5,
      low = 0.35 + 0.65 * smooth(0, 1.4, up);
    wind.set(
      (gust + place_ * 2.6) * low,
      (noise1(t * 0.8 + s.at.x * 0.33 + 40) - 0.36) * 2.6 * low,
      (noise1(t * 0.7 + s.at.x * 0.17 + 90) - 0.5) * 2.4 * low,
    );
    const track = s.down > 0 && Math.abs(side) < 0.24 && along > -0.95; // in line with the wheels nothing lifts it: they get there first
    const wake =
      speed > 1.5 && up < 2.2 && !track ? smooth(1.7, 0.25, Math.abs(side)) * smooth(-4.5, -0.4, along) * smooth(1.6, 0.3, along) : 0;
    if (wake > 0) {
      const push = Math.sign(side || 1) * smooth(-1.2, 0.8, along) * speed * 0.5;
      wind.x += (sx * speed * 0.62 + sz * push) * wake;
      wind.z += (sz * speed * 0.62 - sx * push) * wake;
      wind.y += speed * 0.3 * wake;
    }
    n.set(0, 0, 1).applyQuaternion(s.q);
    air.copy(wind).sub(s.v);
    const heavy = 1 + s.soak * 2.2; // three times its weight, when it has drunk

    if (s.down > 0) {
      s.down += h;
      const blow = Math.hypot(wind.x, wind.z),
        hold = 0.8 + s.k * 1.5 + s.soak * 7,
        pressed = speed > 0.5 && Math.abs(along) < 0.9 && Math.abs(side) < 0.22;
      // flat on the ground, face up or face down, dragged a little when the wind is almost enough
      n.y >= 0 ? turn.set(-n.z, 0, n.x) : turn.set(n.z, 0, -n.x);
      const a = Math.min(1, h * (6 + s.soak * 8)),
        l = turn.length();
      if (l > 1e-4) s.q.premultiply(spin.setFromAxisAngle(turn.divideScalar(l), Math.asin(Math.min(1, l)) * a)).normalize();
      if (pressed) {
        s.worn = Math.min(0.0065, s.worn + h * 0.09);
        s.v.x += sx * speed * h * 0.5;
        s.v.z += sz * speed * h * 0.5;
        s.lift *= 1 - Math.min(1, h * 30);
        s.soak = Math.max(s.soak, wet * 0.8);
      } else if (blow > hold && s.down > 0.25 && !(track && along < 3 && speed > 1.5)) {
        s.down = 0;
        s.v.set(wind.x * 0.4, 0.9 + blow * (0.3 + s.k * 0.45), wind.z * 0.4);
        s.w.set((s.k - 0.5) * 9, (((s.k * 7) % 1) - 0.5) * 5, -3 - s.k * 5);
        return;
      } else {
        const slide = smooth(hold * 0.62, hold, blow) * (1 - s.soak);
        s.v.x = damp(s.v.x, wind.x * 0.3 * slide, 9, h);
        s.v.z = damp(s.v.z, wind.z * 0.3 * slide, 9, h);
      }
      const drag = Math.exp(-h * (4 + s.soak * 14));
      s.v.x *= drag;
      s.v.z *= drag;
      s.v.y = 0;
      s.at.x += s.v.x * h;
      s.at.z += s.v.z * h;
      s.at.y = floor;
      // one corner is never quite stuck: it trembles, and slaps when a gust comes
      const free = s.k > 0.42 ? 1 : 0.18,
        beat = 0.55 + 0.45 * Math.sin(t * (17 + s.k * 14) + s.k * 60) * smooth(0.6, 2.4, blow),
        want = pressed
          ? 0
          : free * (0.006 + 0.021 * smooth(0.5, 3.2, blow) * beat) * (1 - s.soak * 0.94) +
            /* soaked it is glued to the stones, all but one corner that had already curled */ (pressed || s.k < 0.55 ? 0 : 0.017 * s.soak);
      s.lift = damp(s.lift, want, 26, h);
      const curl = (0.5 + s.k * 1.3) * (1 - 0.95 * s.soak);
      s.bend[0] = damp(s.bend[0], curl * (n.y > 0 ? 1 : -1), 6, h);
      s.bend[2] = damp(s.bend[2], ((s.k * 13) % 1) - 0.5, 6, h);
      s.flap = damp(s.flap, 0, 9, h);
      s.worn = Math.max(s.worn, s.soak * 0.0026);
      s.soak = Math.min(1, s.soak + h * g.rain * (0.3 + s.k * 0.25));
      return;
    }
    // in the air: the face is held, the edge slips, and the pressure sits ahead of the middle, so the sheet keeps turning
    const vn = air.dot(n),
      held = (FACE * Math.abs(vn)) / heavy,
      slip = (EDGE * air.length()) / heavy + 0.08,
      kn = 1 - Math.exp(-held * h),
      kt = 1 - Math.exp(-slip * h);
    air.addScaledVector(n, -vn);
    s.v.addScaledVector(n, vn * kn).addScaledVector(air, kt);
    s.v.y -= 9.81 * h;
    turn.crossVectors(n, air).multiplyScalar((vn * TURN * h) / heavy);
    s.w.add(turn).multiplyScalar(Math.exp(-h * (1.7 + 0.5 * s.w.length() * 0.2)));
    const spun = s.w.length();
    if (spun > 16) s.w.multiplyScalar(16 / spun);
    if (spun > 1e-4) s.q.premultiply(spin.setFromAxisAngle(turn.copy(s.w).normalize(), Math.min(spun, 16) * h)).normalize();
    s.at.addScaledVector(s.v, h);
    s.lift = damp(s.lift, 0, 9, h);
    // he cuts through the air, and the eye behind him too: nothing slaps against the lens or hangs between the two of them
    const e = g.rig.camera.position;
    air.set(b.x + sx * 1.8, floor + 1.15, b.z + sz * 1.8).sub(e);
    const reach = clamp(turn.copy(s.at).sub(e).dot(air) / Math.max(air.lengthSq(), 1e-3), 0, 1);
    turn.addScaledVector(air, -reach);
    const clear_ = turn.length();
    if (clear_ < ROOM) {
      turn.y = Math.max(turn.y, 0.12);
      s.at.addScaledVector(turn.normalize(), (ROOM - clear_) * (1 - Math.exp(-h * 11)));
    }
    // dry it is a sail, wet it hangs from its own middle like a cloth
    s.bend[0] = damp(
      s.bend[0],
      (clamp(vn * 5.5, -1, 1) * (4.5 + 8.5 * ((s.k * 7) % 1)) + Math.sin(t * 5 + s.k * 50) * 2) * (1 - 0.6 * s.soak) -
        11 * s.soak * clamp(n.y * 2, -1, 1),
      11,
      h,
    );
    s.bend[1] += (0.25 + s.k * 0.5) * (s.k > 0.5 ? h : -h);
    s.bend[2] = damp(s.bend[2], clamp(s.w.z * 0.12, -0.8, 0.8), 8, h);
    s.flap = damp(s.flap, clamp(air.length() * 0.0016, 0.001, 0.0065), 8, h);
    s.soak = Math.min(1, s.soak + h * g.rain * (0.05 + 0.09 * s.k));
    if (s.at.y < floor + 0.02 + (1 - Math.abs(n.y)) * 0.1 && s.v.y < 0) {
      if (Math.abs(n.y) > 0.72) {
        s.down = 1e-3;
        s.at.y = floor;
        s.w.set(0, 0, 0);
        s.v.multiplyScalar(0.45);
      } else {
        s.at.y = floor + 0.02 + (1 - Math.abs(n.y)) * 0.1;
        s.v.y *= -0.1;
        s.v.x *= 0.9;
        s.v.z *= 0.9;
        const e = Math.sign(n.y || 1);
        s.w.x -= n.z * e * 14 * h;
        s.w.z += n.x * e * 14 * h;
      }
    }
  };

  /** The last one is dry, and has somewhere to go: it flies into the tunnel ahead of the scooter, towards the light, on the side the eye leaves free. */
  let last = -1;
  const way = new Vector3(),
    tilt = new Euler();
  const lead = (s: Sheet, h: number) => {
    const b = g.rider.bike,
      R = place.route,
      on = Math.min(R.length - 0.5, R.project(b.x, b.z).s + 5.2 + 1.6 * noise1(last * 0.5) + smooth(0, 5, last) * 2.4),
      a = R.at(on),
      y = place.ground.height(a.x, a.z),
      sway = Math.sin(last * 1.7) * 0.55 + (noise1(last * 0.9 + 3) - 0.5) * 0.7,
      k = 1 - Math.exp(-h * (0.8 + 4 * smooth(0, 2, last)));
    way.set(
      a.x + Math.cos(a.yaw) * (sway - 1),
      y + 1.55 + 0.35 * Math.sin(last * 2.3) + 0.25 * noise1(last),
      a.z - Math.sin(a.yaw) * (sway - 1),
    );
    s.at.lerp(way, k);
    s.v.set(0, 0, 0);
    s.down = 0;
    s.soak = 0;
    s.lift = 0;
    s.worn = 0.0005;
    // swinging like a falling leaf, but forward: face up on one side, face down on the other
    tilt.set(
      -Math.PI / 2 + 0.75 + 0.5 * Math.sin(last * 3.1),
      a.yaw + Math.PI + 0.5 * Math.sin(last * 1.7 + 0.6),
      0.6 * Math.cos(last * 1.7),
      "YXZ",
    );
    s.q.slerp(spin.setFromEuler(tilt), 1 - Math.exp(-h * 7));
    s.bend[0] = 1.5 + 6 * Math.sin(last * 3.1);
    s.bend[1] = 1.2 + 0.5 * Math.sin(last * 1.3);
    s.bend[2] = 0.5 * Math.sin(last * 1.9);
    s.flap = 0.004;
  };

  /** While he says where they went, two of them pass by with the front towards who looks: from far ahead to beside the lens, on the side where nobody sits. `k` runs from 0 to 1. */
  const pass_ = (s: Sheet, k: number, h: number, turnBy: number) => {
    const c = g.rig.camera,
      e = c.position,
      far = 10.5 - 8.7 * k ** 0.85,
      side = (0.55 + 1.15 * k * k) * Math.min(1, c.aspect * 0.75),
      lift = 0.5 - 0.35 * k + 0.16 * Math.sin(k * 7 + turnBy);
    air.set(0, 0, -1).applyQuaternion(c.quaternion).setY(0).normalize();
    turn.set(-air.z, 0, air.x);
    way.copy(e).addScaledVector(air, far).addScaledVector(turn, side);
    way.y = e.y + lift;
    s.v.copy(way).sub(s.at).divideScalar(Math.max(h, 1e-3));
    if (s.v.length() > 14) s.v.setLength(14);
    s.at.copy(way);
    s.down = 0;
    s.soak = 0;
    s.lift = 0;
    s.worn = 0.0005;
    s.page = 1;
    // it swings, but not so far that one cannot read it
    tilt.set(
      0.32 * Math.sin(k * 8 + turnBy),
      Math.atan2(e.x - way.x, e.z - way.z) + 0.38 * Math.sin(k * 6.1 + 1 + turnBy),
      0.3 * Math.sin(k * 5 + turnBy) - 0.12,
      "YXZ",
    );
    s.q.setFromEuler(tilt);
    s.w.set(0, 0, 0);
    s.bend[0] = 2.2 + 3.4 * Math.sin(k * 9 + turnBy);
    s.bend[1] = 0.5 + turnBy;
    s.bend[2] = 0.3 * Math.sin(k * 5);
    s.flap = 0.004;
  };
  /** Seconds since he said it, when each of the two leaves, and how long it takes. */
  let told = -1;
  const PASS = [
    [0.35, 2.5, 0.4],
    [2.9, 2.5, 2.1],
  ];

  return {
    spots: [],
    dispose() {
      gone = true;
      g.hud.listen(false);
      Object.assign(g.rig.bias, { up: 0, dist: 1, fov: 0 });
      g.rain = 0;
      (g.rainfall.roof.value as Vector4).set(0, 0, 0, 99);
      g.rider.bike.wet = 0;
      if (g.mirror) g.mirror.dusk.value = 1;
      g.air.cloud = g.air.flash = g.air.murk = 0;
      g.air.front = null;
      g.air.haste = 1;
      g.air.mood = null;
      dusk.dispose();
      spouts.dispose();
      if (place.wind) place.wind.value = 1;
      for (const k of ["map", "orm"] as const) paper.look[k]?.dispose();
    },
    update(dt) {
      // `s`: metres along the two streets. The lid closes while the rider still has the cat in front of him, the water waits for the corner
      t += dt;
      const b = g.rider.bike,
        s = b.z < 50 || b.z > 200 ? (b.x > 60 ? 400 : 0) : b.z + Math.max(0, b.x),
        dark = smooth(62, 166, s),
        here = smooth(140, 204, s),
        K = g.air.cloud;
      // who comes from the middle of nowhere finds it as it would be by now
      if (Math.abs(s - was) > 25) {
        if (here > 0.02) g.hud.hush();
        g.rain = here;
        wet = Math.max(wet, smooth(146, 192, s));
      }
      was = s;
      // whoever holds the bars gets a step back and a lift of the chin: what is about to open its eyes is six storeys tall, and has to be there whole
      // the cloud is over the roofs in front long before it is over the sun, and the eye knows what is coming
      g.air.front = damp(g.air.front ?? 0, clamp((s - 58) / 76, 0, 1), 1.6, dt);
      g.air.haste = K > 0.01 && K < 0.97 ? 2.6 : 1;
      const chin = g.auto ? 0 : smooth(98, 122, s) * smooth(178, 162, s);
      if (chin || awed) {
        awed = chin > 0;
        Object.assign(g.rig.bias, { up: 0.17 * chin, dist: 1 + 0.2 * chin, fov: 5 * chin });
      }
      g.air.cloud = damp(K, dark, 1.9, dt);
      const first = g.rain < 0.006;
      g.rain = damp(g.rain, here, 0.9, dt);
      if (first && g.rain >= 0.006) g.hud.hush(); /* the good years are over before the first drop */
      // a stone needs six seconds and a half: spots, then dark, then it shines. Under four drops it never gets past the spots
      if (g.rain > 0.006) wet = Math.max(wet, Math.min(0.24 + 0.76 * smooth(0.02, 0.3, g.rain), wet + dt / 6.5));
      b.wet = wet;
      if (g.mirror) g.mirror.dusk.value = 1 - g.rain;
      g.air.murk = g.rain;
      if (place.wind) place.wind.value = 1 + 2 * dark * (1 - 0.4 * g.rain);
      gloom = Math.max(gloom, K);
      dusk.update(dt, K, smooth(0.35, 1, K), g.air.flash);
      for (const r of rooms)
        if (!r.on && gloom > r.at * 0.9) {
          r.on = true;
          L!.glow(r.id, ...r.c);
        }
      // a photographer would not open the lens to turn this into day
      const noon = g.air.hour,
        [hard, full, pale = 1] = noon.film ?? [1, 1];
      g.air.mood =
        K > 0.01
          ? {
              key: noon.key + (DARK - noon.key) * K,
              film: [hard + (FILM[0] - hard) * K, full + (FILM[1] - full) * K, pale + (FILM[2] - pale) * K],
            }
          : null;
      // the first bolt falls while there is still some sky over the cat: that is what wakes her. The second one waits for the end of the other
      // street, where the sky is wide. Two strokes each, the second one longer
      next -= dt;
      const due = struck === 0 ? K > 0.55 : struck === 1 ? b.x > 30 && Math.sin(b.yaw) > 0.9 : next < 0;
      if (due && dark > 0) {
        next = 7 + d() * 8;
        bolt = 0;
        struck++;
        far = 0.7 + d() * 1.4;
        const e = b.yaw + (struck === 1 ? FIRST : struck === 2 ? SECOND : (d() - 0.5) * 0.16),
          D = 330;
        fire.strike(b.x + Math.sin(e) * D, b.z + Math.cos(e) * D, 210, 6, Math.sin(e), Math.cos(e));
        g.sound.thunder(far, 1.15 - far * 0.25);
      }
      bolt += dt;
      const blaze = Math.exp(-bolt * 22) + (bolt > 0.12 ? 0.85 * Math.exp(-(bolt - 0.12) * 8) * (0.8 + 0.2 * Math.sin(bolt * 90)) : 0);
      g.air.flash = K * blaze;
      fire.set(blaze);
      spouts.update(g.rain);
      cat?.update(dt, struck ? 1 : 0);
      // what the drops are seen against: the grey air, the nearest lamp, the headlight, a bolt
      const R = g.rainfall,
        L_ = g.air.beam,
        lamps = R.lamps.map((l) => l.value as Vector4);
      dusk.nearest(b.x + Math.sin(b.yaw) * 9, b.z + Math.cos(b.yaw) * 9, lamps);
      (R.roof.value as Vector4).set(1, 0, 0, rain.to);
      R.floor.value = place.ground.height(b.x, b.z);
      R.air.value.setRGB(0.5 + 2.4 * blaze, 0.56 + 2.8 * blaze, 0.64 + 3.4 * blaze);
      (R.head.value as Vector3).copy(L_.position);
      const to = R.ahead.value as Vector4;
      n.copy(L_.target.position).sub(L_.position).normalize();
      to.set(n.x, n.y, n.z, L_.intensity > 0 ? 1.6 : 0);
      if (!said && here > 0.6) {
        said = true;
        told = 0;
        g.hud.say("Third year, layoffs everywhere. My CVs went nowhere.");
        g.hud.listen(true);
        void g.clock.wait(9).then(() => g.hud.listen(false));
      }
      const near = ready && Math.abs(b.x - 75) < 110 && b.z > 120;
      mesh.visible = paper.under.visible = near;
      if (!near) return;
      const gust = 1.5 + noise1(t * 0.45) * 2.6 + smooth(0.72, 0.95, noise1(t * 0.8 + 7)) * 2.2,
        steps = Math.max(1, Math.ceil(dt * 90)),
        h = dt / steps,
        eye = g.rig.camera.position,
        pan = g.rainfall.pan;
      let thrown = 0;
      paper.look.shine = 0.17 * (1 + 2.5 * g.air.flash);
      paper.look.lit = 0.62;
      if (told >= 0) told += dt;
      if (last < 0 && b.x > rain.to - 26 && b.speed > 2) last = 0;
      if (last >= 0) last += dt;
      S.forEach((s, i) => {
        if (i === 0 && last >= 0) {
          lead(s, dt);
          n.set(0, 0, 1).applyQuaternion(s.q);
          paper.turn(i, s, n.x * (eye.x - s.at.x) + n.y * (eye.y - s.at.y) + n.z * (eye.z - s.at.z) < 0);
          paper.write(i, s, place.ground.height(s.at.x, s.at.z) + 0.02, eye, t, 0, 0, pan);
          paper.ink(i, 0.6, 1);
          return;
        }
        const T = PASS[i - 1];
        if (T && told > T[0] && told < T[0] + T[1] && g.rider.mode === "ride") {
          const k = (told - T[0]) / T[1];
          pass_(s, k, dt, T[2]);
          paper.turn(i, s, false);
          paper.write(i, s, place.ground.height(s.at.x, s.at.z) + 0.02, eye, t, 0, 0, pan);
          paper.ink(i, 0.72, smooth(0, 0.08, k) * smooth(1, 0.94, k));
          s.age = 9;
          if (k > 0.94) s.at.x = -99;
          return;
        }
        s.age += dt;
        const y = place.ground.height(s.at.x, s.at.z),
          floor = y + 0.012 + (i % 11) * 0.0007,
          was = s.down;
        for (let k = 0; k < steps; k++) fly(s, h, gust, floor);
        if (was > 0 && s.down === 0) thrown++;
        const mid = middle(s.at.x);
        if (Math.abs(s.at.z - mid) > ASIDE) {
          s.v.z *= -0.3;
          s.at.z = clamp(s.at.z, mid - ASIDE, mid + ASIDE);
        }
        // whoever is left behind comes back from above, dry, further on: the street never runs out of them
        // Around the mouth of the tunnel one in three has gone already
        const end = rain.to - (s.k < 0.34 ? 32 : 3);
        if (s.at.x > end || s.at.x < b.x - (b.speed > 3 ? 9 : 24)) {
          const x = clamp(b.x + 13 + s.k * 26 + r() * 9, rain.from + 4, end - 5);
          s.age = 0;
          s.at.set(x, y + 1.8 + r() * 4.6, middle(x) + (gutter(i) || (r() - 0.5) * 7.4));
          s.page = Math.abs(s.at.z - middle(x)) < 3.7 || i % 3 ? 1 : 0;
          if (Math.abs(s.at.x - b.x) > 12) {
            s.v.set(gust * 0.5, 0, 0);
            s.w.set(r() * 4 - 2, r() * 4 - 2, r() * 4 - 2);
            s.down = 0;
            s.soak = 0.35 * g.rain * s.k;
            s.worn = 0.0005;
            s.lift = 0;
          }
        }
        n.set(0, 0, 1).applyQuaternion(s.q);
        paper.turn(i, s, n.x * (eye.x - s.at.x) + n.y * (eye.y - s.at.y) + n.z * (eye.z - s.at.z) < 0);
        const lie = s.down > 0 ? 0.12 : 0,
          gx = lie && clamp((place.ground.height(s.at.x + lie, s.at.z) - y) / lie, -0.15, 0.15),
          gz = lie && clamp((place.ground.height(s.at.x, s.at.z + lie) - y) / lie, -0.15, 0.15);
        paper.write(i, s, floor, eye, t, gx, gz, pan);
        const dx = s.at.x - eye.x,
          dy = s.at.y - eye.y,
          dz = s.at.z - eye.z,
          high = dy / (Math.hypot(dx, dz) + 0.1);
        /* wet paper is grey, but on wet stones nothing is paler: as dark as them, a sheet was a tile */ paper.ink(
          i,
          s.down > 0
            ? 0.74 - 0.28 * s.soak
            : (0.4 + 0.6 * smooth(0.02, 0.16, high) * smooth(14, 5, Math.abs(s.at.z - middle(s.at.x)) * 2.5)) * (1 - 0.3 * s.soak),
          smooth(0, 0.7, s.age),
        );
      });
      paper.flush();
      rustle -= dt;
      if (thrown && rustle < 0) {
        g.sound.hit("paper", 0.5);
        rustle = 0.5;
      }
    },
  };
};
