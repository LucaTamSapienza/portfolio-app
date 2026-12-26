// Everything that lies: asphalt, pavements, cobbles, earth, slabs, still water. One shader, and the rain falls on all of it.
import { Vector2, Vector3 } from "three/webgpu";
import * as TSL from "three/tsl";
import { DoubleSide } from "three/webgpu";
import { BLACK, GREY, knob, slot } from "../../core/family.ts";
import { alone } from "../../core/grain.ts";
import { behind, trail } from "../beam.ts";
import { rings, type Mirror } from "../mirror.ts";
import { streaks } from "../streaks.ts";
import { StreetMaterial, flooded, haloMap, open, settle, soft } from "./light.ts";
import { bump, dice, lay, pixels, type Macro } from "./surface.ts";
import { tileOf } from "./wall.ts";

const {
  Break,
  Fn,
  If,
  Loop,
  attribute,
  cameraPosition,
  clamp,
  dFdx,
  dFdy,
  dot,
  float,
  floor,
  fract,
  fwidth,
  hash,
  log2,
  luminance,
  max,
  min,
  mix,
  mod,
  normalViewGeometry,
  normalWorldGeometry,
  normalize,
  positionView,
  positionWorld,
  property,
  round,
  select,
  smoothstep,
  step,
  texture,
  uniform,
  uv,
  varying,
  vec2,
  vec3,
  vec4,
  length,
  sin,
} = TSL as any;
type N = any;
/** Which part of the shader a floor uses. */
/** What stands in the basin of Minerva, and makes rings: x, z, how wide it is, how tall the rings are. Her neck, the shaft of the spear, the marble that broke off, the books that fell in (minerva.ts). */
const STANDING = [
  [0, 100.4, 1.45, 0.05],
  [-5.35, 99.95, 0.17, 0.085],
  [3.35, 95.3, 0.24, 0.04],
  [0.55, 94.9, 0.24, 0.04],
  [-4.3, 94.7, 0.24, 0.04],
  [1.75, 97.1, 0.24, 0.04],
  [5.7, 97.4, 0.24, 0.04],
] as const;

export const ASPHALT = 0,
  SIDEWALK = 1,
  SOIL = 2,
  PAVING = 3,
  COBBLES = 4,
  BASIN = 5;

/** Cobbles come four courses at a time, eight hands to a sheet (tools/blender/street/stones.py). Each hand is dealt anew and slid sideways: the joint
 * between two hands runs straight, so nobody sees the cut and no eye finds the sheet. Metres in, place on the sheet out. */
const HANDS = 8;
const deal = (q: N, size: N): N => {
  const y = q.y.div(size).mul(HANDS).toVar(),
    row = floor(y).toVar(),
    dice = hash(row.add(4096)).mul(HANDS).toVar();
  return vec2(q.x.div(size).add(fract(dice.mul(5.7))), floor(dice).add(y.sub(row)).div(-HANDS));
};

/** The first drops on a dry stone: dark coins, a few here, a few there, no two alike. `much` is how many of them have fallen, 0 to 1. From far away they are what they add up to. */
const coins = (g: N, much: N, pixel: N): N => {
  let dry: N = float(1);
  const soft = pixel.mul(0.7).max(0.0016).toVar();
  for (const [size, big, seed] of [
    [0.083, 0.017, 0],
    [0.127, 0.025, 17.3],
    [0.059, 0.0105, 5.9],
  ]) {
    const q = g.div(size).add(seed).toVar(),
      i = floor(q).toVar(),
      a = dice(i, seed),
      b = dice(i, seed + 2.3),
      c = dice(i, seed + 5.1).toVar(),
      o = fract(q).sub(0.5).sub(vec2(a, b).sub(0.5).mul(0.52)).mul(size).toVar(),
      r = c.mul(0.6).add(0.5).mul(big).toVar();
    // what it hits is rough, so its rim is not a compass's
    const rag = o.x
      .mul(610)
      .sin()
      .mul(o.y.mul(530).add(a.mul(9)).cos())
      .mul(0.13)
      .add(1);
    dry = dry.mul(
      smoothstep(r.add(soft), r.sub(soft), o.length().mul(rag))
        .mul(clamp(r.div(soft), 0, 1).pow(2))
        .mul(step(fract(c.mul(13.7).add(a)), much))
        .oneMinus(),
    );
  }
  return dry.oneMinus();
};

export interface GroundKit {
  macro: Macro;
  wet: N;
  rain: N;
  skim: N;
  contact: N | null;
  mirror: Mirror | null;
}

export function groundGraph(kit: GroundKit): () => StreetMaterial {
  /** Where one stops telling the thread of light on a single stone: in a picture that does not remember the last one they would twinkle. */ const NEAR =
    alone() ? [6, 20] : [18, 50];
  /** The smoothest a wet stone gets, to the fourth. */ const MILD = alone() ? 0.02 : 0.004;
  const { macro, mirror } = kit,
    kind = knob(0, (l) => l.kind),
    base = tileOf("a"),
    other = tileOf("b"),
    wild = knob(0, (l) => l.wild),
    setts = knob(0, (l) => l.setts),
    /** The dead of night, when a bank has only the lamps: 1 at the Colosseum. */ lamplit = knob(0, (l) =>
      l.light?.night && l.light.sky < 0.1 ? 1 : 0,
    );
  const sheet = slot((l) => l.road?.map ?? haloMap(l), GREY),
    marks = slot((l) => l.road?.marks, BLACK),
    cells = knob(new Vector2(1, 1), (l) => (l.road ? CELLS.set(l.road.cols, l.road.rows) : undefined)),
    paved = knob(0, (l) => (l.road ? 1 : 0)),
    gain = knob(new Vector3(1, 1, 1), (l) => l.gain);
  const mask = varying(attribute("_mask", "vec4")) as N,
    tint = attribute("color", "vec4") as N,
    paint = varying(tint.rgb.pow(2.2)) as N,
    p = varying(uv()) as N,
    w = positionWorld as N,
    time = uniform(0).onFrameUpdate((f: any) => f.time) as N;
  const rough = property("float", "GroundRough") as N,
    normal = property("vec3", "GroundNormal") as N,
    glow = property("vec3", "GroundGlow") as N,
    pond = property("float", "GroundPond") as N,
    lean = property("vec2", "GroundLean") as N,
    /** How much sky is left under who stands here: what the floor mirrors goes dark there as well. */ spare = property(
      "float",
      "GroundSpare",
    ) as N;

  const colour = Fn(() => {
    const col = vec3(0.1).toVar(),
      low = float(0).toVar(),
      still = float(1).toVar(),
      gloss = float(0.3).toVar(),
      dull = float(0).toVar(),
      shy = float(0).toVar(),
      /** Still water seen from afar: a thousand small waves in one pixel, and an edge in it is never an edge. */ melt = float(0).toVar(),
      facet = vec2(0).toVar(),
      /** How much of a mirror a damp floor becomes at the lowest angle: a street that is not under water is never white from end to end. */ grain =
        float(0.97).toVar(),
      flat = smoothstep(0.9, 0.98, normalWorldGeometry.y).toVar(),
      g = w.xz;
    rough.assign(1);
    normal.assign(normalViewGeometry);
    glow.assign(vec3(0));
    spare.assign(kit.contact ?? 1);
    pond.assign(0);
    lean.assign(vec2(0));
    // where the ground sinks, whatever it is made of: water runs from the asphalt to the stones without asking whose they are. The last two are the tongues it puts out at its rim
    // Ground sinks slowly, over a metre or more: read as fine as it is drawn, the noise would give a puddle the outline of a cloud
    const span = min(dFdx(g).length(), dFdy(g).length()).toVar(),
      dip = (k: number, n: number, at: N = g) => {
        const res = 512 / 2 ** n,
          q = at
            .mul(k * res)
            .add(0.5)
            .toVar(),
          f = fract(q).toVar();
        return macro(
          floor(q)
            .add(
              f
                .mul(f)
                .mul(f)
                .mul(f.mul(f.mul(6).sub(15)).add(10)),
            )
            .sub(0.5)
            .div(res),
        ).level(log2(span.mul(k * 512).max(1e-4)).max(n));
      };
    const sunk = dip(0.033, 3)
        .r.mul(0.52)
        .add(dip(0.083, 3).r.mul(0.32))
        .add(dip(0.47, 4).r.sub(0.5).mul(0.1))
        .add(macro(g.mul(1.7)).b.sub(0.5).mul(0.03))
        .toVar(),
      pour = smoothstep(0.74, 0.97, kit.wet).toVar(),
      /** A pavement shines long before the street is under water. */ soon = smoothstep(0.3, 0.75, kit.wet).toVar(),
      drink = float(0.42).toVar(),
      /** The side of a stone that turns to the eye: under a white sky it is the brightest thing in a wet street. */ crown =
        float(0).toVar();
    If(kind.lessThan(ASPHALT + 0.5), () => {
      const d = lay(base, g, macro),
        /** From here to twelve metres one sees the single stones. */ near = smoothstep(14, 5, positionView.length()).toVar(),
        dry = kit.wet.mul(3).clamp(0, 1).oneMinus().toVar(),
        far = macro(g.mul(0.021)),
        slow = macro(vec2(p.x.mul(0.31), p.y.mul(0.045))).toVar(),
        tone = float(0.5).toVar(),
        k = float(0).toVar(),
        white = float(0).toVar(),
        away = float(0).toVar(),
        half = float(99).toVar(),
        later = float(0).toVar();
      If(paved.greaterThan(0.5), () => {
        const row = round(mask.x.mul(255)),
          strip = round(mask.y.mul(255)),
          width = mask.z.mul(20).max(1),
          known = step(0.01, mask.z),
          c = mod(row, cells.x),
          r = floor(row.div(cells.x)),
          H = cells.y.mul(224);
        const q = vec2(
            c.add(clamp(p.y.div(24).sub(strip), 0.0006, 0.9994)).div(cells.x),
            r
              .mul(224)
              .add(4)
              .add(clamp(p.x.div(width).add(0.5), 0.004, 0.996).mul(216))
              .div(H),
          ),
          s = texture(marks, q).toVar(),
          z = texture(sheet, q).toVar();
        away.assign(p.x.abs());
        half.assign(mix(99, width.mul(0.5), known));
        // the maps tell distances, in metres (tools/blender/street/gen/ground.py): here they become lines as thin as the pixel, and asphalt never breaks along a ruler
        const bite = macro(g.mul(2.7))
            .g.sub(0.5)
            .mul(0.045)
            .add(macro(g.mul(9.1)).b.sub(0.5).mul(0.03))
            .toVar(),
          line = s.g.mul(2).sub(1).mul(0.08).add(bite.mul(0.12)).toVar(),
          l = fwidth(line).mul(0.7).max(0.0015).toVar(),
          thin = macro(g.mul(1.3)).r.sub(0.36).max(0).mul(0.016).add(0.0016).toVar();
        k.assign(
          smoothstep(thin.add(l), thin, line.abs())
            .mul(smoothstep(0.58, 0.72, s.r))
            .mul(clamp(thin.mul(2.4).div(l), 0, 1))
            .mul(known),
        );
        const edge = z.g.sub(0.5).mul(0.44).add(bite).toVar(),
          e = fwidth(edge).mul(0.7).max(0.002).toVar();
        later.assign(smoothstep(e.negate(), e, edge).mul(known));
        // along the cut there is a groove, and on the old side the pale dust that nobody sweeps
        tone.assign(
          mix(
            0.5,
            mix(z.r, z.b, later).add(
              smoothstep(-0.09, -0.004, edge)
                .mul(smoothstep(0.012, -0.002, edge))
                .mul(0.075),
            ),
            known,
          ),
        );
        k.assign(
          max(
            k,
            smoothstep(e.add(0.007), 0.002, edge.abs())
              .mul(clamp(float(0.011).div(e), 0, 1))
              .mul(slow.b.mul(0.7).add(0.35))
              .mul(known),
          ),
        );
        const h = fwidth(s.a).mul(0.7).max(0.012).toVar();
        white.assign(smoothstep(float(0.5).sub(h), float(0.5).add(h), s.a.add(bite.mul(0.7))).mul(known));
      });
      // tyres wear two smooth bands a lane; dust and grit stay by the kerb, where nobody drives
      const at = away.div(half),
        track = smoothstep(0.3, 0.05, at.sub(0.29).abs().mul(half))
          .max(smoothstep(0.3, 0.05, at.sub(0.71).abs().mul(half)))
          .mul(slow.r.mul(0.8).add(0.4))
          .clamp(0, 1)
          .toVar(),
        grit = smoothstep(0.75, 0.05, half.sub(away).add(slow.g.sub(0.5).mul(0.5))).toVar();
      // paint goes first where the wheels pass, and from the top of the stones: it fades by the metre and it breaks by the grain, never by the hand's breadth in between
      const age = macro(g.mul(0.17))
          .level(3)
          .r.mul(0.6)
          .add(macro(g.mul(0.71)).level(5).g.mul(0.4)),
        chalk = white
          .mul(smoothstep(-0.16, 0.12, age.sub(0.43).sub(track.mul(0.1)).sub(d.h.sub(0.5).mul(0.75))))
          .mul(0.9)
          .toVar(),
        tyre = track.mul(chalk.oneMinus()).toVar(),
        t = tone.sub(0.5);
      // engines drip where they stand and where they go slowly: between the two bands, never on them. Blots of every size that run into each other. The sheet is read wide, and twice: read small it came back every half metre, and the oil was a row of dashes
      const drip = macro(vec2(p.x.mul(0.23).add(p.y.mul(0.013)), p.y.mul(0.071))).toVar(),
        blot = macro(g.mul(0.31))
          .r.mul(0.55)
          .add(macro(vec2(g.x.add(g.y), g.y.sub(g.x)).mul(0.093)).b.mul(0.45)),
        oil = smoothstep(0.5, 0.74, drip.b.mul(0.4).add(blot.mul(0.6)))
          .mul(exp_(at.sub(0.5).mul(half).add(drip.g.sub(0.5).mul(0.7)).div(0.34)))
          .mul(chalk.oneMinus())
          .mul(paved)
          .toVar();
      // from the saddle the single stones melt into one dark grey: half of what the scan of a bright day shows. Old asphalt is bleached, new patches stay blue-black, and their grain is coarse
      const bare = mix(vec3(0.112, 0.113, 0.114), d.col, 0.5)
        .mul(paint)
        .mul(t.mul(2.2).add(0.76).clamp(0.3, 1.15))
        .mul(mix(vec3(0.95, 0.98, 1.04), vec3(1.03, 1.0, 0.94), smoothstep(0.38, 0.62, tone)))
        .mul(far.r.sub(0.5).mul(0.45).add(1))
        .mul(tyre.mul(-0.19).add(1))
        .mul(mix(float(1), smoothstep(0.15, 0.85, d.h).mul(0.7).add(0.65), later.mul(0.8)));
      col.assign(
        mix(
          mix(bare, vec3(0.17, 0.155, 0.13).mul(d.h.mul(0.4).add(0.8)), grit.mul(0.4)),
          vec3(0.52, 0.51, 0.47).mul(d.h.mul(0.3).add(0.8)),
          chalk,
        )
          .mul(k.mul(-0.74).add(1))
          .mul(oil.mul(-0.34).add(1)),
      );
      // crushed stone, pale heads and black gaps: without it a low sun makes wax of a road. And it is grey: the pink is all in the light
      col.mulAssign(
        mix(
          vec3(1),
          vec3(0.97, 1.0, 1.03).mul(smoothstep(0.25, 0.8, d.h).mul(0.95).add(0.5)),
          near.mul(0.45).add(0.27).mul(dry).mul(chalk.mul(-0.7).add(1)),
        ),
      );
      rough.assign(
        clamp(
          d.rough
            .sub(t.mul(mix(0.3, 0.12, dry)))
            .add(k.mul(0.1))
            .sub(tyre.mul(mix(0.2, 0.06, dry)))
            .sub(later.mul(0.05))
            .sub(oil.mul(mix(0.2, 0.12, dry))),
          0.35,
          1,
        ),
      );
      normal.assign(
        bump(
          d.n.mul(k.oneMinus()),
          g,
          tyre
            .mul(-0.14)
            .add(later.mul(0.12))
            .add(0.26)
            .add(near.mul(dry).mul(tyre.mul(-0.22).add(0.42))),
        ),
      );
      low.assign(
        clamp(
          sunk
            .add(t.mul(-0.1))
            .add(d.h.sub(0.5).mul(-0.08))
            .add(grit.mul(0.07))
            .add(0.1)
            .sub(pour.mul(grit.mul(-0.08).add(0.215)))
            .add(
              /* the same pools the cobbles have: a hollow does not stop where the paving changes */ smoothstep(0.52, 0.62, sunk)
                .mul(pour)
                .mul(0.3),
            ),
          0,
          1,
        ),
      );
      // a rough floor hides most of itself from who skims it: without this a low sun turns all of it into orange sand. The bands still shine, towards the light
      shy.assign(
        tyre
          .mul(mix(-0.24, -0.14, dry))
          .add(mix(0.7, 0.78, dry))
          .mul(chalk.mul(-0.5).add(1)),
      );
      // skimmed by the eye even old asphalt is a mirror, a poor one: towards a low sun the road turns to pale metal, most of all where the tyres pass
      const graze = normalize(cameraPosition.sub(w))
        .y.clamp(0, 1)
        .oneMinus()
        .pow(9)
        .mul(kit.skim)
        .mul(chalk.mul(-0.6).add(1))
        .mul(
          /* not a sheet of light: one stone catches it, the next does not */ mix(
            float(0.72),
            smoothstep(0.42, 0.85, d.h).mul(1.5).add(0.12),
            near.mul(0.6).add(0.4),
          ),
        )
        .mul(slow.r.mul(0.7).add(0.45))
        .mul(0.62)
        .mul(k.oneMinus())
        .clamp(0, 1)
        .toVar();
      rough.assign(mix(rough, float(0.5).sub(tyre.mul(0.14)).add(tone.sub(0.5).mul(0.3)).add(k.mul(0.2)), graze));
      normal.assign(normalize(mix(normal, normalViewGeometry, graze.mul(0.35))));
      shy.mulAssign(graze.mul(0.9).oneMinus());
      // a crack is a hole and mirrors nothing: smooth as it was drawn, it lay like a chalk line in the shadow of a pole
      shy.assign(mix(shy, float(1), k));
      rough.assign(mix(rough, float(1), k));
      // damp, not flooded: the stones of the grain stand out of the film dry, and what is left between them breaks a lamp into crumbs
      dull.assign(smoothstep(0.25, 0.85, d.h).mul(0.4).add(0.42));
      gloss.assign(
        smoothstep(
          0.34,
          0.7,
          macro(g.mul(0.12))
            .r.mul(0.7)
            .add(macro(g.mul(0.61)).b.mul(0.3)),
        )
          .mul(0.22)
          .add(0.13)
          .mul(later.mul(-0.5).add(1)),
      );
      facet.assign(d.n.mul(0.06));
      grain.assign(0.52);
      // by night the light comes low, and every stone of the grain keeps its neighbour in the shade: soaked asphalt is pepper and salt, not cardboard
      col.mulAssign(mix(float(1), smoothstep(0.2, 0.8, d.h).mul(0.9).add(0.56), kit.wet.clamp(0, 1).mul(chalk.oneMinus())));
      // under every asphalt of Rome there is an older street. Along the kerb nobody covers it: a strip of basalt setts laid on the diagonal, and a torn edge
      If(setts.greaterThan(0.01), () => {
        const rim = half
            .sub(away)
            .sub(setts)
            .add(macro(g.mul(0.47)).r.sub(0.5).mul(0.2))
            .add(macro(g.mul(2.7)).g.sub(0.5).mul(0.1))
            .add(
              /* the last gang was generous: for a few steps here and there the asphalt goes up to the kerb */ smoothstep(
                0.66,
                0.78,
                macro(g.mul(0.071)).r,
              ).mul(0.85),
            )
            .toVar(),
          old = smoothstep(0.012, -0.012, rim).toVar(),
          q = vec2(p.x.add(p.y), p.y.sub(p.x)).mul(0.70711).toVar(),
          e = deal(q, other.size).toVar(),
          k = vec2(1, -1).div(other.size),
          ex = dFdx(q).mul(k).toVar(),
          ey = dFdy(q).mul(k).toVar();
        const c = texture(other.c, e).grad(ex, ey).toVar(),
          n = texture(other.n, e).grad(ex, ey).ra.mul(2).sub(1),
          stone = smoothstep(0.28, 0.6, c.a).toVar(),
          b = macro(g.mul(0.19)),
          /* tar and tyre dust: most of these stones are as dark as the road, and one in five is still polished */ clean = smoothstep(
            0.12,
            0.2,
            c.r,
          )
            .mul(b.r.mul(0.8).add(0.3))
            .clamp(0, 1)
            .toVar(),
          worn = c.rgb
            .mul(vec3(0.99, 1, 1.02))
            .mul(b.r.mul(0.3).add(0.34))
            .mul(clean.mul(0.7).add(0.72))
            .mul(smoothstep(0.02, -0.16, rim).mul(0.45).add(0.55)),
          dirt = vec3(0.075, 0.064, 0.05).mul(b.g.mul(0.5).add(0.6));
        col.assign(
          mix(col, mix(dirt, worn, stone.mul(grit.mul(-0.25).add(1))), old).mul(smoothstep(0.07, 0, rim.add(0.03).abs()).mul(-0.42).add(1)),
        );
        rough.assign(mix(rough, clamp(float(0.9).sub(stone.mul(0.3)), 0.35, 1), old));
        normal.assign(normalize(mix(normal, bump(n, q, 1.1), old)));
        shy.assign(mix(shy, float(0.97).sub(stone.mul(clean).mul(0.26)), old));
      });
    })
      .ElseIf(kind.lessThan(SIDEWALK + 0.5), () => {
        const d = lay(base, g, macro),
          a = macro(g.mul(0.05)),
          b = macro(g.mul(0.31)),
          edge = max(mask.x, mask.y).pow(5),
          k = b.a.mul(0.8);
        // who dug here laid it again in rectangles, square to the kerb: one stretch in two has its own. And fifty years of chewing gum, trodden black
        const c = vec2(p.x.abs().div(1.7), p.y.div(6.5)).toVar(),
          id = floor(c).add(p.x.sign().mul(11)).toVar(),
          o = fract(c).sub(0.5).mul(vec2(1.7, 6.5)).toVar(),
          da = dice(id).toVar(),
          db = dice(id, 3.1).toVar(),
          dc = dice(id, 7.7).toVar(),
          soft = span.mul(0.8).max(0.003).toVar();
        const rim = min(
            db
              .mul(0.42)
              .add(0.3)
              .sub(o.x.add(dc.sub(0.5).mul(0.3)).abs()),
            dc
              .mul(dc)
              .mul(2.2)
              .add(0.35)
              .sub(o.y.add(da.sub(0.5)).abs()),
          )
            .add(macro(g.mul(2.7)).g.sub(0.5).mul(0.04))
            .sub(step(0.52, dice(id, 5.3)).mul(9))
            .sub(setts.mul(9))
            .toVar(),
          again = smoothstep(soft.negate(), soft, rim).toVar(),
          groove = smoothstep(soft.add(0.007), 0.002, rim.abs())
            .mul(clamp(float(0.011).div(soft), 0, 1))
            .toVar();
        // trodden gum: many small ones and a few large, thick where people stand and wait, none of them round. The last ones are still pale
        const G = g.div(0.23).toVar(),
          I = floor(G).toVar(),
          size = dice(I, 4.9).toVar(),
          old = dice(I, 6.1).toVar(),
          r = size.mul(size).mul(0.017).add(0.006).toVar(),
          spot = fract(G)
            .sub(0.5)
            .add(vec2(dice(I), dice(I, 2.3)).sub(0.5).mul(0.8))
            .mul(0.23)
            .length()
            .mul(macro(g.mul(5.3)).r.sub(0.5).mul(1.1).add(1)),
          crowd = smoothstep(0.44, 0.7, macro(g.mul(0.13)).b)
            .mul(0.34)
            .add(0.035);
        const gum = smoothstep(r.add(soft), r.sub(0.002), spot)
          .mul(clamp(r.div(soft), 0, 1).pow(2))
          .mul(step(dice(I, 9.7), crowd))
          .mul(wild.oneMinus())
          .toVar();
        col.assign(
          d.col
            .mul(gain)
            .mul(a.r.sub(0.5).mul(0.7).add(1))
            .mul(vec3(1.04, 1, 0.93))
            .mul(b.b.mul(-0.14).add(1))
            .mul(k.mul(-0.6).add(1))
            .mul(mix(vec3(1), vec3(0.78, 0.74, 0.62), edge.mul(0.8)))
            .mul(mix(vec3(1), mix(vec3(0.6, 0.62, 0.65), vec3(1.16, 1.14, 1.1), step(0.62, da)), again))
            .mul(groove.mul(-0.5).add(1))
            .mul(gum.mul(old.lessThan(0.14).select(0.24, old.mul(-0.46).sub(0.12))).add(1)),
        );
        // `setts`: an older pavement, laid in slabs of grey stone, in courses along the kerb: no two of one colour, some of them sunk, black in the joints
        const S = vec2(0.62, 0.94),
          row = floor(p.x.div(S.x)).toVar(),
          Q = vec2(p.x, p.y.add(dice(vec2(row, 2.7)).mul(0.94))).toVar(),
          slab = vec2(row, floor(Q.y.div(S.y))).toVar(),
          sa = dice(slab).toVar(),
          sb = dice(slab, 3.1).toVar(),
          sc = dice(slab, 7.7).toVar(),
          fq = fract(Q.div(S)),
          gap = min(fq, fq.oneMinus())
            .mul(S)
            .add(macro(g.mul(3.1)).b.sub(0.5).mul(0.008))
            .toVar(),
          joint = smoothstep(soft.add(0.009), 0.003, min(gap.x, gap.y))
            .mul(clamp(float(0.014).div(soft), 0, 1))
            .mul(setts)
            .toVar();
        col.mulAssign(mix(vec3(1), mix(vec3(0.66, 0.68, 0.71), vec3(1.14, 1.12, 1.06), sa), setts).mul(joint.mul(-0.68).add(1)));
        // the mirror lies on the road, eleven centimetres lower: against the walls it would show a slip of light
        rough.assign(clamp(d.rough.add(0.1).sub(gum.mul(0.2)), 0.4, 1));
        normal.assign(bump(d.n.mul(gum.mul(-0.8).add(1)).add(vec2(sb, sc).sub(0.5).mul(0.05).mul(setts)), g, 0.9)); // when it pours water stands on it in sheets, a stride or two wide, and against the kerb that keeps it from the road
        const sheets = smoothstep(
          0.36,
          0.66,
          macro(g.mul(0.23))
            .level(3)
            .r.mul(0.62)
            .add(macro(g.mul(0.71)).level(3).g.mul(0.38)),
        )
          .max(smoothstep(0.86, 0.97, mask.x))
          .mul(soon)
          .toVar();
        low.assign(
          sunk
            .add(0.07)
            .add(sc.sub(0.42).mul(0.2).add(joint.mul(0.12)).mul(setts))
            .sub(pour.mul(0.14))
            .add(d.h.sub(0.5).mul(-0.06))
            .add(groove.mul(0.1))
            .add(sheets.mul(0.12)),
        );
        drink.assign(mix(0.31, 0.24, sheets));
        dull.assign(smoothstep(0.25, 0.85, d.h).mul(0.4).add(0.4).mul(sheets.mul(-0.7).add(1)));
        shy.assign(0.55);
        gloss.assign(
          mix(
            b.r.mul(0.3).add(0.04).mul(again.mul(-0.4).add(1)),
            /* a sheet of water wears thin here and there, a hand or two wide */ smoothstep(
              0.32,
              0.6,
              macro(g.mul(1.9))
                .r.mul(0.65)
                .add(macro(g.mul(4.7)).g.mul(0.35)),
            )
              .mul(0.62)
              .add(0.38),
            sheets,
          ),
        );
        facet.assign(d.n.mul(0.05).add(vec2(sb, sa).sub(0.5).mul(vec2(0.012, 0.05)).mul(setts)));
        gloss.mulAssign(joint.mul(-0.85).add(1));
        still.assign(smoothstep(0.95, 0.7, mask.y));
        grain.assign(0.52);
      })
      .ElseIf(kind.lessThan(SOIL + 0.5), () => {
        // gravel and trodden earth; where it is wild, dry grass over it, greener here and there
        // on a bank nobody walks and rain washes the dust away: what holds it together is grass, darker than any field
        const bank = smoothstep(0.985, 0.93, normalWorldGeometry.y).mul(wild).toVar(),
          /* the picture lies on the slope as it does on the level: thrown from above it came down every bank in stripes, like combed hair */ G =
            mix(g, p, wild).toVar(),
          clay = mask.x.mul(bank).toVar();
        const a = macro(G.mul(0.037)),
          b = macro(G.mul(0.21)),
          d = lay(base, G, macro),
          e = lay(other, G.mul(mix(float(1.7), float(1), wild)), macro),
          k = smoothstep(0.35, 0.65, a.r.add(b.r.sub(0.5).mul(0.5)).add(e.h.sub(d.h).mul(0.3)).sub(mask.x.mul(0.9)))
            .max(bank)
            .toVar(); // the mask is where feet have passed, the tint is whose field it is. Only grass goes to straw: bare earth would turn to brick
        const dry = smoothstep(0.38, 0.62, macro(G.mul(0.013)).g.mul(0.75).add(b.g.mul(0.25))).mul(wild);
        col.assign(
          mix(d.col.mul(mix(float(0.9), float(0.6), wild)), e.col.mul(mix(vec3(0.85), vec3(0.58, 0.56, 0.37), wild)), k)
            .mul(b.b.mul(0.25).add(0.8))
            .mul(mix(vec3(1), vec3(1.42, 1.06, 0.72), dry.mul(k)))
            .mul(macro(G.mul(0.09)).b.mul(0.5).add(0.72))
            .mul(bank.mul(-0.42).add(1)),
        );
        // and where no blade holds on there is earth, paler than the grass round it, with the small stones that rain has uncovered
        const heap = macro(G.mul(0.9));
        col.assign(
          mix(
            col,
            vec3(1.3, 1.02, 0.74)
              .mul(
                col
                  .dot(vec3(0.2126, 0.7152, 0.0722))
                  .mul(0.35)
                  .add(0.042),
              )
              .mul(heap.r.sub(0.5).mul(0.9).add(1)),
            smoothstep(0.15, 0.7, clay.add(heap.g.sub(0.5).mul(0.7).mul(clay.mul(4).min(1)))),
          ).mul(paint),
        );
        // a bank is not a blanket: grass that has dried in tongues as long as a car, darker hollows, and clods at the size of a hand
        const tongue = macro(G.mul(0.071).add(0.37)).toVar(),
          clod = macro(G.mul(0.57)).toVar();
        col.mulAssign(
          mix(
            vec3(1),
            mix(vec3(0.62, 0.66, 0.6), vec3(1.6, 1.52, 1.06), smoothstep(0.36, 0.66, tongue.g.mul(0.7).add(clod.r.mul(0.3)))).mul(
              clod.b.sub(0.5).mul(1.1).add(1),
            ),
            bank,
          ),
        );
        // one picture a metre wide, again and again along a hundred metres, is a net thrown over the hill. The same grass once more, turned and three times as large, and a third of the bank where nothing grows
        const hill = bank.mul(lamplit).toVar();
        If(hill.greaterThan(0.01), () => {
          const T = vec2(G.x.mul(0.819).sub(G.y.mul(0.574)), G.x.mul(0.574).add(G.y.mul(0.819))).toVar(),
            wide = lay(other, T.mul(0.31), macro),
            m = macro(T.mul(0.043).add(0.61)).toVar(),
            n = macro(T.mul(0.19).add(0.23)).toVar(),
            l = (c: N): N => dot(c, vec3(0.2126, 0.7152, 0.0722));
          // what the small copy says is taken back by half and said again by the large one
          const flat_ = mix(float(1), float(0.24).div(l(e.col).max(0.05)).clamp(0.5, 1.9), smoothstep(0.006, 0.05, span).mul(0.4).add(0.5)),
            big = l(wide.col).div(0.24).clamp(0.45, 1.8);
          col.mulAssign(mix(float(1), flat_.mul(big), hill));
          const bare = smoothstep(0.47, 0.56, m.r.mul(0.7).add(n.g.mul(0.3)).add(wide.h.sub(0.5).mul(0.12))).mul(hill);
          col.assign(mix(col, vec3(1.18, 1, 0.8).mul(l(col).mul(0.3).add(0.034)).mul(n.b.mul(0.5).add(0.75)), bare.mul(0.85)));
        });
        // the scans are of red earth, and a sun at the horizon paints it once more: here it is dust
        col.assign(
          mix(vec3(col.dot(vec3(0.2126, 0.7152, 0.0722))), col, 0.6).mul(mix(vec3(1.27, 0.985, 0.85), vec3(0.99, 1.02, 0.86), bank)),
        );
        // in the shade the sky paints everything blue, and grey earth under it is shallow water: it has to stay warmer than the road beside it. Small stones, the pale ones on top
        const pebble = smoothstep(0.62, 0.78, macro(G.mul(6.3)).r.mul(0.55).add(d.h.mul(0.45)))
          .mul(bank.oneMinus())
          .toVar();
        col.mulAssign(pebble.mul(0.55).add(0.94));
        // between the clods and the blades the glare is lost: a bank seen along its slope would mirror the sky and pass for snow
        shy.assign(0.92);
        rough.assign(d.rough);
        /* and its blades are millimetres: from across the valley their relief was the same net once more, lit by every lamp */ normal.assign(
          bump(
            mix(d.n, e.n, k).mul(
              hill
                .mul(smoothstep(0.006, 0.04, span))
                .mul(-0.85)
                .add(1),
            ),
            G,
            1.1,
          ),
        );
        low.assign(a.r.mul(0.62));
        gloss.mulAssign(wild.oneMinus()); // earth drinks: puddles here and there, never a lake. And a lawn is a million blades: soaked as it is, no film of water lies on it
      })
      .ElseIf(kind.lessThan(PAVING + 0.5), () => {
        // the square as they drew them in 1935: fields of lava stone between bands of travertine that run on from the edges of the avenue. Bands from far away, slabs from close by, and every slab lies its own way
        const from = vec2(g.x.abs().sub(4.5), g.y.sub(75.3)).toVar(),
          u = mod(from, 6).toVar(),
          n = floor(from.div(6)).toVar(),
          near = min(u, u.sub(6).negate()).toVar(),
          foot = pixels(g).max(0.0008).toVar();
        const on = near.lessThan(0.3).select(vec2(1), vec2(0)).toVar(),
          field = on.x.add(on.y).lessThan(0.5).toVar(),
          turn = mod(n.x.add(n.y), 2).toVar(),
          q = u.sub(0.3).toVar(),
          S = vec2(0.45, 0.9).toVar();
        If(field, () => {
          q.assign(mix(q, q.yx, turn));
          foot.assign(mix(foot, foot.yx, turn));
          q.y.addAssign(mod(floor(q.x.div(0.45)), 2).mul(0.45));
        }).Else(() => {
          q.assign(mix(q, mod(u.add(0.3), 6), on));
          S.assign(mix(vec2(1.35), vec2(0.6), on));
        });
        const slab = floor(q.div(S))
            .add(n.mul(vec2(13, 29)))
            .add(on.mul(7))
            .add(g.x.sign().mul(step(4.5, g.x.abs())).mul(3))
            .toVar(),
          a = dice(slab).toVar(),
          b = dice(slab, 3.1).toVar(),
          c = dice(slab, 7.7).toVar();
        const f = fract(q.div(S)),
          side = min(f, f.oneMinus())
            .mul(S)
            .add(macro(g.mul(3.1)).b.sub(0.5).mul(0.006)),
          cut = smoothstep(foot.add(0.006), vec2(0.003), side)
            .mul(float(0.009).div(foot.add(0.009)))
            .toVar(),
          joint = max(cut.x, cut.y).toVar();
        const strip = clamp(float(0.3).sub(near).div(foot).add(0.5), 0, 1)
            .mul(mix(vec2(1), vec2(0.1), smoothstep(vec2(2), vec2(5), foot)))
            .toVar(),
          pale = max(strip.x, strip.y).toVar();
        const d = lay(base, g, macro),
          rel = d.col.mul(gain).toVar(),
          lum = rel.dot(vec3(0.2126, 0.7152, 0.0722)),
          worn = macro(g.mul(0.043))
            .r.sub(0.5)
            .mul(0.5)
            .add(macro(g.mul(0.29)).r.sub(0.5).mul(0.35))
            .add(1);
        col.assign(
          mix(
            vec3(0.074, 0.074, 0.076).mul(lum.mul(0.7).add(0.3)).mul(a.mul(0.5).add(0.75)),
            vec3(0.36, 0.335, 0.29).mul(rel).mul(a.mul(0.26).add(0.86)),
            pale,
          )
            .mul(worn)
            .mul(joint.mul(-0.72).add(1)),
        );
        rough.assign(clamp(mix(float(0.66), float(0.52), pale).add(b.sub(0.5).mul(0.2)).add(joint.mul(0.3)), 0.3, 1));
        normal.assign(normalize(bump(d.n.mul(0.6).add(vec2(b, c).sub(0.5).mul(0.03)), g)));
        // some have sunk by a hair and keep the water inside their own four joints; stone drinks more than asphalt and goes dark
        low.assign(sunk.add(0.03).add(c.sub(0.5).mul(0.02)).add(joint.mul(0.06)));
        drink.assign(mix(0.62, 0.5, pale));
        dull.assign(b.mul(0.06).add(0.4));
        // The rain has stopped an hour ago and the whole square is damp, more here and less there, over five or six metres: a slab is never wetter than the next one by more than a hair. So a lamp lies on it as one
        // column, all the way to the feet of who looks, and what breaks it is as small as the marks of the chisel. When every slab leaned its own way and the damp had a shore, the lamps came back in patches, like a camouflage net
        const soak = smoothstep(
            0.22,
            0.78,
            macro(g.mul(0.052))
              .level(3)
              .r.mul(0.6)
              .add(macro(g.mul(0.17)).level(3).r.mul(0.4)),
          ).toVar(),
          /* two sheets, turned against each other and against the slabs, so wide that neither comes back within two strides: read small they drew the tread of a tyre */ cut_ =
            (k: number, x: number, z: number, n: number): N =>
              macro(vec2(g.x.mul(x).add(g.y.mul(z)), g.y.mul(x).sub(g.x.mul(z))).mul(k))
                .level(log2(span.mul(k * 512).max(1e-4)).max(n))
                .rgb.sub(0.5),
          chisel = cut_(0.53, 0.83, 0.557, 2.2)
            .add(cut_(0.91, 0.391, -0.92, 2.6))
            .toVar(),
          crumb = smoothstep(0.15, 0.85, d.h).mul(0.5).add(0.75);
        gloss.assign(
          soak
            .mul(0.26)
            .add(0.24)
            .add(b.sub(0.5).mul(0.035))
            .mul(chisel.b.mul(0.22).add(1))
            .mul(crumb)
            .mul(joint.mul(-0.7).add(1))
            .clamp(0, 1),
        );
        /* small: any more, and at the foot of a lit wall every hollow chose by itself between the gold and the sky, and the patches were back */ facet.assign(
          vec2(a, c)
            .sub(0.5)
            .mul(vec2(0.002, 0.006))
            .add(chisel.rg.mul(vec2(0.004, 0.011)))
            .add(d.n.mul(vec2(0.008, 0.016))),
        );
        grain.assign(0.8);
      })
      .ElseIf(kind.lessThan(COBBLES + 0.5), () => {
        // Laid square to the street, or on the slant where carts used to turn. The courses wander a hand's breadth in the length of a car and never within that of a stone: read any
        // finer, the noise folded the whole street like a cloth
        const wide0 = mask.z.mul(20).toVar(),
          slant = smoothstep(0.2, 0.1, wide0.sub(7).abs()).greaterThan(0.5).toVar(),
          P0 = p.add(dip(0.0105, 5, p).rb.sub(0.5).mul(vec2(0.1, 0.3))).toVar(),
          k = vec2(1, -1).div(base.size).toVar(),
          dist = positionView.length(),
          near = smoothstep(16, 7, dist);
        const dg = dFdx(g).toVar(),
          eg = dFdy(g).toVar(),
          step_ = min(dg.length(), eg.length()).mul(0.8).max(0.002).toVar(),
          dx0 = dFdx(P0).toVar(),
          dy0 = dFdy(P0).toVar(),
          lean45 = (q: N) => select(slant, vec2(q.x.add(q.y), q.y.sub(q.x)).mul(0.70711), q);
        // Rome never leaves its cobbles alone. Who dug for a pipe laid them again with the courses running the other way, or came late with a barrow of asphalt: rectangles, square to the kerb. `wild`: how many
        const cell = vec2(p.x.div(3.1), p.y.div(9.3)).toVar(),
          id = floor(cell).toVar(),
          o = fract(cell).sub(0.5).mul(vec2(3.1, 9.3)).toVar(),
          da = dice(id, 1.7).toVar(),
          db = dice(id, 3.1).toVar(),
          dc = dice(id, 7.7).toVar();
        const rim = min(
            db
              .mul(0.5)
              .add(0.32)
              .sub(o.x.add(dc.sub(0.5).mul(0.7)).abs()),
            dc
              .mul(dc)
              .mul(2.2)
              .add(0.55)
              .sub(o.y.add(da.sub(0.5).mul(2)).abs()),
          )
            .sub(step(wild, dice(id, 5.3)).mul(9))
            .sub(step(wide0, 1).mul(9))
            .toVar(),
          dug = rim.greaterThan(0).toVar(),
          tarred = da.greaterThan(0.76).toVar();
        // and where the street ends and a square begins, or against a kerb, a line of travertine a foot wide keeps the two apart. `setts`: how wide
        const verge = wide0.mul(0.5).sub(p.x.abs()).toVar(),
          guide = smoothstep(step_, step_.negate(), verge.sub(setts)).mul(step(1, wide0)).mul(step(0.01, setts)).toVar();
        const turn = (q: N) => select(dug, q.yx, lean45(q)),
          P = turn(P0)
            .add(select(dug, vec2(7.31, 3.17), vec2(0)))
            .toVar();
        // where the plane of the street runs, seen from the pixel: metres of uv per metre of world
        const dx = turn(dx0).toVar(),
          dy = turn(dy0).toVar(),
          wx = dg,
          wy = eg,
          det = wx.x.mul(wy.y).sub(wx.y.mul(wy.x)),
          inv = float(1).div(det.abs().max(1e-9).mul(det.lessThan(0).select(-1, 1))),
          v = w.sub(cameraPosition).normalize(),
          across = v.xz.div(max(v.y.negate(), 0.12));
        const ahead = dx
            .mul(across.x.mul(wy.y).sub(across.y.mul(wy.x)))
            .add(dy.mul(across.y.mul(wx.x).sub(across.x.mul(wx.y))))
            .mul(inv)
            .toVar(),
          run = ahead.mul(0.021).mul(near).toVar(),
          gx = dx.mul(k).toVar(),
          gy = dy.mul(k).toVar();
        const q = P.toVar(),
          depth = float(0).toVar(),
          h = float(1).toVar(),
          was = float(1).toVar(),
          steps = 10;
        Loop(steps, () => {
          h.assign(texture(base.c, deal(q, base.size)).grad(gx, gy).a);
          If(depth.greaterThanEqual(h.oneMinus()), () => {
            Break();
          });
          was.assign(h);
          depth.addAssign(1 / steps);
          q.addAssign(run.mul(1 / steps));
        });
        const over = depth.sub(h.oneMinus()),
          under = was.oneMinus().sub(depth.sub(1 / steps)),
          hit = q.sub(run.mul(clamp(over.div(over.add(under).max(1e-4)), 0, 1).div(steps))).toVar();
        const e = deal(hit, base.size).toVar(),
          t = texture(base.c, e).grad(gx, gy).toVar(),
          nn = texture(base.n, e).grad(gx, gy).ra.mul(2).sub(1).toVar(),
          a = macro(w.xz.mul(0.033)).toVar(),
          b = macro(w.xz.mul(0.19)).toVar(),
          stone = smoothstep(0.28, 0.6, t.a).toVar();
        // tyres polish two bands a lane, rubber and oil darken them; sand gathers by the kerb and in the hollows
        const wide = mask.z.mul(20).max(3),
          x = p.x.div(wide).mul(2).abs(),
          lane = smoothstep(0.24, 0.0, x.sub(0.28).abs())
            .max(smoothstep(0.2, 0.0, x.sub(0.72).abs()))
            .mul(b.r.mul(0.6).add(0.5))
            .clamp(0, 1),
          edge = smoothstep(0.86, 1.0, x.add(b.r.sub(0.5).mul(0.12)));
        // what lies against a kerb mirrors the kerb, which is dark: the picture of the street upside down leaves kerbs out, and showed a shop window there as a thread of fire
        still.assign(mix(float(1), smoothstep(0.02, 0.1, mask.z.mul(10).sub(p.x.abs())), step(0.01, mask.z)));
        const sand = clamp(
            stone
              .oneMinus()
              .mul(0.55)
              .add(edge.mul(0.5))
              .add(smoothstep(0.62, 0.8, a.b).mul(0.25)),
            0,
            0.85,
          ),
          moss = smoothstep(0.6, 0.85, b.b.mul(0.6).add(a.g.mul(0.5)))
            .mul(stone.oneMinus())
            .mul(edge.mul(0.7).add(0.3))
            .mul(0.6);
        // the ground under them gave way where the wheels pass, and a little everywhere: slopes of one or two degrees that only show when the light skims them
        const sink = x.sub(0.5).abs().sub(0.22).clamp(-0.12, 0.12).mul(x.sub(0.5).sign()).mul(p.x.sign()).mul(0.16),
          sway = vec2(b.r.sub(0.5).mul(0.07).add(sink), macro(w.xz.mul(0.13).add(0.37)).r.sub(0.5).mul(0.07)).toVar();
        col.assign(
          mix(
            mix(
              t.rgb
                .mul(vec3(0.97, 1.0, 1.04))
                .mul(a.r.sub(0.5).mul(0.55).add(1))
                .mul(lane.mul(-0.16).add(1)),
              vec3(0.09, 0.08, 0.064).mul(b.g.mul(0.5).add(0.65)),
              sand.mul(0.6),
            ),
            vec3(0.055, 0.07, 0.025),
            moss,
          )
            .mul(gain)
            .mul(stone.mul(0.34).add(0.66)),
        );
        // seen from far the joints melt into the colour, and so does their bump. A stone mirrors as one piece, not grain by grain: its lean throws the picture up and down, and hardly sideways
        rough.assign(clamp(float(0.86).sub(stone.mul(0.26)).sub(lane.mul(stone).mul(0.16)).add(sand.mul(0.12)), 0.3, 1));
        normal.assign(bump(nn.mul(smoothstep(14, 60, dist).mul(-0.45).add(1)).add(sway), hit));
        // every stone is a cushion that sits a degree or two askew: the side that turns away from the eye finds the lamp, the side that turns to it finds the dark above, and between the two there is no edge
        const dome = texture(base.n, e)
            .level(log2(max(gx.length(), gy.length()).mul(1024)).max(2.4))
            .ra.mul(2)
            .sub(1)
            .add(sway)
            .toVar(),
          turned = dome.dot(ahead.div(ahead.length().max(1e-4))).toVar(),
          soft_ = (x: N, most: number) => x.div(x.abs().div(most).add(1)),
          side = mix(smoothstep(-0.11, 0.13, turned).mul(1.25).add(0.12), float(1), smoothstep(14, 40, dist));
        gloss.assign(
          stone
            .mul(
              smoothstep(0.3, 0.72, macro(P.mul(0.85)).r)
                .mul(0.45)
                .add(0.3),
            )
            .mul(side)
            .mul(t.r.mul(3).add(0.7).clamp(0.75, 1.2))
            .add(0.02),
        );
        facet.assign(vec2(soft_(dome.x.mul(0.3), 0.02), soft_(dome.y.mul(1.5), 0.13)).mul(stone)); // the height of the stones decides where the water ends: it fills the joints first, then the low stones, and the heads of the others stay out. Nothing here may follow the street, or a puddle gets a side drawn with a ruler
        low.assign(
          clamp(
            sunk
              .add(t.a.oneMinus().mul(0.4))
              .add(t.r.sub(0.12).clamp(-0.1, 0.12).mul(0.7))
              .add(macro(P.mul(0.85)).g.sub(0.5).mul(0.16))
              .add(edge.mul(0.1).mul(b.g.add(0.4)))
              .sub(0.06)
              .sub(pour.mul(edge.mul(-0.07).add(0.125)))
              .add(
                /* where the road has sunk the rain stands: a few flat pools, metres wide */ smoothstep(0.52, 0.62, sunk)
                  .mul(pour)
                  .mul(0.34),
              ),
            0,
            1,
          ),
        );
        // under a downpour water runs over the head of every stone, and only the joints between them stay rough and black
        gloss.assign(
          mix(
            gloss,
            stone
              .mul(stone)
              .mul(side.mul(0.3).add(0.62))
              .mul(macro(P.mul(0.85)).r.mul(0.5).add(0.72))
              .clamp(0, 1),
            pour,
          ),
        );
        // The water itself is nearly black: what one sees of a wet stone is the thread of sky on the side that turns to the eye, brighter on some and missing on others, broken by the grain of the stone
        crown.assign(
          mix(
            smoothstep(0.06, 0.24, mix(turned, nn.add(sway).dot(ahead.div(ahead.length().max(1e-4))), 0.7).negate())
              .mul(
                smoothstep(0.3, 0.7, macro(P.mul(0.85)).r)
                  .mul(1.5)
                  .add(0.12),
              )
              .mul(b.r.mul(2).sub(0.35).clamp(0.15, 1.25)),
            float(0.13),
            smoothstep(NEAR[0], NEAR[1], dist),
          )
            .mul(stone)
            .mul(pour),
        );
        drink.assign(mix(0.42, 0.28, pour));
        // the seam all round what was laid again, and the asphalt that somebody poured instead of the stones: coarse, blue-black, a finger lower, torn at the rim
        const seam = smoothstep(step_.add(0.014), 0.003, rim.abs())
            .mul(clamp(float(0.016).div(step_), 0, 1))
            .toVar(),
          torn = rim
            .add(macro(g.mul(2.7)).g.sub(0.5).mul(0.07))
            .add(macro(g.mul(9.1)).b.sub(0.5).mul(0.03))
            .toVar(),
          tar = smoothstep(step_.mul(-0.7), step_.mul(0.7), torn)
            .mul(select(tarred, 1, 0))
            .toVar();
        col.mulAssign(
          seam
            .mul(-0.5)
            .add(1)
            .mul(select(dug.and(tarred.not()), db.mul(0.3).add(0.88), 1)),
        );
        If(tar.greaterThan(0.003), () => {
          const u = vec2(1, -1).div(other.size),
            at = g.mul(u).toVar(),
            c = texture(other.c, at).grad(dg.mul(u), eg.mul(u)).toVar(),
            n = texture(other.n, at).grad(dg.mul(u), eg.mul(u)).ra.mul(2).sub(1),
            worn = macro(g.mul(0.47)).r.mul(0.5).add(0.72);
          col.assign(
            mix(
              col,
              vec3(0.056, 0.056, 0.058)
                .mul(smoothstep(0.2, 0.8, c.a).mul(0.9).add(0.5))
                .mul(worn)
                .mul(gain.x.add(gain.y).add(gain.z).mul(0.5)),
              tar,
            ),
          );
          rough.assign(mix(rough, 0.86, tar));
          normal.assign(normalize(mix(normal, bump(n, g, 0.8), tar)));
          gloss.assign(mix(gloss, smoothstep(0.85, 0.25, c.a).mul(0.35).add(0.16).add(pour.mul(0.24)), tar));
          facet.assign(mix(facet, n.mul(0.05), tar));
          crown.mulAssign(tar.oneMinus());
          low.assign(mix(low, clamp(sunk.add(0.08).add(c.a.sub(0.5).mul(-0.08)).sub(pour.mul(0.16)), 0, 1), tar));
        });
        If(guide.greaterThan(0.003), () => {
          const along = p.y.add(p.x.sign().mul(0.37)).div(0.92).toVar(),
            i = floor(along).add(p.x.sign().mul(5)).toVar(),
            f = fract(along),
            gap = smoothstep(step_.add(0.007), 0.003, min(min(f, f.oneMinus()).mul(0.92), min(verge, setts.sub(verge)).abs()))
              .mul(clamp(float(0.011).div(step_), 0, 1))
              .toVar(),
            t = dice(vec2(i, 3.3), 2.1).toVar(),
            age = macro(g.mul(0.9)).toVar();
          col.assign(
            mix(col, vec3(0.27, 0.245, 0.205).mul(t.mul(0.4).add(0.76)).mul(age.r.mul(0.5).add(0.72)).mul(gap.mul(-0.72).add(1)), guide),
          );
          rough.assign(mix(rough, 0.62, guide));
          normal.assign(
            normalize(
              mix(
                normal,
                normalize(
                  bump(
                    vec2(t.sub(0.5), dice(vec2(i, 8.1), 4.4).sub(0.5))
                      .mul(0.05)
                      .add(age.gb.sub(0.5).mul(0.06)),
                    g,
                  ),
                ),
                guide,
              ),
            ),
          );
          gloss.assign(mix(gloss, smoothstep(0.3, 0.7, age.b).mul(0.34).add(0.12).mul(gap.mul(-0.8).add(1)), guide));
          facet.assign(mix(facet, vec2(t.sub(0.5).mul(0.02), dice(vec2(i, 8.1), 4.4).sub(0.5).mul(0.06)), guide));
          crown.mulAssign(guide.mul(-0.7).add(1));
        });
      })
      .Else(() => {
        // a shallow basin with nobody in it: still, a little green, ruffled where the air touches it
        // Waves that are waves: a picture of noise has corners between its points, and what the water showed came back cut out with scissors. A slow swell bends the crests, short ones ride on it and are gone before they are thinner than a pixel; here and there the air does not touch it at all
        const away = length(cameraPosition.sub(w)).toVar(),
          bent = vec2(
            sin(g.y.mul(0.83).add(time.mul(0.21))).add(sin(g.x.mul(0.47).sub(g.y.mul(0.31)).add(time.mul(0.13)))),
            sin(g.x.mul(0.71).sub(time.mul(0.17))).add(sin(g.y.mul(0.59).add(g.x.mul(0.37)))),
          ).toVar(),
          air = macro(g.mul(0.021).add(time.mul(0.0011)))
            .r.mul(1.5)
            .add(0.15)
            .toVar();
        const crest = (long: number, turn: number, pace: number, tall: number): N => {
          const k = 6.2832 / long,
            x = Math.cos(turn),
            z = Math.sin(turn);
          return vec2(x, z).mul(
            sin(
              g.x
                .mul(k * x)
                .add(g.y.mul(k * z))
                .add(bent.x.mul(1.1 + 0.12 * k * x))
                .add(bent.y.mul(0.9 - 0.12 * k * z))
                .add(time.mul(pace)),
            ).mul(tall),
          );
        };
        // Three long ones that cross at odd angles and never fall into step, a little shorter ones where the air is, almost nothing where it is not: what makes water is the smooth next to the ruffled. And small rings where something stands in it: her neck, the spear, the books that fell in
        const airy = smoothstep(
          0.38,
          0.66,
          macro(g.mul(0.043).add(vec2(time.mul(0.0016), time.mul(-0.0009))))
            .g.mul(0.7)
            .add(macro(g.mul(0.13).add(time.mul(0.0021))).r.mul(0.3)),
        ).toVar();
        const swell = crest(6.1, 0.42, 0.5, 0.064)
            .add(crest(3.3, 2.03, -0.68, 0.056))
            .add(crest(1.9, 2.86, 0.92, 0.042))
            .mul(airy.mul(0.5).add(0.5)),
          /* two, soft, and of different length. The ones of a hand and less made every upright edge in the water climb down in steps, one for each row of the picture */ short =
            crest(0.97, 1.23, 1.3, 0.034)
              .mul(smoothstep(20, 5, away))
              .add(crest(0.52, 2.44, -1.7, 0.017).mul(smoothstep(9, 2.5, away)))
              .mul(airy);
        const ring = ([x, z, r, tall]: readonly number[]): N => {
          const d = g.sub(vec2(x, z)).toVar(),
            l = length(d).max(0.01).toVar(),
            out = l.sub(r).toVar();
          return d.div(l).mul(
            sin(
              out
                .mul(23 - r * 4)
                .sub(time.mul(1.9 + r))
                .add(bent.x.mul(0.8)),
            )
              .mul(out.max(0).mul(-2.1).exp())
              .mul(smoothstep(-0.06, 0.05, out))
              .mul(tall),
          );
        };
        const stirred = STANDING.map(ring)
          .reduce((p, q) => p.add(q))
          .mul(smoothstep(20, 6, away));
        col.assign(vec3(0.02, 0.032, 0.028));
        rough.assign(0.04);
        lean.assign(swell.add(short.mul(air)).add(stirred));
        normal.assign(bump(lean.mul(0.09), g, 1));
        lean.mulAssign(0.05);
        pond.assign(1);
        melt.assign(
          smoothstep(1, 24, away)
            .mul(0.34)
            .add(
              /* what is seen at one's feet is the top of things, and the further from its own foot the softer it comes back */ smoothstep(
                11,
                2,
                away,
              ).mul(0.2),
            ),
        );
        flat.assign(0);
        low.assign(-9);
      });
    // rain on a porous floor: darker, then shiny, then a film of water. `low` is 1 in the hollows. When it pours the film lies on everything, pavements too
    gloss.assign(
      mix(gloss, mix(gloss.mul(0.55).add(0.4), gloss.mul(0.9).add(0.14), step(kind, ASPHALT + 0.5)), pour.mul(step(kind, PAVING + 0.5))),
    );
    dull.mulAssign(pour.mul(-0.6).add(1));
    const damp = smoothstep(0, 0.35, kit.wet.mul(1.5).sub(low.oneMinus().mul(0.6))).toVar();
    If(kit.rain.greaterThan(0.001).and(kit.wet.lessThan(0.5)), () => {
      damp.assign(max(damp, coins(g, smoothstep(0, 0.26, kit.wet), span).mul(0.85)));
    });
    const under = low.sub(float(1.16).sub(kit.wet.mul(0.74))).toVar(),
      /* on a pavement it only gathers, without a shore */ shore = mix(
        float(0.19),
        float(0.42),
        step(0.5, kind)
          .mul(step(kind, SIDEWALK + 0.5))
          .add(step(PAVING - 0.5, kind).mul(step(kind, PAVING + 0.5))),
      ),
      pool = smoothstep(0, shore, under).mul(flat).toVar(),
      /** Only in the middle is there enough water for a picture. Towards the rim the stones come through, and what it shows goes soft before it goes. */ deep =
        max(smoothstep(0.1, 0.34, under), pond);
    col.mulAssign(mix(1, drink, damp).mul(mix(1, 0.6, pool)));
    rough.assign(mix(mix(rough, mix(rough.mul(0.35).add(0.08), rough.mul(0.75).add(0.1), dull), damp), 0.035, pool));
    normal.assign(normalize(mix(normal, normalViewGeometry, pool.mul(0.97))));
    settle(normal, sheet, shy.mul(damp.mul(0.45).oneMinus()).mul(pour.mul(0.6).oneMinus())); // grains stand out of a thin film and go on hiding each other
    if (!mirror)
      open.assign(max(open, pool.mul(0.6))); // still water at a low angle looks down the street, where the sky is open
    else {
      // a mirror where the water stands, a long smear where it only wets. Cobbles break it in pieces: each stone is a small lens of its own
      const v = normalize(cameraPosition.sub(w)),
        film = max(pool.add(damp.mul(gloss)).clamp(0, 1).mul(flat), pond).toVar(),
        clean = max(pool, pond),
        f = float(0.03).add(
          mix(mix(grain, mix(0.78, 0.66, step(kind, SIDEWALK + 0.5)), pour), 0.97, clean).mul(clamp(v.y, 0, 1).oneMinus().pow(5)),
        );
      const sky = dot(soft, vec3(0.2126, 0.7152, 0.0722))
          .div(open.max(0.12))
          .div(Math.PI)
          .toVar(),
        /** How much of what stands up there, on this side of the street, is sky and not a house: under a wall no stone has a white edge. */ sees =
          float(1).toVar();
      If(pour.greaterThan(0.01).and(film.greaterThan(0.004)), () => {
        sees.assign(
          clamp(
            luminance(mirror.see(vec2(0, -0.06), float(0.64)))
              .div(sky.max(1e-4))
              .mul(1.15),
            0.05,
            1,
          ),
        );
      });
      const above = vec3(0.92, 1, 1.12)
        .mul(sky)
        .mul(crown)
        .mul(float(0.03).add(clamp(v.y.add(0.2), 0, 1).oneMinus().pow(5).mul(0.97)))
        .mul(8)
        .mul(sees)
        .toVar();
      open.mulAssign(
        film
          .mul(mirror.on)
          .mul(
            /* no stone lies flat: some of them always look over the roofs. Not from far away, where the eye skims them: there they see the houses at the end of the street, and a road brighter than its sky is snow */ pour
              .mul(smoothstep(0.045, 0.2, v.y))
              .mul(sees)
              .mul(-0.45)
              .add(1),
          )
          .oneMinus(),
      );
      If(film.greaterThan(0.004), () => {
        // under the rain there is no mirror: rings, a chop that never rests, and every stone just under the water still lifts its own piece of the picture
        const chop = macro(g.mul(1.7).add(vec2(time.mul(0.31), time.mul(-0.23))))
          .rg.sub(0.5)
          .mul(0.085)
          .add(
            macro(g.mul(4.3).add(vec2(time.mul(-0.4), time.mul(0.37))))
              .gb.sub(0.5)
              .mul(0.07),
          )
          .mul(kit.rain)
          .toVar();
        glow.assign(
          mirror
            .see(
              rings(kit.rain)
                .mul(2.2)
                .add(chop)
                .mul(pool)
                .add(lean)
                .add(facet.mul(mix(clean.oneMinus(), float(1), kit.rain.mul(0.45)))),
              mix(gloss.mul(-0.36).add(0.73), deep.mul(-0.37).add(0.42), clean).add(melt),
              pond,
            )
            .mul(f)
            .mul(film)
            .mul(still)
            .add(above.mul(film).mul(pool.mul(-0.7).add(1))),
        );
        If(
          kind
            .lessThan(PAVING + 1.5)
            .and(pond.lessThan(0.5))
            .and(behind()),
          () => {
            glow.addAssign(trail(facet.mul(clean.oneMinus()), kit.rain).mul(film));
          },
        );
        // up a slope there is no picture: the lamps one by one. From afar a pixel holds many stones, and each of them leans its own way
        const off = mirror.off.toVar();
        If(off.greaterThan(0.004).and(pond.lessThan(0.5)), () => {
          glow.addAssign(
            streaks(
              normal,
              rough
                .pow(4)
                .max(MILD)
                .add(smoothstep(0.004, 0.09, span).mul(0.03)),
              soft,
            )
              .mul(film)
              .mul(still)
              .mul(off),
          );
        });
        // a wet street that shines right up to the rubber has a scooter pasted on it
        glow.mulAssign(spare.mul(0.9).add(0.1));
      });
    }
    return vec4(col, 1);
  });
  const nodes = {
    colorNode: colour(),
    roughnessNode: rough,
    metalnessNode: null,
    normalNode: normal,
    emissiveNode: glow,
    lightMapNode: soft,
    aoNode: spare,
    lampNode: flooded,
  };
  return () => {
    const m = new StreetMaterial();
    Object.assign(m, nodes, { shadowSide: DoubleSide, vertexColors: false, metalness: 0 });
    m.userData.wet = !!mirror;
    return m;
  };
}
const CELLS = new Vector2();
/** A soft hump, one in the middle. */
function exp_(x: N): N {
  return x.mul(x).negate().exp();
}
