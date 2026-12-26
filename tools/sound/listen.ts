// The sound bench: the real scooter rides the real map, without a picture, and the sound of the ride is written faster than it plays.
import { Autopilot, Scooter, type Controls } from "../../src/actors/scooter.ts";
import { clamp, smooth } from "../../src/core/math.ts";
import { Sound, type Somebody } from "../../src/sound/sound.ts";
import type { Layout } from "../../src/world/layout.ts";
import { PlaceMap } from "../../src/world/map.ts";

const HZ = 50,
  SR = 32000;
/** What a take can do: ride alone, or be told second by second. */
export interface Take {
  place: string;
  from?: number;
  secs: number;
  stop?: [number, number][];
  script?: string;
  only?: "engine" | "air";
}
const plans = import.meta.glob("../../src/world/layouts/*.json");
async function take(o: Take): Promise<string> {
  const plan = ((await plans[`../../src/world/layouts/${o.place}.json`]()) as { default: Layout }).default,
    map = new PlaceMap(plan),
    b = new Scooter(),
    ai = new Autopilot(),
    ctx = new OfflineAudioContext(2, SR * o.secs, SR),
    g = new Sound(),
    errors: string[] = [];
  const a = map.route.at((o.from ?? 0) + map.open[0]);
  b.place(a.x, a.z, a.yaw, map.ground);
  ai.s = (o.from ?? 0) + map.open[0];
  b.engineOn = false;
  g.enter(o.place, plan);
  await g.start(ctx);
  const w: Somebody & Record<string, any> = {
      mode: "ride",
      x: b.x,
      y: b.y,
      z: b.z,
      step: 0,
      pace: 0,
      doing: null,
      bike: b,
      cat: { x: 0, y: 0, z: 0, step: 0, pace: 0, out: false },
    },
    eye = { position: { x: 0, y: 0, z: 0 }, matrixWorld: { elements: new Float32Array(16) } };
  let rain = 0,
    cam = b.yaw,
    open = 1;
  const log: number[][] = [],
    beats = new Set<string>();
  const once = (k: string, f: () => void) => {
      if (!beats.has(k)) {
        beats.add(k);
        f();
      }
    },
    act = o.script ? (new Function("t", "dt", "g", "b", "w", "once", "env", o.script) as (...x: any[]) => Controls | void) : null,
    env = { rain: -1, open: -1, map };
  const frame = (t: number) => {
    const dt = 1 / HZ;
    let c: Controls | void = act?.(t, dt, g, b, w, once, env);
    if (!c) {
      const halt = Math.abs(b.speed) < 0.15 && (o.stop ?? []).some(([s, until]) => t < until - 1.6 && s + map.open[0] - ai.s < 4);
      /* key off: this is where you listen */ if (t > 0.5 && w.mode === "ride") b.engineOn = !halt;
      ai.stopAt = (o.stop ?? []).reduce((m, [s, until]) => (t < until ? Math.min(m, s + map.open[0]) : m), Infinity);
      c = t > 1.9 && b.engineOn && w.mode === "ride" ? ai.drive(b, map.route, dt) : { throttle: 0, steer: 0, brake: false };
    }
    for (let k = 0; k < 3; k++) b.step(dt / 3, c, map.ground, map.walls, map.route, ai.s || undefined);
    ai.s = map.route.project(b.x, b.z, ai.s, 45).s;
    const tun = map.tunnel(b.x, b.z);
    open = env.open >= 0 ? env.open : tun ? 1 - smooth(-6, 30, tun.s) : 1;
    // the rain of San Lorenzo, as src/play/street.ts makes it
    const cl = plan.zones.cloud as { from: number[] } | undefined;
    if (env.rain >= 0) rain = env.rain;
    else if (cl) {
      const k = b.z > 130 ? clamp(b.x - cl.from[0] + (b.z - cl.from[1]), 0, 63) / 63 : 0;
      rain += (smooth(0.45, 1, k) - rain) * (1 - Math.exp(-0.7 * dt));
      b.wet = Math.max(b.wet, rain * 0.95);
    }
    if (w.mode === "ride") {
      w.x = b.x;
      w.y = b.y;
      w.z = b.z;
    }
    cam += Math.atan2(Math.sin(b.yaw - cam), Math.cos(b.yaw - cam)) * Math.min(1, 3 * dt);
    const s = Math.sin(cam),
      k = Math.cos(cam);
    eye.position = { x: w.x - s * 3.4, y: w.y + 1.6, z: w.z - k * 3.4 };
    eye.matrixWorld.elements[8] = -s;
    eye.matrixWorld.elements[10] = -k;
    g.ride(b, open, rain * open);
    g.hear(eye, w, map.walls, map.ground);
    if (Math.round(t * HZ) % 10 === 0)
      log.push([+t.toFixed(2), Math.round(b.rpm), +b.speed.toFixed(1), +b.load.toFixed(2), +open.toFixed(2), +rain.toFixed(2)]);
  };
  for (let i = 1; i < o.secs * HZ; i++)
    void ctx.suspend(i / HZ).then(() => {
      try {
        frame(i / HZ);
      } catch (e: any) {
        if (errors.length < 3) errors.push(String(e.stack ?? e));
      }
      void ctx.resume();
    });
  if (o.only) {
    const m = (g as any).m;
    (o.only === "engine" ? m.air : m.near).gain.value = 0;
    if (o.only === "engine") m.air.disconnect();
    else m.near.disconnect();
  }
  const out = await ctx.startRendering(),
    l = out.getChannelData(0),
    r = out.getChannelData(1),
    pcm = new Int16Array(l.length * 2);
  let clipped = 0;
  for (let i = 0; i < l.length; i++) {
    for (const [j, v] of [
      [0, l[i]],
      [1, r[i]],
    ]) {
      if (Math.abs(v) >= 1) clipped++;
      pcm[i * 2 + j] = clamp(v, -1, 1) * 32767;
    }
  }
  const u = new Uint8Array(pcm.buffer);
  let s = "";
  for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768));
  return JSON.stringify({ errors, clipped, loaded: g.loaded, log, rate: SR, pcm: btoa(s) });
}
(window as any).take = take;
