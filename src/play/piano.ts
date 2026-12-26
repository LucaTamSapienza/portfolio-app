// The crossing outside the middle school, raised as they are where children cross. Its white stripes are the keys of a
// piano, and they sink under a wheel, a shoe, a paw. Whoever stops lets Lulù cross first. Domenico Scarlatti played at Saint
// Peter's and had a cat who walked on his harpsichord: the notes she stepped on became the Cat Fugue (K. 30). Same notes here.
import { Vector3, type Object3D } from "three/webgpu";
import type { Game, Play, PlayMaker, Spot } from "../game.ts";
import type { Place } from "../world/place.ts";
import { softAt } from "../actors/lit.ts";
import { clamp, damp, dampAngle, lerp } from "../core/math.ts";
import { asStatic } from "../world/sun.ts";
import { HALF, Keyboard } from "./keyboard.ts";

const FUGUE = [67, 70, 75, 78, 82, 85, 86];
/** Seconds between two notes, metres she covers meanwhile, and where across the keys she walks. */
const BEAT = 0.64,
  STEP = 0.82,
  LINE = 0.75;
const PAWS = ["toes_f_l", "toes_f_r", "toes_h_l", "toes_h_r"];
/** The middle of the lowest white key: here she turns, and here she begins. */
const LOWEST = HALF - 0.2;
/** The eye walks with her, a cat's step above the keys: metres from her to the left, across the keys, and above them. */
const EYE = [0.5, -1.7, 0.4] as const,
  FOV = 42;
export const piano: PlayMaker = (g: Game, place: Place): Play => {
  const m = place.plan.markers.piano,
    G = place.ground,
    sn = Math.sin(m.yaw),
    cs = Math.cos(m.yaw),
    l = place.level,
    soft = l ? softAt({ info: l.info.probes, data: l.probes.map.image.data as Uint32Array }, m.x, G.terrain(m.x, m.z), m.z) : undefined,
    K = new Keyboard(soft, g.stage.tier.lod === 0);
  const world = (u: number, v: number): [number, number] => [m.x + u * cs + v * sn, m.z - u * sn + v * cs],
    local = (x: number, z: number) => {
      const dx = x - m.x,
        dz = z - m.z;
      return { u: dx * cs - dz * sn, v: dx * sn + dz * cs };
    };
  // it lies on the slope of the road
  const [a, b] = [-2, 2].map((v) => G.terrain(...world(0, v))),
    y0 = (a + b) / 2,
    pitch = Math.atan2(a - b, 4);
  K.root.name = "piano";
  K.root.position.set(m.x, y0, m.z);
  K.root.rotation.order = "YXZ";
  K.root.rotation.set(pitch, m.yaw, 0);
  place.root.add(K.root);
  asStatic(K.root);
  place.watch.push((x, z) => {
    K.root.visible = Math.hypot(x - m.x, z - m.z) < 130;
  });
  const rise = (x: number, z: number) => {
    const { u, v } = local(x, z);
    return Keyboard.rise(u, v);
  };
  G.raised.push(rise);

  /** Who is standing on what, and what will sound by itself in a moment. */
  const on = new Map<string, number>(),
    later: { t: number; key: number; force: number; hold: number }[] = [];
  let said = false,
    waited = 0,
    since = 9,
    look: Vector3 | null = null,
    crossing = false,
    tapped = false;
  const hush = g.input.on("tap", () => {
    tapped = crossing;
  });
  const sync = () => {
    const down = new Set(on.values());
    for (const q of later) if (q.t <= 0) down.add(q.key);
    K.keys.forEach((k, i) => {
      k.want = down.has(i) ? 1 : 0;
    });
  };
  const strike = (key: number, force: number) => {
    g.sound.note(K.keys[key].note, force);
    if (!said) {
      said = true;
      g.hud.say("Middle school. I played the piano.");
    }
  };
  const put = (who: string, key: number, force: number) => {
    if ((on.get(who) ?? -1) === key) return false;
    if (key < 0) on.delete(who);
    else {
      on.set(who, key);
      strike(key, force);
    }
    return key >= 0;
  };
  /** The road answers the front wheel: the rest of the chord runs away from it, left and right. */
  const answer = (key: number, force: number) => {
    const n = K.keys.filter((k) => !k.black).length;
    if (key >= n) return;
    const near = [2, 4, -3, 7, -5]
      .map((d) => key + d)
      .filter((i) => i >= 0 && i < n)
      .slice(0, 3);
    near.forEach((k, i) => later.push({ t: 0.09 * (i + 1), key: k, force: force * (0.72 - i * 0.12), hold: 0.34 }));
  };
  const under = (x: number, z: number) => {
    const { u, v } = local(x, z);
    return K.under(u, v);
  };

  const paws: Object3D[] = [],
    spotOf = new Vector3(),
    print = PAWS.map(() => ({ u: 9, v: 9, high: 1 }));
  /** Height of the keys under a paw, and whether one of the four is pressing a certain key. */
  const feel = (x: number, z: number) => {
      const { u, v } = local(x, z);
      return G.height(x, z) + K.top(u, v);
    },
    weighs = (key: number) => print.some((p) => p.high < 0.026 && K.under(p.u, p.v) === key);
  const shades = (near: boolean) => {
    const r = g.rider,
      k = r.bike,
      h = k.spec.wheelbase / 2,
      s = Math.sin(k.yaw),
      c = Math.cos(k.yaw),
      at = (who: string, x: number, z: number, w: number, d: number, yaw: number, on: boolean, dark = 1, bed = false) => {
        const p = local(x, z);
        if (on) K.darken(who, p.u, p.v, w, d, yaw - m.yaw, dark, bed);
        else K.darken(who);
      };
    at("front", k.x + s * h, k.z + c * h, 0.3, 0.62, k.yaw, near);
    at("rear", k.x - s * h, k.z - c * h, 0.36, 0.7, k.yaw, near);
    const cat = r.cat.out && !r.leap;
    at("cat", r.cat.x, r.cat.z, 0.34, 0.7, r.cat.yaw, cat, 0.38, true);
    // each paw darkens its own piece of key, as wide as the paw and a finger more, and all the more the closer it is: under a raised one the dark goes away
    PAWS.forEach((n, i) => {
      const o = cat ? (paws[i]?.parent ? paws[i] : (paws[i] = r.cast.lulu.getObjectByName(n)!)) : null;
      if (!o) {
        K.darken(n);
        print[i].high = 1;
        return;
      }
      o.updateWorldMatrix(true, false);
      spotOf.setFromMatrixPosition(o.matrixWorld);
      const p = local(spotOf.x, spotOf.z),
        high = spotOf.y - (y0 - p.v * Math.tan(pitch) + 0.05 + K.top(p.u, p.v)),
        near = clamp(1 - (high - 0.021) / 0.06, 0, 1);
      print[i] = { ...p, high };
      if (near > 0.03) K.darken(n, p.u, p.v, 0.135 + 0.05 * (1 - near), 0.17 + 0.05 * (1 - near), r.cat.yaw - m.yaw, 0.99 * near * near);
      else K.darken(n);
    });
    at("man", r.x, r.z, 0.6, 0.5, r.yaw, r.mode === "walk");
  };
  const spot: Spot = { id: "piano", x: m.x, z: m.z, r: 0, s: place.route.project(m.x, m.z).s - 4.7, label: "", act: () => cross() };
  const cross = async () => {
    const r = g.rider,
      c = r.cat,
      bike = r.bike,
      w = g.clock,
      going = since < 1,
      eye = (u: number, v: number, h: number) => {
        const [x, z] = world(u, v);
        return new Vector3(x, y0 - v * Math.tan(pitch) + h, z);
      };
    /** She trots from where she is to a point. */
    const go = (u: number, v: number, seconds: number, each?: (dt: number, t: number) => void) => {
      const [tx, tz] = world(u, v),
        x0 = c.x,
        z0 = c.z,
        d = Math.hypot(tx - x0, tz - z0),
        yaw = Math.atan2(tx - x0, tz - z0);
      let t = 0,
        floor = c.y;
      return w.tween(seconds, (_, k) => {
        if (!crossing) return;
        const dt = (k - t) * seconds;
        t = k;
        c.x = lerp(x0, tx, k);
        c.z = lerp(z0, tz, k);
        {
          const p = local(c.x, c.z);
          floor = damp(floor, G.height(c.x, c.z) + Math.max(0, K.top(p.u, p.v)) * 0.5, 12, dt);
          c.y = floor;
        }
        c.step += (d / seconds) * dt;
        c.pace = damp(c.pace, d / seconds, 14, dt);
        c.sit = 0;
        c.yaw = dampAngle(c.yaw, yaw, 12, dt);
        each?.(dt, k * seconds);
      });
    };
    const film = {
        pos: eye(HALF - 1.5, -2.15, 0.3),
        look: eye(HALF + 0.05, -0.1, 0.26),
        fov: FOV,
        /* she walks as slowly as a cat, and so does the camera: the keys behind her stay keys */ shutter: 0.35,
      },
      follow = (dt: number, ahead = 0.3) => {
        const { u } = local(c.x, c.z),
          k = 1 - Math.exp(-3.2 * dt);
        film.pos.lerp(eye(u + EYE[0], EYE[1], EYE[2]), k);
        film.look.lerp(eye(u - ahead, LINE, 0.2), k);
      };
    const beside = (left: number, ahead: number): [number, number] => {
      const s = Math.sin(bike.yaw),
        k = Math.cos(bike.yaw),
        p = local(bike.x + k * left + s * ahead, bike.z - s * left + k * ahead);
      return [p.u, p.v];
    };
    const act = async () => {
      crossing = true;
      g.hud.listen(true);
      g.rig.play(film, 1.4);
      await w.wait(0.35);
      if (!crossing) return;
      const land = beside(0.75, 1.0),
        [lx, lz] = world(...land);
      r.hop(lx, G.height(lx, lz), lz, m.yaw + 0.6);
      g.sound.bell(0.5);
      await w.wait(0.48);
      /* up the slope in front and along the lowest key: over the lacquered end her hind paws went through it */ await go(
        LOWEST,
        -1.6,
        0.85,
      );
      await go(LOWEST, LINE, 0.8);
      let last = -1,
        next = 0,
        held = 0;
      // one even pace over all of them. A note falls when a paw is on its key: the first one that lands there, or about then
      const end = K.keys[K.of(FUGUE.at(-1)!)].u,
        pace = STEP / BEAT,
        all = (LOWEST - end) / pace,
        early = (HALF + 0.3 - LOWEST) / pace;
      c.ground = feel;
      await go(end, LINE, all, (dt, t) => {
        follow(dt);
        const due = next * BEAT + 0.73 * BEAT - t - early,
          key = next < FUGUE.length ? K.of(FUGUE[next]) : -1;
        held += dt;
        if (last >= 0 && held > 0.3 && !weighs(last)) on.delete(`paw${last}`);
        if (key >= 0 && due < 0.13 && (weighs(key) || due < -0.13)) {
          if (last >= 0) on.delete(`paw${last}`);
          on.set(`paw${key}`, key);
          last = key;
          held = 0;
          strike(key, 0.5 + 0.03 * next++);
        }
      });
      if (!crossing) return;
      while (next < FUGUE.length) {
        const key = K.of(FUGUE[next]);
        on.delete(`paw${last}`);
        on.set(`paw${key}`, key);
        last = key;
        strike(key, 0.5 + 0.03 * next++);
      }
      // the last key stays down: she is sitting on it
      if (!crossing) return;
      look = g.rig.camera.position;
      let t = 0;
      const { u } = local(c.x, c.z),
        p0 = film.pos.clone(),
        l0 = film.look.clone(),
        p1 = eye(u - 0.3, -1.45, 0.25),
        l1 = eye(u + 0.12, LINE, 0.24);
      // and the eye steps aside until the sun is behind her ear
      const settle = (k: number) => {
        film.pos.lerpVectors(p0, p1, k);
        film.look.lerpVectors(l0, l1, k);
        film.fov = lerp(FOV, 34, k);
      };
      await w.tween(1.5, (_, k) => {
        const s = clamp(k * 2.1, 0, 1);
        c.pace = 0;
        c.sit = s;
        c.yaw = dampAngle(c.yaw, m.yaw + Math.PI - 0.35, 6, (k - t) * 1.5);
        settle(k * k * (3 - 2 * k));
        t = k;
      });
      if (!crossing) return;
      g.hud.say("Lulù is better.");
      await w.wait(2.1);
      if (!crossing) return;
      on.delete(`paw${last}`);
      look = null;
      c.ground = null;
      const back = beside(0.5, 0.25),
        far = Math.hypot(back[0] - local(c.x, c.z).u, back[1] - LINE);
      g.rig.play(null, 1.5);
      await go(...back, Math.max(0.9, far / 3.3));
      if (!crossing) return;
      c.pace = 0;
      r.home();
      await w.until(() => !r.leap, 1.5);
    };
    // whoever is in a hurry goes: she is back in the backpack before the wheel turns
    let left = 0;
    const hurry = w.until(() => (left += 1 / 60) > 0.8 && (g.input.throttle > 0 || tapped || g.haste));
    tapped = false;
    await Promise.race([act(), hurry]);
    c.ground = null;
    g.hud.listen(false);
    if (r.cat.out || r.leap) {
      r.seat();
      K.keys.forEach((_, i) => on.delete(`paw${i}`));
    }
    crossing = false;
    look = null;
    if (going || tapped) g.auto = true;
    tapped = false;
  };
  return {
    spots: [spot],
    compass: () => look,
    update(dt) {
      const r = g.rider,
        k = r.bike,
        h = k.spec.wheelbase / 2,
        s = Math.sin(k.yaw),
        c = Math.cos(k.yaw),
        v = Math.abs(k.speed),
        force = clamp(0.4 + v * 0.045, 0.4, 0.85),
        near = Math.hypot(k.x - m.x, k.z - m.z) < 9;
      if (near) {
        const f = under(k.x + s * h, k.z + c * h);
        if (put("front", f, force) && v > 3) answer(f, force);
        put("rear", under(k.x - s * h, k.z - c * h), force * 0.7);
      } else if (on.size) {
        put("front", -1, 0);
        put("rear", -1, 0);
      }
      if (r.mode === "walk") {
        const n = Math.floor(r.step / 0.72),
          side = n % 2 ? 0.1 : -0.1;
        put(
          n % 2 ? "left" : "right",
          under(r.x + Math.cos(r.yaw) * side + Math.sin(r.yaw) * 0.12, r.z - Math.sin(r.yaw) * side + Math.cos(r.yaw) * 0.12),
          0.6,
        );
        if (r.cat.out && !crossing) put("cat", under(r.cat.x, r.cat.z), 0.35);
      } else {
        on.delete("left");
        on.delete("right");
        on.delete("cat");
      }
      for (const q of [...later]) {
        const t = q.t;
        q.t -= dt;
        if (t > 0 && q.t <= 0) strike(q.key, q.force);
        if (q.t < -q.hold) later.splice(later.indexOf(q), 1);
      }
      sync();
      K.update(dt);
      shades(near);
      // whoever stops in front of it lets her go first
      since = g.auto ? 0 : since + dt;
      waited = !spot.done && !g.scene && r.mode === "ride" && v < 0.25 && Math.abs(g.ride.s - spot.s) < 2.6 ? waited + dt : 0;
      if (waited > 0.12) {
        waited = 0;
        void g.perform(spot);
      }
    },
    dispose() {
      hush();
      crossing = false;
      const i = G.raised.indexOf(rise);
      if (i >= 0) G.raised.splice(i, 1);
    },
  };
};
