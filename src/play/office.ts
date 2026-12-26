// Martes AI, at sunset. One window is lit in a dark building. Upstairs there is a hoop, and Lulù keeps the score.
import {
  BufferAttribute,
  BufferGeometry,
  CanvasTexture,
  Color,
  Mesh,
  PlaneGeometry,
  SRGBColorSpace,
  SphereGeometry,
  Vector3,
  type Object3D,
  type Vector4,
} from "three/webgpu";
import * as TSL from "three/tsl";
import type { Game, Play, PlayMaker } from "../game.ts";
import type { Place } from "../world/place.ts";
import { arrange, solid, type Look } from "../core/matter.ts";
import { clamp, damp, smooth } from "../core/math.ts";
import { pack } from "../core/pack.ts";
import { loadSet, type Room } from "../world/set.ts";
import { restless } from "../core/taau.ts";
import { flying as aloft } from "../world/slats.ts";
import { shades } from "./crowd.ts";
import { Glimpse } from "./glimpse.ts";
import { BALL, fly, launch, RIGHT, slack, type Touch } from "./shot.ts";
import { bathe, indoors, upright, view } from "./kit.ts";

const { Fn, attribute, positionLocal, positionPrevious } = TSL as any;
/** Floors are 3.2 m apart; the lit one is the second above the porch. */
const LIT = 2,
  SILL = 0.92;
/** The sun that comes in through the blinds, as strong on whoever is in the room as the one painted on its walls. */
const SUNSET = 8.5;
/** Seconds of the throw: hands at their lowest, and hands empty. */
const WIND = 0.3,
  RELEASE = 0.57;
const HOOP = "Now Martes has an office. And a hoop.";

/** For what moves point by point: where each one was a frame ago is in `was`. Without it the picture is mixed with the one before in the wrong place, and a cord
 *  or a dot of chalk leaves crumbs behind. One graph for both, so it is one shader. */
const trailed = (m: Mesh["material"]) => {
  (m as any).positionNode = Fn((_: any, b: any) => {
    if (b.needsPreviousData()) positionPrevious.assign(attribute("was", "vec3"));
    return positionLocal;
  })();
};

/** The net: it swells while the ball goes through, then swings and settles. */
class Net {
  private still: Float32Array;
  private at: BufferAttribute;
  private was: BufferAttribute;
  private v: Float32Array;
  private kick = 0;
  private t = 9;
  private quiet = true;
  constructor(mesh: Mesh) {
    const g = mesh.geometry as BufferGeometry,
      p = g.getAttribute("position"),
      u = g.getAttribute("uv"),
      n = p.count;
    this.still = new Float32Array(n * 3);
    this.v = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      this.still.set([p.getX(i), p.getY(i), p.getZ(i)], i * 3);
      this.v[i] = u.getY(i);
    }
    this.at = new BufferAttribute(this.still.slice(), 3);
    g.setAttribute("position", this.at);
    mesh.frustumCulled = false;
    this.was = new BufferAttribute(this.still.slice(), 3);
    g.setAttribute("was", this.was);
    const old = mesh.material as any,
      own = solid({ ...old.userData.look }, "net");
    own.color.copy(old.color);
    own.vertexColors = old.vertexColors;
    own.side = old.side;
    trailed(own);
    mesh.material = own;
  }
  hit(k: number) {
    this.kick = k;
    this.t = 0;
    this.quiet = false;
  }
  update(dt: number) {
    if (this.quiet) return;
    (this.was.array as Float32Array).set(this.at.array as Float32Array);
    this.was.needsUpdate = true;
    if (this.t > 2.2) {
      this.quiet = true;
      return;
    }
    this.t += dt;
    const t = this.t,
      a = this.at.array as Float32Array,
      s = this.still,
      swell = this.kick * Math.exp(-t * 9) * smooth(0, 0.05, t),
      flip = this.kick * Math.exp(-t * 3.4) * Math.sin(t * 17) * smooth(0, 0.08, t);
    for (let i = 0; i < this.v.length; i++) {
      const v = this.v[i],
        b = v * v,
        r = 1 + swell * 0.5 * Math.sin(v * Math.PI) - flip * 0.24 * b;
      a[i * 3] = s[i * 3] * r + flip * 0.1 * b;
      a[i * 3 + 1] = s[i * 3 + 1] + (flip * 0.42 - swell * 0.5) * b;
      a[i * 3 + 2] = s[i * 3 + 2] * r + flip * 0.06 * b;
    }
    this.at.needsUpdate = true;
  }
}

/** The way the ball would take, in chalk: close dots at the ball, further apart and smaller towards the basket. White with a dark edge, because behind them the
 *  wall is striped with sun. All in one mesh that faces the eye. */
class Arc {
  readonly mesh: Mesh;
  private readonly at: BufferAttribute;
  private readonly was: BufferAttribute;
  private readonly eye = new Vector3();
  private readonly side = new Vector3();
  private readonly up = new Vector3();
  private static readonly DOTS = 17;
  private static readonly SIDES = 12;
  constructor(material: Mesh["material"]) {
    const { DOTS, SIDES } = Arc,
      each = 1 + SIDES * 3,
      c = new Float32Array(DOTS * each * 3),
      ix: number[] = [];
    for (let i = 0; i < DOTS; i++) {
      const o = i * each;
      for (let k = 0; k < each; k++) c.fill(k <= SIDES ? 1 : 0.03, (o + k) * 3, (o + k) * 3 + 3);
      for (let k = 0; k < SIDES; k++) {
        const n = (k + 1) % SIDES,
          a = o + 1 + SIDES + k,
          b = o + 1 + SIDES + n;
        ix.push(o, o + 1 + k, o + 1 + n, a, a + SIDES, b + SIDES, a, b + SIDES, b);
      }
    }
    const g = new BufferGeometry();
    g.setAttribute("position", new BufferAttribute(new Float32Array(DOTS * each * 3), 3));
    g.setAttribute("normal", new BufferAttribute(new Float32Array(DOTS * each * 3).fill(1), 3));
    /* without a normal the chalk is black */ g.setAttribute("color", new BufferAttribute(c, 3));
    g.setIndex(ix);
    arrange(g);
    this.at = g.getAttribute("position") as BufferAttribute;
    this.was = new BufferAttribute(new Float32Array(this.at.array.length), 3);
    g.setAttribute("was", this.was);
    this.mesh = new Mesh(g, material);
    trailed(material);
    this.mesh.name = "arc";
    this.mesh.frustumCulled = this.mesh.castShadow = this.mesh.visible = false;
    this.mesh.receiveShadow = true;
  }
  /** `show`: how big they are, 0 to 1. `eye`: where they are looked at from, in the room. */
  draw(from: Vector3, v: Vector3, eye: Vector3, show: number) {
    const old = this.mesh.visible;
    this.mesh.visible = show > 0.02;
    if (!this.mesh.visible) return;
    (this.was.array as Float32Array).set(this.at.array as Float32Array);
    const { DOTS, SIDES } = Arc,
      a = this.at.array as Float32Array,
      each = 1 + SIDES * 3,
      d = v.y * v.y - 19.62 * (2.12 - from.y),
      last = Math.min(d > 0 ? (v.y + Math.sqrt(d)) / 9.81 : (v.y / 9.81) * 1.6, (6.28 - from.z) / v.z);
    for (let i = 0; i < DOTS; i++) {
      const k = i / (DOTS - 1),
        t = 0.028 + (last - 0.028) * (0.72 * k + 0.28 * k * k),
        x = from.x + v.x * t,
        y = from.y + v.y * t - 4.905 * t * t,
        z = from.z + v.z * t,
        r = (0.0135 - 0.0035 * k) * show;
      this.eye.set(eye.x - x, eye.y - y, eye.z - z).normalize();
      this.side.set(this.eye.z, 0, -this.eye.x).normalize();
      this.up.crossVectors(this.eye, this.side);
      const put = (q: number, w: number, g: number) => {
        const c = Math.cos(w) * g,
          s = Math.sin(w) * g,
          o = (i * each + q) * 3;
        a[o] = x + this.side.x * c + this.up.x * s;
        a[o + 1] = y + this.up.y * s;
        a[o + 2] = z + this.side.z * c + this.up.z * s;
      };
      put(0, 0, 0);
      for (let q = 0; q < SIDES; q++) {
        const w = (q / SIDES) * 2 * Math.PI;
        put(1 + q, w, r);
        put(1 + SIDES + q, w, r);
        put(1 + SIDES * 2 + q, w, r * (1.34 + 0.3 * k));
      }
    }
    if (!old) (this.was.array as Float32Array).set(a);
    this.at.needsUpdate = this.was.needsUpdate = true;
  }
}

/** What a screen shows to whoever stands behind it: a tree of files, lines of code in few colours, a panel with a log. Too far away to be read, close enough to be believed. */
function picture(seed: number) {
  const c = document.createElement("canvas"),
    w = (c.width = 512),
    h = (c.height = 288),
    x = c.getContext("2d")!,
    R = (i: number) => (((Math.sin((i + seed * 57) * 127.1 + 311.7) * 43758.5453) % 1) + 1) % 1,
    box = (f: string, a: number, b: number, d: number, e: number) => {
      x.fillStyle = f;
      x.fillRect(a, b, d, e);
    };
  box("#3b3f46", 0, 0, w, h);
  box("#32363c", 0, 0, 92, h);
  box("#2c2f35", 0, 0, w, 16);
  box("#3b3f46", 92, 0, 84, 16);
  box("#2f3339", 92, 222, w, h);
  box("#2a5a7a", 0, 280, w, 8);
  for (let y = 26, i = 0; y < 270; y += 9, i++)
    if (R(i + 900) > 0.12) box(i === 6 ? "#9aa1ab" : "#6d737c", 10 + (R(i + 700) > 0.45 ? 10 : 0), y, 24 + R(i + 800) * 38, 3);
  const ink = ["#a7adb6", "#7fa7c9", "#b58fb4", "#a3b387", "#a7adb6"];
  let deep = 0;
  for (let y = 26, i = 0; y < 214; y += 8, i++) {
    box("#565b63", 100, y, 7, 3);
    if (R(i) < 0.14) {
      deep = Math.max(0, deep - 1);
      continue;
    }
    let at = 118 + deep * 14;
    for (let k = 0; k < 2 + R(i + 80) * 4; k++) {
      const l = 9 + R(i * 7 + k) * 44;
      if (at + l > w - 24) break;
      box(ink[Math.floor(R(i * 3 + k * 11) * ink.length)], at, y, l, 3.2);
      at += l + 5;
    }
    deep = clamp(deep + (R(i + 200) > 0.6 ? 1 : R(i + 200) < 0.24 ? -1 : 0), 0, 4);
  }
  for (let y = 234, i = 0; y < 272; y += 8, i++) {
    box(i % 3 ? "#7b828b" : "#8fae7c", 100, y, 14, 3);
    box("#7b828b", 120, y, 60 + R(i + 400) * 190, 3);
  }
  const t = new CanvasTexture(c);
  t.colorSpace = SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}

/** A small basketball: leather with a grain, two circles and two bows. */
function leather() {
  const c = document.createElement("canvas"),
    w = (c.width = 512),
    h = (c.height = 256),
    x = c.getContext("2d")!,
    im = x.createImageData(w, h),
    R = (i: number, j: number) => (((Math.sin(i * 127.1 + j * 311.7) * 43758.5453) % 1) + 1) % 1;
  for (let j = 0; j < h; j++)
    for (let i = 0; i < w; i++) {
      const a = ((i + 0.5) / w) * 2 * Math.PI,
        b = ((j + 0.5) / h) * Math.PI,
        X = Math.sin(b) * Math.cos(a),
        Y = Math.cos(b),
        seam = smooth(0.018, 0.034, Math.min(Math.abs(X), Math.abs(Y), Math.abs(Math.abs(X) - 0.68)));
      // pebbles two pixels wide, darker between one and the next, and the hands of a year in the middle of the panels
      const u = i / 3.2 + (Math.floor(j / 3) % 2) * 0.5,
        p = Math.hypot((u % 1) - 0.5, ((j % 3) - 1) / 3),
        k =
          (0.86 + 0.2 * smooth(0.5, 0.1, p)) *
          (0.94 + 0.1 * R(Math.floor(u), Math.floor(j / 3))) *
          (1 - 0.1 * smooth(0.1, 0.4, Math.min(Math.abs(X), Math.abs(Y))));
      im.data.set([26 + (206 * k - 26) * seam, 20 + (112 * k - 20) * seam, 16 + (40 * k - 16) * seam, 255], (j * w + i) * 4);
    }
  x.putImageData(im, 0, 0);
  const t = new CanvasTexture(c);
  t.colorSpace = SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}

/** The name down the side of the pillar by the door, a letter under the other, on dark enamel with a lamp on it: dark letters on brass in the shade of a porch are read by nobody. */
function blade() {
  const c = document.createElement("canvas"),
    w = (c.width = 128),
    h = (c.height = 740),
    x = c.getContext("2d")!,
    word = "MARTES AI",
    /* the foot of it stays empty: a parked car hides it */ step = (h * 0.8) / (word.length - 0.4);
  x.fillStyle = "#1b1d1f";
  x.fillRect(0, 0, w, h);
  x.strokeStyle = "#8d7a55";
  x.lineWidth = 3;
  x.strokeRect(7, 7, w - 14, h - 14);
  x.fillStyle = "#f3e6cb";
  x.font = `700 ${Math.round(step * 0.98)}px 'Helvetica Neue', Helvetica, Arial, sans-serif`;
  x.textAlign = "center";
  x.textBaseline = "alphabetic";
  let y = 17 + step * 0.5;
  for (const l of word) {
    if (l === " ") {
      y += step * 0.6;
      continue;
    }
    x.fillText(l, w / 2, y + step * 0.35);
    y += step;
  }
  const t = new CanvasTexture(c);
  t.colorSpace = SRGBColorSpace;
  t.anisotropy = 8;
  const m = new Mesh(arrange(new PlaneGeometry(0.38, 2.2)), solid({ map: t, lit: 0, shine: 0.5, specular: 0 }, "blade"));
  m.name = "blade";
  m.rotation.y = Math.PI;
  m.userData.map = t;
  return m;
}

export const office: PlayMaker = (g: Game, place: Place): Play => {
  const m = place.plan.markers.office,
    b = place.plan.buildings.find((q) => q.id === "office")!,
    [p, q] = b.poly,
    L = place.level,
    /** The glass door is at the back of the porch: the level knows where, the plan only guesses. */ door =
      (L?.info.anchors.door as number[] | undefined) ?? ((q) => [q[0], m.y, q[1]])((m as { door?: number[] }).door ?? [m.x - 3.5, m.z]),
    panes = (L?.info.anchors.office ?? []) as [number, number, number, number, number][];
  // the lit one is on the second floor, right above the door
  const mid = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2],
    hero = L?.info.anchors.office_lit as [number, number, number] | undefined,
    far = (w: number[]) => (hero ? Math.hypot(w[2] - hero[0], w[3] - hero[1], w[4] - hero[2]) : Math.abs(w[4] - m.z)),
    lit = panes.filter((w) => w[1] === LIT).sort((a, c) => far(a) - far(c))[0] ?? [0, LIT, mid[0], b.y + LIT * 3.2 + 2.2, mid[1]],
    sill = new Vector3(lit[2], lit[3], lit[4]),
    warm = (piece: number, k: number, cold = 0) => L?.glow(piece, 2.7 * k, (1.45 + cold * 0.3) * k, (0.52 + cold * 0.4) * k);
  if (L) warm(lit[0], 1.7);
  const inward = Math.atan2(b.poly[2][0] - q[0], b.poly[2][1] - q[1]);
  let room: Room | null = null,
    net: Net | null = null,
    gone = false;
  const soften = new Set<Object3D>(),
    glimpse = hero ? new Glimpse(sill, inward, g.assets) : null;
  if (glimpse) place.root.add(glimpse.mesh);
  /** Two metres before the door, on the side of the pillar that whoever arrives has in front of him. */
  const sign = L?.info.anchors.door ? blade() : null;
  if (sign) {
    sign.position.set(door[0] + 4.93, door[1] + 1.465, door[2] - 1.862);
    place.root.add(sign);
  }
  const ready = pack
    .soon(() =>
      Promise.all([
        loadSet("office", { ktx2: g.assets.ktx2, base: g.assets.base }),
        g.rider.cast.practise?.("actors/luca_hoop.glb").catch(() => {}),
      ]),
    )
    .then(async ([r]) => {
      if (gone) {
        r.dispose();
        return;
      }
      r.root.position.set(sill.x + Math.sin(inward) * 0.5, sill.y - SILL, sill.z + Math.cos(inward) * 0.5);
      r.root.rotation.y = inward;
      r.root.updateMatrixWorld(true);
      r.nodes.net?.traverse((o) => {
        if ((o as Mesh).isMesh && !net) net = new Net(o as Mesh);
      });
      if (g.started) await g.stage.compile(r.root).catch(() => {});
      if (gone) {
        r.dispose();
        return;
      }
      screens(r);
      shine(r);
      r.nodes.ball?.traverse((o) => {
        const q = o as Mesh;
        if (!q.isMesh) return;
        const skin = leather();
        shown.push(skin);
        q.castShadow = false;
        /* its shadow is worked out: see `past` in world/slats.ts */ q.geometry.dispose();
        q.geometry = arrange(new SphereGeometry(BALL, 32, 20));
        /* packed files keep the size of a thing in its node */ q.scale.setScalar(1);
        if (q !== r.nodes.ball) q.position.set(0, 0, 0);
        q.material = solid({ map: skin, rough: 0.58, specular: 0.55 }, "ball");
      });
      r.root.add(under);
      r.root.visible = false;
      place.root.add(r.root);
      r.root.add(arc.mesh);
      room = r;
    })
    .catch((e) => console.warn("office:", e));
  /** The lid of his backpack hangs open with its grey lining outwards. In a sun as orange as this one, in front of wood, it became the colour of the wood: one could see through the bag. */
  const NYLON = new Color(0.5, 0.74, 1.2),
    grey = (yes: boolean) =>
      g.rider.cast.luca.traverse((o) => {
        const q = o as Mesh,
          m = q.material as any;
        if (!q.isMesh || m?.name !== "lining") return;
        if (yes) o.userData.tint = new Color().copy(m.color).multiply(NYLON);
        else delete o.userData.tint;
      });
  // the light on the desks and on the wall that one sees from the street comes from them: at sunset they are on, and low. A ball that goes in wakes them up
  const shine = (r: Room) => {
    for (const n of Object.keys(r.nodes)) {
      const k = /^light_ceiling/.test(n) ? (["bulb", 1.9 * Math.min(4, (r.lamps.bulb.r / 0.7) ** 1.6)] as const) : null;
      if (k)
        r.nodes[n].traverse((o) => {
          const a = (o as Mesh).material as any;
          if (a?.emissive) {
            a.emissive.copy(r.lamps[k[0] as "bulb"]);
            a.emissiveIntensity = k[1];
          }
        });
    }
  };
  /** The desk on the right has its own work on it. */
  const shown: { dispose(): void }[] = [],
    screens = (r: Room) => {
      const pics = [picture(1), picture(2)],
        mats = pics.map((map) => solid({ map, lit: 0, shine: 0.62, specular: 0 }, "display"));
      shown.push(...pics, ...mats);
      for (const n of Object.keys(r.nodes))
        if (/^screen_\d$/.test(n))
          r.nodes[n].traverse((o) => {
            const q = o as Mesh;
            if (!q.isMesh) return;
            q.geometry.computeBoundingBox();
            const g = q.geometry,
              p = g.getAttribute("position"),
              { min, max } = g.boundingBox!,
              uv = new Float32Array(p.count * 2);
            for (let i = 0; i < p.count; i++) {
              uv[i * 2] = (p.getX(i) - min.x) / (max.x - min.x);
              uv[i * 2 + 1] = (p.getY(i) - min.y) / (max.y - min.y);
            }
            g.setAttribute("uv", new BufferAttribute(uv, 2));
            q.material = mats[r.nodes[n].getWorldPosition(new Vector3()).applyMatrix4(r.root.matrixWorld.clone().invert()).x < 0 ? 1 : 0];
          });
    };
  /** What to do, as long as there is something to do: with the ball in the air one looks at the ball. */
  const tell = (yes: boolean) => g.hud.hint(yes ? (g.input.touch ? "" : "E") : null, "Hold to aim, let go to shoot", true);
  // chalk dots along the way the ball would take
  const chalk = solid({ color: 0xffffff, lit: 0, shine: 1.5, specular: 0 }, "chalk"),
    GO = new Color(1, 0.3, 0.03),
    WAIT = new Color(1, 1, 1),
    arc = new Arc(chalk);

  const pos = new Vector3(),
    vel = new Vector3(),
    hand = new Vector3(),
    tmp = new Vector3(),
    from = new Vector3(),
    eye = new Vector3();
  let live = false,
    held = false,
    power = 0,
    flying = false,
    letting = -1,
    tries = 0,
    scored = false,
    above = false,
    rest = 0,
    swish = 0,
    streak = 0,
    won = false,
    idle = 0,
    party = -1,
    waiting = 0,
    back = 1,
    joy = 0,
    own = false,
    taught = false,
    end: (() => void) | null = null,
    on = false;
  /** What tells how far away a ball is: the dark spot under it. */
  const under = shades([[0, 0.004, 0, 0.12, 0.12]]);
  const hit = (f: number, k: Touch) => {
      if (Math.abs(f) > 0.5) g.sound.hit(k, clamp(Math.abs(f) / 5, 0.1, 1));
    },
    went = () => {
      if (scored) return;
      scored = won = true;
      streak++;
      swish = joy = 1;
      g.sound.hit("net");
      net?.hit(1.5);
      vel.multiplyScalar(0.42);
      if (!told2) {
        told2 = true;
        g.hud.say(HOOP);
      }
    };
  const sim = (dt: number) => {
    const n = Math.ceil(dt / 0.004);
    for (let i = 0; i < n; i++) above = fly(pos, vel, dt / n, above, hit, went);
  };
  /** The wall gives it back: half a second through the air, and it is on his fingers again. */
  const again = (flight = true) => {
    waiting = 0;
    idle = 0;
    flying = false;
    letting = -1;
    power = 0;
    rest = 0;
    held = false;
    above = false;
    back = flight ? 0 : 1;
    from.copy(pos);
    g.rider.doing = "hoop_aim";
  };

  const beside = (r: number) => Math.hypot(g.rider.bike.x - m.x - 6, g.rider.bike.z - m.z) < r;
  let told = false,
    told2 = false,
    waited = 0,
    lifts = false,
    sure = false,
    /** Seconds since he said which window it is. */ said = 99;
  /** From the other pavement, with a long lens: the window in the middle of the picture and what is behind it. */
  const window_ = (fov: number) => {
    const tall = upright();
    return view([m.x + 10.4, m.y + 1.9, sill.z - 3.4], [sill.x, sill.y - (tall ? 0.5 : 0.28), sill.z], tall ? fov * 1.5 : fov);
  };
  /** While he says which window it is the eye goes there and comes back, unless he rides off. The rest of the house goes down half a stop: a lens does that to its corners. */
  let looks = false;
  const LENS = g.stage.look.vignette.value as number,
    peek = (yes: boolean) => {
      if (looks === yes) return;
      looks = yes;
      if (yes) g.rig.play(window_(17), 1.7);
      else if (!g.scene) g.rig.play(null, 1.5);
    };
  const act = async () => {
    const r = g.rider,
      c = g.clock,
      luca = r.cast.luca,
      lulu = r.cast.lulu;
    r.dismount(g.journey.world);
    peek(false);
    g.rig.play(window_(16.5), 2.1);
    if (!told) {
      told = true;
      g.hud.say("This is where I work.");
      await c.wait(2.3);
    }
    g.hud.say("We build AI agents for companies. When I joined, Martes AI wasn't even a company yet.");
    /* closer and closer while he tells it, as one looks at a window one knows */ void c.wait(2.1).then(() => {
      if (!on) g.rig.play(window_(12.5), 5);
    });
    await Promise.all([c.wait(5.4), c.of(ready)]);
    /* he finishes his sentence, then one goes in: read over a ball in the air, nobody reads it */ if (!room) {
      g.rider.mount();
      return;
    }
    const R = room as Room,
      world = (x: number, y: number, z: number): [number, number, number] =>
        R.root.localToWorld(new Vector3(x, y, z)).toArray() as [number, number, number],
      stand = R.nodes.stand_luca.position,
      tall = upright(),
      /* upright there is no room for her desk: she sits on the floor, under the basket */ seat = tall
        ? new Vector3(-0.28, 0, 3.75)
        : R.nodes.sit_lulu.position;
    await g.fade(true, 0.38);
    on = true;
    R.root.visible = true;
    const a = world(stand.x, 0, stand.z),
      l = world(seat.x, seat.y, seat.z);
    Object.assign(r, { doing: "hoop_aim", x: a[0], y: a[1], z: a[2], yaw: inward, pace: 0 });
    Object.assign(r.cat, { x: l[0], y: l[1], z: l[2], yaw: inward - 0.5, pace: 0, sit: 1, out: true });
    r.leap = null;
    if (!soften.size) {
      soften.add(luca);
      soften.add(lulu);
    }
    const s1 = R.soft(luca),
      s2 = R.soft(lulu);
    luca.position.set(...a);
    lulu.position.set(...l);
    R.moment("enter");
    bathe(luca, s1);
    bathe(lulu, s2);
    // over his shoulder: his neck, both hands on the ball, the hoop, her on the desk. From further back one saw a back and two sleeves
    g.rig.play(
      tall ? view(world(-0.15, 2.05, 0.9), world(0.5, 1.12, 6.2), 48) : view(world(-0.45, 1.9, 1.25), world(-0.1, 1.53, 6.2), 52),
      0.01,
    );
    indoors(g, place, R.root);
    grey(true);
    g.air.let({ at: R.root.matrixWorld, power: SUNSET, colour: [1, 0.55, 0.25] });
    power = 0;
    tries = 0;
    streak = 0;
    won = taught = false;
    party = -1;
    scored = false;
    joy = 0;
    again(false);
    await c.wait(0.3);
    g.stage.meter.reset();
    await g.fade(false, 0.45);
    live = true;
    await g.enough((d) => {
      end = d;
      return () => {
        end = null;
      };
    });
    live = false;
    g.hud.hint(null);
    arc.mesh.visible = false;
    if (!told2) {
      told2 = true;
      g.hud.say(HOOP);
    }
    await c.tween(1.6, (k) => {
      R.moment("during", "end", k);
      shine(R);
    });
    await c.wait(1.1);
    await g.fade(true, 0.38);
    // outside nothing has moved: the same few rooms are lit as when he went in (the level says which), and his is the warmest
    on = false;
    indoors(g, place, null);
    grey(false);
    restless.value = 0;
    g.air.let(null);
    R.root.visible = false;
    bathe(luca, null);
    bathe(lulu, null);
    r.doing = null;
    r.mount();
    g.rig.play(view([m.x + 14.6, m.y + 1.5, m.z - 15], [mid[0], b.y + 7.4, mid[1] - 1], 50), 0.01);
    await g.fade(false, 0.45);
    await c.wait(3.3);
    g.rig.snap(r.subject());
  };
  return {
    spots: [
      {
        id: "office",
        x: m.x + 5.2,
        z: m.z,
        r: 7.5,
        s: place.route.project(m.x + 8, m.z).s,
        label: "Visit Martes AI, where I work",
        act,
        on: () => ({ x: door[0], y: door[1] + 2.2, z: door[2] }),
        aside: true,
        /* while he says which window it is the eye goes up to it, then comes back to him */ get high() {
          return lifts ? 0.47 : 0.2;
        },
      },
    ],
    /** She does not lose sight of the ball. In the street she looks where he looks: up, at the window with the light on. */
    compass: () => (on ? (room ? tmp.copy(pos).applyMatrix4(room.root.matrixWorld) : null) : beside(26) ? tmp.copy(sill) : null),
    dispose() {
      gone = true;
      grey(false);
      restless.value = 0;
      g.stage.look.vignette.value = LENS;
      glimpse?.dispose();
      indoors(g, place, null);
      g.air.let(null);
      end = null;
      bathe(g.rider.cast.luca, null);
      bathe(g.rider.cast.lulu, null);
      room?.dispose();
      shown.forEach((q) => q.dispose());
      chalk.dispose();
      arc.mesh.geometry.dispose();
      if (sign) {
        sign.geometry.dispose();
        (sign.material as { dispose(): void }).dispose();
        (sign.userData.map as CanvasTexture).dispose();
      }
    },
    update(dt) {
      said += dt;
      const still = !told && !g.scene && g.rider.mode === "ride" && Math.abs(g.rider.bike.speed) < 0.4 && beside(9);
      // first the eye goes up, then he speaks: "that window" means nothing if the window is not in the picture
      if (still) {
        waited += dt;
        const e = tmp.copy(sill).project(g.stage.camera);
        if (waited > 1.2 && e.z < 1 && Math.abs(e.x) < 0.8 && Math.abs(e.y) < 0.72) {
          told = true;
          said = 0;
          g.hud.say("That window with the light on is where I work.");
          peek(true);
        }
      } else if (!told) waited = 0;
      lifts = still ? waited > 0.35 : lifts && said < 4.4;
      if (looks && (said > 4.6 || Math.abs(g.rider.bike.speed) > 0.5)) peek(false);
      const V = g.stage.look.vignette;
      V.value = damp(V.value as number, !on && (looks || g.scene === "office") ? 0.92 : LENS, 2.4, dt);
      const R = room;
      if (glimpse) {
        const e = g.stage.camera.position,
          near = !on && Math.hypot(e.x - sill.x, e.z - sill.z) < 75;
        glimpse.update(dt, near);
      }
      if (!R || !on) return;
      net?.update(dt);
      if (live) tell(!flying && letting < 0 && back >= 1);
      /* nobody at the ball: he takes the shot himself, and he has had practice */ if (!own) {
        own = live && !flying && !held && letting < 0 && !won && waiting > 2 && g.input.quiet > 5.5;
        taught ||= own;
      } else if (!live || g.input.quiet < 0.5 || power >= RIGHT - 0.006) own = false;
      const ball = R.nodes.ball,
        press = live && (own || g.input.pointer.down || g.input.held("KeyE", "Space", "Enter")),
        cast = g.rider.cast;
      g.rider.cast.palms?.(hand);
      R.root.worldToLocal(hand);
      if (!cast.palms) hand.set(0.05, 1.73, 2.6);
      if (!flying) {
        // hold: he bends his knees and the dots reach further; let go: he throws
        if (letting < 0) {
          if (press && party < 0 && back >= 1) {
            held = true;
            power = Math.min(1, power + dt * 0.62);
            cast.act?.("hoop_throw", { from: WIND * smooth(0, 0.75, power), speed: 0.0001 });
            g.rider.doing = "hoop_throw";
          } else if (held && power > 0.1) {
            letting = WIND * smooth(0, 0.75, power);
            cast.act?.("hoop_throw", { from: letting });
          } else if (held) {
            held = false;
            power = 0;
            g.rider.doing = "hoop_aim";
          }
        } else if ((letting += dt) >= RELEASE) {
          flying = true;
          tries++;
          rest = 0;
          scored = false;
          launch(hand, power, tries - 1, vel);
          g.sound.hit("throw");
        }
        waiting += dt;
        pos.copy(hand);
        if (back < 1) {
          back = Math.min(1, back + dt / 0.5);
          pos.lerpVectors(from, hand, back);
          pos.y += 1.5 * back * (1 - back);
          ball?.rotateX(-dt * 9);
          if (back >= 1) g.sound.hit("catch", 0.4);
        }
        if (
          won &&
          live &&
          !held &&
          letting < 0 &&
          party < 0 &&
          (idle += dt) > /* whoever has just been shown how it is done may want the ball */ (taught && g.input.quiet < 25 ? 5 : 2.4)
        ) {
          end?.();
          idle = -99;
        }
        launch(hand, power, tries, tmp);
        arc.draw(hand, tmp, R.root.worldToLocal(eye.copy(g.rig.camera.position)), held && letting < 0 ? smooth(0, 0.16, power) : 0);
        // right now: the whole line lights up, and a phone says so to the thumb
        const go = held && letting < 0 && Math.abs(power - RIGHT) < slack(tries);
        if (go !== sure) {
          sure = go;
          (chalk as any).color.copy(go ? GO : WAIT);
          (chalk.userData.look as Look).shine = go ? 2.6 : 1.7;
          if (go) {
            g.buzz(10);
            g.sound.hit("click", 0.25);
          }
        }
      } else {
        arc.mesh.visible = false;
        sim(dt);
        rest += dt;
        ball?.rotateX(dt * 7);
        swish = damp(swish, 0, 2, dt);
        if (scored && rest > 1.2) {
          if (streak >= 3) {
            party = 0;
            streak = 0;
          }
          tries = 2;
          if (live) again();
        } else if (rest > 1.75 && !scored) {
          streak = 0;
          if (tries >= 6) {
            end?.();
            rest = -99;
          } else if (live) again();
        }
      }
      if (ball) ball.position.copy(pos);
      under.position.set(pos.x, 0, pos.z);
      under.scale.setScalar(0.62 + pos.y * 0.9);
      under.visible = pos.y < 0.4;
      (under.material.userData.look as Look).opacity = smooth(0.4, 0.09, pos.y);
      // three in a row: the whole floor finds out. The ceiling beats like an arena, and Lulù gets up
      if (party >= 0) {
        const was = party;
        party += dt;
        const beat = (party % 0.5) / 0.5,
          k = party < 3 ? smooth(0, 0.26, beat) * Math.exp(-Math.max(0, beat - 0.26) * 3.4) : 0;
        if (Math.floor(was / 0.5) !== Math.floor(party / 0.5) && party < 3) {
          g.sound.hit("switch");
          net?.hit(0.5);
        }
        R.moment("enter");
        R.lamps.bulb.multiplyScalar(1 + 2.4 * k);
        shine(R);
        g.rider.cat.sit = party < 3 ? 0 : 1;
        if (party >= 3.1) {
          party = -1;
          idle = 0;
        }
      }
      // one basket: the lamps blink once, and she looks at who made it
      else if (joy > 0 && live) {
        if (joy === 1) g.rider.glimpse(2.2, g.rider.cast.luca.position.clone().setY(g.rider.cast.luca.position.y + 1.6));
        joy = Math.max(0, joy - dt / 0.7);
        R.moment("enter");
        R.lamps.bulb.multiplyScalar(1 + 1.5 * joy * joy);
        shine(R);
      }
      R.relight();
      R.root.localToWorld(tmp.copy(pos));
      (aloft.value as Vector4).set(tmp.x, tmp.y, tmp.z, BALL);
      restless.value = flying ? 1 : Math.max(0, restless.value - dt / 0.6);
    },
  };
};
