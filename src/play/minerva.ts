// Minerva at the university, at the blue hour. A few books turn in the open sky on her other side, away from what is written on the walls. Ask, and the right ones come down
// and open in front of you, each with its source. When there is no source, they all fly off.
import { CanvasTexture, Matrix4, Mesh, PlaneGeometry, Quaternion, SRGBColorSpace, Vector3 } from "three/webgpu";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { softAt } from "../actors/lit.ts";
import type { Game, Play, PlayMaker } from "../game.ts";
import type { Place } from "../world/place.ts";
import { arrange as fit, clear, softly, tintOf, type Look, type Soft } from "../core/matter.ts";
import { bulbs } from "../core/bulbs.ts";
import { gentle } from "../core/gentle.ts";
import { clamp, damp, lerp, smooth, wrap } from "../core/math.ts";
import { ASK, INVITE, type Fact } from "../words.ts";
import { MIRRORED, asMoving } from "../world/sun.ts";
import { bindings, coverOf } from "./bindery.ts";
import { Book, Flight, PAGE, Shade, print } from "./book.ts";
import { Flock } from "./flock.ts";
import { WATER, goddessOf } from "./goddess.ts";
import { find } from "./library.ts";
import { view, words } from "./kit.ts";

/** Once it has arrived the eye does not stop: for almost half a minute it goes on towards her, slower than anybody notices, by this much of the way. The books come along. */
const NEARER = 0.085,
  /** And it rises, as somebody does who stands on tiptoe to see her whole, metres. */ RISE = 0.4,
  LONG = 26,
  /** Seconds on the wall with the words. */ READ = 5.4,
  /** Somebody asked, read and went for a coffee: after this long without a touch the day goes on. Reading and thinking of another question take their time. */ STAY = 90,
  creep = (t: number) => {
    const k = Math.min(1, t / LONG);
    return gentle ? 0 : k * k * (3 - 2 * k) * 0.35 + (1 - (1 - k) ** 2) * 0.65;
  };
/** What to ask first: the work, the cat, and the one she will not answer. The rest comes after the first answer. */
const FIRST = new Set([1, 3, 4]);
/** Where he stands, where she sits (on the rim, of course), and where we look from. */
/** On a wide screen the eye stands two metres to the side: from there the crest is past the last letter of VRBIS. */
const WIDE = { eye: [1.95, 1.56, 87.1], stand: [1.18, 90.45], rim: [1.42, 0.56, 91.42], look: [3.12, 2.6, 100] } as const,
  TALL = { eye: [0.62, 1.56, 87.1], stand: [-0.03, 90.4], rim: [0.86, 0.56, 91.42], look: [0, 0.1, 100] } as const,
  /** With a book open on a tall screen the eye looks lower by this much: she goes up, and her face is over the page and not behind it. */ UNDER = 1.66,
  FOV = 42,
  upright = () => innerWidth / innerHeight < 0.9;

export const minerva: PlayMaker = (g: Game, place: Place): Play => {
  const m = place.plan.markers.ask,
    she = goddessOf(place),
    X = she?.x ?? 0,
    Z = she?.z ?? 100,
    light = place.level ? { info: place.level.info.probes, data: place.level.probes.map.image.data as Uint32Array } : null,
    phone = g.stage.tier.lod === 1;
  const sky: Soft = light ? softAt(light, X, 6, Z) : softly();
  if (light) {
    tintOf(sky, 3, 0.86, 0.56, 0.31);
    /* from below the lamps of the square: a cover is red, green or ochre, and has to be seen to be */ sky.y = 3;
    sky.low = 0;
    sky.high = 14;
  }
  const flock = new Flock(4, phone ? 3 : 5, phone ? 2 : 8, bindings(phone ? 1024 : 2048), sky, phone);
  place.root.add(flock.mesh);
  asMoving(flock.mesh);
  flock.mesh.layers.disable(2);
  // by the light of the lamps under her chin and of the page itself
  const lamp = softly();
  [
    [0.42, 0.4, 0.42],
    [0.42, 0.4, 0.42],
    [0.46, 0.46, 0.54],
    [0.6, 0.4, 0.22],
    [0.5, 0.4, 0.3],
    [0.62, 0.54, 0.44],
  ].forEach((c, i) => {
    tintOf(lamp, i, c[0], c[1], c[2]);
    tintOf(lamp, i + 6, c[0], c[1], c[2]);
  });
  const box = document.querySelector<HTMLElement>("#ask")!,
    form = box.querySelector("form")!,
    field = box.querySelector("input")!,
    chips = box.querySelector<HTMLElement>(".chips")!,
    answer = box.querySelector<HTMLElement>(".answer")!,
    out = box.querySelector<HTMLButtonElement>(".leave")!;
  const eye = new Vector3(),
    face = new Quaternion(),
    right = new Vector3(),
    up = new Vector3(),
    ahead = new Vector3();
  let set: typeof WIDE | typeof TALL = WIDE,
    /** Seconds since the eye arrived, and the picture it is taking. */ here = 0,
    low = 0,
    shot = view([0, 0, 0], [0, 0, 1], FOV);
  const to = new Vector3(),
    aim = () => {
      set = upright() ? TALL : WIDE;
      eye.fromArray(set.eye);
      eye.lerp(to.fromArray(set.look), NEARER * creep(here));
      if (set === WIDE) eye.y += RISE * creep(here);
      if (set === TALL) to.y -= UNDER * low;
      shot.pos.copy(eye);
      shot.look.copy(to);
      const M = new Matrix4().lookAt(eye, to, new Vector3(0, 1, 0));
      face.setFromRotationMatrix(M);
      M.extractBasis(right, up, ahead);
      ahead.negate();
    };
  aim();
  let books: Flight[] = [],
    given: Flight[] = [],
    front = 0,
    want = 0,
    flood = 1,
    on = false,
    leave: (() => void) | null = null,
    near = 0,
    rustle = 0,
    heading: { x: number; z: number; yaw: number; t: number; then?: () => void } | null = null,
    asked = 0,
    last = "",
    film = -1,
    cue = 0,
    typed: { q: string; t: number } | null = null;
  const spot = new Vector3(),
    tilt = new Quaternion(),
    AX = new Vector3(1, 0, 0),
    UP = new Vector3(0, 1, 0),
    OUT = new Vector3(0, 0, 1);

  /** On a wide screen the book on the left and her on the right, on a tall one the book under her. One is open and can be read; the others wait above it with their covers shut, and a label says which is which. */
  const arrange = () => {
    const a = innerWidth / innerHeight,
      tall = set === TALL,
      fov = (FOV * lerp(1, 1.25, smooth(1.25, 0.55, a)) * Math.PI) / 180,
      foot = ((box.hidden ? 0 : box.offsetHeight) + innerHeight * 0.04) / innerHeight,
      wide = PAGE.w * 2;
    let q = 0;
    books.forEach((b, i) => {
      if (b.away) return;
      const me = i === front,
        k = me ? 0 : q++,
        d = me ? 0.92 : 1.2 + k * 0.12,
        H = 2 * d * Math.tan(fov / 2),
        W = H * a,
        hp = me
          ? tall
            ? Math.min(0.385 * H, (0.84 * W * PAGE.h) / PAGE.w)
            : Math.min(0.387 * H, (0.357 * W * PAGE.h) / wide)
          : tall
            ? Math.min(0.11 * H, (0.31 * W * PAGE.h) / wide)
            : Math.min(0.19 * H, (0.24 * W * PAGE.h) / wide),
        s = hp / PAGE.h;
      b.big = s;
      b.wants = me ? 0 : 1;
      const x = me ? (tall ? -(PAGE.w * s) / 2 : -0.25 * W) : tall ? (k ? 0.32 : -0.32) * W : (k ? -0.29 : -0.188) * W - (PAGE.w * s) / 2,
        y = me
          ? tall
            ? (foot - 0.5) * H + hp * 0.54
            : Math.max(-0.062 * H, (foot - 0.5) * H + hp * 0.54)
          : tall
            ? (foot - 0.5) * H + 0.475 * H
            : (k ? 0.335 : 0.345) * H;
      b.goal.copy(eye).addScaledVector(ahead, d).addScaledVector(right, x).addScaledVector(up, y);
      b.look.copy(face).multiply(tilt.setFromAxisAngle(AX, me ? (tall ? -0.19 : -0.34) : 0.12));
      if (!me) b.look.multiply(tilt.setFromAxisAngle(UP, k ? 1.3 : 1.18));
      else if (!tall)
        b.look
          .multiply(tilt.setFromAxisAngle(UP, 0.27))
          .multiply(tilt.setFromAxisAngle(OUT, 0.035)); /* held in the air, not hung on the glass */
    });
  };
  const choose = (i: number) => {
    if (!books[i] || books[i].away || i === front) return;
    front = i;
    books[i].hurry();
    g.sound.hit("paper", 0.5);
    mark();
  };
  /** The open book says its own title: next to where its words come from stands what that line is, or it reads like something the goddess has just said. The shut ones keep their names. */
  const mark = () =>
    answer.querySelectorAll("li").forEach((l, i) => {
      const on = given[i] === books[front],
        b = l.querySelector("button")!;
      l.classList.toggle("on", on);
      b.textContent = on ? "Source" : b.dataset.title!;
    });
  const shelve = () => {
    for (const b of books) b.go();
    while (books.length > 4) {
      const b = books.shift()!;
      flock.give(b.seat, b.book.root.position, spot.set(0, 3, 4));
      b.book.dispose();
    }
    front = -1;
  };
  const ask = (q: string) => {
    q = q.trim();
    if (!q) return;
    asked++;
    g.hud.hush();
    field.value = "";
    last = q;
    offer();
    shelve();
    const f = find(q);
    answer.replaceChildren();
    box.classList.toggle("lost", !f.length);
    g.hud.asked(q);
    dismiss();
    /* also when there is no answer: "no source" to what? */ if (f.length) read(false);
    if (!f.length) {
      const p = document.createElement("p");
      p.textContent = "No source, no answer. Try one of these.";
      answer.append(p);
      flock.scatter();
      want = 0;
      flood = 0.32;
      g.sound.hit("paper", 1);
      g.sound.hit("thud", 0.4);
      read(true);
      return;
    }
    flock.gather();
    want = 1;
    flood = 1.12;
    g.sound.hit("paper");
    bring(f);
    const ul = document.createElement("ol");
    f.forEach((x, i) => {
      g.sound.note([64, 67, 71][i], 0.35, i * 0.3 + 1.4);
      const li = document.createElement("li"),
        p = document.createElement("span"),
        a = document.createElement(x.url ? "a" : "span");
      p.className = "sr";
      p.textContent = `${x.title}. ${x.text} Source: `;
      a.textContent = x.source;
      a.className = "source";
      if (a instanceof HTMLAnchorElement) {
        a.href = x.url!;
        if (!x.url!.startsWith("mailto")) a.target = "_blank";
        a.rel = "noopener";
      }
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = b.dataset.title = x.title;
      b.setAttribute("aria-label", `Bring forward: ${x.title}`);
      b.onclick = () => choose(books.indexOf(given[i]));
      li.append(b, p, a);
      ul.append(li);
    });
    answer.append(ul);
    mark();
  };
  /** The answer first. The other two go round overhead until it has been written, then they come and wait with their covers shut. */
  const bring = (f: Fact[]) => {
    front = books.length;
    given = [];
    f.forEach((x, i) => {
      const t = flock.take(spot.set(X + (i - 1) * 2.5, 5.5, Z - 3)),
        b = new Book(x, coverOf(x), lamp, phone ? 0.5 : 1);
      place.root.add(b.root);
      asMoving(b.root);
      b.root.traverse((o) => o.layers.disable(2));
      const fl = new Flight(b, t.at, t.v, i ? 3.5 + i * 0.6 : 0);
      fl.seat = t.i;
      books.push(fl);
      given.push(fl);
    });
    arrange();
  };

  /** What one could ask next. Never the question whose answer is open: it is decided here and nowhere else, because the list is also built late, when somebody may have asked already. */
  const offer = () => {
    if (!chips.children.length)
      chips.replaceChildren(
        ...ASK.map((q) => {
          const b = document.createElement("button");
          b.type = "button";
          b.textContent = q;
          b.onclick = () => ask(q);
          return b;
        }),
      );
    [...(chips.children as HTMLCollectionOf<HTMLElement>)].forEach((b, i) => {
      b.hidden = b.textContent === last || (!asked && !FIRST.has(i));
    });
  };
  /** She does not answer, and the wall says why: SINE FONTE NVLLVM RESPONSVM. The eye goes up to it and stays as long as it takes to read four words, with her face still in the picture. */
  let reading = 0;
  const read = (yes: boolean) => {
    if (yes === reading > 0) {
      if (yes) reading = READ;
      return;
    }
    reading = yes ? READ : 0;
    if (yes) {
      const tall = set === TALL;
      g.rig.play(
        view(tall ? [-2.2, 1.7, 87.4] : [-0.6, 1.62, 87.3], tall ? [18.6, 14.2, 147] : [14.2, 11.2, 147], tall ? 30 : 27),
        gentle ? 0.01 : 1.9,
      );
    } else if (on) {
      shot = view([0, 0, 0], [0, 0, 1], FOV);
      aim();
      g.rig.play(shot, gentle ? 0.01 : 2.4);
    }
  };

  const submit = (e: Event) => {
    e.preventDefault();
    ask(field.value);
  };
  const act = async () => {
    const r = g.rider,
      c = g.clock;
    shelve();
    g.hud.asked(null);
    on = true;
    asked = cue = reading = 0;
    last = "";
    film = -1;
    typed = null;
    const off = r.dismount(g.journey.world);
    here = low = 0;
    shot = view([0, 0, 0], [0, 0, 1], FOV);
    aim();
    g.rig.play(shot, 3.2);
    g.hud.say("I worked on Minerva, the Italian language model. My part was finding the sources.");
    await c.wait(off + 0.05);
    heading = { x: set.stand[0], z: set.stand[1], yaw: set === TALL ? -0.05 : 0.12, t: 0 };
    await c.wait(Math.max(0.6, 2.6 - off));
    offer();
    answer.replaceChildren();
    box.classList.remove("lost");
    box.hidden = false;
    form.addEventListener("submit", submit);
    if (!g.input.touch) field.focus({ preventScroll: true });
    await g.enough((d) => {
      const stops = [
        g.input.on("tap", () => choose(touched())),
        g.input.on("key", (k: string) => {
          if (/^Arrow(Left|Right)$/.test(k)) turn(k === "ArrowRight" ? 1 : -1);
        }),
      ];
      g.hud.leave(null);
      leave = d;
      out.onclick = () => d();
      field.onkeydown = (e) => {
        if (e.key === "Escape") d();
        else if (!field.value && /^Arrow(Left|Right)$/.test(e.key)) turn(e.key === "ArrowRight" ? 1 : -1);
      };
      return () => {
        stops.forEach((s) => s());
        leave = null;
        field.onkeydown = null;
        box.hidden = true;
        g.hud.asked(null);
        form.removeEventListener("submit", submit);
        field.blur();
        g.stage.canvas.focus();
      };
    });
    shelve();
    want = 0;
    flood = 1;
    heading = null;
    on = false;
    reading = 0;
    g.hud.hush();
    if (r.mode === "walk") r.board();
  };
  /** Nobody asks anything: he does, letter by letter, and turns the pages. Seconds after the silence began to weigh. The last question is the one she has no source for. */
  const FILM: [number, () => void][] = [
    [
      0,
      () => {
        typed = { q: ASK[1], t: 0 };
      },
    ],
    [11.5, () => turn(1)],
    [
      17.5,
      () => {
        if (given.length > 2) turn(1);
      },
    ],
    [
      23.5,
      () => {
        typed = { q: ASK[4], t: 0 };
      },
    ],
    [31, () => leave?.()],
  ];
  const wait = (dt: number) => {
    if (film < 0) {
      if (!asked && g.input.quiet > 8) film = 0;
      else if (asked && g.input.quiet > (field.value ? 150 : STAY)) leave?.();
      return;
    }
    if (g.input.quiet < 1) {
      film = -1;
      asked++;
      if (typed) field.value = "";
      typed = null;
      return;
    } // somebody is there after all
    film += dt;
    if (cue < FILM.length && film > FILM[cue][0]) FILM[cue++][1]();
    if (!typed) return;
    typed.t += dt;
    field.value = typed.q.slice(0, Math.floor(typed.t * 19));
    if (typed.t * 19 > typed.q.length + 9) {
      const q = typed.q;
      typed = null;
      ask(q);
    }
  };
  const turn = (s: number) => {
    const l = books.map((_, i) => i).filter((i) => !books[i].away);
    if (l.length > 1) choose(l[(l.indexOf(front) + s + l.length) % l.length]);
  };
  /** The waiting book under the finger. A little larger than it looks, because fingers are. */
  const touched = () => {
    const { nx, ny } = g.input.pointer,
      cam = g.rig.camera;
    return books.findIndex((b, i) => {
      if (b.away || i === front) return false;
      const r = b.book.root,
        s = r.scale.x,
        c = spot.copy(r.position).project(cam),
        x = c.x,
        y = c.y,
        e = spot
          .copy(r.position)
          .addScaledVector(right, PAGE.w * s * 1.12)
          .addScaledVector(up, PAGE.h * s * 0.6)
          .project(cam);
      return Math.abs(nx - x) < Math.abs(e.x - x) && Math.abs(ny - y) < Math.abs(e.y - y);
    });
  };
  /** He walks up to the water. She takes the best seat. */
  const settle = (dt: number) => {
    const r = g.rider,
      c = r.cat;
    if (r.mode !== "walk" || r.busy) return;
    if (heading) {
      const h = heading,
        dx = h.x - r.x,
        dz = h.z - r.z,
        d = Math.hypot(dx, dz);
      h.t += dt;
      if (d > 0.16 && h.t < 7) {
        const k = clamp(d * 1.6, 0.35, 1) / d;
        r.walk(dt, dx * k, dz * k, d > 4, g.journey.world);
      } else {
        r.walk(dt, 0, 0, false, g.journey.world);
        r.yaw = damp(r.yaw, h.yaw, 5, dt);
      }
    }
    if (!c.out || r.leap) return;
    const up = c.y > 0.4,
      tx = set.rim[0],
      tz = up ? set.rim[2] : set.rim[2] - 0.62,
      dx = tx - c.x,
      dz = tz - c.z,
      d = Math.hypot(dx, dz);
    if (up) {
      c.pace = damp(c.pace, 0, 12, dt);
      c.sit = Math.min(1, c.sit + dt * 1.6);
      c.yaw += (0.1 - c.yaw) * (1 - Math.exp(-4 * dt));
      return;
    }
    if (d > 0.12) {
      c.sit = Math.max(0, c.sit - dt * 3);
      c.pace = damp(c.pace, clamp(d * 1.8, 0.5, 2.6), 6, dt);
      const y = Math.atan2(dx, dz);
      c.yaw += Math.atan2(Math.sin(y - c.yaw), Math.cos(y - c.yaw)) * (1 - Math.exp(-9 * dt));
      const s = Math.min(d, c.pace * dt);
      c.x += (dx / d) * s;
      c.z += (dz / d) * s;
      c.step += s;
      return;
    }
    const from = new Vector3(c.x, c.y + r.cast.lift, c.z);
    [c.x, c.y, c.z] = set.rim;
    c.pace = 0;
    r.leap = { t: 0, up: false, from, yaw: c.yaw };
    c.yaw = 0.1;
    g.sound.bell(0.5);
  };
  // places to sit on the rim of the basin, and where the water has carried the ones that fell in
  flock.perches.push(
    ...(
      [
        [4.62, 0.578, 91.52, 2.95],
        [7.98, 0.578, 99.4, -1.2],
        [-3.4, 0.578, 91.52, 3.3],
      ] as const
    ).map(([x, y, z, yaw]) => ({ at: new Vector3(x, y, z), yaw })),
  );
  flock.drown(
    (
      [
        [3.35, 95.3, 2.5],
        [0.55, 94.9, -2.2],
        [-4.3, 94.7, 0.7],
        [1.75, 97.1, 1.2],
        [5.7, 97.4, -0.4],
      ] as const
    ).map(([x, z, yaw]) => ({ at: new Vector3(x, WATER - 0.034, z), yaw, wet: true })),
  );

  // the notice on the barrier: printed in a hurry, twice the size it needed. A phone does without it, and without the barrier's cars
  const bar = phone ? undefined : place.plan.props.find((p) => p.type === "transenna");
  if (bar) {
    const n = words(
        [
          { text: "SESSIONE D'ESAMI", size: 0.125, weight: 800 },
          { text: "SILENZIO", size: 0.2, weight: 800 },
        ],
        { w: 1.3, h: 0.44, px: 400, ink: "#2a1512", paper: "#d9d3c2", align: "center", pad: 0.03 },
      ),
      y = place.ground.height(bar.x, bar.z),
      s = Math.sin(bar.yaw),
      c = Math.cos(bar.yaw);
    n.name = "notice";
    n.position.set(bar.x + s * 0.029, y + 0.74, bar.z + c * 0.029);
    n.rotation.y = bar.yaw;
    if (place.level)
      n.userData.soft = softAt(
        { info: place.level.info.probes, data: place.level.probes.map.image.data as Uint32Array },
        bar.x + s * 0.4,
        y + 0.8,
        bar.z + c * 0.4,
      );
    n.receiveShadow = true;
    place.root.add(n);
  }

  // Nobody asks, and he stands there. After a while one of them comes down to see who it is: it hangs in the air in front of him,
  // looks at him with its head on one side, turns a page, and goes back up. It never comes from the same side twice
  const shade = new Shade();
  place.root.add(shade.mesh);
  const SPOTS = [
      [-0.54, -0.2, 3.5],
      [0.5, -0.24, 3.5],
      [-0.56, -0.26, 3.6],
      [0.52, -0.2, 3.8],
      [-0.52, -0.16, 3.6],
    ] as const,
    /** What nobody may cover: her face, the hand on the spear, its wrist, and him. */ SHOWN = [
      [0, 3.1, -0.4],
      [-5.4, 2.5, -0.4],
      [-5.9, 1.1, -0.4],
    ] as const,
    free = (l: readonly (readonly [number, number, number])[]) => {
      const cam = g.rig.camera,
        seen = [
          ...SHOWN.map((q) => new Vector3(X + q[0], q[1], Z + q[2])),
          ...(on
            ? []
            : [-0.9, 0, 0.7].map((a) => {
                const q = g.rider.subject();
                return new Vector3(q.x + Math.sin(q.yaw) * a, 0.75, q.z + Math.cos(q.yaw) * a);
              })),
        ]
          .map((q) => q.project(cam))
          .filter((q) => q.z < 1);
      const ok = l.filter(([x, y]) => seen.every((q) => Math.abs(q.x - x) > 0.34 || Math.abs(q.y - y) > 0.62));
      return ok.length ? ok : l;
    },
    spots = () => (upright() ? LAP : on ? HERE : SPOTS),
    /* and never on the four words of the wall */ HERE = [
      [-0.6, -0.12, 2.4],
      [-0.3, -0.2, 2.6],
    ] as const,
    LAP = [
      [0.42, 0.42, 3.2],
      [-0.4, 0.5, 3.4],
    ] as const;
  let guest: { f: Flight; t: number; at: readonly [number, number, number]; lean: number; twice: boolean } | null = null,
    lull = 0.35,
    visits = 0,
    invite: ReturnType<typeof print> | null = null;
  const dismiss = () => {
      if (!guest || guest.f.away) return;
      guest.f.alive = guest.f.roll = 0;
      guest.f.go();
    },
    visit = (dt: number, still: boolean) => {
      const cam = g.rig.camera;
      if (!guest) {
        if (!still || (lull -= dt) > 0) return;
        lull = 4.5 + Math.random() * 1.5;
        const t = flock.take(spot.copy(cam.position)),
          b = new Book(INVITE, coverOf(INVITE), null, 1, (invite ??= print(INVITE, 0.5))),
          list = free(spots());
        place.root.add(b.root);
        asMoving(b.root);
        b.root.traverse((o) => {
          o.layers.disable(2);
          if (!phone) o.layers.enable(MIRRORED);
        }); /* wet stones show it once more, from below */
        const f = new Flight(b, t.at, t.v, 0, 2 + Math.random() * 0.4);
        const at = list[visits++ % list.length];
        f.seat = t.i;
        f.leaf = 0;
        f.alive = 1;
        /* the lamp post nearest to it is what warms one side of its paper */ {
          let far = 30;
          for (const l of bulbs.list) {
            const q = Math.hypot(l.at.x - cam.position.x, l.at.z - cam.position.z);
            if (l.on > 0 && q < far) {
              far = q;
              b.lamp.copy(l.at);
            }
          }
        }
        f.via = Math.sign(at[0]);
        guest = { f, t: 0, at, lean: Math.random() < 0.5 ? 1 : -1, twice: Math.random() < 0.4 };
        g.sound.hit("paper", 0.35);
      }
      const q = guest,
        f = q.f;
      if (!f.away) {
        const list = free(spots());
        if (!list.includes(q.at)) q.at = list[0]; // the view has turned, and it was about to stand in front of her hand
        const M = cam.matrixWorld.elements,
          [nx0, ny, d] = q.at,
          /** A book has a width: all of it stays in the picture, with a hand of air. */ edge =
            1 - (PAGE.w * 1.2 * 1.12 + 0.3) / (Math.tan((cam.fov * Math.PI) / 360) * d * cam.aspect),
          nx = clamp(nx0, -edge, edge),
          h = Math.tan((cam.fov * Math.PI) / 360) * d;
        f.goal.set(
          M[12] + M[0] * nx * h * cam.aspect + M[4] * ny * h - M[8] * d,
          M[13] + M[1] * nx * h * cam.aspect + M[5] * ny * h - M[9] * d,
          M[14] + M[2] * nx * h * cam.aspect + M[6] * ny * h - M[10] * d,
        );
        f.look
          .setFromRotationMatrix(cam.matrixWorld)
          .multiply(tilt.setFromAxisAngle(UP, nx * -0.55 + q.lean * 0.3))
          .multiply(tilt.setFromAxisAngle(AX, -0.55))
          .multiply(tilt.setFromAxisAngle(OUT, q.lean * 0.09));
        f.big = 1.2; /* as it would lie in two hands, not like a sign */
        if (!still) dismiss();
        else if (f.home) {
          const was = q.t;
          q.t += dt;
          const t = q.t,
            over = q.twice ? 5.2 : 4;
          f.roll = q.lean * 0.3 * (smooth(0.1, 0.6, t) - 2 * smooth(1.1, 1.6, t) + smooth(2, 2.6, t));
          const leaf = (a: number) => {
            if (was < a && t >= a) g.sound.hit("sheet", 0.3);
            return smooth(a, a + 1.1, t);
          };
          f.leaf = leaf(2.3) - (q.twice ? leaf(3.7) : 0);
          if (t > over) {
            dismiss();
            g.sound.hit("sheet", 0.5);
          }
        }
      }
      f.lead(dt);
      const left = f.update(dt, g.clock.t, 7, flock.roost.at);
      f.book.root.updateMatrixWorld();
      {
        const p = f.book.root.position;
        shade.under(f.book.root, Math.abs(p.x - X) < 8.3 && Math.abs(p.z - Z) < 9 ? WATER : place.ground.height(p.x, p.z));
      }
      if (left) {
        shade.mesh.visible = false;
        flock.give(f.seat, f.book.root.position, spot.set(0, 2, 4));
        f.book.dispose();
        guest = null;
      }
    };
  const spill = new Spill(X, Z);
  if (light) place.root.add(spill.mesh);
  const at = m.z - 4,
    SWOOP = 5.2,
    roost = new Vector3();
  let met = false,
    swoop = 0,
    /** Seconds he has been standing there. */ tour = 0;
  const TOUR = 30;
  return {
    // as far as the side of the basin: whoever stops there has her in front of him, and the cat keeps quiet for her sake
    spots: [
      {
        id: "ask",
        x: m.x,
        z: at,
        r: 12,
        s: place.route.project(m.x, at - 2).s,
        label: "Ask Minerva about me",
        act,
        /* on the dark of the shield, beside her neck: never on her face */ on: () => ({ x: X + 2, y: 1.7, z: Z + 3.7 }),
      },
    ],
    /** Lulù follows the books as she would follow pigeons. */
    compass: () => {
      if (guest && !guest.f.away) return guest.f.book.root.position;
      if (!on) return null;
      const b = books.find((q) => !q.away && !q.home);
      return b ? b.book.root.position : spot.set(flock.roost.at.x + Math.sin(g.clock.t * 0.7) * 4, flock.roost.at.y - 1, Z - 2);
    },
    dispose() {
      Object.assign(g.rig.bias, { yaw: 0, dist: 1, height: 0, up: 0 });
      box.hidden = true;
      leave = null;
      books.forEach((b) => b.book.dispose());
      books = [];
      guest?.f.book.dispose();
      guest = null;
      invite?.dispose();
      shade.dispose();
      spill.dispose();
      g.hud.asked(null);
      she?.dispose();
    },
    update(dt) {
      const s = g.rider.subject(),
        d = Math.hypot(s.x - X, s.z - Z),
        c = g.rig.camera.position;
      near = damp(near, on ? 1 : smooth(62, 20, d) * 0.62, 0.8, dt);
      // the road goes round the water: whoever rides keeps looking at her, as anybody would
      const away = wrap(Math.atan2(X - s.x, Z - s.z) - s.yaw);
      g.rig.bias.yaw =
        on || g.rider.mode !== "ride" ? 0 : clamp(away, -1.3, 1.3) * 0.72 * smooth(40, 20, d) * smooth(2.5, 1.5, Math.abs(away));
      // whoever stops in front of her and asks nothing: the eye leaves his back, goes round to the side of the spear while it comes down a little and draws away, and there they are, he and she and the whole wall. Then slowly home. Once every half a minute, and never while somebody holds the picture
      {
        const still_ =
          !on && !g.scene && g.rider.mode === "ride" && d < 34 && Math.abs(s.speed) < 0.4 && Math.abs(away) < 0.9 && g.input.quiet > 1.5;
        tour = still_ && !gentle ? tour + dt : Math.max(0, tour - dt * 3);
        const k = Math.sin(Math.PI * Math.min(1, (tour % TOUR) / TOUR)) ** 2,
          B = g.rig.bias;
        B.yaw -= 0.62 * k;
        B.dist = 1 + 0.6 * k;
        B.height = 0.5 * k;
        B.up = 0.1 * k; /* it climbs while it passes: any lower, and his helmet goes across her face */
      }
      // Once, when you come into the square, they leave their piece of sky to have a look at you
      const R = flock.roost,
        e = c.distanceTo(R.at) + 6;
      if (!met && !on && g.rider.mode === "ride" && d < 64 && d > 48 && Math.abs(away) < 0.6) {
        met = true;
        swoop = SWOOP;
        g.sound.hit("paper", 0.7);
      }
      swoop = Math.max(0, swoop - dt);
      const over = Math.sin(Math.PI * smooth(0, 1, 1 - swoop / SWOOP)) ** 0.8 * (swoop > 0 ? 1 : 0),
        far = smooth(16, 60, e);
      // the sky on her right hand is empty: no words, no buttons, no spear. Over the wing with SINE FONTE for whoever comes; lower, between the pine and the tower, for whoever stands at the water
      if (on) roost.set(X + 7.4, 9.6, Z + 8);
      else
        roost
          .set(X + 13.5, 14.2, Z + 2)
          .lerp(spot.set(X + 9.6, 9.8, Z - 2), smooth(44, 26, d))
          .lerp(
            /* from the end of the avenue they are over the roof, in the piece of sky between the pines: any lower and they fly in front of what is written on the wall */ spot.set(
              X + 2.6,
              18.2,
              Z + 2,
            ),
            smooth(40, 58, d),
          );
      R.at.copy(roost).lerp(spot.set(s.x + Math.sin(s.yaw) * 15 + 5.4, 7.2, s.z + Math.cos(s.yaw) * 15), over);
      R.wide = damp(R.wide, on ? 2.6 : lerp(3.6, 4.6, far), 1, dt);
      R.tall = R.wide * 0.55;
      R.pace = lerp(6.6, 5.2, near) + over * 8.5;
      flock.grown = damp(flock.grown, on ? 1.85 : lerp(1.7, 3.6, far), 2, dt);
      /* few, and large: many small ones over a roof are litter in the wind */ flock.bird = far * 0.05;
      flock.tight = lerp(0.05, 0.2, near);
      flock.swirl = 0.5 * (1 - over * 0.8);
      flock.calm = on;
      flock.bank = on ? X + 4.6 : swoop > 0 ? X + 1.6 : X + lerp(6.5, -4, smooth(40, 58, d));
      flock.shun.set(X, WATER + 3.2, Z);
      flock.beyond.at.set(X + (on ? 12 : 4), on ? 66 : 33, Z + 66);
      flock.eye.copy(c);
      flock.sharp = innerHeight / (2 * Math.tan((g.rig.camera.fov * Math.PI) / 360));
      flock.update(dt);
      visit(
        dt,
        !books.length &&
          (on
            ? !!leave && asked > 0 && !typed && !field.value && g.input.quiet > 5
            : g.rider.mode === "ride" && !g.scene && d < 34 && Math.abs(s.speed) < 0.4),
      );
      if ((rustle -= dt) < 0) {
        rustle = 0.25 + Math.random() * 0.8;
        if (near > 0.4) g.sound.hit("paper", 0.05 + near * 0.1);
      }
      if (she) {
        she.see(Math.hypot(c.x - X, c.z - Z));
        /* lamps go down as on a dimmer, twice as slowly as they come up: with the eye still, the picture remembers bright edges for a third of a second, and a light that fell faster than that left a row of white dots on her lips */ she.answer =
          damp(she.answer, want, want < she.answer ? 0.6 : 1.3, dt);
        she.flood = damp(she.flood, flood * (1 + Math.sin(g.clock.t * 1.7) * 0.02), flood < she.flood - 0.05 ? 0.6 : 1.6, dt);
        she.update();
        spill.set(on && books.length ? she.answer * smooth(1, 0, low) : 0);
      }
      if (on && reading <= 0 && upright() !== (set === TALL)) {
        shot = view([0, 0, 0], [0, 0, 1], FOV);
        aim();
        g.rig.play(shot, 0.8);
        heading = { x: set.stand[0], z: set.stand[1], yaw: 0, t: 0 };
      }
      if (on) {
        const under = set === TALL && front >= 0 && books.length ? 1 : 0;
        if (leave && (here < LONG + 1 || Math.abs(low - under) > 1e-3)) {
          here += dt;
          low = gentle ? under : damp(low, under, 2.4, dt);
          aim();
        }
        settle(dt);
      }
      if (reading > 0 && (reading -= dt) <= 0) {
        reading = 1e-9;
        read(false);
      }
      if (leave) wait(dt);
      if (books.length) arrange();
      for (let i = books.length - 1; i >= 0; i--) {
        const b = books[i],
          was = b.home;
        b.lead(dt);
        if (b.update(dt, g.clock.t, i, R.at)) {
          flock.give(b.seat, b.book.root.position, spot.set(0, 2, 4));
          b.book.dispose();
          books.splice(i, 1);
          if (front > i) front--;
        } else if (b.home && !was) g.sound.hit("paper", 0.6);
      }
    },
  };
};

/** The light of an open book, on what lies under it: the travertine of the rim and the water behind it. A white page this large, this close to a lamp, is a lamp. */
class Spill {
  readonly mesh: Mesh;
  private look: Look;
  constructor(X: number, Z: number) {
    const n = 96,
      c = document.createElement("canvas"),
      x = c.getContext("2d")!;
    c.width = c.height = n;
    const im = x.createImageData(n, n);
    for (let j = 0; j < n; j++)
      for (let i = 0; i < n; i++) {
        const u = ((i + 0.5) / n) * 2 - 1,
          v = ((j + 0.5) / n) * 2 - 1,
          a = Math.max(0, 1 - Math.hypot(u, v)) ** 1.7,
          o = (j * n + i) * 4;
        im.data[o] = 255;
        im.data[o + 1] = 206;
        im.data[o + 2] = 138;
        im.data[o + 3] = 255 * a;
      }
    x.putImageData(im, 0, 0);
    const map = new CanvasTexture(c);
    map.colorSpace = SRGBColorSpace;
    const quad = (w: number, d: number, x: number, y: number, z: number) =>
      new PlaneGeometry(w, d).rotateX(-Math.PI / 2).translate(X + x, y, z);
    this.look = { map, lit: 0, specular: 0, shine: 0.5, opacity: 0 };
    const m = clear(this.look, "glass_glow");
    this.look = m.userData.look;
    this.mesh = new Mesh(fit(mergeGeometries([quad(3.6, 0.62, 4.1, 0.582, Z - 9), quad(4.8, 3.6, 4.1, WATER + 0.014, Z - 6.9)])!), m);
    this.mesh.name = "spill";
    this.mesh.renderOrder = 3;
    this.mesh.receiveShadow = true;
    this.mesh.userData.unseen = true;
  }
  set(k: number) {
    this.look.opacity = 0.34 * k;
    this.mesh.visible = k > 0.01;
  }
  dispose() {
    this.mesh.removeFromParent();
    this.look.map?.dispose();
    this.mesh.geometry.dispose();
  }
}
