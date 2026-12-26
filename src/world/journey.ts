// Which place is in memory, which one comes next, and how the ride passes from one to the other without a seam.
import { Color } from "three/webgpu";
import { clamp, smooth, wrap } from "../core/math.ts";
import type { Stage } from "../core/stage.ts";
import type { Scooter } from "../actors/scooter.ts";
import { Bore, HANDOVER, MODULE, type Bend } from "./bore.ts";
import { Colliders } from "./collide.ts";
import type { Air } from "./hours.ts";
import { Ground, Route, type Layout } from "./layout.ts";
import type { Mouth } from "./map.ts";
import { DAY, Place, lampOf, loadPlan, type PlaceName } from "./place.ts";
import { asStatic } from "./sun.ts";
import { LAMP_POWER, lobe } from "./tunnel/glow.ts";
import type { TunnelKit, TunnelRun } from "./tunnel/kit.ts";
import { LAMP_S, LAMP_Y } from "./tunnel/shape.ts";
import { SIGN_HEIGHT, SIGN_SIDE, ageSign } from "./tunnel/signs.ts";

/** What the wheels, the walls and the autopilot need, wherever the ride is. */
export interface World {
  ground: Ground;
  walls: Colliders;
  route: Route;
  /** Metres off the last paved thing. */ wild?(x: number, z: number): number;
}
const FLAT: Layout = {
  name: "tunnel",
  sky: { hdri: "", sunToward: [0, 1], sunElevation: 0, time: "" },
  areas: [],
  roads: [],
  buildings: [],
  walls: [],
  props: [],
  markers: {},
  portals: {},
  zones: {},
  route: [],
  colliders: { segments: [], circles: [], boxes: [] },
  height: { x0: 0, z0: 0, step: 1, nx: 2, nz: 2, data: [0, 0, 0, 0] },
  bounds: [0, 0, 1, 1],
};

/** The stretch between two places. It grows for as long as the next one needs. */
class Passage implements World {
  readonly bore: Bore;
  readonly walls = new Colliders();
  readonly ground: Ground;
  route: Route;
  run: TunnelRun;
  s = 0;
  travelled = 0;
  private shown = 0;
  private signsAt: number[] = [];
  ages: number[];
  constructor(
    kit: TunnelKit,
    bends: Bend[],
    ages: number[],
    readonly to: PlaceName,
    readonly at: string,
    readonly from: { name: PlaceName; at: string },
  ) {
    this.ages = ages;
    this.bore = new Bore({ x: 0, z: 0, yaw: 0 }, 0, bends);
    this.ground = new Ground(FLAT, [{ x: 0, z: 0, r: 1e9, y: 0, test: () => true }]);
    this.run = kit.run(this.bore, lampOf(from.name, from.at), false, 26);
    this.bore.bends.forEach((_, i) => this.bore.fence(this.walls, i));
    this.route = new Route(this.bore.line(0, this.bore.length, -1.15));
    ages.forEach((_, k) => this.signsAt.push(HANDOVER + 22 + k * 30));
    while (this.bore.length < (this.signsAt.at(-1) ?? HANDOVER) + 40) this.grow();
    this.signsAt.forEach((d, k) => {
      const p = this.bore.at(d, -SIGN_SIDE),
        g = ageSign(ages[k]);
      g.position.set(p.x, SIGN_HEIGHT, p.z);
      g.rotation.y = p.yaw + Math.PI + 0.1;
      this.run.root.add(g);
    });
  }
  private grow(b?: Bend) {
    const n = this.bore.bends.length,
      turn = b ?? ((Math.floor((n - 7) / 5) % 2 === 0 ? -1 : 1) as Bend);
    this.bore.push(turn);
    this.bore.fence(this.walls, n);
    this.run.show(n);
    this.route = new Route(this.bore.line(0, this.bore.length, -1.15));
  }
  update(x: number, z: number) {
    const p = this.bore.project(x, z, this.s);
    if (p) this.s = p.s;
    while (this.shown < Math.floor(this.s / MODULE) - 6) this.run.hide(this.shown++);
    while (this.bore.length < this.s + 9 * MODULE) this.grow(-1);
    return p;
  }
  /** The way out joins a mouth seen from inside: seven pieces in a row that turn right. */
  get aligned() {
    const i = Math.floor(this.s / MODULE);
    if (this.s < (this.signsAt.at(-1) ?? HANDOVER) + 10) return false;
    for (let k = i - 5; k <= i + 5; k++) if ((this.bore.bends[k] ?? -1) !== -1) return false;
    return true;
  }
}

export class Journey {
  place!: Place;
  passage: Passage | null = null;
  private next: { name: PlaceName; plan: Promise<Layout>; ready: Place | null } | null = null;
  /** 1 under the sky, 0 deep inside: how open the eye is, how far sounds go. */
  open = 1;
  /** Share of daylight left where the ride is. It falls much faster. */
  day = 1;
  private busy = false;
  /** Colour of the lamps overhead. */
  readonly lamp = new Color(1, 0.5, 0.15);
  onEnter: ((p: Place, first: boolean) => void) | null = null;
  onLeave: ((p: Place) => void) | null = null;
  onAge: ((age: number) => void) | null = null;
  /** Asked before a tunnel closes behind the rider: how a place is dressed. */
  dress: (p: Place) => Promise<void> | void = () => {};
  /** The way out is near: whoever has files to send for may start. */
  onSoon: ((name: PlaceName) => void) | null = null;
  /** Asked once a place is dressed: shaders compiled before anybody sees it. */
  ready: (p: Place) => Promise<void> | void = () => {};
  constructor(
    readonly stage: Stage,
    readonly air: Air,
    readonly kit: TunnelKit,
  ) {}
  get world(): World {
    return this.passage ?? this.place;
  }

  private async build(name: PlaceName, plan?: Promise<Layout>) {
    const p = new Place(await (plan ?? loadPlan(name)), this.kit);
    await this.dress(p);
    this.signs(p);
    asStatic(p.root);
    await this.ready(p);
    return p;
  }
  private signs(p: Place) {
    const i = DAY.findIndex((d) => d.name === p.name),
      age = DAY[i].age;
    if (p.mouths.exit) p.sign("exit", age, 40, true);
    if (p.mouths.entry) p.sign("entry", age, 20, false);
  }
  private show(p: Place) {
    this.place = p;
    this.stage.scene.add(p.root);
    this.air.enter(p.name, p.plan, p.level);
    this.onEnter?.(p, true);
  }

  /** Straight there: at the start, and when somebody asks for the Colosseum. */
  async cut(name: PlaceName, marker = "spawn", scooter: Scooter) {
    this.busy = true;
    const p = await this.build(name);
    this.leave();
    this.show(p);
    const m = p.plan.markers[marker];
    scooter.place(m.x, m.z, m.yaw, p.ground);
    this.air.u.inside.value = 0;
    this.open = this.day = 1;
    this.air.settle(1);
    this.busy = false;
    return p;
  }
  private leave() {
    if (this.passage) {
      this.passage.run.dispose();
      this.passage = null;
    }
    if (this.next?.ready) this.next.ready.dispose();
    this.next = null;
    if (this.place) {
      this.onLeave?.(this.place);
      this.place.dispose();
    }
  }

  /** Every step, after the scooter has moved. Returns the turn of the world when the ride changes hands. */
  update(sc: Scooter): { yaw: number } | null {
    if (this.busy) return null;
    if (this.passage) return this.inPassage(sc, this.passage);
    const t = this.place.tunnel(sc.x, sc.z);
    this.open = t ? 1 - smooth(-6, 30, t.s) : 1;
    this.day = t ? 13 / (13 + t.s * t.s) : 1;
    for (const m of Object.values(this.place.mouths))
      if (!this.next && this.place.near(m.id, sc.x, sc.z) < 70 && m.portal.to !== "borgata") {
        this.next = { name: m.portal.to as PlaceName, plan: loadPlan(m.portal.to as PlaceName), ready: null };
        this.onSoon?.(this.next.name);
      }
    if (!t) return null;
    const inward = Math.cos(wrap(sc.yaw - t.yaw)) * sc.speed;
    if (t.s < HANDOVER || inward < 0) return null;
    return this.enterPassage(sc, t.mouth, t);
  }
  private enterPassage(sc: Scooter, m: Mouth, t: { s: number; lat: number; yaw: number }) {
    const i = DAY.findIndex((d) => d.name === this.place.name),
      to = m.portal.to as PlaceName,
      j = DAY.findIndex((d) => d.name === to),
      a = DAY[i].age,
      b = DAY[j].age,
      ages: number[] = [];
    if (to === "borgata" && m.id === "exit") {
      /* a new day */
    } else if (b > a) for (let k = a + 1; k <= b; k++) ages.push(k);
    else for (let k = a - 1; k >= b; k--) ages.push(k);
    const pass = new Passage(this.kit, [...m.bore.bends], ages, to, m.portal.at, { name: this.place.name, at: m.id }),
      q = pass.bore.at(t.s, t.lat),
      dy = wrap(q.yaw - t.yaw);
    sc.teleport(q.x, q.z, wrap(sc.yaw + dy), pass.ground);
    sc.y = 0;
    pass.s = t.s;
    const old = this.place,
      plan = this.next?.name === to ? this.next.plan : loadPlan(to);
    this.passage = pass;
    this.stage.scene.add(pass.run.root);
    this.onLeave?.(old);
    old.dispose();
    this.air.u.inside.value = 1;
    this.open = this.day = 0;
    const job = (this.next = { name: to, plan, ready: null as Place | null });
    this.build(to, plan).then((p) => {
      if (this.next === job) job.ready = p;
      else p.dispose();
    });
    return { yaw: dy };
  }
  private inPassage(sc: Scooter, pass: Passage) {
    const before = pass.s,
      p = pass.update(sc.x, sc.z);
    pass.travelled += Math.abs(pass.s - before);
    this.open = this.day = 0;
    if (!p || !this.next?.ready || !pass.aligned) return null;
    const place = this.next.ready,
      m = place.mouths[pass.at];
    if (!m) return null; // a new day has no tunnel at the other end: the game fades instead
    // from the inside the same bend turns the other way, so distance and side are mirrored
    const s = HANDOVER - (pass.s % MODULE),
      q = m.bore.at(s, -p.lat);
    place.runs[pass.at].carryOn(pass.s + s, -1);
    const rel = wrap(sc.yaw - p.yaw),
      yaw = wrap(q.yaw + Math.PI + rel),
      dy = wrap(yaw - sc.yaw);
    sc.teleport(q.x, q.z, yaw, place.ground);
    sc.y = m.portal.y;
    pass.run.dispose();
    this.passage = null;
    this.next = null;
    this.air.u.inside.value = 0;
    this.show(place);
    this.air.settle(0);
    return { yaw: dy };
  }
  /** True when the tunnel that leads to a new day has done its part. */
  get dawn() {
    return !!this.passage && !!this.next?.ready && !this.next.ready.mouths[this.passage.at] && this.passage.travelled > 60;
  }
  /** The lamps before, above and after light whoever passes under them. */
  lights(x: number, y: number, z: number) {
    const L = this.air.lamps,
      near = this.place?.tunnel(x, z),
      bore = this.passage?.bore ?? near?.mouth.bore,
      t = this.passage ? bore!.project(x, z, this.passage.s) : near;
    if (!t || !bore) {
      for (const l of L) l.intensity = 0;
      return;
    }
    this.lamp.copy(this.passage ? this.passage.run.lamp : this.place.runs[near!.mouth.id].lamp);
    const c = Math.round((t.s - LAMP_S) / MODULE);
    for (let k = c - 1; k <= c + 1; k++) {
      const l = L[((k % 3) + 3) % 3],
        s = LAMP_S + k * MODULE,
        q = bore.at(clamp(s, 0, bore.length)),
        away = Math.abs(s - t.s),
        down = 4 / Math.hypot(4, away);
      l.position.set(q.x, y + LAMP_Y, q.z);
      l.color.copy(this.lamp);
      l.intensity = s < 0 ? 0 : LAMP_POWER * lobe(down) * smooth(1.5 * MODULE, 1.2 * MODULE, away);
      l.updateMatrixWorld();
    }
  }
}
