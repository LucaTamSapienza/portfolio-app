// Home, at dawn. The garage door is half up and the light is on. Inside, a PC in pieces on the bench. I was twelve.
import { BufferAttribute, BufferGeometry, CanvasTexture, Mesh, type Object3D, Quaternion, SRGBColorSpace, Vector3 } from "three/webgpu";
import type { Game, Play, PlayMaker } from "../game.ts";
import type { Oncoming } from "../actors/instinct.ts";
import type { Part as Piece } from "../sound/foley.ts";
import type { Place } from "../world/place.ts";
import { arrange, clear, solid, tintOf, type Soft } from "../core/matter.ts";
import { approach, damp, smooth } from "../core/math.ts";
import { pack } from "../core/pack.ts";
import { loadSet, type Room } from "../world/set.ts";
import { bathe, block, indoors, prowl, under, upright, view } from "./kit.ts";
import { shades } from "./crowd.ts";

/** The board goes first: half of the others are plugged into it. */
const ORDER: Piece[] = ["board", "cooler", "memory", "graphics", "disk", "power"],
  ON_BOARD = new Set<Piece>(["cooler", "memory", "graphics"]);
/** Half open for whoever is still far away, all the way up for whoever comes closer. */
const AJAR = 0.4,
  CLOSE = 13;
/** Nobody parks in the road when there is a yard in front of the door: metres to the left of his lane, and how many it takes to turn in behind the last fence. */
const YARD: [number, number] = [4.6, 9];

/** In the metres of the room, which looks into the house: where the scooter sleeps, where she waits for him. */
const PARKED = [1.15, 0, -4.3] as const,
  WAITS = [-0.75, 0, -2.5] as const;

/** What the monitor says, one line after the other. */
class Terminal {
  readonly face;
  private c = document.createElement("canvas");
  private t: CanvasTexture;
  private shown = -1;
  constructor(private readonly lines: string[]) {
    this.c.width = 1024;
    this.c.height = 576;
    this.t = new CanvasTexture(this.c);
    this.t.colorSpace = SRGBColorSpace;
    this.t.flipY = false;
    this.t.anisotropy = 4;
    this.face = solid({ map: this.t, lit: 0, specular: 0.4, rough: 0.22, shine: 0 }, "screen");
    this.draw(0);
  }
  /** `k` counts lines, with a cursor that blinks after the last one. */
  draw(k: number, blink = true) {
    const n = Math.floor(k) * 2 + (blink ? 1 : 0);
    if (n === this.shown) return;
    this.shown = n;
    const x = this.c.getContext("2d")!,
      last = this.lines.length - 1;
    x.fillStyle = "#04080e";
    x.fillRect(0, 0, 1024, 576);
    x.textBaseline = "top";
    this.lines.slice(0, Math.floor(k)).forEach((l, i) => {
      const big = i === last;
      x.font = `${big ? 700 : 500} ${big ? 104 : 40}px Menlo, Consolas, monospace`;
      x.fillStyle = big ? "#e9f6ff" : "#8fb6d2";
      x.fillText(l, 70, big ? 356 : 70 + i * 62);
      if (big && blink) x.fillRect(70 + x.measureText(l).width + 18, 366, 52, 88);
    });
    this.t.needsUpdate = true;
  }
  set light(v: number) {
    this.face.userData.look.shine = v;
  }
  dispose() {
    this.t.dispose();
    this.face.dispose();
  }
}

/** The light of the bulb on the ground in front of the door: a fan that gets wider and weaker, and is gone in three steps. `sill` is how high the threshold is: the concrete climbs to it. */
function spill(place: Place, x: number, sill: number, z: number, facing: number) {
  const n = 10,
    deep = 3.0,
    s = Math.sin(facing),
    c = Math.cos(facing),
    P: number[] = [],
    U: number[] = [],
    I: number[] = [];
  for (let j = 0; j <= n; j++)
    for (let i = 0; i <= n; i++) {
      const v = j / n,
        w = 1.25 + v * 1.5,
        a = ((i / n) * 2 - 1) * w,
        d = v * deep - 0.05,
        px = x + s * d + c * a,
        pz = z + c * d - s * a,
        y = place.ground.height(px, pz);
      P.push(px, y + 0.016 + Math.max(0, sill - 0.012 - y) * Math.min(1, Math.max(0, 1 - (d - 0.05) / 0.62)), pz);
      U.push(i / n, v);
      if (i < n && j < n) {
        const k = j * (n + 1) + i;
        I.push(k, k + 1, k + n + 2, k, k + n + 2, k + n + 1);
      }
    }
  const g = new BufferGeometry();
  g.setAttribute("position", new BufferAttribute(new Float32Array(P), 3));
  g.setAttribute("uv", new BufferAttribute(new Float32Array(U), 2));
  g.setIndex(I);
  g.computeVertexNormals();
  const cv = document.createElement("canvas");
  cv.width = cv.height = 64;
  const q = cv.getContext("2d")!,
    im = q.createImageData(64, 64);
  for (let j = 0; j < 64; j++)
    for (let i = 0; i < 64; i++) {
      const v = (j + 0.5) / 64,
        u = Math.abs((i + 0.5) / 32 - 1),
        soft = 0.05 + v * 0.75,
        stain = 0.86 + 0.14 * Math.sin(i * 0.31 + 2 * Math.sin(j * 0.17)) * Math.sin(j * 0.27 + 1.3 * Math.sin(i * 0.21));
      im.data.set([255, 255, 255, 255 * stain * Math.pow(1 - v, 2) * (1 - smooth(1 - soft, 1, u))], (j * 64 + i) * 4);
    }
  q.putImageData(im, 0, 0);
  const t = new CanvasTexture(cv);
  t.flipY = false;
  const m = new Mesh(arrange(g), clear({ map: t, color: 0xffc294, lit: 0, specular: 0, rough: 1, shine: 0, opacity: 0.55 }, "spill"));
  m.name = "spill";
  m.receiveShadow = true;
  /* it takes no light, but without this it is one more shader */ m.castShadow = false;
  return m;
}

export const home: PlayMaker = (g: Game, place: Place): Play => {
  const m = place.plan.markers.home,
    from = place.level?.info.anchors.garage as number[] | undefined,
    [ax, ay, az, facing] = from ?? [m.x + 4.6, place.ground.height(m.x, m.z), m.z - 3.3, -Math.PI / 2],
    phone = g.stage.tier.lod === 1,
    sun = Math.sin(facing),
    side = Math.cos(facing);
  // a plain shut door until the room behind it is here
  const shut = block(2.5, 2.4, 0.06, 0x5f6d64);
  shut.position.set(ax - sun * 0.12, ay + 1.2, az - side * 0.12);
  shut.rotation.y = facing;
  place.root.add(shut);
  const pool = spill(place, ax, ay, az, facing);
  place.root.add(pool);
  let room: Room | null = null,
    dip = 1,
    gone = false,
    open = 0,
    wide = false,
    inside = 0,
    over: string | null = null,
    live = false,
    flying = 0,
    done: (() => void) | null = null,
    spin = 0,
    booted = -1,
    pace = 0;
  const lifted: Record<string, number> = {},
    placed = new Set<string>(),
    screen = new Terminal(["cpu ......... ok", "memory ...... ok", "graphics .... ok", "disk ........ ok", "It works."]),
    v = new Vector3(),
    q = new Quaternion();
  const ready = pack
    .soon(() => loadSet("garage", { ktx2: g.assets.ktx2, base: g.assets.base }))
    .then(async (r) => {
      if (gone) {
        r.dispose();
        return;
      }
      r.root.position.set(ax, ay, az);
      r.root.rotation.y = facing + Math.PI;
      r.root.updateMatrixWorld(true);
      r.door(0);
      r.nodes.screen?.traverse((o) => {
        if ((o as Mesh).isMesh) (o as Mesh).material = screen.face;
      });
      for (const p of r.pieces) {
        r.nodes[p].userData.pick = p.slice(5);
        r.nodes[p].traverse((o) => (o.userData.shutter = 0.35)); /* a graphics card in the air has to be read as one */
      }
      // dust on everything: what stands still in there gives back a third of what new things do, and the dawn in the doorway stays out of the oil and of the bottles
      for (const n of ["room", "desk"])
        r.nodes[n]?.traverse((o) => {
          const l = (o as Mesh).material && ((o as Mesh).material as any).userData?.look;
          if (l) l.specular = 0.3;
        });
      // the light that was baked already knows where things touch: the shade painted on their sheets on top of it drew everybody's outline in ink
      r.root.traverse((o) => {
        const l = ((o as Mesh).material as any)?.userData?.look;
        if (l?.ao) l.ao = 0.5;
      });
      if (g.started) await g.stage.compile(r.root).catch(() => {});
      if (gone) {
        r.dispose();
        return;
      }
      glow(r, 0);
      place.root.add(r.root);
      shut.removeFromParent();
      room = r;
    })
    .catch((e) => console.warn("garage:", e));
  /** What the old wood under her sends back up, and what a lit monitor sends sideways. The probes stand further along the bench and know neither: half of her was black. */
  let hers: Soft | null = null;
  const fill = () => {
    if (!hers || !room) return;
    const { bulb, screen } = room.lamps,
      add = (i: number, r: number, g: number, b: number) => {
        const e = hers!.at[Math.floor(i / 3)].elements,
          k = (i % 3) * 3;
        tintOf(hers!, i, e[k] + r, e[k + 1] + g, e[k + 2] + b);
      };
    for (const [i, w, c] of [
      [0, 0.07, 0.03],
      [1, 0.07, 0.12],
      [2, 0.012, 0.015],
      [3, 0.075, 0.01],
      [4, 0.02, 0.02],
      [5, 0.055, 0.04],
    ] as const)
      for (const h of [0, 6]) {
        const k = h ? 0.7 : 1;
        add(h + i, (bulb.r * w + screen.r * c) * k, (bulb.g * w * 0.82 + screen.g * c) * k, (bulb.b * w * 0.6 + screen.b * c) * k);
      }
  };
  /** The bulb and the little lights on the case, as bright as the room says they are. */
  const glow = (r: Room, on: number) => {
    r.lamps.day.multiplyScalar(0.17);
    r.lamps.bulb.multiplyScalar(dip * 1.15);
    r.relight();
    fill();
    for (const [n, c, k] of [
      ["bulb", r.lamps.bulb, 9],
      ["led", r.lamps.screen, 1.6 * on],
      ["key", r.lamps.screen, 1.8 * on],
    ] as const)
      r.nodes[n]?.traverse((o) => {
        const a = (o as Mesh).material as any;
        if (a?.emissive) {
          a.emissive.copy(c);
          a.emissiveIntensity = k;
        }
      });
  };
  const world = (x: number, y: number, z: number): [number, number, number] =>
      room!.root.localToWorld(new Vector3(x, y, z)).toArray() as [number, number, number],
    eye = (n: string) =>
      view(
        room!.nodes[n].getWorldPosition(new Vector3()).toArray() as [number, number, number],
        world(...room!.info.eyes[n].look),
        room!.info.eyes[n].fov,
      );
  // upright: the bench low in the picture, tools and bulb above it. Then a step aside, because what counts at the end is the monitor
  const bench = () => (upright() ? view(world(0.34, 1.66, 2.42), world(0.34, 1.4, 4.95), 43) : eye("cam_bench")),
    works = () => (upright() ? view(world(-0.12, 1.6, 2.5), world(-0.16, 1.36, 4.95), 42) : null);

  /** Behind the net at the end of the yard passes the road he came from. Sixty metres away a van that drives behind a net is a handful of dots: while this picture lasts, nobody does. */
  const empty = (yes: boolean) => {
    for (const v of g.coming as (Oncoming & { root?: Object3D; shadow?: Object3D })[])
      for (const o of [v.root, v.shadow]) if (o) o.visible = !(yes && Math.hypot(v.x - ax, v.z - az) > 25);
  };
  /** The last picture: the whole yard from the road, a little from the side. */
  const yard = () =>
    upright() ? view(world(-1.9, 1.75, -9.4), world(0.3, 1.25, -1.5), 56) : view(world(-1.9, 1.4, -8.6), world(0.72, 1.06, -3.2), 36);

  /** A piece takes off, goes round the edge of the case and slides in from the open side. */
  const fit = async (id: Piece) => {
    const r = room;
    if (!r || !live || placed.has(id)) return;
    const n = r.nodes[`part_${id}`];
    if (!n) return;
    if (ON_BOARD.has(id) && !placed.has("board")) {
      hop(id);
      await g.clock.wait(0.24);
      hop("board");
      return;
    }
    placed.add(id);
    flying++;
    g.sound.hit("throw", 0.5);
    r.wear(`part_${id}`, "air");
    const to = n.userData.home as { p: Vector3; q: Quaternion },
      p0 = n.position.clone(),
      q0 = n.quaternion.clone(),
      p1 = p0.clone().add(v.set(0, 0.34, -0.12)),
      p2 = to.p.clone().add(new Vector3(0, 0.03, -0.34));
    await g.clock.tween(0.74, (k, t) => {
      const i = 1 - k;
      n.position
        .copy(p0)
        .multiplyScalar(i * i * i)
        .addScaledVector(p1, 3 * i * i * k)
        .addScaledVector(p2, 3 * i * k * k)
        .addScaledVector(to.p, k * k * k);
      n.quaternion.slerpQuaternions(q0, to.q, smooth(0.08, 0.72, t));
    });
    r.wear(`part_${id}`, "alone");
    g.sound.part(id);
    g.rig.shake = 0.16;
    flying--;
    if (placed.size === ORDER.length && !flying) {
      for (const p of r.pieces) r.wear(p, "all");
      done?.();
    }
  };
  const hop = (id: string) => {
    lifted[id] = 1.9;
    g.sound.hit("thud", 0.12);
  };
  const next = () => {
    const id = ORDER.find((p) => !placed.has(p));
    if (id) void fit(id);
  };
  const off = [
    g.input.on("tap", () => {
      if (!live) return;
      const o = pointed(g.input.touch ? 0.1 : 0.05);
      if (o) void fit(o as Piece);
      else if (g.input.touch) next();
    }),
    g.input.on("act", () => {
      if (live) next();
    }),
  ];
  /** The piece under the finger, or the closest one: small things are hard to touch. */
  const pointed = (reach: number) => {
    const r = room!,
      free = ORDER.filter((p) => !placed.has(p) && r.nodes[`part_${p}`]),
      hit = under(
        g,
        free.map((p) => r.nodes[`part_${p}`]),
      );
    if (hit) return hit.userData.pick as string;
    let best: string | null = null,
      bd = reach;
    for (const p of free) {
      r.nodes[`part_${p}`].getWorldPosition(v).project(g.rig.camera);
      const d = Math.hypot((v.x - g.input.pointer.nx) * g.rig.camera.aspect, v.y - g.input.pointer.ny);
      if (d < bd) {
        bd = d;
        best = p;
      }
    }
    return best;
  };

  const act = async () => {
    const r = g.rider,
      c = g.clock;
    if (!room) {
      g.hud.hint(null);
      await c.of(ready);
      if (!room) return;
    }
    const R = room as Room,
      lulu = r.cast.lulu,
      warm = (hers = R.soft(lulu, 0.46));
    wide = true;
    r.dismount(g.journey.world);
    g.rig.play(eye("cam_door"), 1.9);
    /* once the eye is at the bench: said at the door, the words sat on her head as she ran in */ void c.wait(3.5).then(() => {
      if (!gone) g.hud.say("At 12 I built a gaming PC. On my own.", 7);
    });
    await c.wait(1.3);
    // she knows the way, and takes the best seat
    const s = R.nodes.sit_lulu.position,
      AIR = 0.058 /* between her shoulder and the case: a hand fits in there, and the light gets through */,
      seat = world(s.x + 0.03 + AIR, s.y, s.z + 0.11),
      dark = shades([
        [seat[0], seat[1] + 0.003, seat[2], 0.19, 0.19],
        ...[
          [-0.091, -0.012],
          [-0.045, -0.05],
          [-0.074, 0.048],
          [0.011, -0.012],
        ].map(([x, z]) => [...world(s.x + AIR + x, s.y + 0.004, s.z + z), 0.062, 0.062]) /* one under each paw, where they come to rest */,
      ]);
    dark.visible = false;
    R.root.attach(dark);
    let lit = false;
    const under = shades([[0, 0.006, 0, 0.15, 0.15]]);
    /* the floor of a room does not know who runs on it */ under.visible = false;
    place.root.add(under);
    const in_ = prowl(g, {
      from: world(1.25, 0, -2.7),
      by: [world(0.6, 0, 1.4), world(s.x + 0.05, 0, s.z - 0.75)],
      top: seat,
      yaw: facing + 0.35,
      each: (x, y, z) => {
        under.position.set(x, ay, z);
        under.visible = lit && y - ay < 0.12;
        if (!lit && (x - ax) * -sun + (z - az) * -side < 0) return;
        if (!lit) {
          lit = true;
          bathe(lulu, warm);
        }
        R.relight();
        fill();
      },
    });
    inside = 1;
    g.air.mood = { film: [1.24, 1.12], key: 0.125 };
    await c.wait(1.35);
    g.rig.play(bench(), 2.1);
    await Promise.all([
      in_.then(() => {
        under.removeFromParent();
        dark.visible = true;
      }),
      c.wait(2.15),
    ]);
    indoors(g, place, R.root);
    await c.wait(0.5);
    live = true;
    g.hud.hint(g.input.touch ? "" : "E", "Put it together");
    g.hud.onAct = next;
    await g.enough((end) => {
      done = end;
      return () => {
        done = null;
      };
    });
    live = false;
    over = null;
    g.stage.canvas.style.cursor = "";
    g.hud.hint(null);
    if (placed.size === ORDER.length) {
      /* it goes on for a while by itself: whoever has seen enough can still say so, and the rest of it hurries up */ g.hud.leave(() => {
        g.hud.leave(null);
        g.input.emit("back");
      });
      await c.wait(0.3);
      if (R.nodes.cables) R.nodes.cables.visible = true;
      g.sound.hit("click", 0.5);
      await c.wait(0.55);
      g.sound.hit("switch");
      booted = 0;
      const w = works();
      if (w) g.rig.play(w, 1.8);
      await c.tween(1.5, (k, t) => {
        R.moment("during", "end", k);
        glow(R, k);
        spin = 26 * t * t;
        screen.light = 2.1 * smooth(0.35, 0.6, t);
        dip = 1 - 0.75 * smooth(0.02, 0.06, t) + 0.55 * smooth(0.1, 0.3, t);
      });
      await c.wait(1.1);
      g.hud.hush();
      g.hud.say("It worked.", 2.3);
      await c.wait(2.9);
    }
    // while nobody looks the scooter goes where it always slept, on its own stain of oil. Then one step back, out of the door: the warm room, him, and her already waiting
    bathe(lulu, null);
    hers = null;
    dark.removeFromParent();
    const b = r.bike,
      [bx, , bz] = world(...PARKED),
      [cx, , cz] = world(...WAITS),
      G = place.ground;
    r.mount();
    b.place(bx, bz, facing + 0.55, G);
    r.dismount(g.journey.world, false);
    r.yaw = Math.atan2(cx - r.x, cz - r.z);
    Object.assign(r.cat, { x: cx, z: cz, y: G.height(cx, cz), yaw: Math.atan2(r.x - cx, r.z - cz) - 0.5, pace: 0, sit: 1 });
    indoors(g, place, null);
    inside = 0;
    g.air.mood = null;
    empty(true);
    g.rig.play(yard(), 2.4);
    /* the second half of the sentence belongs to who stands in the yard today */ if (booted >= 0)
      void c.wait(1.1).then(() => {
        if (!gone) g.hud.say("Ten years later, same habit.", 4.4);
      });
    await c.wait(5);
    await new Promise<void>((d) => {
      r.board(d);
      void c.wait(7).then(() => {
        r.mount();
        d();
      });
    });
    empty(false);
    g.rig.snap(r.subject());
  };
  return {
    spots: [
      {
        id: "home",
        x: m.x,
        z: m.z,
        r: 10.5,
        s: place.route.project(m.x, m.z).s,
        label: "See what I built at age 12",
        act,
        on: () => ({ x: ax, y: ay + 2.3, z: az }),
        aside: true,
        berth: YARD,
      },
    ],
    /** Lulù follows whatever moves on the bench. */
    compass: () => {
      if (!inside || !room) return null;
      const n = over ? room.nodes[`part_${over}`] : null;
      return (n ?? room.nodes.screen ?? room.root).getWorldPosition(v);
    },
    update(dt) {
      const r = room;
      if (!r) return;
      const s = g.rider.subject(),
        d = Math.hypot(s.x - ax, s.z - az);
      if (d < CLOSE) wide = true;
      r.root.visible = d < (phone ? 26 : 60) || inside > 0;
      pool.material.userData.look.shine = room ? 0.3 * smooth(0, 1, open) : 0;
      const to = wide ? 1 : AJAR,
        was = open;
      open = open < AJAR ? approach(open, AJAR, dt * 0.5) : damp(open, to, 1.7, dt);
      if (Math.abs(open - was) > 1e-5) r.door(open);
      if (spin > 0) r.spin(spin * dt);
      if (booted >= 0) {
        booted += dt;
        screen.draw(booted < 0.8 ? 0 : Math.min(5, (booted - 0.8) / 0.24), booted % 1 < 0.55);
      }
      // nobody touches anything: his own hands remember how it goes
      if (live && g.input.quiet > 5) {
        if ((pace -= dt) < 0) {
          pace = 1.2;
          next();
        }
      } else pace = 0;
      if (live && !g.input.touch) {
        const o = pointed(0.05);
        if (o !== over) {
          over = o;
          g.stage.canvas.style.cursor = o ? "pointer" : "";
          if (o) lifted[o] = Math.max(lifted[o] ?? 0, 0.4);
        }
      }
      // what the pointer is on leaves the bench by a finger, and what cannot go in yet jumps
      if (inside)
        for (const p of ORDER) {
          const n = r.nodes[`part_${p}`],
            b = r.nodes[`rest_${p}`];
          if (!n || !b || placed.has(p)) continue;
          const k = (lifted[p] = damp(lifted[p] ?? 0, live && over === p ? 1 : 0, 9, dt));
          n.position.copy(b.position);
          n.position.y += k * 0.022;
          n.quaternion.copy(b.quaternion).multiply(q.setFromAxisAngle(v.set(1, 0, 0), -k * 0.07));
        }
    },
    dispose() {
      gone = true;
      g.rewire();
      indoors(g, place, null);
      g.air.mood = null;
      off.forEach((f) => f());
      done = null;
      g.stage.canvas.style.cursor = "";
      bathe(g.rider.cast.lulu, null);
      room?.dispose();
      screen.dispose();
    },
  };
};
