// The Colosseum at night, switched on by whoever rides past. Old lamps strike one after the other and run ahead along the
// arches; over eight of them a projector throws the name of something I made, and takes a moment to focus.
import { CanvasTexture, SRGBColorSpace, Vector3 } from "three/webgpu";
import type { Game, Play, PlayMaker, Spot } from "../game.ts";
import { pack } from "../core/pack.ts";
import { clamp, damp, smooth, wrap } from "../core/math.ts";
import { WORK } from "../words.ts";
import { BAND, PLAN, bayNear, ring } from "../world/colosseum.ts";
import { moonlight } from "../core/matter.ts";
import { moon } from "../world/moon.ts";
import type { Place } from "../world/place.ts";
import { gather, shades, traffic } from "./crowd.ts";
import { upright, view } from "./kit.ts";

const n = PLAN.bays,
  SERIF = "Palatino, 'Palatino Linotype', 'Book Antiqua', 'Noto Serif', Georgia, serif";
const wrapBay = (i: number) => ((Math.round(i) % n) + n) % n,
  apart = (a: number, b: number) => {
    const d = (((a - b) % n) + n) % n;
    return d > n / 2 ? d - n : d;
  };

/** Thrown under the name: one row, in letters as tall as an arm, or nobody reads it from a saddle. Cut from what the page says about that thing, never written anew. */
const ROW: Record<string, string> = {
  bench: "Traps hidden in real agent skills",
  injection: "Finds hidden instructions in files",
  glance: "Memory for agents",
  wrapped: "Your year with coding agents",
  adapter: "PyTorch code on OpenVINO",
  openvino: "11 pull requests in Intel's toolkit",
  faqbuddy: "My thesis",
  prisma: "Every exam question, tested",
};
const under = (w: (typeof WORK)[number]) => {
  const r = ROW[w.id];
  return r && w.line.includes(r) ? r[0].toUpperCase() + r.slice(1) : "";
};

/** Cut as the Romans did: capitals, and a dot where we would leave a space. `width` is in bays. */
function inscription(title: string, line = "", width = 0, broad = false) {
  const c = document.createElement("canvas"),
    x = c.getContext("2d")!,
    name = title.toUpperCase().replace(/[-_ ]+/g, "\u2009\u00b7\u2009"),
    H = line ? 512 : 256;
  width ||= clamp(1.6 + name.length * 0.07, 2.3, 2.62);
  c.height = H;
  c.width = Math.min(4096, Math.round((H * width * ring().W) / (BAND.to - BAND.from) / 4) * 4);
  x.textAlign = "center";
  let mid = c.width / 2;
  const room = c.width * (line ? 0.86 : 0.95),
    set = (weight: number, size: number) => {
      x.font = `${weight} ${size}px ${SERIF}`;
    },
    wide = (s: string) => x.measureText(s).width;
  let big = line ? 268 : 250;
  set(700, big);
  big *= Math.min(1, room / wide(name));
  set(700, big);
  const cap = big * 0.7,
    GAP = 46;
  let size = 0;
  if (line) {
    set(600, 100);
    size = Math.min(100 * (room / wide(line)), 168);
    if (broad) size = Math.max(size * 1.3, 176);
    /* the longest row came out a fifth smaller than the others, and it is the one that goes furthest round the bend */ size = Math.min(
      size,
      H * 0.88 - cap - GAP,
    );
    // the row under the name may be wider than the name: it is the one that says what the thing is, and it has to be read from a saddle
    const w = Math.round((size * wide(line)) / 100 / 0.92 / 4) * 4;
    if (w > c.width) {
      width *= w / c.width;
      c.width = w;
      mid = w / 2;
      x.textAlign = "center";
    }
  }
  const top = (H - cap - (line ? GAP + size * 0.95 : 0)) / 2,
    write = () => {
      set(700, big);
      x.fillText(name, mid, top + cap);
      if (line) {
        set(600, size);
        x.fillText(line, mid, top + cap + GAP + size * 0.76);
      }
    };
  // light leaks round the edge of every letter and settles on the stone about it: without this it looks like white paint. It is gone before the edge of the picture, or the wall would show the frame of a slide
  x.shadowColor = "rgba(255, 214, 160, 0.3)";
  x.shadowBlur = H * 0.12;
  x.fillStyle = "#ffe8c6";
  write();
  x.shadowColor = "transparent";
  x.globalCompositeOperation = "destination-in";
  for (const [w, h] of [
    [c.width, 0],
    [0, H],
  ]) {
    const g = x.createLinearGradient(0, 0, w, h),
      e = w ? 0.07 : 0.1;
    for (const [at, a] of [
      [0, 0],
      [e * 0.5, 0.3],
      [e, 1],
      [1 - e, 1],
      [1 - e * 0.5, 0.3],
      [1, 0],
    ])
      g.addColorStop(at, `rgba(0, 0, 0, ${a})`);
    x.fillStyle = g;
    x.fillRect(0, 0, c.width, H);
  }
  x.globalCompositeOperation = "source-over";
  x.fillStyle = "#ffe8c6";
  write();
  const t = new CanvasTexture(c);
  t.colorSpace = SRGBColorSpace;
  t.anisotropy = 8;
  return { t, width };
}
/** A sodium lamp: it stutters, gives up, then warms from ember to gold in a couple of seconds. */
const strike = (t: number, luck: number) => {
  if (t <= 0) return 0;
  const a = 0.06 + luck * 0.1,
    b = a + 0.1 + luck * 0.12,
    c = b + 0.06;
  if (t < a) return 0.5;
  if (t < b) return 0.03;
  if (t < c) return 0.3;
  const k = Math.min(1, (t - c) / 2.4);
  return 0.14 + 0.86 * k * k * (3 - 2 * k);
};

/** How each lamp has aged: nothing at all where one is broken, always the same ones. Somebody chose them: never under a name, and
 *  where the wall is seen from the terrace the dark ones make it round. Storeys 0 to 2, then the row that washes the attic. */
const BROKEN = [
    [13, 16, 22, 27, 33, 38],
    [14, 19, 25, 26, 32, 37],
    [13, 17, 18, 24, 29, 30, 36, 40],
    [14, 16, 19, 20, 23, 26, 29, 31, 34, 37, 39],
  ],
  FORCE = [0.62, 1, 0.92, 0.62];
const mood = (f: number, i: number) => {
  const h = Math.abs(Math.sin(i * 12.9898 + f * 78.233) * 43758.5453) % 1;
  if (i >= PLAN.from && i <= PLAN.to ? BROKEN[f].includes(i) : h > 0.7) return 0;
  return FORCE[f] * (0.36 + 0.94 * ((h * 7.13) % 1) ** 0.8);
};
/** Somebody is always at work in there: these are on before you arrive, and tell from far away what the rest will be like. */
const AWAKE = [
  [20, 30, 35],
  [13, 15, 16, 18, 21, 23, 24, 28, 29, 31, 34, 36, 39],
  [14, 15, 16, 20, 21, 22, 27, 28, 33, 34, 37, 39],
  [17, 18, 24, 25, 30, 33, 38],
];

/** Height of the wall on the terrace, measured on the stone where he sits (it goes down six millimetres for every metre to his right), and of the one his clips were
 *  made for. Built in cut stone it is 2.3 cm over what the plan says: with the old number whoever sat on it sat in it, and every shade was under the stone. */
const WALL = 0.863,
  SEAT = 0.48;
/** From how many bays away a name lights up: from further it is seen along the wall, and its letters are sticks. */
const SEEN = 4.6;
/** How far from him Lulù sits: his arm is made for this. */
const HER = 0.56;

export const arches: PlayMaker = (g: Game, place: Place): Play => {
  const C = place.colosseum,
    oval = place.plan.colosseum!,
    luck = Float32Array.from({ length: n * 3 }, (_, i) => Math.abs(Math.sin(i * 91.7) * 43758.5) % 1);
  if (C) C.base.value = 0.36;
  const works = WORK.map((w, k) => {
    // names stand where the plan says, between one bay and the next if need be
    const t = ((place.plan.zones.arches as { projects: number[] }).projects[k] * Math.PI) / 180,
      x = oval.a * Math.cos(t),
      z = oval.b * Math.sin(t),
      b = bayNear(x, z),
      bay = b.i + ((x - b.x) * -b.nz + (z - b.z) * b.nx) / ring().W,
      s = place.route.project(b.x + b.nx * 15, b.z + b.nz * 15).s - 11,
      q = place.route.at(s); // the name is read while it is still ahead
    return {
      w,
      b,
      bay,
      x,
      z,
      nx: b.nx,
      nz: b.nz,
      q,
      s,
      sheet: C ? inscription(w.name, under(w), 0, innerWidth > innerHeight) : null,
      on: 0,
      leaving: false,
      under: false,
      shown: false,
      seen: false,
    };
  });
  /** Where the last of them is read, in metres of the ride. */
  const LAST = Math.max(...works.map((k) => k.s + 11));
  /** Seconds since each lamp was switched on: storeys follow one another. */
  const since = new Float32Array(n * 3).fill(-1),
    force = Float32Array.from({ length: n * 4 }, (_, j) => mood(Math.floor(j / n), j % n)),
    early = new Float32Array(n * 4);
  AWAKE.forEach((l, f) =>
    l.forEach((i, k) => {
      early[f * n + i] = (0.5 + 0.4 * ((k * 0.618) % 1)) * FORCE[f];
    }),
  );
  let lo = 0,
    hi = -1,
    all = false,
    inYard = 0,
    onTerrace = 0,
    onSlope = 0,
    told = false,
    rest = -1;
  const light = (i: number) => {
    const b = wrapBay(i);
    if (since[b] >= 0) return;
    for (let f = 0; f < 3; f++) since[f * n + b] = 0;
    if (Math.abs(i - (lo + hi) / 2) < 40) g.sound.hit("switch", 0.16);
  };
  const spots: Spot[] = works.map((k) => ({
    id: `work-${k.w.id}`,
    x: k.q.x,
    z: k.q.z,
    r: 9.5,
    s: k.s,
    label: "See it on GitHub",
    quiet: true,
    link: k.w.url,
    act: () => {},
    on: () => ({ x: k.x, y: BAND.from - 1.85, z: k.z }),
  }));
  // who made all this, written the way emperors did
  const narrow = innerWidth < innerHeight,
    signed = C ? inscription("LVCA TAM FECIT", "", narrow ? 4.3 : 7) : null;
  let sign = 0;
  // the clothes he sits in come along by themselves during the ride, and at the latest behind the black
  let changing: Promise<void> | null = null,
    changed = false;
  const change = () =>
    (changing ??= (g.rider.cast.lounge?.() ?? Promise.resolve())
      .catch(() => {})
      .then(() => {
        changed = true;
      }));
  const m = place.plan.markers.muretto,
    edge = (() => {
      const w = place.plan.walls.find((q) => q.id === "muretto")?.pts ?? [
        [0, 159.6],
        [1, 159.6],
      ];
      for (let i = 0; i + 1 < w.length; i++) {
        const [a, b] = [w[i], w[i + 1]];
        if ((a[0] - m.x) * (b[0] - m.x) <= 0) return a[1] + ((b[1] - a[1]) * (m.x - a[0])) / (b[0] - a[0] || 1);
      }
      return w[0][1];
    })(),
    sit: Spot = {
      id: "muretto",
      x: m.x,
      z: m.z + 3,
      r: 9,
      s: place.route.length - 90,
      label: "Sit down",
      last: true,
      on: () => ({ x: m.x, y: place.ground.height(m.x, m.z) + WALL + 0.05, z: edge }),
      act: async () => {
        void change();
        const r = g.rider,
          y = place.ground.height(m.x, m.z),
          top = y + WALL,
          tall = upright();
        all = true;
        if (touch) touch.visible = true;
        g.rig.play(view([m.x + 2.4, y + 2.1, m.z + 7], [m.x * 0.6, y + 6, 90], 50), 2.6);
        await g.clock.wait(r.dismount(g.journey.world) + 0.5);
        await g.fade(true, 0.4);
        await g.clock.until(() => changed, 2.5);
        Object.assign(r, { doing: "sit_wall", x: m.x, z: edge, y: top - SEAT - 0.01, yaw: Math.PI, pace: 0 });
        Object.assign(r.cat, { x: m.x + HER, z: edge - 0.02, y: top - 0.012, yaw: Math.PI, pace: 0, sit: 1 });
        rest = 0;
        g.rig.play(
          tall
            ? view([m.x + 0.46, y + 1.4, edge + 3.3], [m.x - 1, y + 11, 60], 44)
            : view([m.x + 1.04, y + 1.3, edge + 2.5], [m.x - 6.5, y + 9.5, 60], 38),
          0.01,
        );
        await g.clock.wait(0.5);
        await g.fade(false, 0.9);
        g.rig.play(
          tall
            ? view([m.x + 0.6, y + 1.9, edge + 4.9], [m.x - 1, y + 14, 60], 50)
            : view([m.x + 1.74, y + 1.42, edge + 3.35], [m.x - 5, y + 12.8, 60], 43),
          tall ? 5 : 11,
        );
        await g.clock.wait(2.4);
        g.hud.end(true);
        g.hud.say("That's my day. Come say hi.", 1e6);
        await g.clock.wait(1.2);
        g.hud.hint(g.input.touch ? "" : "E", "One more ride");
        await g.enough((d) => {
          const stops = [g.input.on("act", d), g.input.on("tap", d)];
          g.hud.leave(null);
          g.hud.onAct = d;
          return () => stops.forEach((f) => f());
        }, true);
        g.hud.end(false);
        g.hud.hint(null);
        await g.fade(true, 0.35);
        rest = -1;
        if (touch) touch.visible = false;
        r.mount();
        g.rig.play(null, 0.01);
        g.rig.snap(r.subject());
        // he asked for one more ride: the scooter takes him there, also when he had come here by hand
        g.auto = true;
        await g.fade(false, 0.5);
      },
    };
  sit.s = place.route.project(m.x, m.z + 4, place.open[1] - 60, 60).s;
  spots.push(sit);

  // on the low side too somebody has left a lamp on: one arch in three, never at the same step
  if (C)
    for (const [f, l] of [
      [0, [0, 2, 5, 7, 45, 47, 50, 53, 55, 58, 61, 63, 66, 69, 71, 74, 76, 79]],
      [1, [1, 4, 6, 44, 46, 49, 52, 56, 59, 62, 65, 68, 70, 73, 77, 78]],
    ] as const)
      for (const i of l) {
        force[f * n + i] = Math.max(force[f * n + i], 0.62);
        early[f * n + i] = 0.34 + 0.2 * ((i * 0.618) % 1);
      }

  if (C) void g.rider.later.then(() => pack.later(change));
  // the moon has just come up where the wall is broken, and nobody has mentioned it
  let silver = 0;
  const luna = C ? moon(11, 17, 1.7) : null,
    cars = C ? traffic(place) : null;
  if (luna) {
    place.root.add(luna.mesh);
    void gather(g, place);
  }

  const stone = (dx: number) => place.ground.height(m.x, m.z) + WALL + 0.003 - 0.0062 * dx,
    shade = (dx: number, dz: number, w: number, d: number) => [m.x + dx, stone(dx), edge + dz, w, d],
    touch = C
      ? shades([shade(0, -0.06, 0.36, 0.25), shade(0, -0.05, 0.28, 0.19), shade(-0.47, -0.1, 0.27, 0.2), shade(HER, -0.035, 0.16, 0.17)])
      : null;
  if (touch) {
    touch.visible = false;
    place.root.add(touch);
  }

  const lamps = (dt: number, here: number) => {
    if (inYard > 0.15) {
      // the light starts where you come in, then runs ahead faster than you do
      if (hi < lo) {
        lo = here - 4;
        hi = here + 4;
        for (let i = lo; i <= hi; i++) light(i);
      }
      const pace = dt * 3.1,
        from = Math.floor(lo),
        to = Math.ceil(hi),
        at = lo + apart(here, lo);
      if (hi - lo < n - 1) {
        lo = Math.max(Math.min(lo, at - 9), lo - pace);
        hi = Math.min(Math.max(hi, at + 9), hi + pace);
        for (let i = Math.floor(lo); i < from; i++) light(i);
        for (let i = to + 1; i <= Math.ceil(hi); i++) light(i);
      }
    }
    if (all && hi >= lo && hi - lo < n - 1) {
      const from = Math.floor(lo),
        to = Math.ceil(hi);
      lo -= dt * 7;
      hi += dt * 7;
      for (let i = Math.floor(lo); i < from; i++) light(i);
      for (let i = to + 1; i <= Math.ceil(hi); i++) light(i);
    } else if (all && hi < lo) {
      lo = hi = 20;
      light(20);
    }
    if (!C) return;
    for (let f = 0; f < 3; f++)
      for (let i = 0; i < n; i++) {
        const j = f * n + i;
        if (since[j] >= 0) since[j] += dt;
        const on = since[j] < 0 ? 0 : strike(since[j] - f * 0.85 - luck[j] * 0.35, luck[j]);
        C.level(i, f, Math.max(early[j], on * force[j]));
        if (f === 2)
          C.level(i, 3, Math.max(early[3 * n + i], since[j] < 0 ? 0 : force[3 * n + i] * strike(since[j] - 2.7 - luck[j] * 0.6, luck[j])));
      }
    for (const k of works) if (since[k.b.i] < 0) C.level(k.b.i, 0, Math.max(early[k.b.i], 0.09));
  };
  // the words on the page have the corner at the top left: a name goes out before it slides under them
  let desk: DOMRect | null = null,
    measured = 9;
  const corner = new Vector3(),
    hides = (k: (typeof works)[number]) => {
      if (!desk || !desk.width || !k.sheet) return false;
      const half = (k.sheet.width * ring().W) / 2,
        cam = g.rig.camera;
      let x0 = 1e9,
        y0 = 1e9,
        y1 = -1e9,
        x1 = -1e9;
      for (const [u, y] of [
        [-1, BAND.from],
        [-1, BAND.to],
        [1, BAND.from],
        [1, BAND.to],
      ]) {
        corner.set(k.x - k.nz * u * half, y, k.z + k.nx * u * half).project(cam);
        if (corner.z > 1) return true;
        const px = (corner.x * 0.5 + 0.5) * innerWidth,
          py = (0.5 - corner.y * 0.5) * innerHeight;
        x0 = Math.min(x0, px);
        x1 = Math.max(x1, px);
        y0 = Math.min(y0, py);
        y1 = Math.max(y1, py);
      }
      return x0 < desk.right + 40 && x1 > desk.left && y0 < desk.bottom + 24 && y1 > desk.top;
    };
  // one name at a time: the next one waits until this has gone by, and lights up as it goes out
  let read = -1;
  const names = (dt: number, x: number, z: number, here: number, way: number) => {
    let next = -1,
      best = 1e9;
    works.forEach((k, i) => {
      const a = apart(k.bay, here) * way;
      if (a > 1.2 && a < SEEN && a < best && !k.under) {
        best = a;
        next = i;
      }
    });
    if (next !== read && (read < 0 || works[read].on < 0.3 || next < 0)) read = next;
    if ((measured += dt) > 1) {
      measured = 0;
      desk = document.getElementById("who")?.getBoundingClientRect() ?? null;
    }
    works.forEach((k, i) => {
      const ahead = apart(k.bay, here) * way,
        d = Math.hypot(k.q.x - x, k.q.z - z),
        lit = since[k.b.i] > 1.1,
        near = ahead > -1.4 && ahead < SEEN;
      if (!near) k.under = false;
      else if (k.on > 0 && hides(k)) k.under = true;
      const want = lit && inYard > 0.2 && near && !k.under && i === read && i === next;
      k.leaving = !want;
      k.on = clamp(k.on + (want ? dt / 0.42 : -dt / 0.55), 0, 1);
      spots[i].r =
        k.on > 0.5 ? 28 : 0; /* the button speaks of the name one is reading, for as long as it can be read, or it is not there */
      if (want && !k.shown) {
        k.shown = true;
        g.sound.note([57, 60, 64, 67, 69, 72, 76, 81][i], 0.42);
      }
      if (!k.seen && k.on > 0.6 && d < 24) {
        k.seen = true;
        if (works.every((q) => q.seen) && !told) {
          told = all = true;
          g.hud.say("That's the lot, for now.");
        }
      }
    });
    // two projectors for eight names: each serves whoever is nearest among its own. The last night belongs to the signature
    sign = clamp(sign + (rest > 3.2 ? dt / 2.2 : -dt), 0, 1);
    if (C && signed && sign > 0) {
      C.projector.set(0, signed.t, narrow ? 14.4 : 15.7, signed.width, 0);
      C.projector.value(0, 1.5 * smooth(0, 1, sign), 6 * (1 - smooth(0, 1, sign)) ** 2);
      C.projector.value(1, 0);
    } else if (C)
      for (const slot of [0, 1] as const) {
        const k = works.reduce((a, q, i) => (i % 2 === slot && q.on > a.on ? q : a), works[slot]),
          focus = smooth(0, 1, k.on);
        if (k.on > 0) C.projector.set(slot, k.sheet!.t, k.bay, k.sheet!.width, 0);
        /* it comes into focus, but goes out sharp: a blur without letters is a stain */ C.projector.value(
          slot,
          1.7 * focus * (k.on < 1 ? 0.85 + 0.15 * Math.sin(k.on * 61) : 1),
          k.leaving ? 0 : 5 * (1 - smooth(0, 0.62, k.on)) ** 3,
        );
      }
  };
  return {
    spots,
    compass: () => {
      const k = works.find((w) => w.on > 0.25 && !w.leaving) ?? works.find((w) => !w.seen);
      /* the cat reads what he reads */ return k && g.ride.s > works[0].s - 160 ? { x: k.b.x, y: 5, z: k.b.z } : null;
    },
    update(dt) {
      const r = g.rider,
        b = r.bike,
        x = r.mode === "ride" ? b.x : r.x,
        z = r.mode === "ride" ? b.z : r.z,
        bay = bayNear(x, z),
        out = (x - bay.x) * bay.nx + (z - bay.z) * bay.nz,
        close = z > -8 && out < 32 ? 1 : 0;
      inYard = damp(inYard, close, 1.4, dt);
      const yaw = r.mode === "ride" ? b.yaw : r.yaw,
        left = -(Math.cos(yaw) * bay.nx - Math.sin(yaw) * bay.nz),
        way = Math.sin(wrap(yaw - bay.yaw)) > 0 ? -1 : 1; // bays are counted the other way round from the ride
      // what the sky does to the stone hardly counts once somebody has switched the lamps on: arches rule, the wall between them stays dark.
      // Riding under it the eye is wide open for the dark square, so the sky gives less and the lamps more than from the terrace
      if (C) {
        C.base.value = damp(C.base.value, 0.36 + 0.04 * onTerrace - 0.08 * inYard, 0.8, dt);
        C.lamp.value = damp(C.lamp.value, 1.25 + 0.35 * inYard, 0.8, dt);
      }
      // from below the hill hides the two tunnels, but not from the machine that draws: forty calls for nothing
      if (C) {
        const v = g.rig.camera.position,
          below = v.z < 120 || (v.z < 152 && Math.abs(v.x) > 60);
        for (const t of Object.values(place.runs)) t.root.visible = !below;
      }
      luna?.follow(g.rig.camera);
      // on the road it is a thread of cold light on a shoulder; on the wall, where nothing else moves, it is what draws the three of them
      if (luna) {
        silver = damp(silver, g.journey.open * (rest >= 0 ? 2.1 : 0.4), 1.2, dt);
        moonlight.colour.value.setRGB(0.34, 0.47, 0.72).multiplyScalar(silver);
        moonlight.from.value.set(0.52, 0.4, -0.75).normalize();
      }
      cars?.(dt, g.rig.camera.position);
      lamps(dt, bay.i);
      names(dt, x, z, bay.i, way);
      // the eye leaves the road to the scooter and goes along the wall
      const look = g.scene || r.mode !== "ride" ? 0 : 1,
        calm = g.auto ? 1 : 0.6,
        aside = clamp(wrap(Math.atan2(-x, -z) - yaw), -1.6, 1.6);
      onTerrace = damp(onTerrace, z > 145 && g.journey.open > 0.9 ? 1 : 0, 1.4, dt);
      const up = place.ground.height(x, z);
      onSlope = damp(onSlope, up > 0.6 && up < 7.9 && z < 158 && g.journey.open > 0.9 ? 1 : 0, 1.1, dt);
      // upright there is room for one name at a time, so the eye goes to the one that is lit
      // after the last name there is nothing more to read: he goes quicker, the eye comes down to his wheels and holds on to the monument until the road turns away from it
      const past = smooth(4, 22, g.ride.s - LAST) * inYard,
        hold = past * calm * clamp(Math.abs(aside) - 1.66, 0, 0.45) * smooth(0, 0.5, Math.abs(left)) * Math.sign(left);
      const tall = smooth(1.25, 0.55, g.rig.camera.aspect),
        lit = works.reduce((a, q) => (q.on > a.on ? q : a)),
        there = clamp(wrap(Math.atan2(lit.x - x, lit.z - z) - yaw), -1.35, 1.35),
        along = 0.66 * left + (there - 0.66 * left) * tall * smooth(0, 0.6, lit.on);
      Object.assign(g.rig.bias, {
        yaw: look * (along * inYard + hold + aside * calm * ((0.62 + 0.3 * tall) * onTerrace + (0.42 + 0.3 * tall) * onSlope)),
        up: 0.29 * inYard - 0.17 * past + look * (0.1 * onTerrace + 0.08 * onSlope),
        dist: 1 + (0.3 + 0.2 * tall) * look * inYard,
        fov: look * ((6 + 7 * tall) * inYard + 6 * onTerrace),
      });
      g.hands.stroll = inYard > 0.4 ? 7 : Infinity;
      g.pilot.cruise = inYard > 0.4 ? 4.1 + 4 * past : onTerrace > 0.4 ? 7.5 : 11.5;
      // on the wall he looks, and now and then strokes her
      if (rest >= 0) {
        rest += dt;
        const k = rest % 15;
        r.doing = k > 5 && k < 10.5 ? "pet" : "sit_wall";
      }
    },
    dispose() {
      Object.assign(g.rig.bias, { yaw: 0, up: 0, dist: 1, fov: 0 });
      g.pilot.cruise = 11.5;
      g.hands.stroll = Infinity;
      works.forEach((k) => k.sheet?.t.dispose());
      signed?.t.dispose();
      luna?.dispose();
      if (luna) moonlight.colour.value.setRGB(0, 0, 0);
    },
  };
};
