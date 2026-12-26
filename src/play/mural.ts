// San Lorenzo. A hundred metres of wall that paint themselves while you ride along: first the rollers, then the shapes, the
// lines, the letters, and last the drips. The pictures come from tools/mural. They lie on the real wall like paint does:
// where there is none, or where it came off, the plaster is still there.
import { Mesh, PlaneGeometry, RepeatWrapping, SRGBColorSpace, Vector2, Vector4, type Texture } from "three/webgpu";
import * as TSL from "three/tsl";
import { FLAT, WHITE, knob, slot } from "../core/family.ts";
import { clamp, damp } from "../core/math.ts";
import type { Game, Play, PlayMaker } from "../game.ts";
import type { Place } from "../world/place.ts";
import { StreetMaterial } from "../world/materials.ts";
import { shade } from "../world/street/light.ts";
import { bump } from "../world/street/surface.ts";
import { giantWall } from "./giant.ts";

const {
  Fn,
  float,
  fwidth,
  mix,
  positionWorld,
  property,
  smoothstep,
  texture,
  uniform,
  uv,
  vec2,
  vec3,
  vec4,
  clamp: within,
  dot,
} = TSL as any;
type N = any;
/** Metres between the first roller and the last drip, how far ahead of the rider the first roller is, height of the paint above the ground. */
const SPAN = 15,
  LEAD = 32,
  FOOT = 0.64,
  TALL = 4.52;

/** One wall of paint, for the graph below. Every wall in the street is the same shader. */
export interface Paint {
  art: Texture;
  under: Texture;
  order: Texture;
  /** Direction of growing u, on the ground. */ way?: Vector2;
  /** Foot and height of the paint, seconds of head start in metres (a wall that was there before the ride), number of the wall among the names given to `wallLight`. */ wall?: Vector4;
}
const LONG = new Vector2(0, -1),
  HERE = new Vector4(FOOT, TALL, 0, 0);

interface Cans {
  art: Texture[];
  under: Texture[];
  order: Texture[];
  relief: Texture;
}
let cans: Promise<Cans | null> | null = null;
/** The pictures, fetched once: whoever comes back finds them ready. */
const open = (g: Game) =>
  (cans ??= (async () => {
    if (!(await g.assets.has("mural/art_1.ktx2"))) return null;
    const get = (f: string, colour = false) =>
        g.assets.ktx2.loadAsync(`${g.assets.base}mural/${f}.ktx2`).then((t) => {
          if (colour) t.colorSpace = SRGBColorSpace;
          t.anisotropy = g.stage.tier.aniso;
          t.userData.shared = true;
          return t as Texture;
        }),
      three = (n: string, colour = false) => Promise.all([1, 2, 3].map((i) => get(`${n}_${i}`, colour)));
    const [art, under, order, relief] = await Promise.all([three("art", true), three("under", true), three("order"), get("relief")]);
    relief.wrapS = relief.wrapT = RepeatWrapping;
    return { art, under, order, relief };
  })());

/** Where the brushes are and how far the paint has dried, both in metres along the street. */
interface Wet {
  brush: { value: number };
  dry: { value: number };
}
const walls = new WeakMap<Place, Wet>();

/** Puts the painting on its wall, before the place is shown, so that its shader is ready with the others. */
export async function hang(g: Game, place: Place) {
  const z = place.plan.zones.mural as { from: number; to: number } | undefined,
    strip = place.level?.info.walls?.mural?.[0];
  if (!z || !strip) return;
  const paint = await open(g);
  if (!paint) return;
  const brush = uniform(z.from - SPAN),
    dry = uniform(z.from - SPAN),
    art = slot((l) => l.art, WHITE),
    under = slot((l) => l.under, WHITE),
    order = slot((l) => l.order, FLAT),
    rough = property("float", "PaintRough") as N,
    normal = property("vec3", "PaintNormal") as N,
    { macro } = g.kit,
    way = knob(LONG, (l: Paint) => l.way),
    wall_ = knob(HERE, (l: Paint) => l.wall);
  const colour = Fn(() => {
    const at = vec2(uv().x, uv().y.oneMinus()),
      p = vec2(dot((positionWorld as N).xz, way), (positionWorld as N).y).toVar(),
      z_ = p.x.add(wall_.z).negate(),
      when = texture(order, at).rgb.toVar(),
      a = macro(p.mul(0.37)).toVar(),
      b = macro(p.mul(2.1)).toVar(),
      wall = g.kit.surface("plaster_old", p),
      skin = texture(paint.relief, p.mul(2)).ra.mul(2).sub(1).toVar();
    // a loaded brush does not arrive everywhere at once
    const now = (brush as N).sub(z_).div(SPAN).add(b.b.sub(0.5).mul(0.035)).toVar(),
      set = (dry as N).sub(z_).div(SPAN),
      ground = smoothstep(0, 0.018, now.sub(when.r)),
      // letters and figures come out of a can: a breath of dots runs a hand ahead of them, thicker and thicker
      last = smoothstep(
        0,
        0.014,
        now
          .sub(when.g)
          .add(macro(p.mul(17)).r.sub(0.5).mul(0.075))
          .add(b.r.sub(0.5).mul(0.03)),
      ).toVar(),
      /** How whole the coat is here. A letter that nobody has painted yet has no outline either. */ whole = (x: N) =>
        mix(smoothstep(0.02, 0.5, x), x, last),
      coat_ = whole(when.b).toVar();
    // the high grains of the plaster wear first, and more where there is only one coat: figures and letters have two or three
    const thin = mix(0.17, 0.46, smoothstep(0.02, 0.1, when.g.sub(when.r)).oneMinus()),
      crisp = coat_.mul(coat_.oneMinus()).mul(4).toVar(),
      chips = macro(p.mul(vec2(7.3, 6.1))).toVar(),
      // it lets go in flakes: how much of it there is falls slowly towards the edge, the noise says where it broke, and the break is as wide as a pixel or two at any distance
      flake = coat_
        .add(b.b.sub(0.5).mul(0.26))
        .add(chips.b.sub(0.5).mul(0.55).add(chips.g.sub(0.5).mul(0.3)).add(wall.h.sub(0.5).mul(0.35)).mul(crisp))
        .sub(smoothstep(0.84, 1.06, wall.h.mul(0.66).add(a.b.mul(0.46))).mul(thin))
        .sub(0.5)
        .toVar(),
      soft = within(fwidth(flake).mul(0.85), 0.035, 0.5).toVar(),
      cover = smoothstep(soft.negate(), soft, flake).toVar(),
      // three coats are a millimetre thick: under an edge that hangs there is a thread of shade, the one that looks up catches the sun
      over = whole(texture(order, at.sub(vec2(0, 0.0032))).b)
        .sub(coat_)
        .toVar(),
      close = smoothstep(0.0035, 0.012, fwidth(p.y)).oneMinus().toVar(),
      hangs = smoothstep(0.06, 0.4, over).mul(cover.oneMinus()).mul(close).mul(0.42).toVar(),
      col = mix(texture(under, at).rgb, texture(art, at).rgb, last).toVar();
    // two years of sun and rain: chalky in places, streaks under the coping, dust at the foot
    const run = macro(p.mul(vec2(0.52, 0.05))).g,
      high = p.y.sub(wall_.x).div(wall_.y),
      streak = smoothstep(0.45, 0.8, run.add(high.mul(0.3)).add(a.r.mul(0.1))).mul(smoothstep(0.45, 1, high)),
      foot = smoothstep(0.35, 0.9, a.r.mul(0.5).add(float(1).sub(high.mul(5)).max(0).mul(0.6)));
    col.mulAssign(smoothstep(0.08, 0.45, over.negate()).mul(close).mul(0.22).add(1));
    const old = within(set.sub(when.g).mul(1.4), 0, 1).toVar(),
      tone = a.r.sub(0.5).mul(0.2).add(1).mul(wall.h.sub(0.5).mul(0.28).add(1));
    col.mulAssign(tone);
    col.assign(mix(col, mix(col, vec3(0.42, 0.39, 0.34), 0.13), smoothstep(0.35, 0.75, a.g).mul(old)));
    col.mulAssign(mix(vec3(1), vec3(0.62, 0.6, 0.56), streak.mul(0.45)));
    col.assign(mix(col, vec3(0.3, 0.27, 0.22), foot.mul(0.32)));
    // fresh paint is dark and shines, for a couple of seconds
    const fresh = old.oneMinus().pow(1.4).toVar();
    col.mulAssign(mix(float(1), float(0.62), fresh));
    rough.assign(mix(wall.h.mul(-0.12).add(0.86), float(0.2), fresh));
    normal.assign(bump(skin.mul(fresh.mul(0.3).add(0.12)).add(wall.n.mul(mix(0.34, 0.3, fresh))), p));
    const there = ground.max(last).toVar(),
      all = cover.add(hangs).mul(there);
    return vec4(within(mix(vec3(0.035, 0.03, 0.026), col, cover.div(cover.add(hangs).max(0.001))), 0.02, 0.85), all);
  })();
  const light = place.level!.wallLight(["mural", "giant"], positionWorld, wall_.w).mul(shade),
    nodes = { colorNode: colour, roughnessNode: rough, normalNode: normal, lightMapNode: light, openNode: float(0.45) },
    one = (z.to - z.from) / 3;
  const coat = (look: Paint) => {
    const m = new StreetMaterial();
    Object.assign(m, nodes, {
      metalness: 0,
      transparent: true,
      depthWrite: false,
      polygonOffset: true,
      polygonOffsetFactor: -2,
      polygonOffsetUnits: -4,
    });
    m.name = "mural";
    m.userData.look = { light: place.level!.light, ...look };
    return m;
  };
  for (let i = 0; i < 3; i++) {
    const o = new Mesh(new PlaneGeometry(one, TALL), coat({ art: paint.art[i], under: paint.under[i], order: paint.order[i] }));
    o.name = `mural_${i + 1}`;
    o.position.set(strip.o[0] + 0.008, FOOT + TALL / 2, z.from + one * (i + 0.5));
    o.rotation.y = Math.PI / 2;
    o.receiveShadow = true;
    place.root.add(o);
  }
  walls.set(place, { brush, dry } as Wet);
  await giantWall(g, place, coat);
}

export const mural: PlayMaker = (g: Game, place: Place): Play => {
  const z = place.plan.zones.mural as { x: number; from: number; to: number },
    w = walls.get(place);
  let far = z.from - SPAN,
    said = false,
    first = false,
    credit = false,
    hiss = 0;
  // a tall screen sees the wall only from further away: there the painters work further ahead
  const lead = () => LEAD + 16 * clamp((1.25 - g.rig.camera.aspect) / 0.7, 0, 1);
  return {
    spots: [],
    update(dt) {
      const r = g.rider,
        riding = r.mode === "ride",
        x = riding ? r.bike.x : r.x,
        at = riding ? r.bike.z : r.z;
      if (x > z.x - 1 && x < 6 && at > z.from - lead() - 4 && at < z.to + 12) {
        const want = clamp(at + lead(), far, z.to + SPAN + 2);
        if (want > far) {
          far = want;
          hiss -= dt;
          if (hiss < 0 && r.bike.speed > 1 && far < z.to + SPAN) {
            g.sound.hit("spray");
            hiss = 0.34;
          }
        }
        if (!said && at > z.from - 4) {
          said = true;
          if (at < z.from + 40) g.hud.say("My first two years at Sapienza University.", 3.2);
        }
        // «NEVER MET BEFORE. THIRD PLACE.» tells the whole story, except of what
        if (!first && at > z.from + 37) {
          first = true;
          if (at < z.from + 60) g.hud.say("My first hackathon.", 2.5, true);
        }
        // the big letters of 2024 are the one thing here somebody may want to look up
        if (!credit && at > z.from + 66) {
          credit = true;
          if (at < z.from + 84) g.hud.say("Google Summer of Code 2024, with OpenVINO. I wrote a PyTorch adapter.", 0, true);
        }
      }
      if (w) {
        w.brush.value = damp(w.brush.value, far, 5, dt);
        w.dry.value = damp(w.dry.value, w.brush.value, 0.9, dt);
      }
    },
  };
};
