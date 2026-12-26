// Plaster and everything that is cast, cut or fired: paint over an older coat over the bare render, stained by water.
import { Vector2, Vector3 } from "three/webgpu";
import * as TSL from "three/tsl";
import { knob } from "../../core/family.ts";
import { dice, lay, pixels, type Macro, type Tile } from "./surface.ts";

const { If, float, floor, fract, max, min, mix, mod, smoothstep, vec2, vec3 } = TSL as any;
type N = any;

/** What makes one mineral different from another: numbers, read when it is drawn. */
export interface Mineral {
  /** Turns the texture into a change around one, and how much of it shows through the paint. */ gain: Vector3;
  show: number;
  /** 1 for painted plaster, with its older coats. */ plaster?: number;
  /** Dark patches on sills and kerbs. */ dim?: number;
  /** Colour that is always there, when the texture shows only in part. */ rest?: Vector3;
  /** How deep its joints are. */ cut?: number;
  /** 1 joints of cement blocks, 2 thin joints between slabs, 3 the low courses of a palace of 1935, `size` metres each. */ joints?: number;
  size?: Vector2;
}
const own = <K extends keyof Mineral>(k: K, start: any) => knob(start, (l) => (l.mineral as Mineral | undefined)?.[k]);
const gain = own("gain", new Vector3(1, 1, 1)),
  show = own("show", 1),
  plaster = own("plaster", 0),
  dim = own("dim", 0),
  joints = own("joints", 0),
  size = own("size", new Vector2(1, 1)),
  rest = own("rest", new Vector3(0, 0, 0)),
  cut = own("cut", 0);

/** Colour, roughness and bump at `p` metres. `mask`: under a sill, near the ground, under the eaves, inside a channel. */
export function mineral(base: Tile, under: Tile, macro: Macro, p: N, paint: N, age: N, mask: N) {
  const d = lay(base, p, macro),
    a = macro(p.mul(vec2(0.055, 0.075))).toVar(),
    b = macro(p.mul(0.37)).toVar(),
    run = macro(p.mul(vec2(0.52, 0.05))).g,
    blot = macro(p.mul(vec2(0.021, 0.027)).add(0.37));
  const col = paint
      .mul(d.col.mul(gain).mul(show).add(rest))
      .mul(smoothstep(0.5, 0.15, d.h).mul(cut).mul(-0.45).add(1))
      .toVar(),
    nrm = d.n.mul(cut.mul(0.8).add(1)).toVar(),
    rough = d.rough.toVar();
  // stone in courses is sorted at the quarry: half of the wide stains that a wall gets when it is made in one go
  const sorted = joints.greaterThan(2.5).select(float(0.5), float(1)).toVar();
  col.mulAssign(
    a.r
      .sub(0.5)
      .mul(sorted)
      .mul(0.6)
      .add(1)
      .mul(b.r.sub(0.5).mul(0.22).add(1))
      .mul(
        mix(
          vec3(1.05, 1.01, 0.95),
          vec3(0.9, 0.84, 0.8),
          smoothstep(0.25, 0.75, blot.r.mul(0.7).add(a.b.mul(0.3)).sub(0.5).mul(sorted).add(0.5)),
        ),
      ),
  );
  If(plaster.greaterThan(0.5), () => {
    const old = lay(under, p.mul(0.8), macro),
      lost = smoothstep(
        0.0,
        0.05,
        a.b
          .mul(0.34)
          .add(b.r.mul(0.3))
          .add(mask.y.mul(0.34))
          .add(mask.x.mul(0.1))
          .add(old.h.mul(0.05))
          .sub(float(1.0).sub(age.mul(0.42))),
      ).toVar(),
      rim = lost.mul(lost.oneMinus()).mul(4);
    col.assign(
      mix(col, vec3(0.34, 0.3, 0.245).mul(old.col.div(0.42)), lost)
        .mul(rim.mul(-0.35).add(1))
        .mul(smoothstep(0.35, 0.9, b.a).mul(age).mul(-0.5).add(1)),
    );
    // horizontal channels and other hollows keep the dirt; the hand of the plasterer leaves slow waves that only low sun can see
    nrm.assign(mix(nrm.mul(0.9), old.n.mul(1.3), lost).add(macro(p.mul(0.11)).rg.sub(0.5).mul(0.16)));
    rough.assign(mix(rough, 0.95, lost));
    col.mulAssign(mask.w.mul(-0.55).add(1));
  });
  // rain: streaks under sills and copings, splashes at the foot, soot under the eaves
  const streak = smoothstep(0.32, 0.72, run.add(mask.x.mul(0.35)).add(b.r.mul(0.1)))
      .mul(mask.x)
      .mul(age.mul(0.6).add(0.4)),
    foot = smoothstep(0.35, 1.0, mask.y.add(a.r.mul(0.45)).add(b.b.mul(0.2)).sub(0.35)),
    cap = smoothstep(0.35, 0.9, mask.z.add(b.r.mul(0.5)).sub(0.25))
      .mul(age.mul(0.7).add(0.3))
      .mul(joints.greaterThan(2.5).select(float(0), float(1)));
  col.mulAssign(
    mix(vec3(1), vec3(0.45, 0.43, 0.39), streak.mul(0.62))
      .mul(mix(vec3(1), vec3(0.55, 0.51, 0.43), foot.mul(0.65)))
      .mul(mix(vec3(1), vec3(0.52, 0.5, 0.45), cap.mul(0.5)))
      .mul(
        smoothstep(0.45, 0.8, b.b.mul(0.6).add(a.g.mul(0.5)))
          .mul(dim)
          .mul(smoothstep(0.15, 0.29, age))
          .oneMinus(),
      ),
  ); // stone that says it is young has no patches: they have an outline, and on a long low wall they are camouflage
  If(joints.greaterThan(0.5), () => {
    const q = vec2(p.x.div(size.x).add(mod(floor(p.y.div(size.y)), 2).mul(0.5)), p.y.div(size.y)).toVar(),
      f = fract(q).toVar(),
      one = dice(floor(q)),
      side = min(f, f.oneMinus()).mul(size).toVar();
    If(joints.lessThan(1.5), () => {
      col.mulAssign(
        max(smoothstep(0.03, 0.0, side.x), smoothstep(0.02, 0.0, side.y))
          .mul(-0.35)
          .add(1)
          .mul(one.mul(0.2).add(0.9)),
      );
    })
      .ElseIf(joints.greaterThan(2.5), () => {
        // Courses a forearm high that run the whole length of the front, and in each of them the uprights fall where the slab happened to end. The long lines are what one reads from across the square,
        // the uprights are half as strong; every course has a tone of its own because it came off one saw
        const row = floor(p.y.div(size.y)).toVar(),
          long = size.x.mul(dice(vec2(row, 3.7)).mul(0.5).add(0.8)).toVar(),
          u = p.x
            .div(long)
            .add(dice(vec2(row, 9.1)).mul(7))
            .toVar(),
          fu = fract(u),
          fv = fract(p.y.div(size.y)),
          dx = min(fu, fu.oneMinus()).mul(long),
          dy = min(fv, fv.oneMinus()).mul(size.y);
        const px = max(pixels(p), 0.0005).toVar(),
          line = (d: N, w: number, k: number, aa: N) =>
            smoothstep(aa.add(w), float(w * 0.4), d)
              .mul(max(float(w * 2.6).div(aa.add(w * 2.6)), 0.42))
              .mul(-k)
              .add(1),
          tone = dice(vec2(floor(u), row))
            .sub(0.5)
            .mul(0.075)
            .add(dice(vec2(row, 5.3)).sub(0.5).mul(0.085))
            .add(1.03);
        // the holes of the reeds lie along the beds: long as a finger, thin as a straw, gone before they are smaller than a pixel
        const reeds = smoothstep(
          0.6,
          0.74,
          macro(p.mul(vec2(0.62, 5.4)))
            .b.mul(0.55)
            .add(macro(p.mul(vec2(1.7, 11.0))).g.mul(0.45)),
        ).mul(smoothstep(0.03, 0.008, px.y));
        col.mulAssign(
          tone
            .mul(line(dy, 0.006, 0.42, px.y))
            .mul(line(dx, 0.004, 0.26, px.x))
            .mul(reeds.mul(-0.2).add(1)),
        );
        nrm.mulAssign(0.7);
        col.assign(min(col.mul(vec3(1.34, 1.275, 1.145)), vec3(0.84)));
        // Water comes over the coping where the lead is bent, not everywhere: a few places, and each tongue as long as the gutter has been broken
        const where = smoothstep(
            0.5,
            0.66,
            macro(vec2(p.x.mul(0.043), 0.31))
              .r.mul(0.6)
              .add(macro(vec2(p.x.mul(0.17), 0.77)).g.mul(0.4)),
          ),
          thread = macro(vec2(p.x.mul(0.83), p.y.mul(0.012))).r,
          reach = where
            .mul(smoothstep(0.3, 0.78, thread))
            .mul(0.95)
            .toVar();
        const tongue = smoothstep(0.0, 0.45, mask.z.sub(reach.oneMinus())).mul(smoothstep(0.02, 0.2, reach)),
          film = smoothstep(0.82, 1.0, mask.z.add(b.r.sub(0.5).mul(0.12)));
        col.mulAssign(mix(vec3(1), vec3(0.42, 0.4, 0.37), min(tongue.mul(0.62).add(film.mul(0.28)), 0.8)));
      })
      .Else(() => {
        // travertine: thin joints, every slab cut from another part of the quarry
        // From across a square only the courses are left: long lines one above the other, never a wall of bricks
        const aa = max(pixels(p).x, 0.0005).toVar(),
          soot = smoothstep(0.18, 0.86, mask.z.mul(1.05).add(run.sub(0.5).mul(1.15)).add(b.r.sub(0.5).mul(0.4))).mul(
            smoothstep(0, 0.14, mask.z),
          ),
          line = (d: N, w: number, k: number) =>
            smoothstep(float(w).add(aa), w * 0.5, d)
              .mul(float(w * 1.8).div(aa.add(w * 1.8)))
              .mul(-k)
              .add(1);
        col.mulAssign(
          one
            .mul(0.2)
            .add(dice(vec2(floor(q.y), 5.3)).mul(0.05))
            .add(0.93)
            .mul(line(side.y, 0.007, 0.5))
            .mul(line(side.x, 0.006, 0.5)),
        );
        nrm.mulAssign(0.7);
        // cream, not grey; and under the coping, where the water comes off the roof, ninety years of black that runs down in tongues
        col.assign(min(col.mul(vec3(1.34, 1.265, 1.115)), vec3(0.84)));
        col.mulAssign(mix(vec3(1), vec3(0.3, 0.285, 0.262), soot.mul(0.86)));
      });
  });
  // Holes and trowel marks are a few millimetres: once a pixel is wider than they are, the wall is flat. What the smaller copies of the picture still hold is not relief, it is the squares
  // they were packed in, and a lamp right above a wall lights them up one by one
  const px = pixels(p).toVar(),
    wide = max(px.x, px.y),
    worn = plaster.greaterThan(0.5).select(smoothstep(0.022, 0.006, wide), smoothstep(0.0085, 0.0022, wide));
  nrm.mulAssign(mix(float(1), worn.mul(0.88).add(0.12), max(plaster, smoothstep(1.4, 1.6, joints)).clamp(0, 1)));
  return { col, rough, nrm, a, plaster };
}
